"""Tests for KitchenOwl integration setup and teardown."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntryState

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kitchenowl.coordinator import KitchenOwlShoppingListCoordinator

from .conftest import MOCK_HOUSEHOLD, MOCK_SHOPPING_LIST, MOCK_ITEM_1, MOCK_ITEM_2


async def test_setup_creates_coordinator_per_list(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Integration setup creates one coordinator per shopping list."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED

    coordinators: list[KitchenOwlShoppingListCoordinator] = mock_config_entry.runtime_data
    assert len(coordinators) == 1
    assert coordinators[0].list_id == MOCK_SHOPPING_LIST["id"]
    assert coordinators[0].list_name == MOCK_SHOPPING_LIST["name"]
    assert coordinators[0].household_id == MOCK_HOUSEHOLD["id"]


async def test_setup_multiple_lists(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Integration creates one coordinator per list across all households."""
    second_list = {"id": 2, "name": "Hardware Store", "household_id": 1, "created_at": 0, "updated_at": 0}
    mock_kitchenowl_api.get_shoppinglists.return_value = [MOCK_SHOPPING_LIST, second_list]

    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    coordinators = mock_config_entry.runtime_data
    assert len(coordinators) == 2
    assert {c.list_name for c in coordinators} == {"Groceries", "Hardware Store"}


async def test_setup_multiple_households(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Each household's lists all get their own coordinator."""
    second_household = {**MOCK_HOUSEHOLD, "id": 2, "name": "Cabin"}
    second_list = {"id": 2, "name": "Cabin Supplies", "household_id": 2, "created_at": 0, "updated_at": 0}

    mock_kitchenowl_api.get_households.return_value = [MOCK_HOUSEHOLD, second_household]
    mock_kitchenowl_api.get_shoppinglists.side_effect = [
        [MOCK_SHOPPING_LIST],
        [second_list],
    ]

    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    coordinators = mock_config_entry.runtime_data
    assert len(coordinators) == 2
    assert {c.list_name for c in coordinators} == {"Groceries", "Cabin Supplies"}


async def test_unload(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Integration unloads cleanly."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_todo_entity_created(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A todo entity is registered for each shopping list."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("todo.groceries")
    assert state is not None
    # State is the count of NEEDS_ACTION items
    assert state.state == "2"
