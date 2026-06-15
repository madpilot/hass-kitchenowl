"""Tests for the KitchenOwl config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.data_entry_flow import FlowResultType

from homeassistant.core import HomeAssistant

from kitchenowl_python.exceptions import KitchenOwlAuthException, KitchenOwlException

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kitchenowl.const import DOMAIN

from .conftest import TEST_TOKEN, TEST_URL


async def _init_flow(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def test_form_shows_on_init(hass: HomeAssistant) -> None:
    """The user step shows a form on first load."""
    result = await _init_flow(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}


async def test_successful_setup(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """A valid URL and token creates a config entry."""
    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == TEST_URL
    assert result2["data"] == {
        CONF_URL: TEST_URL,
        CONF_TOKEN: TEST_TOKEN,
    }
    mock_kitchenowl_api.test_connection.assert_called_once()


async def test_trailing_slash_stripped_from_url(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Trailing slashes are stripped from the URL before saving."""
    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL + "/", CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"][CONF_URL] == TEST_URL


async def test_invalid_auth_error(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """A KitchenOwlAuthException surfaces as an invalid_auth error."""
    mock_kitchenowl_api.test_connection.side_effect = KitchenOwlAuthException()

    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: "wrong-token"},
    )

    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "invalid_auth"}


async def test_cannot_connect_error(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """A KitchenOwlException surfaces as a cannot_connect error."""
    mock_kitchenowl_api.test_connection.side_effect = KitchenOwlException()

    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: "http://unreachable", CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "cannot_connect"}


async def test_false_connection_returns_cannot_connect(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """test_connection returning False shows cannot_connect."""
    mock_kitchenowl_api.test_connection.return_value = False

    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "cannot_connect"}


async def test_unknown_error(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """An unexpected exception surfaces as an unknown error."""
    mock_kitchenowl_api.test_connection.side_effect = RuntimeError("boom")

    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "unknown"}


async def test_can_recover_after_error(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """User can fix credentials after an error and succeed."""
    mock_kitchenowl_api.test_connection.side_effect = [
        KitchenOwlAuthException(),
        True,
    ]

    result = await _init_flow(hass)
    # First attempt — wrong token
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: "wrong"},
    )
    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "invalid_auth"}

    # Second attempt — correct token
    result3 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )
    assert result3["type"] is FlowResultType.CREATE_ENTRY


async def test_duplicate_server_aborts(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """Configuring the same server URL twice aborts with already_configured."""
    existing = MockConfigEntry(
        domain=DOMAIN,
        unique_id=TEST_URL.lower(),
        data={CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )
    existing.add_to_hass(hass)

    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.ABORT
    assert result2["reason"] == "already_configured"


async def test_second_server_allowed(
    hass: HomeAssistant, mock_kitchenowl_api: AsyncMock
) -> None:
    """A second KitchenOwl server with a different URL can be added."""
    existing = MockConfigEntry(
        domain=DOMAIN,
        unique_id=TEST_URL.lower(),
        data={CONF_URL: TEST_URL, CONF_TOKEN: TEST_TOKEN},
    )
    existing.add_to_hass(hass)

    second_url = "http://kitchenowl-cabin.local:8080"
    result = await _init_flow(hass)
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: second_url, CONF_TOKEN: TEST_TOKEN},
    )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"][CONF_URL] == second_url
