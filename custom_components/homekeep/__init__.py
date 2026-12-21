"""Homekeep: household chores for Home Assistant."""

from __future__ import annotations

import hashlib
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import websocket
from .const import (
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    STATIC_URL,
)
from .store import HomekeepData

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
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the Chores sidebar panel."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    hass.data[DOMAIN].pop("data", None)
    return True
