import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import selector
from .api import API
from .const import DOMAIN, DEFAULTS

class Flow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    @property
    def api(self):
        return API(async_get_clientsession(self.hass))

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                rows = await self.api.cities(user_input["city"].strip())
                self.cities = {str(r["citySym"]): " / ".join(str(r.get(k, "")) for k in ("voivodeshipName", "countyName", "cityName")) for r in rows if r.get("citySym")}
                if self.cities:
                    return await self.async_step_pick_city()
                errors["base"] = "not_found"
            except Exception:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required("city"): str}), errors=errors)

    async def async_step_pick_city(self, user_input=None):
        if user_input is not None:
            self.city = user_input["city_sym"]
            return await self.async_step_street()
        return self.async_show_form(step_id="pick_city", data_schema=vol.Schema({vol.Required("city_sym"): vol.In(self.cities)}))

    async def async_step_street(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                rows = await self.api.streets(self.city, user_input.get("street", "").strip())
                self.streets = {str(r["symUl"]): r["name"] for r in rows if r.get("symUl") and r.get("name")}
                if not self.streets and user_input.get("street", "").strip():
                    errors["base"] = "not_found"
                else:
                    self.streets["ALL"] = "Cała miejscowość / Entire city"
                    return await self.async_step_pick_street()
            except Exception:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="street", data_schema=vol.Schema({vol.Optional("street", default=""): str}), errors=errors)

    async def async_step_pick_street(self, user_input=None):
        if user_input is not None:
            self.street = user_input["street_sym"]
            return await self.async_step_finish()
        return self.async_show_form(step_id="pick_street", data_schema=vol.Schema({vol.Required("street_sym"): vol.In(self.streets)}))

    async def async_step_finish(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(f"{self.city}:{self.street}")
            self._abort_if_unique_id_configured()
            data = {"city_sym": self.city, "street_sym": None if self.street == "ALL" else self.street, "city_label": self.cities[self.city], "street_label": self.streets[self.street]}
            return self.async_create_entry(title=user_input["name"], data=data, options={k:user_input[k] for k in DEFAULTS})
        return self.async_show_form(step_id="finish", data_schema=vol.Schema({vol.Required("name", default=self.cities[self.city].split(" / ")[-1] + " " + self.streets[self.street]): str, **fields(DEFAULTS)}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()

def fields(values):
    return {vol.Required("interval", default=values["interval"]): vol.All(vol.Coerce(int), vol.Range(min=5,max=120)), **{vol.Required(k, default=values[k]): bool for k in ("planned", "failures", "calendar")}}

class Options(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields(DEFAULTS | dict(self.config_entry.options))))
