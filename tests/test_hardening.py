"""Hostile or broken import files, and exports that are safe to open in a spreadsheet."""

import csv
import io
from datetime import date

import pytest

from homeassistant.helpers import area_registry as ar

from custom_components.homekeep import importer
from custom_components.homekeep.const import DOMAIN

from .test_import_api import _ready, _ws

HEAD = "room,chore,frequency_days,assignee\n"


def _alias_bomb(levels: int = 9) -> str:
    lines = ["rooms:", "  - x:", "    - &a0 [" + ",".join(["lol"] * 10) + "]"]
    lines += [f"    - &a{i} [" + ",".join([f"*a{i - 1}"] * 10) + "]" for i in range(1, levels)]
    return "\n".join([*lines, f"    name: *a{levels - 1}"])


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (_alias_bomb(), "aliases"),
        ("rooms: " + "[" * 5000, "nested too deeply"),
        ("rooms:hi", "should start with"),
        ("rooms: hi", "must be a list"),
        ("rooms: [[1]]", "must be a list"),
        ("rooms: [{name: K, chores: hi}]", "must be a list"),
        (HEAD + "K,a,inf,\n", "number of days"),
        (HEAD + "K," + "a" * 200_000 + ",1,\n", "Couldn't read the CSV"),
        (HEAD + "K," + "a" * 101 + ",1,\n", "chore name is longer"),
        (HEAD + "K" * 101 + ",a,1,\n", "room name is longer"),
        (HEAD + "".join(f"K,c{i},1,\n" for i in range(importer.MAX_CHORES + 1)), "at most"),
    ],
    ids=["alias-bomb", "nesting", "no-space", "rooms-text", "room-list", "chores-text", "infinity",
         "huge-cell", "long-chore", "long-room", "too-many"],
)
def test_bad_files_give_a_clear_error(text, message):
    with pytest.raises(ValueError, match=message):
        importer.parse(text)


def test_yaml_date_with_time_is_just_a_date():
    text = "rooms: [{name: K, chores: [{name: a, frequency_days: 1, next_due: 2026-12-21 10:00:00}]}]"
    assert repr(importer.parse(text)[0].next_due) == repr(date(2026, 12, 21))


@pytest.mark.parametrize("bad", ["interval", "person"])
async def test_failed_import_changes_nothing(hass, hass_ws_client, hass_admin_user, freezer, bad):
    """New areas aren't left behind when a later chore turns out to be invalid."""
    _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    days, extra = (4001, {}) if bad == "interval" else (1, {"people": {"Zed": "person.nobody"}})
    msg = {"text": HEAD + f"Attic,ok,1,\nAttic,bad,{days},Zed\n", **extra}
    for kind in ("preview", "run"):
        res = await _ws(client, {"type": f"homekeep/import/{kind}", **msg})
        assert not res["success"] and res["error"]["code"] == "invalid_format"
    assert ar.async_get(hass).async_get_area_by_name("Attic") is None
    assert not hass.data[DOMAIN]["data"].tasks


NAMES = ['=HYPERLINK("http://x.test","hi")', "+1", "-1", "@SUM(A1)", "'=1", "''=1", "'quoted'", "＝1", "Wipe = shine"]


def test_exported_formulas_are_text_and_import_back():
    tasks = [
        {"name": n, "area_id": "k", "completed_at": None, "due": None, "assignee": None,
         "recurrence": {"type": "standard", "every": 1, "unit": "days"}, "assign": {"mode": "anyone"}}
        for n in NAMES
    ]
    text = importer.export_tasks(tasks, {"k": "=Kitchen"}, {})
    for row in csv.DictReader(io.StringIO(text)):
        assert not any(v and v[0] in "=+-@＝" for v in row.values()), row
    back = importer.parse(text)
    assert sorted(c.name for c in back) == sorted(NAMES)
    assert {c.room for c in back} == {"=Kitchen"}


def test_history_export_escapes_formulas():
    from datetime import datetime

    record = {"completed_at": "2027-03-10T18:00:00+00:00", "date": "2027-03-10",
              "task_name": "=1+1", "area_name": "@home", "person_name": "+Alex"}
    row = next(csv.DictReader(io.StringIO(importer.export_history([record], datetime.fromisoformat))))
    assert (row["chore"], row["room"], row["person"]) == ("'=1+1", "'@home", "'+Alex")
