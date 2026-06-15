"""The KitchenOwl integration."""

from __future__ import annotations

from kitchenowl_python.kitchenowl import KitchenOwl

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .coordinator import KitchenOwlShoppingListCoordinator

PLATFORMS: list[Platform] = [Platform.TODO]

type KitchenOwlConfigEntry = ConfigEntry[list[KitchenOwlShoppingListCoordinator]]


async def async_setup_entry(hass: HomeAssistant, entry: KitchenOwlConfigEntry) -> bool:
    """Set up KitchenOwl from a config entry."""
    session = async_get_clientsession(hass)
    api = KitchenOwl(session, entry.data[CONF_URL], entry.data[CONF_TOKEN])

    households = await api.get_households()

    coordinators: list[KitchenOwlShoppingListCoordinator] = []
    for household in households:
        shopping_lists = await api.get_shoppinglists(household["id"])
        for shopping_list in shopping_lists:
            coordinator = KitchenOwlShoppingListCoordinator(
                hass,
                entry,
                api,
                household["id"],
                shopping_list["id"],
                shopping_list["name"],
            )
            await coordinator.async_config_entry_first_refresh()
            coordinators.append(coordinator)

    entry.runtime_data = coordinators
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KitchenOwlConfigEntry) -> bool:
    """Unload a KitchenOwl config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
