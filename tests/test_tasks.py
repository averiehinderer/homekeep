"""Task 3: adding tasks of each type to a room."""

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


async def test_create_each_type_and_list(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    await hass.config.async_set_time_zone("America/Los_Angeles")
    kitchen = ar.async_get(hass).async_create("Kitchen")
    bath = ar.async_get(hass).async_create("Bathroom")
    await _setup(hass)
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")  # after auth, so the token stays valid

    async def create(**kw):
        res = await _ws(client, {"type": "homekeep/task/create", **kw})
        assert res["success"], res
        return res["result"]["task"]

    wipe = await create(name="  Wipe counters ", area_id=kitchen.id,
                        recurrence={"type": "standard", "every": 3, "unit": "days"})
    assert wipe["name"] == "Wipe counters"
    assert wipe["recurrence"] == {"type": "standard", "every": 3, "unit": "days"}
    assert wipe["due"] == "2027-03-10"  # new repeating task is due now

    bins = await create(name="Bins out", area_id=kitchen.id,
                        recurrence={"type": "fixed", "every": 1, "unit": "weeks", "anchor": "2027-03-01"})
    assert bins["due"] == "2027-03-15"

    sponges = await create(name="Buy sponges", area_id=kitchen.id)
    assert sponges["recurrence"] == {"type": "once"}
    assert sponges["due"] is None

    party = await create(name="Party prep", area_id=kitchen.id,
                         recurrence={"type": "once"}, deadline="2027-03-12")
    assert party["due"] == "2027-03-12"

    await create(name="Scrub tub", area_id=bath.id)

    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    # Soonest due first; no deadline last.
    assert [t["name"] for t in res["result"]["tasks"]] == [
        "Wipe counters", "Party prep", "Bins out", "Buy sponges"]


async def test_due_defaults_to_today_in_ha_timezone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("America/Los_Angeles")
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await _setup(hass)
    # 07:00 UTC on Jan 2 is still Jan 1 in Los Angeles.
    freezer.move_to("2027-01-02 07:00:00+00:00")
    task = await hass.data[DOMAIN]["data"].async_create_task(
        name="Mop", area_id=kitchen.id, recurrence={"type": "standard", "every": 1, "unit": "weeks"}
    )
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


async def test_tasks_saved_before_types_existed_become_one_offs(
    hass: HomeAssistant, hass_ws_client, hass_storage
) -> None:
    kitchen = ar.async_get(hass).async_create("Kitchen")
    old = {"id": "01OLD", "name": "Mop", "area_id": kitchen.id, "due": "2026-12-22",
           "recurrence": None, "assignee": None, "created_at": "2026-12-21T19:40:00+00:00",
           "completed_at": None}
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY,
                                 "data": {"enabled_rooms": [kitchen.id], "known_rooms": [kitchen.id],
                                          "tasks": [old]}}
    await _setup(hass)
    client = await hass_ws_client(hass)
    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    (task,) = res["result"]["tasks"]
    assert task["recurrence"] == {"type": "once"}
    assert task["due"] == "2026-12-22"  # kept as its deadline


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
        ({"name": "Mop", "area_id": kitchen.id, "deadline": "2027-02-30"}, "Invalid deadline"),
        ({"name": "Mop", "area_id": kitchen.id, "deadline": "2027-03-01",
          "recurrence": {"type": "standard", "every": 1, "unit": "weeks"}}, "Only one-off"),
        ({"name": "Mop", "area_id": kitchen.id,
          "recurrence": {"type": "standard", "every": 0, "unit": "weeks"}}, "at least 1"),
    ]:
        res = await _ws(client, {"type": "homekeep/task/create", **msg})
        assert not res["success"]
        assert needle in res["error"]["message"]
