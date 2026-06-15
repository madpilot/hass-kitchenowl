"""DataUpdateCoordinator for KitchenOwl shopping lists."""

from __future__ import annotations

import logging

from kitchenowl_python.kitchenowl import KitchenOwl
from kitchenowl_python.exceptions import KitchenOwlException
from kitchenowl_python.types import KitchenOwlShoppingListItem

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class KitchenOwlShoppingListCoordinator(
    DataUpdateCoordinator[list[KitchenOwlShoppingListItem]]
):
    """Coordinator that fetches items for a single KitchenOwl shopping list."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        api: KitchenOwl,
        household_id: int,
        list_id: int,
        list_name: str,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {list_name}",
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api
        self.household_id = household_id
        self.list_id = list_id
        self.list_name = list_name

    async def _async_update_data(self) -> list[KitchenOwlShoppingListItem]:
        """Fetch items from KitchenOwl."""
        try:
            return await self.api.get_shoppinglist_items(self.list_id)
        except KitchenOwlException as err:
            raise UpdateFailed(
                f"Error communicating with KitchenOwl API: {err}"
            ) from err
