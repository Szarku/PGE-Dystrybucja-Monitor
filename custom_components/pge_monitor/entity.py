from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from datetime import timedelta
from .const import DOMAIN, VERSION
from .naming import device_name

class Base(CoordinatorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        entry = coordinator.entry
        self.key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=device_name(entry.title), manufacturer="PGE Dystrybucja", sw_version=VERSION)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_interval(self.hass, self._tick, timedelta(minutes=1)))

    async def _tick(self, now):
        self.async_write_ha_state()

    @property
    def icon(self):
        if self.key == "api_available":
            return "mdi:cloud-check-outline" if self.coordinator.health.ok else "mdi:cloud-off-outline"
        if self.key in ("api_response_ms", "api_consecutive_errors", "api_last_success"):
            return {"api_response_ms": "mdi:timer-outline", "api_consecutive_errors": "mdi:alert-circle-outline", "api_last_success": "mdi:cloud-check-outline"}[self.key]
        if self.key == "status":
            return {"failure": "mdi:alert-octagon", "planned_active": "mdi:flash-off", "planned": "mdi:calendar-clock", "clear": "mdi:check-circle-outline"}.get(self.coordinator.snapshot()["status"], "mdi:help-circle-outline")
        if self.key in ("failure", "planned", "outage"):
            active = self.coordinator.snapshot()[self.key]
            return {"failure": ("mdi:alert-circle", "mdi:shield-check-outline"), "planned": ("mdi:calendar-clock", "mdi:calendar-check"), "outage": ("mdi:flash-off", "mdi:flash")}[self.key][0 if active else 1]
        return {"failure_count": "mdi:alert-circle-outline", "planned_count": "mdi:calendar-multiple", "next_start": "mdi:calendar-start", "next_end": "mdi:calendar-end", "hours": "mdi:timer-outline", "restoration": "mdi:flash", "updated": "mdi:update", "calendar": "mdi:calendar-month", "refresh": "mdi:refresh", "planned_duration": "mdi:timer-outline", "restoration_hours": "mdi:timer-sand", "planned_list": "mdi:calendar-range", "failure_list": "mdi:alert-outline", "affected_area": "mdi:map-marker-radius-outline"}.get(self.key)
