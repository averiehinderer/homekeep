"""Websocket API used by the Chores panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN


def _data(hass: HomeAssistant):
    return hass.data[DOMAIN]["data"]


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_rooms_list)
    websocket_api.async_register_command(hass, ws_rooms_set)


@websocket_api.websocket_command({vol.Required("type"): "homekeep/rooms/list"})
@callback
def ws_rooms_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], {"rooms": _data(hass).rooms()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/rooms/set",
        vol.Required("area_ids"): [str],
    }
)
@websocket_api.async_response
async def ws_rooms_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        await _data(hass).async_set_enabled_rooms(msg["area_ids"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"rooms": _data(hass).rooms()})
