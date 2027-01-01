"""Find local SP548E controllers or configure manually."""
import voluptuous as vol
from homeassistant.components import network
from homeassistant.config_entries import ConfigFlow

from . import DOMAIN
from .client import Client


class SPFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is None:
            try:
                adapters = await network.async_get_adapters(self.hass)
                self.found = await self.hass.async_add_executor_job(Client.discover, adapters)
            except OSError:
                self.found = {}
            if not self.found:
                return await self.async_step_manual()
        else:
            mac = user_input["device"]
            if mac == "manual":
                return await self.async_step_manual()
            self.client = Client(self.found[mac], mac)
            self.experimental = user_input.get("experimental", False)
            await self.async_set_unique_id(mac)
            self._abort_if_unique_id_configured()
            return await self.async_step_confirm()
        choices = {mac: f"SP548E · {host} · {mac}" for mac, host in self.found.items()}
        choices["manual"] = "IP / MAC"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("device", default=next(iter(choices))): vol.In(choices),
                vol.Optional("experimental", default=False): bool,
            }),
        )

    async def async_step_manual(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                host = Client.local_ip(user_input["host"].strip())
                mac = user_input.get("mac", "").strip()
                if not mac:
                    mac = await self.hass.async_add_executor_job(Client.discover_mac, host)
                self.client = Client(host, mac)
                self.experimental = user_input.get("experimental", False)
                await self.async_set_unique_id(self.client.mac)
                self._abort_if_unique_id_configured()
                if not user_input.get("mac", "").strip():
                    return await self.async_step_confirm()
                await self.hass.async_add_executor_job(self.client.checked)
            except OSError:
                errors["base"] = "cannot_connect"
            except ValueError:
                errors["base"] = "invalid_device"
            else:
                return self._entry()
        return self.async_show_form(
            step_id="manual", errors=errors,
            data_schema=vol.Schema({
                vol.Required("host"): str,
                vol.Optional("mac"): str,
                vol.Optional("experimental", default=False): bool,
            }),
        )

    def _entry(self):
        return self.async_create_entry(
            title="SP548E " + self.client.mac[-5:].replace(":", ""),
            data={"host": self.client.host, "mac": self.client.mac,
                  "experimental": self.experimental},
        )

    async def async_step_confirm(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._abort_if_unique_id_configured()
            try:
                await self.hass.async_add_executor_job(self.client.checked)
            except OSError:
                errors["base"] = "cannot_connect"
            except ValueError:
                errors["base"] = "invalid_device"
            else:
                return self._entry()
        return self.async_show_form(
            step_id="confirm", data_schema=vol.Schema({}), errors=errors,
            description_placeholders={"host": self.client.host, "mac": self.client.mac},
        )
