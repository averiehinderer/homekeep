"""Import/export Tasks 4-5: chores and history as CSV."""

import csv
import io
from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN

DAILY = {"type": "standard", "every": 1, "unit": "days"}
KEEP = ("name", "recurrence", "due", "assign", "assignee", "paused")


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    res = await client.receive_json()
    assert res["success"], res
    return res["result"]


async def _ready(hass, hass_ws_client, hass_admin_user, freezer, **client_kw):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    for pid, name in (("averie", "Averie"), ("jamie", "Jamie"), ("pat", "Pat")):
        attrs = {"friendly_name": name} | ({"user_id": hass_admin_user.id} if pid == "averie" else {})
        hass.states.async_set(f"person.{pid}", "home", attrs)
    reg = ar.async_get(hass)
    kitchen, bath = reg.async_create("Kitchen"), reg.async_create("Bathroom")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass, **client_kw)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, bath, client


async def test_round_trip(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, bath, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    mk = lambda **kw: _ws(client, {"type": "homekeep/task/create", **kw})  # noqa: E731
    await mk(name='Wipe "the" counters, quickly', area_id=kitchen.id, recurrence=DAILY)
    await mk(name="Scrub tub", area_id=bath.id, recurrence={"type": "standard", "every": 2, "unit": "weeks"},
             assign={"mode": "person", "person": "person.jamie"})
    await mk(name="Bins", area_id=kitchen.id,
             recurrence={"type": "fixed", "every": 1, "unit": "weeks", "anchor": "2027-03-12"},
             assign={"mode": "rotate", "people": ["person.averie", "person.jamie"], "person": "person.jamie"})
    await mk(name="Fix tap", area_id=bath.id, deadline="2027-04-01")
    await mk(name="Someday", area_id=bath.id)
    oven = (await mk(name="Clean oven", area_id=kitchen.id, recurrence={"type": "standard", "every": 3, "unit": "months"}))["task"]
    await _ws(client, {"type": "homekeep/task/update", "task_id": oven["id"], "name": oven["name"],
                       "area_id": kitchen.id, "recurrence": oven["recurrence"], "due": oven["due"], "paused": True})

    data = hass.data[DOMAIN]["data"]
    before = sorted(({k: t[k] for k in KEEP} | {"area_id": t["area_id"]} for t in data.tasks.values()),
                    key=lambda t: t["name"])
    out = await _ws(client, {"type": "homekeep/export/tasks"})
    assert out["filename"] == "chores-2027-03-10.csv"
    rows = list(csv.DictReader(io.StringIO(out["csv"])))
    assert [r["chore"] for r in rows][:2] == ["Fix tap", "Scrub tub"]  # Bathroom first, then by name
    assert any(r["chore"] == 'Wipe "the" counters, quickly' for r in rows)
    bins = next(r for r in rows if r["chore"] == "Bins")
    assert (bins["assignee"], bins["rotation"], bins["currently_with"]) == ("Rotate", "Averie; Jamie", "Jamie")

    data.tasks.clear()
    await data.async_save()
    res = await _ws(client, {"type": "homekeep/import/run", "text": out["csv"]})
    assert res["added"] == 6
    after = sorted(({k: t[k] for k in KEEP} | {"area_id": t["area_id"]} for t in data.tasks.values()),
                   key=lambda t: t["name"])
    assert after == before


async def test_history_export(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, bath, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    wipe = (await _ws(client, {"type": "homekeep/task/create", "name": "Wipe", "area_id": kitchen.id, "recurrence": DAILY}))["task"]
    tub = (await _ws(client, {"type": "homekeep/task/create", "name": "Tub", "area_id": bath.id, "recurrence": DAILY}))["task"]
    # 07:30 UTC on Jan 1 is still Dec 31 in Los Angeles: lands in last year's file.
    for when, task in (("2026-01-01 07:30:00+00:00", wipe), ("2027-03-10 18:05:00+00:00", tub),
                       ("2027-03-10 19:00:00+00:00", wipe)):
        freezer.move_to(when)
        await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})

    out = await _ws(client, {"type": "homekeep/export/history"})
    rows = list(csv.DictReader(io.StringIO(out["csv"])))
    assert [(r["date"], r["time"], r["chore"], r["room"], r["person"]) for r in rows] == [
        ("2027-03-10", "11:00", "Wipe", "Kitchen", "Averie"),
        ("2027-03-10", "10:05", "Tub", "Bathroom", "Averie"),
        ("2025-12-31", "23:30", "Wipe", "Kitchen", "Averie"),
    ]
    room = await _ws(client, {"type": "homekeep/export/history", "area_id": kitchen.id})
    assert room["filename"] == "chore-history-kitchen-2027-03-10.csv"
    assert [r["chore"] for r in csv.DictReader(io.StringIO(room["csv"]))] == ["Wipe", "Wipe"]


async def test_export_allowed_for_non_admins(hass, hass_ws_client, hass_admin_user, hass_read_only_access_token, freezer):
    *_, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer,
                              access_token=hass_read_only_access_token)
    assert (await _ws(client, {"type": "homekeep/export/tasks"}))["csv"].startswith("room,chore,")


async def test_history_export_fills_old_records(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    data = hass.data[DOMAIN]["data"]
    # Shape of records saved by early versions: no names.
    await data.history.async_add({"id": "old", "task_id": "x", "task_name": "Old", "area_id": kitchen.id,
                                  "user_id": hass_admin_user.id, "person": None,
                                  "completed_at": "2027-03-01T18:00:00+00:00", "date": "2027-03-01"})
    rows = list(csv.DictReader(io.StringIO((await _ws(client, {"type": "homekeep/export/history"}))["csv"])))
    assert (rows[0]["room"], rows[0]["person"]) == ("Kitchen", "Averie")
