"""Task 11: edit, delete and undo."""

from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.history import history_key

WEEKLY = {"type": "standard", "every": 1, "unit": "weeks"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, hass_admin_user, freezer):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie", "user_id": hass_admin_user.id})
    hass.states.async_set("person.jamie", "home", {"friendly_name": "Jamie", "user_id": "jamie-user"})
    areas = ar.async_get(hass)
    kitchen, bath = areas.async_create("Kitchen"), areas.async_create("Bathroom")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, bath, client


async def _create(client, **kw):
    res = await _ws(client, {"type": "homekeep/task/create", **kw})
    assert res["success"], res
    return res["result"]["task"]


async def _update(client, task, **changes):
    msg = {"type": "homekeep/task/update", "task_id": task["id"], "name": task["name"],
           "area_id": task["area_id"], "recurrence": task["recurrence"], "assign": task["assign"],
           "due": task["due"], **changes}
    return await _ws(client, msg)


async def test_edit_name_room_schedule_due(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, bath, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    res = await _update(client, task, name="Wipe counters", area_id=bath.id,
                        recurrence={"type": "standard", "every": 3, "unit": "days"}, due="2027-03-15")
    assert res["success"], res
    t = res["result"]["task"]
    assert (t["name"], t["area_id"], t["due"]) == ("Wipe counters", bath.id, "2027-03-15")
    assert t["recurrence"] == {"type": "standard", "every": 3, "unit": "days"}
    kitchen_tasks = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"]
    assert kitchen_tasks == []


async def test_edit_to_one_off_and_fixed(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Bins", area_id=kitchen.id, recurrence=WEEKLY)
    t = (await _update(client, task, recurrence={"type": "once"}, deadline="2027-04-01", due=None))["result"]["task"]
    assert t["due"] == "2027-04-01"
    t = (await _update(client, t, recurrence={"type": "fixed", "every": 1, "unit": "weeks",
                                              "anchor": "2027-03-01"}, due=None))["result"]["task"]
    assert t["due"] == "2027-03-15"  # next Monday from the anchor
    res = await _update(client, t, recurrence=WEEKLY, deadline="2027-04-01")
    assert not res["success"]  # deadlines are for one-offs


async def test_edit_assignment_keeps_turn(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=WEEKLY,
                         assign={"mode": "rotate", "person": "person.jamie"})
    assert task["assignee"] == "person.jamie"
    t = (await _update(client, task, name="Do dishes"))["result"]["task"]
    assert t["assignee"] == "person.jamie"  # editing doesn't reset whose turn it is
    t = (await _update(client, t, assign={"mode": "person", "person": "person.averie"}))["result"]["task"]
    assert t["assignee"] == "person.averie"
    t = (await _update(client, t, assign={"mode": "anyone"}))["result"]["task"]
    assert t["assignee"] is None


async def test_delete_keeps_history(hass, hass_ws_client, hass_admin_user, freezer, hass_storage):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    res = await _ws(client, {"type": "homekeep/task/delete", "task_id": task["id"]})
    assert res["success"]
    assert (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"] == []
    hist = (await _ws(client, {"type": "homekeep/history"}))["result"]["records"]
    assert [r["task_name"] for r in hist] == ["Wipe"]
    res = await _ws(client, {"type": "homekeep/task/delete", "task_id": task["id"]})
    assert not res["success"]


async def test_undo_restores_everything(hass, hass_ws_client, hass_admin_user, freezer, hass_storage):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=WEEKLY,
                         assign={"mode": "rotate"})
    before = dict(hass.data[DOMAIN]["data"].tasks[task["id"]])
    rec = (await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]}))["result"]["record"]
    after = hass.data[DOMAIN]["data"].tasks[task["id"]]
    assert after["due"] == "2027-03-17" and after["assignee"] == "person.jamie"

    res = await _ws(client, {"type": "homekeep/task/undo", "record_id": rec["id"], "date": rec["date"]})
    assert res["success"], res
    restored = hass.data[DOMAIN]["data"].tasks[task["id"]]
    for key in ("due", "assignee", "last_completed", "completed_at"):
        assert restored[key] == before[key], key
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["completed_today"] == []
    assert [t["name"] for t in home["due"]] == ["Dishes"]
    assert hass_storage[history_key(2027)]["data"]["records"] == []


async def test_undo_one_off(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Buy sponges", area_id=kitchen.id)
    rec = (await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]}))["result"]["record"]
    await _ws(client, {"type": "homekeep/task/undo", "record_id": rec["id"], "date": rec["date"]})
    tasks = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"]
    assert [t["name"] for t in tasks] == ["Buy sponges"]


async def test_only_latest_can_be_undone(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence={"type": "standard", "every": 1, "unit": "days"})
    first = (await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]}))["result"]["record"]
    freezer.move_to("2027-03-10 19:00:00+00:00")
    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    res = await _ws(client, {"type": "homekeep/task/undo", "record_id": first["id"], "date": first["date"]})
    assert not res["success"]
    assert "most recent" in res["error"]["message"]


async def test_undo_logbook(hass, hass_ws_client, hass_admin_user, freezer):
    from unittest.mock import patch

    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    hass.config.components.add("logbook")
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    with patch("homeassistant.components.logbook.async_log_entry"):
        rec = (await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]}))["result"]["record"]
    with patch("homeassistant.components.logbook.async_log_entry") as log:
        await _ws(client, {"type": "homekeep/task/undo", "record_id": rec["id"], "date": rec["date"]})
    log.assert_called_once_with(hass, "Chores", "Wipe (Kitchen) marked not done by Averie", DOMAIN)
