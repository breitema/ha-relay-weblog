"""Configuration UI for Relay WebLog 250."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig, SelectSelectorMode
from .api import WebLogClient, WebLogError
from .const import DOMAIN, DEFAULT_SCAN_INTERVAL


def _meter_name(meter):
    name = meter.get("TXT1") or meter.get("ID") or "Meter"
    return f"{name} (UID {meter['UID']})"


def _meter_label(meter):
    details = [
        f"UID {meter['UID']}",
        meter.get("ID"),
        meter.get("TXT1"),
        meter.get("MEDIUM"),
    ]
    return " - ".join(str(detail) for detail in details if detail)


def _entry_title(selected_uids, meters):
    meter_by_uid = {str(meter["UID"]): meter for meter in meters}
    names = [_meter_name(meter_by_uid[str(uid)]) for uid in selected_uids]
    return f"WebLog {', '.join(names)}"


class RelayWebLogFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                client = WebLogClient(
                    async_get_clientsession(self.hass),
                    user_input["url"],
                    user_input["password"],
                )
                await client.login()
                self._meters = await client.get_meters()
                if not self._meters:
                    errors["base"] = "no_meters_found"
                else:
                    self._user_data = user_input
                    return await self.async_step_meters()
            except (WebLogError, KeyError, TypeError, ValueError):
                errors["base"] = "cannot_connect"
        schema = vol.Schema({
            vol.Required("url", default="http://192.168.140.26"): str,
            vol.Required("password"): str,
            vol.Optional("scan_interval", default=DEFAULT_SCAN_INTERVAL): vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_meters(self, user_input=None):
        errors = {}
        meters_by_uid = {str(meter["UID"]): meter for meter in self._meters}
        if user_input is not None:
            selected_uids = user_input["meter_uids"]
            if not selected_uids or any(uid not in meters_by_uid for uid in selected_uids):
                errors["base"] = "invalid_meter_selection"
            else:
                selected_uids = [int(uid) for uid in selected_uids]
                first_uid = selected_uids[0]
                await self.async_set_unique_id(
                    f"{self._user_data['url'].rstrip('/')}_{first_uid}"
                )
                self._abort_if_unique_id_configured()
                data = {
                    **self._user_data,
                    "meter_uid": first_uid,
                }
                options = {
                    "meter_uids": selected_uids,
                    "meter_names": {
                        str(uid): _meter_name(meters_by_uid[str(uid)])
                        for uid in selected_uids
                    },
                }
                return self.async_create_entry(
                    title=_entry_title(selected_uids, self._meters),
                    data=data,
                    options=options,
                )

        schema = vol.Schema({
            vol.Required("meter_uids"): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        {"label": _meter_label(meter), "value": str(meter["UID"])}
                        for meter in self._meters
                    ],
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            )
        })
        return self.async_show_form(step_id="meters", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return RelayWebLogOptionsFlow(config_entry)


class RelayWebLogOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        errors = {}
        try:
            client = WebLogClient(
                async_get_clientsession(self.hass),
                self.config_entry.data["url"],
                self.config_entry.data["password"],
            )
            await client.login()
            meters = await client.get_meters()
            if not meters:
                errors["base"] = "no_meters_found"
        except (WebLogError, KeyError, TypeError, ValueError):
            meters = []
            errors["base"] = "cannot_connect"

        meters_by_uid = {str(meter["UID"]): meter for meter in meters}
        if user_input is not None and not errors:
            selected_uids = user_input["meter_uids"]
            if not selected_uids or any(uid not in meters_by_uid for uid in selected_uids):
                errors["base"] = "invalid_meter_selection"
            else:
                selected_uids = [int(uid) for uid in selected_uids]
                return self.async_create_entry(
                    title="",
                    data={
                        "meter_uids": selected_uids,
                        "meter_names": {
                            str(uid): _meter_name(meters_by_uid[str(uid)])
                            for uid in selected_uids
                        },
                    },
                )

        current_uids = self.config_entry.options.get(
            "meter_uids",
            [self.config_entry.data["meter_uid"]],
        )
        current_uids = [str(uid) for uid in current_uids if str(uid) in meters_by_uid]
        schema = vol.Schema({
            vol.Required("meter_uids", default=current_uids): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        {"label": _meter_label(meter), "value": str(meter["UID"])}
                        for meter in meters
                    ],
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            )
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
