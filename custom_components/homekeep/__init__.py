"""Homekeep: household chores for Home Assistant."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.dispatcher import async_dispatcher_send

from . import websocket
from .const import (
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    SIGNAL_UPDATED,
    STATIC_URL,
)
from .store import HomekeepData

PLATFORMS = [Platform.SENSOR]
FRONTEND_DIR = Path(__file__).parent / "frontend"
_STATIC_REGISTERED = f"{DOMAIN}_static_registered"
PANEL_JS = "homekeep-panel.js"


def _panel_js_hash() -> str:
    return hashlib.sha256((FRONTEND_DIR / PANEL_JS).read_bytes()).hexdigest()[:10]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load data, register the API and the Chores sidebar panel."""
    data = HomekeepData(hass)
    await data.async_load()
    domain_data = hass.data.setdefault(DOMAIN, {})
    domain_data["data"] = data
    # Areas and people live in Home Assistant; refresh pages when they change.
    @callback
    def _changed(_event: Event | None = None) -> None:
        async_dispatcher_send(hass, SIGNAL_UPDATED)

    @callback
    def _is_person(event_data: Mapping[str, Any]) -> bool:
        """A person added, removed, renamed or re-linked; not location updates."""
        if not event_data["entity_id"].startswith("person."):
            return False
        old, new = event_data.get("old_state"), event_data.get("new_state")
        if old is None or new is None:
            return True
        keys = ("friendly_name", "user_id")
        return any(old.attributes.get(k) != new.attributes.get(k) for k in keys)

    entry.async_on_unload(hass.bus.async_listen(ar.EVENT_AREA_REGISTRY_UPDATED, _changed))
    # A new day: counters reset, new chores come due, open pages refresh.
    entry.async_on_unload(
        async_track_time_change(hass, _changed, hour=0, minute=0, second=1)
    )
    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_person)
    )

    if not domain_data.get("ws_registered"):
        websocket.async_register(hass)
        domain_data["ws_registered"] = True

    # Static paths can't be unregistered, so only add them once per HA run.
    if not hass.data.get(_STATIC_REGISTERED):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
        hass.data[_STATIC_REGISTERED] = True

    # Cache-bust on every change to the panel script, so phones pick up updates.
    version = await hass.async_add_executor_job(_panel_js_hash)
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name=PANEL_ELEMENT,
        frontend_url_path=PANEL_URL_PATH,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/{PANEL_JS}?v={version}",
        embed_iframe=False,
        require_admin=False,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the Chores sidebar panel and counters."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    hass.data[DOMAIN].pop("data", None)
    return True
