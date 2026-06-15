"""Shared fixtures for KitchenOwl tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant import loader

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kitchenowl.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    hass: HomeAssistant,
    enable_custom_integrations: None,
) -> None:
    """Enable custom integrations for all tests."""

TEST_URL = "http://kitchenowl.local:8080"
TEST_TOKEN = "test-token-abc123"

MOCK_HOUSEHOLD = {
    "id": 1,
    "name": "Home",
    "created_at": 0,
    "updated_at": 0,
    "language": "en",
    "photo": None,
    "expenses_feature": False,
    "planner_feature": False,
    "default_shopping_list": {"id": 1, "name": "Groceries", "created_at": 0, "updated_at": 0, "household_id": 1},
    "member": [],
    "view_ordering": [],
}

MOCK_SHOPPING_LIST = {
    "id": 1,
    "name": "Groceries",
    "household_id": 1,
    "created_at": 0,
    "updated_at": 0,
}

MOCK_ITEM_1 = {
    "id": 101,
    "name": "Milk",
    "description": "",
}

MOCK_ITEM_2 = {
    "id": 102,
    "name": "Eggs",
    "description": "Free range",
}


@pytest.fixture
def mock_kitchenowl_api() -> Generator[AsyncMock, None, None]:
    """Mock the KitchenOwl API client used in both __init__ and config_flow."""
    mock_instance = AsyncMock()
    mock_instance.test_connection.return_value = True
    mock_instance.get_households.return_value = [MOCK_HOUSEHOLD]
    mock_instance.get_shoppinglists.return_value = [MOCK_SHOPPING_LIST]
    mock_instance.get_shoppinglist_items.return_value = [MOCK_ITEM_1, MOCK_ITEM_2]
    mock_instance.add_shoppinglist_item.return_value = {
        "id": 103, "name": "Butter", "description": ""
    }
    mock_instance.remove_shoppinglist_item.return_value = True
    mock_instance.update_item.return_value = {"id": 101, "name": "Whole Milk"}
    mock_instance.update_shoppinglist_item_description.return_value = {
        "id": 101, "name": "Milk", "description": "2%"
    }

    with (
        patch(
            "custom_components.kitchenowl.config_flow.KitchenOwl",
            return_value=mock_instance,
        ),
        patch(
            "custom_components.kitchenowl.KitchenOwl",
            return_value=mock_instance,
        ),
    ):
        yield mock_instance


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock KitchenOwl config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=TEST_URL.lower(),
        data={
            CONF_URL: TEST_URL,
            CONF_TOKEN: TEST_TOKEN,
        },
        title=TEST_URL,
    )
