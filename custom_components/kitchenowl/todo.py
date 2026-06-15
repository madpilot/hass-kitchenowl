"""KitchenOwl todo platform — one entity per shopping list."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from kitchenowl_python.types import KitchenOwlShoppingListItem

from .coordinator import KitchenOwlShoppingListCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up KitchenOwl todo entities from a config entry."""
    coordinators: list[KitchenOwlShoppingListCoordinator] = config_entry.runtime_data
    async_add_entities(
        KitchenOwlTodoListEntity(coordinator, config_entry.entry_id)
        for coordinator in coordinators
    )


def _item_to_todo(item: KitchenOwlShoppingListItem) -> TodoItem:
    """Convert a KitchenOwl shopping list item to a HA TodoItem."""
    description = item.get("description") or None
    # Treat empty-string description as absent
    if description == "":
        description = None
    return TodoItem(
        summary=item["name"],
        uid=str(item["id"]),
        status=TodoItemStatus.NEEDS_ACTION,
        description=description,
    )


class KitchenOwlTodoListEntity(
    CoordinatorEntity[KitchenOwlShoppingListCoordinator], TodoListEntity
):
    """A HA todo entity backed by a KitchenOwl shopping list."""

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(
        self,
        coordinator: KitchenOwlShoppingListCoordinator,
        entry_id: str,
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{coordinator.list_id}"
        self._attr_name = coordinator.list_name

    @property
    def todo_items(self) -> list[TodoItem] | None:
        """Return current items on the list."""
        if self.coordinator.data is None:
            return None
        return [_item_to_todo(item) for item in self.coordinator.data]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Add a new item to the KitchenOwl shopping list."""
        await self.coordinator.api.add_shoppinglist_item(
            self.coordinator.list_id,
            item.summary or "",
            item.description or "",
        )
        await self.coordinator.async_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Update an existing item.

        - status=COMPLETED  → delete from KitchenOwl (it has no completed state)
        - summary changed   → rename the item globally via update_item
        - description changed → update per-list description
        """
        item_id = int(item.uid)

        if item.status == TodoItemStatus.COMPLETED:
            await self.coordinator.api.remove_shoppinglist_item(
                self.coordinator.list_id, item_id
            )
            await self.coordinator.async_refresh()
            return

        existing = next(
            (i for i in (self.coordinator.data or []) if i["id"] == item_id),
            None,
        )

        if existing and item.summary is not None and item.summary != existing["name"]:
            await self.coordinator.api.update_item(item_id, {"name": item.summary})

        if item.description is not None:
            existing_desc = (existing or {}).get("description") or ""
            new_desc = item.description or ""
            if new_desc != existing_desc:
                await self.coordinator.api.update_shoppinglist_item_description(
                    self.coordinator.list_id, item_id, new_desc
                )

        await self.coordinator.async_refresh()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Delete one or more items from the shopping list."""
        for uid in uids:
            await self.coordinator.api.remove_shoppinglist_item(
                self.coordinator.list_id, int(uid)
            )
        await self.coordinator.async_refresh()
