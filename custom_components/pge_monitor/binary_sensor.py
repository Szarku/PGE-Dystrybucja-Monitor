from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.entity import EntityCategory
from .entity import Base

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Binary(entry.runtime_data, key) for key in ("failure", "planned", "outage", "api_available")])

class Binary(Base, BinarySensorEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        if key == "api_available":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def available(self):
        if self.key == "api_available":
            return self.coordinator.health.ok is not None
        return super().available

    @property
    def extra_state_attributes(self):
        if self.key == "api_available":
            h = self.coordinator.health
            return {"last_error": h.last_error, "last_attempt": h.last_attempt.isoformat() if h.last_attempt else None,
                    "data_update_success": self.coordinator.last_update_success}
        return None

    @property
    def is_on(self):
        if self.key == "api_available":
            return self.coordinator.health.ok
        return self.coordinator.snapshot()[self.key]
