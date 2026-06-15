"""Config flow for KitchenOwl integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from kitchenowl_python.kitchenowl import KitchenOwl
from kitchenowl_python.exceptions import KitchenOwlAuthException, KitchenOwlException

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): str,
        vol.Required(CONF_TOKEN): str,
    }
)


class KitchenOwlConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KitchenOwl."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = user_input[CONF_URL].rstrip("/")
            session = async_get_clientsession(self.hass)
            api = KitchenOwl(session, url, user_input[CONF_TOKEN])

            try:
                connected = await api.test_connection()
            except KitchenOwlAuthException:
                errors["base"] = "invalid_auth"
            except KitchenOwlException:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"
            else:
                if not connected:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(url.lower())
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=url,
                        data={**user_input, CONF_URL: url},
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
