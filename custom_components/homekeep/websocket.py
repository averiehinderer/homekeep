"""Websocket API used by the Chores panel."""

from __future__ import annotations

from functools import wraps
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from . import importer
from .const import DOMAIN, SIGNAL_UPDATED
from .store import ANY_DUE, TaskChanged

MAX_IMPORT_CHARS = 1_000_000
ERR_CHANGED = "changed"


def _data(hass: HomeAssistant):
    return hass.data[DOMAIN]["data"]


def _require_edit(func):
    """Refuse a command that changes something when the account is view-only."""

    @wraps(func)
    def with_edit(
        hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
    ) -> None:
        if not _data(hass).can_edit(connection.user):
            raise Unauthorized
        func(hass, connection, msg)

    return with_edit


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_rooms_list)
    websocket_api.async_register_command(hass, ws_rooms_set)
    websocket_api.async_register_command(hass, ws_tasks_list)
    websocket_api.async_register_command(hass, ws_task_create)
    websocket_api.async_register_command(hass, ws_task_complete)
    websocket_api.async_register_command(hass, ws_home)
    websocket_api.async_register_command(hass, ws_people)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_history)
    websocket_api.async_register_command(hass, ws_history_delete)
    websocket_api.async_register_command(hass, ws_task_update)
    websocket_api.async_register_command(hass, ws_task_delete)
    websocket_api.async_register_command(hass, ws_task_undo)
    websocket_api.async_register_command(hass, ws_import_preview)
    websocket_api.async_register_command(hass, ws_import_run)
    websocket_api.async_register_command(hass, ws_export_tasks)
    websocket_api.async_register_command(hass, ws_export_history)
    websocket_api.async_register_command(hass, ws_accounts_list)
    websocket_api.async_register_command(hass, ws_accounts_set)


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
@_require_edit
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
        vol.Optional("assign"): vol.Any(dict, None),
    }
)
@_require_edit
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
            assign=msg.get("assign"),
            creator=_data(hass).person_for_user(_user_id(connection)),
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"task": task})


def _user_id(connection: websocket_api.ActiveConnection) -> str | None:
    return connection.user.id if connection.user else None


def _area_names(hass: HomeAssistant) -> dict[str, str]:
    return {a.id: a.name for a in ar.async_get(hass).async_list_areas()}


@websocket_api.websocket_command({vol.Required("type"): "homekeep/people"})
@callback
def ws_people(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    connection.send_result(
        msg["id"],
        {
            "people": data.people(),
            "me": data.person_for_user(_user_id(connection)),
            "can_edit": data.can_edit(connection.user),
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "homekeep/home", vol.Optional("everyone", default=False): bool}
)
@websocket_api.async_response
async def ws_home(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Everything the Home page needs: due checklist and today's completions."""
    data = _data(hass)
    names = _area_names(hass)
    me = data.person_for_user(_user_id(connection))
    # Without a linked person we can't tell whose tasks are whose, so show all.
    only = None if msg["everyone"] or me is None else me
    due = [{**t, "area_name": names.get(t["area_id"])} for t in data.due_tasks(only)]
    done = [
        {**r, "area_name": names.get(r["area_id"])} for r in await data.async_completed_today()
    ]
    connection.send_result(
        msg["id"],
        {
            "today": data.today(),
            "me": me,
            "due": due,
            "completed_today": done,
            "no_room_count": data.orphaned_count(),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/task/complete",
        vol.Required("task_id"): str,
        # For linked apps; see "Linked apps" in the README.
        vol.Optional("person"): str,
        vol.Optional("if_due"): vol.Any(str, None),
        vol.Optional("done_at"): str,
    }
)
@_require_edit
@websocket_api.async_response
async def ws_task_complete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    user_id = _user_id(connection)
    person = data.person_for_user(user_id)
    if "person" in msg:
        # A person's own login speaks only for them; an app's login has no person.
        if person not in (None, msg["person"]):
            raise Unauthorized
        person = msg["person"]
        if person not in [p["entity_id"] for p in data.people()]:
            connection.send_error(
                msg["id"], websocket_api.ERR_INVALID_FORMAT, f"Unknown person: {person}"
            )
            return
    try:
        done_at = data.parse_done_at(msg["done_at"]) if "done_at" in msg else None
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    try:
        record = await data.async_complete_task(
            msg["task_id"],
            user_id=user_id,
            person=person,
            if_due=msg.get("if_due", ANY_DUE),
            done_at=done_at,
        )
    except TaskChanged as err:
        connection.send_error(msg["id"], ERR_CHANGED, str(err))
        return
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"], {"record": record})


@websocket_api.websocket_command({vol.Required("type"): "homekeep/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send an event whenever chores, rooms or people change, so pages can refresh."""

    @callback
    def forward() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], {"changed": True}))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_UPDATED, forward)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/history",
        vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=200)),
        vol.Optional("before"): vol.Any(None, [str]),
        vol.Optional("area_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def ws_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A page of past completions, newest first. Pass the last record's
    [completed_at, id] as `before` to get the next page."""
    before = msg.get("before")
    if before is not None and len(before) != 2:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "before is [completed_at, id]")
        return
    records, more = await _data(hass).history.async_page(
        limit=msg["limit"], before=tuple(before) if before else None, area_id=msg.get("area_id")
    )
    names = _area_names(hass)
    records = [{**r, "area_name": names.get(r["area_id"], r.get("area_name"))} for r in records]
    connection.send_result(msg["id"], {"records": records, "more": more})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/history/delete",
        vol.Required("record_id"): str,
        vol.Required("date"): str,
    }
)
@_require_edit
@websocket_api.async_response
async def ws_history_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    try:
        await data.async_delete_record(
            msg["record_id"], msg["date"], person=data.person_for_user(_user_id(connection))
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/task/update",
        vol.Required("task_id"): str,
        vol.Required("name"): str,
        vol.Required("area_id"): str,
        vol.Required("recurrence"): vol.Any(dict, None),
        vol.Optional("deadline"): vol.Any(str, None),
        vol.Optional("due"): vol.Any(str, None),
        vol.Optional("assign"): vol.Any(dict, None),
        vol.Optional("paused"): bool,
    }
)
@_require_edit
@websocket_api.async_response
async def ws_task_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        task = await _data(hass).async_update_task(
            msg["task_id"],
            name=msg["name"],
            area_id=msg["area_id"],
            recurrence=msg["recurrence"],
            deadline=msg.get("deadline"),
            due=msg.get("due"),
            assign=msg.get("assign"),
            paused=msg.get("paused"),
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"task": task})


@websocket_api.websocket_command(
    {vol.Required("type"): "homekeep/task/delete", vol.Required("task_id"): str}
)
@_require_edit
@websocket_api.async_response
async def ws_task_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        await _data(hass).async_delete_task(msg["task_id"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/task/undo",
        vol.Required("record_id"): str,
        vol.Required("date"): str,
    }
)
@_require_edit
@websocket_api.async_response
async def ws_task_undo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    try:
        await data.async_undo(
            msg["record_id"], msg["date"], person=data.person_for_user(_user_id(connection))
        )
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"])


# Which accounts may change chores (admins only)


@websocket_api.websocket_command({vol.Required("type"): "homekeep/accounts/list"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_accounts_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], {"accounts": await _data(hass).async_accounts()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homekeep/accounts/set",
        vol.Required("user_id"): str,
        vol.Required("can_edit"): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_accounts_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    try:
        await data.async_set_can_edit(msg["user_id"], msg["can_edit"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"accounts": await data.async_accounts()})


# Import


async def _async_import_plan(hass: HomeAssistant, msg: dict[str, Any]):
    """Parse the file and plan the import with the given (or suggested) matches."""
    data = _data(hass)
    # A big file takes seconds to read; don't hold up the rest of Home Assistant.
    chores = await hass.async_add_executor_job(importer.parse, msg["text"])
    if not chores:
        raise ValueError("The file has no chores in it")
    areas = {r["area_id"]: r["name"] for r in data.rooms()}
    people = {p["entity_id"]: p["name"] for p in data.people()}
    rooms, persons = importer.matches(chores, areas, people)
    room_map = {r["name"]: r["match"] for r in rooms} | msg.get("rooms", {})
    people_map = {p["name"]: p["match"] for p in persons} | msg.get("people", {})
    for r in rooms:
        r["match"] = room_map[r["name"]]
    for p in persons:
        p["match"] = people_map[p["name"]]
    plan = importer.plan(
        chores,
        room_map=room_map,
        people_map=people_map,
        existing=data.open_task_keys(),
        known_areas=set(areas),
        known_people=list(people),
        today=dt_util.now().date(),
    )
    summary = {
        "total": len(chores),
        "new": len(plan.tasks),
        "paused": sum(1 for t in plan.tasks if t["paused"]),
        "duplicates": plan.duplicates,
        "skipped": plan.skipped,
        "create_areas": plan.create_areas,
        "rooms": rooms,
        "people": persons,
    }
    return plan, summary


IMPORT_SCHEMA = {
    vol.Required("text"): vol.All(str, vol.Length(max=MAX_IMPORT_CHARS, msg="The file is too big (1 MB at most)")),
    vol.Optional("rooms"): {str: str},
    vol.Optional("people"): {str: str},
}


@websocket_api.websocket_command({vol.Required("type"): "homekeep/import/preview", **IMPORT_SCHEMA})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        _, summary = await _async_import_plan(hass, msg)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], summary)


@websocket_api.websocket_command({vol.Required("type"): "homekeep/import/run", **IMPORT_SCHEMA})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_run(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    try:
        plan, summary = await _async_import_plan(hass, msg)
        summary["added"] = await _data(hass).async_import(plan.tasks, plan.create_areas)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], summary)


# Export (anyone signed in)


@websocket_api.websocket_command({vol.Required("type"): "homekeep/export/tasks"})
@callback
def ws_export_tasks(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    areas = {a.id: a.name for a in ar.async_get(hass).async_list_areas()}
    people = {p["entity_id"]: p["name"] for p in data.people()}
    connection.send_result(
        msg["id"],
        {
            "filename": f"chores-{data.today()}.csv",
            "csv": importer.export_tasks(list(data.tasks.values()), areas, people),
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "homekeep/export/history", vol.Optional("area_id"): str}
)
@websocket_api.async_response
async def ws_export_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    data = _data(hass)
    area_id = msg.get("area_id")
    records, _ = await data.history.async_page(limit=10**9, area_id=area_id)
    # Records saved before names were stored: fill in today's names.
    areas = {a.id: a.name for a in ar.async_get(hass).async_list_areas()}
    people = {p["entity_id"]: p["name"] for p in data.people()}
    records = [
        r | {
            "area_name": r.get("area_name") or areas.get(r.get("area_id"), ""),
            "person_name": r.get("person_name")
            or people.get(r.get("person") or data.person_for_user(r.get("user_id")) or "", ""),
        }
        for r in records
    ]
    text = importer.export_history(
        records, lambda iso: dt_util.as_local(dt_util.parse_datetime(iso))
    )
    suffix = ""
    if area_id and (area := ar.async_get(hass).async_get_area(area_id)):
        suffix = "-" + "".join(ch if ch.isalnum() else "-" for ch in area.name.lower()).strip("-")
    connection.send_result(
        msg["id"], {"filename": f"chore-history{suffix}-{data.today()}.csv", "csv": text}
    )
