from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from .entity import Base
from homeassistant.helpers.entity import EntityCategory

HEALTH_KEYS = ("api_response_ms", "api_consecutive_errors", "api_last_success")
from .details import details
from homeassistant.util.dt import utcnow

KEYS = ("status", "failure_count", "planned_count", "next_start", "next_end", "hours", "restoration", "updated", "planned_duration", "restoration_hours", "planned_list", "failure_list", "affected_area")
async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Sensor(entry.runtime_data, key) for key in KEYS + HEALTH_KEYS])

class Sensor(Base, SensorEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        if key in HEALTH_KEYS:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if key == "api_response_ms":
            self._attr_native_unit_of_measurement = "ms"
            self._attr_device_class = SensorDeviceClass.DURATION
        if key in ("api_last_success", "next_start", "next_end", "restoration", "updated"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        if key in ("hours", "planned_duration", "restoration_hours"):
            self._attr_native_unit_of_measurement = "h"
        if key == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["failure", "planned_active", "planned", "clear"]

    @property
    def available(self):
        if self.key in HEALTH_KEYS:
            return self.coordinator.health.ok is not None
        return super().available

    def _details(self):
        return details((self.coordinator.data or {}).get("rows", []), utcnow())

    @property
    def native_value(self):
        if self.key in HEALTH_KEYS:
            return self.coordinator.health.snapshot()[self.key]
        if self.key in ("planned_duration", "restoration_hours", "planned_list", "failure_list", "affected_area"):
            return self._details()[self.key]
        return self.coordinator.snapshot()[self.key]

    @property
    def extra_state_attributes(self):
        if self.key in ("planned_list", "failure_list", "affected_area"):
            data = self._details()
            if self.key == "affected_area":
                return {"areas": data["areas"], "outages": data["planned_events"] + data["failure_events"]}
            return {"outages": data["planned_events" if self.key == "planned_list" else "failure_events"]}
        if self.key == "status":
            return {"outages": [{**r, "start": r["start"].isoformat() if r["start"] else None, "end": r["end"].isoformat() if r["end"] else None} for r in self.coordinator.data["rows"]]}
        return None
