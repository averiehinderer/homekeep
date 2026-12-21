"""Task 10: History view API and logbook entries."""

from typing import Any
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.history import history_key

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, hass_admin_user, freezer):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie", "user_id": hass_admin_user.id})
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


async def test_paging_newest_first(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, bath, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    tub = await _create(client, name="Tub", area_id=bath.id, recurrence=DAILY)
    for minute in range(5):
        freezer.move_to(f"2027-03-10 18:{minute:02d}:00+00:00")
        await _ws(client, {"type": "homekeep/task/complete", "task_id": (wipe if minute % 2 == 0 else tub)["id"]})

    page = (await _ws(client, {"type": "homekeep/history", "limit": 2}))["result"]
    assert [r["completed_at"][14:16] for r in page["records"]] == ["04", "03"]
    assert page["more"] is True
    last = page["records"][-1]
    page = (await _ws(client, {"type": "homekeep/history", "limit": 2,
                               "before": [last["completed_at"], last["id"]]}))["result"]
    assert [r["completed_at"][14:16] for r in page["records"]] == ["02", "01"]
    last = page["records"][-1]
    page = (await _ws(client, {"type": "homekeep/history", "limit": 2,
                               "before": [last["completed_at"], last["id"]]}))["result"]
    assert [r["completed_at"][14:16] for r in page["records"]] == ["00"]
    assert page["more"] is False

    room = (await _ws(client, {"type": "homekeep/history", "area_id": bath.id}))["result"]
    assert [r["task_name"] for r in room["records"]] == ["Tub", "Tub"]
    assert room["records"][0]["area_name"] == "Bathroom"
    assert room["records"][0]["person_name"] == "Averie"


async def test_paging_across_years(hass, hass_ws_client, hass_admin_user, freezer, hass_storage):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    # An older year already on disk from a previous HA run.
    hass_storage[history_key(2025)] = {"version": 1, "key": history_key(2025), "data": {"records": [
        {"id": "01OLD", "task_id": "x", "task_name": "Old chore", "area_id": kitchen.id,
         "user_id": None, "person": None, "completed_at": "2025-06-01T12:00:00+00:00",
         "date": "2025-06-01", "was_due": None}]}}
    wipe = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": wipe["id"]})

    data = hass.data[DOMAIN]["data"]

    async def fake_years():
        return [2027, 2026, 2025]

    data.history._all_years = fake_years  # hass_storage has no real files to scan
    page = (await _ws(client, {"type": "homekeep/history", "limit": 1}))["result"]
    assert [r["task_name"] for r in page["records"]] == ["Wipe"]
    last = page["records"][-1]
    page = (await _ws(client, {"type": "homekeep/history", "limit": 1,
                               "before": [last["completed_at"], last["id"]]}))["result"]
    assert [r["task_name"] for r in page["records"]] == ["Old chore"]
    assert page["more"] is False


async def test_finished_one_off_in_history(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Buy sponges", area_id=kitchen.id)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    freezer.move_to("2027-03-12 18:00:00+00:00")  # gone from "today"
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["completed_today"] == []
    page = (await _ws(client, {"type": "homekeep/history"}))["result"]
    assert [r["task_name"] for r in page["records"]] == ["Buy sponges"]


async def test_logbook_entry(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    # The real logbook needs the recorder; pretend it's loaded and capture the call.
    hass.config.components.add("logbook")
    task = await _create(client, name="Wipe counters", area_id=kitchen.id, recurrence=DAILY)
    with patch("homeassistant.components.logbook.async_log_entry") as log:
        await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    log.assert_called_once_with(hass, "Chores", "Wipe counters (Kitchen) completed by Averie", DOMAIN)


async def test_no_logbook_no_error(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    assert res["success"]


async def test_bad_cursor(hass, hass_ws_client, hass_admin_user, freezer):
    _, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = await _ws(client, {"type": "homekeep/history", "before": ["x"]})
    assert not res["success"]
