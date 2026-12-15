import logging
import asyncio
from time import monotonic
from .health import Health
from datetime import timedelta
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.dt import utcnow
from .api import API, normalize
from .const import DEFAULTS, DOMAIN
from homeassistant.helpers.storage import Store
from .history import reconcile, archived_rows, validate_history, needs_save
from .changes import detect_changes
from .address import history_key
from .details import snapshot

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
        self.history_last_saved = None
        self._persisted_history = {}
        self.history_invalid_records = 0
        self._event_baseline_ready = False
        self._clock_listeners = {}
        self._clock_cancel = None
        super().__init__(hass, logging.getLogger(__name__), name=entry.title, update_interval=timedelta(minutes=self.settings["interval"]))

    @callback
    def async_add_clock_listener(self, listener, *, health=False):
        """One clock per address; health diagnostics also update on repeated failures."""
        self._clock_listeners[listener] = health
        if self._clock_cancel is None:
            self._clock_cancel = async_track_time_interval(self.hass, self._async_clock_tick, timedelta(minutes=1))

        @callback
        def remove():
            self._clock_listeners.pop(listener, None)
            if not self._clock_listeners and self._clock_cancel is not None:
                self._clock_cancel()
                self._clock_cancel = None

        return remove

    @callback
    def _async_clock_tick(self, now):
        # HA does not notify listeners for consecutive coordinator failures.
        # On success, diagnostics are already updated by the normal coordinator.
        for listener, health in tuple(self._clock_listeners.items()):
            if (health and not self.last_update_success) or (not health and self.last_update_success):
                listener()

    async def async_load_history(self):
        raw = await self.history_store.async_load()
        self.history, self.history_invalid_records = validate_history(raw)
        self._persisted_history = self.history
        if self.history_invalid_records:
            logging.getLogger(__name__).warning("PGE history: ignored %s invalid records; valid records retained", self.history_invalid_records)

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
            if needs_save(self._persisted_history, history):
                await self.history_store.async_save(history)
                self._persisted_history = history
                self.history_last_saved = utcnow()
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
        data = self.data or {}
        return snapshot(data.get("rows", []), utcnow(), data.get("updated"))
