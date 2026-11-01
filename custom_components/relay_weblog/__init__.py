"""Relay WebLog 250 integration."""
from datetime import timedelta
import logging
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import WebLogClient, WebLogError
from .const import DOMAIN

PLATFORMS = ["sensor"]

async def async_setup_entry(hass, entry):
    client = WebLogClient(async_get_clientsession(hass), entry.data["url"], entry.data["password"])

    async def update():
        try:
            return await client.read_meter(entry.data["meter_uid"])
        except WebLogError as exc:
            raise UpdateFailed(str(exc)) from exc

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__),
        name="Relay WebLog 250", update_method=update,
        update_interval=timedelta(seconds=entry.data["scan_interval"]),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass, entry):
    result = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if result:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return result
