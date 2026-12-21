"""Import/export Task 1: paused tasks."""

from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, hass_admin_user, freezer):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie", "user_id": hass_admin_user.id})
    kitchen = ar.async_get(hass).async_create("Kitchen")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, client


async def _pause(client, task, paused, **extra):
    return await _ws(client, {"type": "homekeep/task/update", "task_id": task["id"], "name": task["name"],
                              "area_id": task["area_id"], "recurrence": task["recurrence"],
                              "assign": task["assign"], "due": task["due"], "paused": paused, **extra})


async def test_paused_never_due(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    a = (await _ws(client, {"type": "homekeep/task/create", "name": "A", "area_id": kitchen.id, "recurrence": DAILY}))["result"]["task"]
    await _ws(client, {"type": "homekeep/task/create", "name": "B", "area_id": kitchen.id, "recurrence": DAILY})
    assert a["paused"] is False
    res = await _pause(client, a, True)
    assert res["success"] and res["result"]["task"]["paused"] is True
    await hass.async_block_till_done()

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert [t["name"] for t in home["due"]] == ["B"]
    assert int(hass.states.get("sensor.chores_averie_due").state) == 1
    room = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"]
    assert [t["name"] for t in room] == ["B", "A"]  # paused last

    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": a["id"]})
    assert not res["success"] and "paused" in res["error"]["message"]


async def test_unpause_without_date_is_due_today(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    a = (await _ws(client, {"type": "homekeep/task/create", "name": "A", "area_id": kitchen.id, "recurrence": DAILY}))["result"]["task"]
    data = hass.data[DOMAIN]["data"]
    data.tasks[a["id"]].update(paused=True, due=None)  # as an import of a paused chore leaves it
    t = (await _pause(client, data.tasks[a["id"]], False))["result"]["task"]
    assert t["paused"] is False and t["due"] == "2027-03-10"


async def test_update_without_paused_keeps_it(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    a = (await _ws(client, {"type": "homekeep/task/create", "name": "A", "area_id": kitchen.id, "recurrence": DAILY}))["result"]["task"]
    await _pause(client, a, True)
    msg = {"type": "homekeep/task/update", "task_id": a["id"], "name": "A2", "area_id": kitchen.id,
           "recurrence": DAILY, "due": a["due"]}
    t = (await _ws(client, msg))["result"]["task"]
    assert t["paused"] is True
