"""Direct local SP548E integration for Home Assistant."""
import asyncio
from pathlib import Path
from homeassistant.setup import async_when_setup
from datetime import timedelta
import logging

from homeassistant.const import Platform
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .client import Client

DOMAIN='avcx_sp548e'
PLATFORMS=[Platform.LIGHT,Platform.NUMBER,Platform.SENSOR,Platform.SELECT]
CONFIG_SCHEMA=cv.config_entry_only_config_schema(DOMAIN)


class Coordinator(DataUpdateCoordinator):
    def __init__(self,hass,entry):
        super().__init__(hass,logging.getLogger(__name__),name=DOMAIN,config_entry=entry,
                         update_interval=timedelta(seconds=10))
        self.client=Client(entry.data['host'],entry.data['mac'])
        self.lock=asyncio.Lock()
        self.experimental=entry.data.get('experimental',False)
        self.info=DeviceInfo(identifiers={(DOMAIN,self.client.mac)},name=entry.title,
                             manufacturer='SPLED',model='SP548E',sw_version='V3.0.19')

    async def _async_update_data(self):
        async with self.lock:
            try:
                method=self.client.checked if self.data is None or not self.last_update_success else self.client.read
                return await self.hass.async_add_executor_job(method)
            except (OSError,ValueError) as err:
                raise UpdateFailed(str(err)) from err

    async def apply(self,steps):
        async with self.lock:
            try:
                result=await self.hass.async_add_executor_job(self.client.command,steps)
            except (ValueError,OSError) as exc:
                self.async_set_update_error(UpdateFailed(str(exc)))
                raise HomeAssistantError(str(exc)) from exc
            self.async_set_updated_data(result)


async def _register_card(hass, _domain):
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    url = "/avcx_sp548e/card.js"
    path = str(Path(__file__).with_name("card.js"))
    await hass.http.async_register_static_paths([StaticPathConfig(url, path, False),
        StaticPathConfig("/avcx_sp548e/pop.png", str(Path(path).parent / "brand" / "pop.png"), False)])
    add_extra_js_url(hass, url + "?v=1.5.1")


async def async_setup(hass, config):
    # Register once per integration, including when frontend finishes loading later.
    async_when_setup(hass, "frontend", _register_card)
    return True


async def async_setup_entry(hass,entry):
    coordinator=Coordinator(hass,entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data=coordinator
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)


async def async_unload_entry(hass,entry):
    return await hass.config_entries.async_unload_platforms(entry,PLATFORMS)
