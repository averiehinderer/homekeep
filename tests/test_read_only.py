"""Read-only Home Assistant accounts can look at chores but not change them."""

import copy

from .test_import_api import _ready, _ws

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def test_read_only_account_cannot_change_anything(
    hass, hass_ws_client, hass_admin_user, hass_read_only_access_token, freezer
):
    start = freezer.time_to_freeze
    kitchen, admin = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    create = {"type": "homekeep/task/create", "name": "Bins", "area_id": kitchen.id, "recurrence": DAILY}
    task = (await _ws(admin, create))["result"]["task"]
    record = (await _ws(admin, {"type": "homekeep/task/complete", "task_id": task["id"]}))["result"]["record"]
    data = hass.data["homekeep"]["data"]
    now = freezer.time_to_freeze
    freezer.move_to(start)  # the login token is only valid around the real time
    viewer = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    freezer.move_to(now)
    before = copy.deepcopy((data.tasks, data.enabled_rooms, await data.async_completed_today()))

    for msg in (
        create,
        {"type": "homekeep/task/update", "task_id": task["id"], "name": "X", "area_id": kitchen.id, "recurrence": DAILY},
        {"type": "homekeep/task/complete", "task_id": task["id"]},
        {"type": "homekeep/task/undo", "record_id": record["id"], "date": record["date"]},
        {"type": "homekeep/task/delete", "task_id": task["id"]},
        {"type": "homekeep/rooms/set", "area_ids": []},
    ):
        res = await _ws(viewer, msg)
        assert not res["success"] and res["error"]["code"] == "unauthorized", msg["type"]
    assert (data.tasks, data.enabled_rooms, await data.async_completed_today()) == before

    for msg in (
        {"type": "homekeep/rooms/list"},
        {"type": "homekeep/home"},
        {"type": "homekeep/tasks/list", "area_id": kitchen.id},
        {"type": "homekeep/history"},
    ):
        assert (await _ws(viewer, msg))["success"], msg["type"]
    assert (await _ws(viewer, {"type": "homekeep/people"}))["result"]["can_edit"] is False


async def test_ordinary_account_can_still_edit(hass, hass_ws_client, hass_admin_user, freezer):
    """A normal non-admin login (the "Users" group) keeps full use of chores."""
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    hass_admin_user.groups = [await hass.auth.async_get_group("system-users")]
    hass_admin_user.invalidate_cache()
    assert not hass_admin_user.is_admin
    assert (await _ws(client, {"type": "homekeep/people"}))["result"]["can_edit"] is True
    res = await _ws(client, {"type": "homekeep/task/create", "name": "Bins", "area_id": kitchen.id})
    assert res["success"], res
