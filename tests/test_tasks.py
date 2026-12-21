"""Task 3: adding one-off tasks to a room."""

from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.store import STORAGE_KEY


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def test_create_and_list(hass: HomeAssistant, hass_ws_client) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    bath = ar.async_get(hass).async_create("Bathroom")
    await _setup(hass)
    client = await hass_ws_client(hass)

    res = await _ws(client, {"type": "homekeep/task/create", "name": "  Wipe counters ",
                             "area_id": kitchen.id, "due": "2027-01-05"})
    assert res["success"], res
    task = res["result"]["task"]
    assert task["name"] == "Wipe counters"
    assert task["due"] == "2027-01-05"
    assert task["recurrence"] is None
    assert task["completed_at"] is None

    await _ws(client, {"type": "homekeep/task/create", "name": "Buy sponges",
                       "area_id": kitchen.id, "due": "2027-01-01"})
    await _ws(client, {"type": "homekeep/task/create", "name": "Scrub tub",
                       "area_id": bath.id, "due": "2027-01-01"})

    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    assert [t["name"] for t in res["result"]["tasks"]] == ["Buy sponges", "Wipe counters"]


async def test_due_defaults_to_today_in_ha_timezone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("America/Los_Angeles")
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await _setup(hass)
    # 07:00 UTC on Jan 2 is still Jan 1 in Los Angeles.
    freezer.move_to("2027-01-02 07:00:00+00:00")
    task = await hass.data[DOMAIN]["data"].async_create_task(name="Mop", area_id=kitchen.id)
    assert task["due"] == "2027-01-01"


async def test_tasks_persist(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await _ws(client, {"type": "homekeep/task/create", "name": "Mop", "area_id": kitchen.id})
    assert [t["name"] for t in hass_storage[STORAGE_KEY]["data"]["tasks"]] == ["Mop"]

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    assert [t["name"] for t in res["result"]["tasks"]] == ["Mop"]


async def test_rooms_saved_before_tasks_existed_still_load(
    hass: HomeAssistant, hass_ws_client, hass_storage
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY,
                                 "data": {"enabled_rooms": [kitchen.id], "known_rooms": [kitchen.id]}}
    await _setup(hass)
    client = await hass_ws_client(hass)
    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    assert res["result"]["tasks"] == []


async def test_rejects_bad_input(hass: HomeAssistant, hass_ws_client) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await _setup(hass)
    client = await hass_ws_client(hass)
    for msg, needle in [
        ({"name": "   ", "area_id": kitchen.id}, "empty"),
        ({"name": "x" * 101, "area_id": kitchen.id}, "longer"),
        ({"name": "Mop", "area_id": "nope"}, "Unknown area"),
        ({"name": "Mop", "area_id": kitchen.id, "due": "2027-02-30"}, "Invalid due date"),
    ]:
        res = await _ws(client, {"type": "homekeep/task/create", **msg})
        assert not res["success"]
        assert needle in res["error"]["message"]
