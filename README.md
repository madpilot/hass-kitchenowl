# hass-kitchenowl

A [Home Assistant](https://www.home-assistant.io/) custom integration that exposes [KitchenOwl](https://kitchenowl.org/) shopping lists as Home Assistant [to-do list](https://www.home-assistant.io/integrations/todo/) entities.

Each shopping list in your KitchenOwl instance becomes a separate to-do entity in Home Assistant, letting you manage your grocery lists through the HA dashboard, automations, and voice assistants.

## Features

- One HA to-do entity per KitchenOwl shopping list
- All households and lists auto-discovered — no manual configuration per list
- Supports multiple KitchenOwl servers
- Create, rename, and delete items
- Per-item descriptions
- Marking an item as completed removes it from KitchenOwl (matching KitchenOwl's own behaviour)
- Polls every 5 minutes for changes made in the KitchenOwl app

## Requirements

- Home Assistant 2024.1 or newer
- A self-hosted [KitchenOwl](https://docs.kitchenowl.org/) server
- A KitchenOwl long-lived access token

## Installation

### HACS (recommended)

1. Add this repository as a [custom HACS repository](https://hacs.xyz/docs/faq/custom_repositories/):
   - URL: `https://github.com/madpilot/hass-kitchenowl`
   - Category: Integration
2. Search for **KitchenOwl** in HACS and install it.
3. Restart Home Assistant.

### Manual

1. Copy the `custom_components/kitchenowl/` directory into your HA config's `custom_components/` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **KitchenOwl**.
3. Enter your server URL (e.g. `http://192.168.1.10:8080`) and a long-lived access token.

### Generating a token

1. Open KitchenOwl and go to **Profile → Long-lived Access Tokens**.
2. Create a new token and copy it.

## Development

### Setup

```bash
python3 -m venv .venv
.venv/bin/pip install "pytest-homeassistant-custom-component" "kitchenowl-python==0.0.3"
```

### Running tests

```bash
.venv/bin/pytest tests/
```

## Notes

- KitchenOwl shopping list items have no "completed" state — they are either on the list or removed. Marking an item complete in HA deletes it from KitchenOwl, which mirrors the behaviour of the KitchenOwl app itself.
- Renaming an item changes the item's name globally across all KitchenOwl lists, since KitchenOwl items are shared objects.

## License

MIT
