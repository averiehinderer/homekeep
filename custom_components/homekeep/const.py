"""Constants for homekeep."""

DOMAIN = "homekeep"
PANEL_URL_PATH = "homekeep"
PANEL_TITLE = "Chores"
PANEL_ICON = "mdi:broom"
PANEL_ELEMENT = "homekeep-panel"
STATIC_URL = "/homekeep_static"
SIGNAL_UPDATED = f"{DOMAIN}_updated"
NO_ROOM = "_no_room"  # pseudo-room for tasks whose HA area was deleted
