import logging
from datetime import timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.dt import utcnow
from .api import API, normalize
from .const import DEFAULTS

class Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, session):
        self.entry = entry
        self.settings = DEFAULTS | dict(entry.options)
        self.api = API(session)
        super().__init__(hass, logging.getLogger(__name__), name=entry.title, update_interval=timedelta(minutes=self.settings["interval"]))

    async def _async_update_data(self):
        try:
            rows = normalize(await self.api.outages(self.entry.data["city_sym"], self.entry.data.get("street_sym")))
            rows = [r for r in rows if self.settings["failures" if r["kind"] == "failure" else "planned"]]
            return {"rows": rows, "updated": utcnow()}
        except Exception as exc:
            raise UpdateFailed(f"PGE: {exc}") from exc

    def snapshot(self):
        now = utcnow()
        rows = self.data["rows"] if self.data else []
        active = [r for r in rows if (r["start"] is None or r["start"] <= now) and (r["end"] is None or r["end"] > now)]
        failures = [r for r in active if r["kind"] == "failure"]
        upcoming = sorted((r for r in rows if r["kind"] == "planned" and r["start"] and r["start"] > now), key=lambda r:r["start"])
        planned_active = [r for r in active if r["kind"] == "planned"]
        nxt = upcoming[0] if upcoming else {}
        return dict(status="failure" if failures else "planned_active" if planned_active else "planned" if upcoming else "clear", failure=bool(failures), planned=bool(upcoming), outage=bool(active), failure_count=len(failures), planned_count=len(upcoming), next_start=nxt.get("start"), next_end=nxt.get("end"), hours=round((nxt["start"]-now).total_seconds()/3600,2) if nxt else None, restoration=max((r["end"] for r in failures if r["end"]), default=None) if all(r["end"] for r in failures) else None, updated=self.data["updated"] if self.data else None)
