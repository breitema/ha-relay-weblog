"""Configuration UI for Relay WebLog 250."""
import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .api import WebLogClient, WebLogError
from .const import DOMAIN, DEFAULT_SCAN_INTERVAL


class RelayWebLogFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                client = WebLogClient(async_get_clientsession(self.hass), user_input["url"], user_input["password"])
                await client.login()
                info = await client.get_meter(user_input["meter_uid"])
                meter = info["meter"]
                identifier = meter.get("ID", str(user_input["meter_uid"]))
                await self.async_set_unique_id(f"{user_input['url'].rstrip('/')}_{user_input['meter_uid']}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f"WebLog {identifier}", data=user_input)
            except (WebLogError, KeyError, TypeError, ValueError):
                errors["base"] = "cannot_connect"
        schema = vol.Schema({
            vol.Required("url", default="http://192.168.140.26"): str,
            vol.Required("password"): str,
            vol.Required("meter_uid", default=1): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Optional("scan_interval", default=DEFAULT_SCAN_INTERVAL): vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
