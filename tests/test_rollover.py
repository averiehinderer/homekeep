"""Task 12: rooms deleted from Home Assistant, and the day rolling over."""

from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.homekeep.const import DOMAIN, NO_ROOM

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, freezer):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    areas = ar.async_get(hass)
    kitchen, attic = areas.async_create("Kitchen"), areas.async_create("Attic")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, attic, client


async def test_deleted_room_tasks_can_be_moved(hass, hass_ws_client, freezer):
    kitchen, attic, client = await _ready(hass, hass_ws_client, freezer)
    res = await _ws(client, {"type": "homekeep/task/create", "name": "Check for leaks",
                             "area_id": attic.id, "recurrence": DAILY})
    task = res["result"]["task"]
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["no_room_count"] == 0

    ar.async_get(hass).async_delete(attic.id)
    await hass.async_block_till_done()

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["no_room_count"] == 1
    assert [t["name"] for t in home["due"]] == ["Check for leaks"]  # still due
    assert home["due"][0]["area_name"] is None
    lost = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": NO_ROOM}))["result"]["tasks"]
    assert [t["name"] for t in lost] == ["Check for leaks"]

    res = await _ws(client, {"type": "homekeep/task/update", "task_id": task["id"], "name": task["name"],
                             "area_id": kitchen.id, "recurrence": DAILY, "due": task["due"]})
    assert res["success"], res
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["no_room_count"] == 0


async def test_rollover_brings_tasks_due(hass, hass_ws_client, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    res = await _ws(client, {"type": "homekeep/task/create", "name": "Wipe", "area_id": kitchen.id,
                             "recurrence": DAILY})
    await _ws(client, {"type": "homekeep/task/complete", "task_id": res["result"]["task"]["id"]})
    sub = (await _ws(client, {"type": "homekeep/subscribe"}))["id"]

    freezer.move_to("2027-03-11 08:00:01+00:00")  # local midnight
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    msg = await client.receive_json()
    assert msg["type"] == "event" and msg["id"] == sub  # open pages are told to refresh

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert [t["name"] for t in home["due"]] == ["Wipe"]
    assert home["completed_today"] == []
