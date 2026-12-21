"""Import over the websocket API."""

from pathlib import Path
from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN

CSV = (Path(__file__).parent / "fixtures" / "chores.csv").read_text()


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, hass_admin_user, freezer, **client_kw):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.alex", "home", {"friendly_name": "Alex", "user_id": hass_admin_user.id})
    hass.states.async_set("person.sam", "home", {"friendly_name": "Sam"})
    reg = ar.async_get(hass)
    kitchen = reg.async_create("Kitchen")
    reg.async_create("Main Bathroom")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass, **client_kw)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, client


async def test_preview_suggests_matches(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = (await _ws(client, {"type": "homekeep/import/preview", "text": CSV}))["result"]
    assert (res["total"], res["new"], res["paused"], res["duplicates"], res["skipped"]) == (6, 6, 1, 0, 0)
    rooms = {r["name"]: r["match"] for r in res["rooms"]}
    assert rooms["Kitchen/Dining"] == kitchen.id
    assert rooms["Garden"] == "create" and res["create_areas"] == ["Garden"]
    assert {p["name"]: p["match"] for p in res["people"]} == {"Sam": "person.sam", "Alex": "person.alex"}
    assert not hass.data[DOMAIN]["data"].tasks  # preview changes nothing


async def test_run_imports_once(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = await _ws(client, {"type": "homekeep/import/run", "text": CSV})
    assert res["success"], res
    assert res["result"]["added"] == 6
    data = hass.data[DOMAIN]["data"]
    garden = ar.async_get(hass).async_get_area_by_name("Garden")
    assert garden and garden.id in data.enabled_rooms

    tasks = {t["name"]: t for t in data.tasks.values()}
    wipe = tasks["Wipe counters"]
    assert wipe["area_id"] == kitchen.id and wipe["due"] == "2027-03-08"
    assert wipe["assign"] == {"mode": "rotate", "people": ["person.alex", "person.sam"]}
    assert wipe["assignee"] == "person.sam"
    assert tasks["Mop floor"]["assignee"] == "person.alex"
    assert tasks["Clean oven"]["paused"] and tasks["Clean oven"]["due"] is None
    assert tasks["Prune roses"]["recurrence"] == {"type": "standard", "every": 12, "unit": "months"}

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["due"] == []  # Wipe counters is Sam's turn, the oven is paused
    again = (await _ws(client, {"type": "homekeep/import/run", "text": CSV}))["result"]
    assert (again["added"], again["duplicates"]) == (0, 6)
    assert len(data.tasks) == 6


async def test_run_with_choices(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    msg = {"type": "homekeep/import/run", "text": CSV,
           "rooms": {"Garden": "skip", "Main Bathroom": kitchen.id}, "people": {"Sam": ""}}
    res = (await _ws(client, msg))["result"]
    assert (res["added"], res["skipped"]) == (5, 1)
    assert ar.async_get(hass).async_get_area_by_name("Garden") is None
    tasks = {t["name"]: t for t in hass.data[DOMAIN]["data"].tasks.values()}
    assert tasks["Scrub tub"]["area_id"] == kitchen.id
    assert tasks["Scrub tub"]["assign"] == {"mode": "anyone"}


async def test_errors(hass, hass_ws_client, hass_admin_user, freezer):
    _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = await _ws(client, {"type": "homekeep/import/preview", "text": "room,chore,frequency_days\nKitchen,X,soon\n"})
    assert not res["success"] and "Line 2 (X)" in res["error"]["message"]
    res = await _ws(client, {"type": "homekeep/import/run", "text": CSV, "rooms": {"Garden": "nope"}})
    assert not res["success"] and "Unknown area" in res["error"]["message"]
    res = await _ws(client, {"type": "homekeep/import/preview", "text": "x" * 1_000_001})
    assert not res["success"]
    assert not hass.data[DOMAIN]["data"].tasks


async def test_admin_only(hass, hass_ws_client, hass_admin_user, hass_read_only_access_token, freezer):
    _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer,
                             access_token=hass_read_only_access_token)
    for kind in ("preview", "run"):
        res = await _ws(client, {"type": f"homekeep/import/{kind}", "text": CSV})
        assert not res["success"] and res["error"]["code"] == "unauthorized"
