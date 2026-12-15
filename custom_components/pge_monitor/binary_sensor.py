from homeassistant.components.binary_sensor import BinarySensorEntity
from .entity import Base

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Binary(entry.runtime_data, key) for key in ("failure", "planned", "outage")])

class Binary(Base, BinarySensorEntity):
    @property
    def is_on(self):
        return self.coordinator.snapshot()[self.key]
