from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .const import DOMAIN, PLATFORMS
from .coordinator import Coordinator

async def async_setup_entry(hass, entry):
    coordinator = Coordinator(hass, entry, async_get_clientsession(hass))
    await coordinator.async_load_history()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(reload_entry))
    return True

async def reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    from homeassistant.helpers.storage import Store
    from .address import history_keys
    for key in history_keys(DOMAIN, entry.entry_id, entry.data):
        await Store(hass, 1, key).async_remove()
