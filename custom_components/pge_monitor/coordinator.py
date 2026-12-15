import logging
import asyncio
from time import monotonic
from .health import Health
from datetime import timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.dt import utcnow
from .api import API, normalize
from .const import DEFAULTS, DOMAIN
from homeassistant.helpers.storage import Store
from .history import reconcile, archived_rows
from .changes import detect_changes
from .address import history_key

class Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, session):
        self.entry = entry
        self.address_data = dict(entry.data)
        self.address_title = entry.title
        self.settings = DEFAULTS | dict(entry.options)
        self.api = API(session, hass.data.setdefault(f"{DOMAIN}_request_limiter", asyncio.Semaphore(2)))
        self.health = Health()
        self.history_store = Store(hass, 1, history_key(DOMAIN, entry.entry_id, self.address_data))
        self.history = {}
        self._event_baseline_ready = False
        super().__init__(hass, logging.getLogger(__name__), name=entry.title, update_interval=timedelta(minutes=self.settings["interval"]))

    async def async_load_history(self):
        self.history = await self.history_store.async_load() or {}

    def calendar_rows(self):
        rows = (self.data or {}).get("rows", [])
        return rows + [r for r in archived_rows(self.history, utcnow())
                       if self.settings["failures" if r["kind"] == "failure" else "planned"]]

    async def _async_update_data(self):
        started = monotonic()
        try:
            async with asyncio.timeout(60):
                rows = normalize(await self.api.outages(self.address_data["city_sym"], self.address_data.get("street_sym")))
        except Exception as exc:
            self.health.record(utcnow(), monotonic() - started, exc)
            raise UpdateFailed(f"PGE API: {type(exc).__name__}") from exc
        now = utcnow()
        self.health.record(now, monotonic() - started)
        try:
            history = reconcile(self.history, rows, now)
            changes = list(detect_changes(self.history, history, now)) if self._event_baseline_ready else []
            if history != self.history:
                await self.history_store.async_save(history)
                self.history = history
            self._event_baseline_ready = True
            for change in changes:
                if self.settings["failures" if change["kind"] == "failure" else "planned"]:
                    self.hass.bus.async_fire("pge_monitor_outage", {
                        **change, "entry_id": self.entry.entry_id,
                        "address": self.address_title,
                    })
            rows = [r for r in rows if self.settings["failures" if r["kind"] == "failure" else "planned"]]
            return {"rows": rows, "updated": now}
        except Exception as exc:
            raise UpdateFailed(f"PGE local processing: {type(exc).__name__}") from exc

    def snapshot(self):
        now = utcnow()
        rows = self.data["rows"] if self.data else []
        active = [r for r in rows if (r["start"] is None or r["start"] <= now) and (r["end"] is None or r["end"] > now)]
        failures = [r for r in active if r["kind"] == "failure"]
        upcoming = sorted((r for r in rows if r["kind"] == "planned" and r["start"] and r["start"] > now), key=lambda r:r["start"])
        planned_active = [r for r in active if r["kind"] == "planned"]
        nxt = upcoming[0] if upcoming else {}
        return dict(status="failure" if failures else "planned_active" if planned_active else "planned" if upcoming else "clear", failure=bool(failures), planned=bool(upcoming), outage=bool(active), failure_count=len(failures), planned_count=len(upcoming), next_start=nxt.get("start"), next_end=nxt.get("end"), hours=round((nxt["start"]-now).total_seconds()/3600,2) if nxt else None, restoration=max((r["end"] for r in failures if r["end"]), default=None) if all(r["end"] for r in failures) else None, updated=self.data["updated"] if self.data else None)
