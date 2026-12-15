from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from .entity import Base

KEYS = ("status", "failure_count", "planned_count", "next_start", "next_end", "hours", "restoration", "updated")
async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Sensor(entry.runtime_data, key) for key in KEYS])

class Sensor(Base, SensorEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        if key in ("next_start", "next_end", "restoration", "updated"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        if key == "hours":
            self._attr_native_unit_of_measurement = "h"
        if key == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["failure", "planned_active", "planned", "clear"]

    @property
    def native_value(self):
        return self.coordinator.snapshot()[self.key]

    @property
    def extra_state_attributes(self):
        if self.key == "status":
            return {"outages": [{**r, "start": r["start"].isoformat() if r["start"] else None, "end": r["end"].isoformat() if r["end"] else None} for r in self.coordinator.data["rows"]]}
        return None
