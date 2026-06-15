"""Tests for KitchenOwl todo entity CRUD operations."""

from __future__ import annotations

from unittest.mock import AsyncMock, call

import pytest

from homeassistant.components.todo import (
    DOMAIN as TODO_DOMAIN,
    TodoItemStatus,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import MOCK_ITEM_1, MOCK_ITEM_2, MOCK_SHOPPING_LIST

ENTITY_ID = "todo.groceries"

# HA todo service constants
ADD_ITEM = "add_item"
UPDATE_ITEM = "update_item"
REMOVE_ITEM = "remove_item"
GET_ITEMS = "get_items"
REMOVE_COMPLETED_ITEMS = "remove_completed_items"


@pytest.fixture(autouse=True)
async def setup_integration(
    hass: HomeAssistant,
    mock_kitchenowl_api: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Set up the integration for all tests in this module."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()


async def test_items_exposed_as_todo(hass: HomeAssistant) -> None:
    """Shopping list items appear as NEEDS_ACTION todo items."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "2"  # two NEEDS_ACTION items


async def test_items_via_websocket(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """Items are returned via the todo/item/list websocket command."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "todo/item/list", "entity_id": ENTITY_ID}
    )
    resp = await client.receive_json()

    assert resp["success"] is True
    items = resp["result"]["items"]
    assert len(items) == 2
    assert items[0]["summary"] == "Milk"
    assert items[0]["uid"] == "101"
    assert items[0]["status"] == "needs_action"
    assert items[0].get("description") is None  # empty string → None, key absent

    assert items[1]["summary"] == "Eggs"
    assert items[1]["description"] == "Free range"


async def test_create_item(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Adding a todo item calls add_shoppinglist_item."""
    await hass.services.async_call(
        TODO_DOMAIN,
        ADD_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": "Butter"},
        blocking=True,
    )

    mock_kitchenowl_api.add_shoppinglist_item.assert_called_once_with(
        MOCK_SHOPPING_LIST["id"], "Butter", ""
    )
    mock_kitchenowl_api.get_shoppinglist_items.assert_called()


async def test_create_item_with_description(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Adding a todo item with a description passes it through."""
    await hass.services.async_call(
        TODO_DOMAIN,
        ADD_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": "Cheese", "description": "Sharp cheddar"},
        blocking=True,
    )

    mock_kitchenowl_api.add_shoppinglist_item.assert_called_once_with(
        MOCK_SHOPPING_LIST["id"], "Cheese", "Sharp cheddar"
    )


async def test_delete_item(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Removing a todo item calls remove_shoppinglist_item."""
    await hass.services.async_call(
        TODO_DOMAIN,
        REMOVE_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": ["101"]},
        blocking=True,
    )

    mock_kitchenowl_api.remove_shoppinglist_item.assert_called_once_with(
        MOCK_SHOPPING_LIST["id"], 101
    )
    mock_kitchenowl_api.get_shoppinglist_items.assert_called()


async def test_delete_multiple_items(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Removing multiple items issues one remove call per item."""
    await hass.services.async_call(
        TODO_DOMAIN,
        REMOVE_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": ["101", "102"]},
        blocking=True,
    )

    assert mock_kitchenowl_api.remove_shoppinglist_item.call_count == 2
    mock_kitchenowl_api.remove_shoppinglist_item.assert_any_call(
        MOCK_SHOPPING_LIST["id"], 101
    )
    mock_kitchenowl_api.remove_shoppinglist_item.assert_any_call(
        MOCK_SHOPPING_LIST["id"], 102
    )


async def test_update_item_rename(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Renaming a todo item calls update_item with the new name."""
    await hass.services.async_call(
        TODO_DOMAIN,
        UPDATE_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": "101", "rename": "Whole Milk"},
        blocking=True,
    )

    mock_kitchenowl_api.update_item.assert_called_once_with(
        101, {"name": "Whole Milk"}
    )
    mock_kitchenowl_api.get_shoppinglist_items.assert_called()


async def test_update_item_description(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Updating an item's description calls update_shoppinglist_item_description."""
    await hass.services.async_call(
        TODO_DOMAIN,
        UPDATE_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": "101", "description": "2% fat"},
        blocking=True,
    )

    mock_kitchenowl_api.update_shoppinglist_item_description.assert_called_once_with(
        MOCK_SHOPPING_LIST["id"], 101, "2% fat"
    )


async def test_update_item_no_change_skips_api(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Updating an item with the same name does not call update_item."""
    await hass.services.async_call(
        TODO_DOMAIN,
        UPDATE_ITEM,
        {ATTR_ENTITY_ID: ENTITY_ID, "item": "101", "rename": "Milk"},
        blocking=True,
    )

    mock_kitchenowl_api.update_item.assert_not_called()


async def test_complete_item_deletes_from_kitchenowl(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Marking an item as completed removes it from KitchenOwl (no completed state)."""
    await hass.services.async_call(
        TODO_DOMAIN,
        UPDATE_ITEM,
        {
            ATTR_ENTITY_ID: ENTITY_ID,
            "item": "101",
            "status": TodoItemStatus.COMPLETED,
        },
        blocking=True,
    )

    mock_kitchenowl_api.remove_shoppinglist_item.assert_called_once_with(
        MOCK_SHOPPING_LIST["id"], 101
    )
    # update_item should NOT be called — deletion short-circuits further updates
    mock_kitchenowl_api.update_item.assert_not_called()


async def test_remove_completed_items_service(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """The remove_completed_items service works (no completed items → no-op)."""
    await hass.services.async_call(
        TODO_DOMAIN,
        REMOVE_COMPLETED_ITEMS,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    # No completed items exist, so remove_shoppinglist_item should not be called
    mock_kitchenowl_api.remove_shoppinglist_item.assert_not_called()


async def test_empty_list(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """An empty shopping list results in a todo entity with state '0'."""
    mock_kitchenowl_api.get_shoppinglist_items.return_value = []

    # Trigger a coordinator refresh
    from custom_components.kitchenowl.coordinator import KitchenOwlShoppingListCoordinator
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    from homeassistant.const import CONF_URL, CONF_TOKEN
    from custom_components.kitchenowl.const import DOMAIN

    # Find the coordinator and force a refresh
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    coordinators: list[KitchenOwlShoppingListCoordinator] = entry.runtime_data
    for coordinator in coordinators:
        await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == "0"
