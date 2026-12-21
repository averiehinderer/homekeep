"""Websocket API used by the Chores panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar

from .const import DOMAIN


def _data(hass: HomeAssistant):
    return hass.data[DOMAIN]["data"]


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_rooms_list)
    websocket_api.async_register_command(hass, ws_rooms_set)
    websocket_api.async_register_command(hass, ws_tasks_list)
    websocket_api.async_register_command(hass, ws_task_create)
    websocket_api.async_register_command(hass, ws_task_complete)
    websocket_api.async_register_command(hass, ws_home)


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


@websocket_api.websocket_command(
    {vol.Required("type"): "homekeep/tasks/list", vol.Required("area_id"): str}
)
@callback
def ws_tasks_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], {"tasks": _data(hass).tasks_in_room(msg["area_id"])})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/task/create",
        vol.Required("name"): str,
        vol.Required("area_id"): str,
        vol.Optional("recurrence"): vol.Any(dict, None),
        vol.Optional("deadline"): vol.Any(str, None),
    }
)
@websocket_api.async_response
async def ws_task_create(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        task = await _data(hass).async_create_task(
            name=msg["name"],
            area_id=msg["area_id"],
            recurrence=msg.get("recurrence"),
            deadline=msg.get("deadline"),
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"task": task})


def _person_for_user(hass: HomeAssistant, user_id: str | None) -> str | None:
    """The person entity linked to a Home Assistant user, if any."""
    if user_id is None:
        return None
    for state in hass.states.async_all("person"):
        if state.attributes.get("user_id") == user_id:
            return state.entity_id
    return None


def _area_names(hass: HomeAssistant) -> dict[str, str]:
    return {a.id: a.name for a in ar.async_get(hass).async_list_areas()}


@websocket_api.websocket_command({vol.Required("type"): "homekeep/home"})
@websocket_api.async_response
async def ws_home(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Everything the Home page needs: due checklist and today's completions."""
    data = _data(hass)
    names = _area_names(hass)
    due = [{**t, "area_name": names.get(t["area_id"])} for t in data.due_tasks()]
    done = [
        {**r, "area_name": names.get(r["area_id"])} for r in await data.async_completed_today()
    ]
    connection.send_result(
        msg["id"], {"today": data.today(), "due": due, "completed_today": done}
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "homekeep/task/complete", vol.Required("task_id"): str}
)
@websocket_api.async_response
async def ws_task_complete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    user_id = connection.user.id if connection.user else None
    try:
        record = await _data(hass).async_complete_task(
            msg["task_id"], user_id=user_id, person=_person_for_user(hass, user_id)
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"], {"record": record})
