from homeassistant.components.button import ButtonEntity
from .entity import Base

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Refresh(entry.runtime_data, "refresh")])

class Refresh(Base, ButtonEntity):
    @property
    def available(self):
        return True

    async def async_press(self):
        await self.coordinator.async_request_refresh()
