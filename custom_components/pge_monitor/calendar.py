from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.util.dt import utcnow
from .entity import Base
from .time_utils import utc
from .changes import calendar_description

async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data.settings["calendar"]:
        async_add_entities([Calendar(entry.runtime_data, "calendar")])

class Calendar(Base, CalendarEntity):
    def events(self):
        events = []
        data = self.coordinator.address_data
        city = data.get("city_label", "").split(" / ")[-1]
        street = data.get("street_label", "") if data.get("street_sym") else ""
        address = ", ".join(x for x in (city, street) if x) or self.coordinator.address_title
        for r in self.coordinator.calendar_rows():
            if not r["start"] or not r["end"] or utc(r["end"]) <= utc(r["start"]):
                continue
            events.append(CalendarEvent(start=r["start"], end=r["end"], summary=("[Archiwum] " if r.get("archived") else "") + ("PGE – Awaria" if r["kind"] == "failure" else "PGE – Planowane wyłączenie") + " – " + self.coordinator.address_title, description=calendar_description(r), location=r["location"] or address, uid=r["uid"]))
        return sorted(events, key=lambda e:utc(e.start))

    @property
    def event(self):
        now = utcnow()
        return next((e for e in self.events() if utc(e.end) > utc(now)), None)

    async def async_get_events(self, hass, start_date, end_date):
        return [e for e in self.events() if utc(e.start) < utc(end_date) and utc(e.end) > utc(start_date)]
