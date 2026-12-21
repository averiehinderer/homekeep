"""Task 4/5: checking tasks off, the Home lists, and history."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.history import history_key
from custom_components.homekeep.store import STORAGE_KEY

WEEKLY = {"type": "standard", "every": 1, "unit": "weeks"}


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    await hass.config.async_set_time_zone("America/Los_Angeles")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, freezer, when="2027-03-10 18:00:00+00:00"):
    kitchen = ar.async_get(hass).async_create("Kitchen")
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    freezer.move_to(when)  # after auth, so the token stays valid
    return kitchen, entry, client


async def _create(client, **kw):
    res = await _ws(client, {"type": "homekeep/task/create", **kw})
    assert res["success"], res
    return res["result"]["task"]


async def test_home_lists_due_and_completed(hass, hass_ws_client, hass_storage, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    wipe = await _create(client, name="Wipe counters", area_id=kitchen.id, recurrence=WEEKLY)
    await _create(client, name="Bins", area_id=kitchen.id,
                  recurrence={"type": "fixed", "every": 1, "unit": "weeks", "anchor": "2027-03-15"})
    await _create(client, name="Buy sponges", area_id=kitchen.id)  # one-off, no deadline
    await _create(client, name="Party", area_id=kitchen.id, deadline="2027-03-20")

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["today"] == "2027-03-10"
    # Future-dated tasks aren't due; one-offs without a deadline are.
    assert [t["name"] for t in home["due"]] == ["Buy sponges", "Wipe counters"]
    assert home["due"][0]["area_name"] == "Kitchen"
    assert home["completed_today"] == []

    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})
    assert res["success"], res

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert [t["name"] for t in home["due"]] == ["Buy sponges"]
    (done,) = home["completed_today"]
    assert done["task_name"] == "Wipe counters"
    assert done["area_name"] == "Kitchen"
    assert done["date"] == "2027-03-10"

    # Repeating task moved a week on from today.
    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    by_name = {t["name"]: t for t in res["result"]["tasks"]}
    assert by_name["Wipe counters"]["due"] == "2027-03-17"

    # History is in its own per-year file, not the tasks file.
    assert len(hass_storage[history_key(2027)]["data"]["records"]) == 1
    assert "records" not in hass_storage[STORAGE_KEY]["data"]


async def test_completed_list_is_today_only(hass, hass_ws_client, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence={"type": "standard", "every": 1, "unit": "days"})
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})

    # 11:59 PM local the same day: still listed.
    freezer.move_to("2027-03-11 07:59:00+00:00")
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert len(home["completed_today"]) == 1
    # Just after local midnight: gone from Completed, and due again.
    freezer.move_to("2027-03-11 08:01:00+00:00")
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["today"] == "2027-03-11"
    assert home["completed_today"] == []
    assert [t["name"] for t in home["due"]] == ["Wipe"]


async def test_one_off_finishes_and_leaves_room(hass, hass_ws_client, hass_storage, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    sponges = await _create(client, name="Buy sponges", area_id=kitchen.id)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": sponges["id"]})

    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    assert res["result"]["tasks"] == []
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["due"] == []
    assert [r["task_name"] for r in home["completed_today"]] == ["Buy sponges"]

    # Completing it again is refused.
    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": sponges["id"]})
    assert not res["success"]
    assert len(hass_storage[history_key(2027)]["data"]["records"]) == 1


async def test_early_completion_from_room(hass, hass_ws_client, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})  # due Mar 17 now
    freezer.move_to("2027-03-13 18:00:00+00:00")
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})  # early
    res = await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id})
    assert res["result"]["tasks"][0]["due"] == "2027-03-20"


async def test_history_split_by_year(hass, hass_ws_client, hass_storage, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer, "2027-12-31 20:00:00+00:00")
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence={"type": "standard", "every": 1, "unit": "days"})
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})
    freezer.move_to("2028-01-01 20:00:00+00:00")
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})
    assert len(hass_storage[history_key(2027)]["data"]["records"]) == 1
    assert len(hass_storage[history_key(2028)]["data"]["records"]) == 1


async def test_history_survives_restart(hass, hass_ws_client, freezer):
    kitchen, entry, client = await _ready(hass, hass_ws_client, freezer)
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert [r["task_name"] for r in home["completed_today"]] == ["Wipe"]


async def test_completion_records_person(hass, hass_ws_client, hass_admin_user, freezer):
    hass.states.async_set("person.averie", "home", {"user_id": hass_admin_user.id})
    kitchen, _, client = await _ready(hass, hass_ws_client, freezer)
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=WEEKLY)
    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})
    assert res["result"]["record"]["person"] == "person.averie"
    assert res["result"]["record"]["user_id"] == hass_admin_user.id


async def test_unknown_task(hass, hass_ws_client, freezer):
    _, _, client = await _ready(hass, hass_ws_client, freezer)
    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": "nope"})
    assert not res["success"]
