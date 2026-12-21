"""Parsing and planning chore imports (no Home Assistant needed)."""

from datetime import date
from pathlib import Path

import pytest

from custom_components.homekeep import importer

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_csv():
    chores = importer.parse((FIXTURES / "chores.csv").read_text())
    assert len(chores) == 6
    wipe, mop, oven = chores[:3]
    assert (wipe.room, wipe.name, wipe.every_days, wipe.assignee, wipe.current) == (
        "Kitchen/Dining", "Wipe counters", 3, "rotate", "Sam")
    assert wipe.next_due == date(2027, 3, 8) and not wipe.paused
    assert mop.assignee == "Alex"  # quoted note with a comma didn't shift columns
    assert oven.paused and oven.next_due is None and oven.assignee == ""


def test_yaml_matches_csv():
    csv_chores = importer.parse((FIXTURES / "chores.csv").read_text())
    yaml_chores = importer.parse((FIXTURES / "chores.yaml").read_text())
    for c in csv_chores:
        c.current = None  # the YAML doesn't say whose turn it is
    assert yaml_chores == csv_chores


def test_csv_with_bom_and_plain_columns():
    chores = importer.parse("\ufeffRoom,Name,Frequency\nKitchen,Dishes,1\n\n")
    assert [(c.room, c.name, c.every_days, c.assignee) for c in chores] == [("Kitchen", "Dishes", 1, "")]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("room,chore,frequency_days\nKitchen,Dishes,often\n", "Line 2 (Dishes): frequency"),
        ("room,chore,frequency_days\nKitchen,Dishes,1\n,Mop,2\n", "Line 3 (Mop): needs both"),
        ("room,chore,frequency_days,next_due\nKitchen,Dishes,1,tomorrow\n", "Line 2 (Dishes): next_due"),
        ("room,chore,frequency_days\nKitchen,Dishes,0\n", "at least 1 day"),
        ("chore,frequency_days\nDishes,1\n", "'room' and 'chore'"),
        ("", "empty"),
    ],
)
def test_bad_rows(text, message):
    with pytest.raises(ValueError, match=message.replace("(", r"\(").replace(")", r"\)")):
        importer.parse(text)


@pytest.mark.parametrize(
    ("days", "expected"),
    [(1, (1, "days")), (3, (3, "days")), (7, (1, "weeks")), (14, (2, "weeks")), (30, (1, "months")),
     (90, (3, "months")), (182, (6, "months")), (365, (12, "months")), (730, (24, "months")), (10, (10, "days"))],
)
def test_interval(days, expected):
    assert importer.interval(days) == expected


def test_suggest():
    areas = {"k": "Kitchen", "mb": "Main Bathroom", "g": "Garage"}
    assert importer.suggest("main bathroom", areas) == "mb"
    assert importer.suggest("Kitchen/Dining", areas) == "k"
    assert importer.suggest("Garden", areas) is None


def test_plan():
    chores = importer.parse((FIXTURES / "chores.csv").read_text())
    plan = importer.plan(
        chores,
        room_map={"Kitchen/Dining": "kitchen", "Main Bathroom": importer.CREATE, "Garden": importer.SKIP},
        people_map={"Sam": "person.sam", "Alex": "person.alex"},
        existing={("kitchen", "mop floor")},
        known_areas={"kitchen"},
        known_people=["person.alex", "person.sam"],
        today=date(2027, 3, 10),
    )
    assert (plan.duplicates, plan.skipped, plan.create_areas) == (1, 1, ["Main Bathroom"])
    by_name = {t["name"]: t for t in plan.tasks}
    assert set(by_name) == {"Wipe counters", "Clean oven", "Scrub tub", "Wash bath mat"}
    assert by_name["Wipe counters"]["assign"] == {
        "mode": "rotate", "people": ["person.alex", "person.sam"], "person": "person.sam"}
    assert by_name["Scrub tub"]["assign"] == {"mode": "person", "person": "person.sam"}
    assert by_name["Scrub tub"]["area_id"] == "create:Main Bathroom"
    assert by_name["Wash bath mat"]["recurrence"] == {"type": "standard", "every": 1, "unit": "months"}
    oven = by_name["Clean oven"]
    assert oven["paused"] and oven["due"] is None and oven["assign"] == {"mode": "anyone"}


def test_plan_without_due_date_is_due_today():
    chores = importer.parse("room,chore,frequency_days\nKitchen,Dishes,1\n")
    plan = importer.plan(chores, room_map={"Kitchen": "k"}, people_map={}, existing=set(),
                         known_areas={"k"}, known_people=[], today=date(2027, 3, 10))
    assert plan.tasks[0]["due"] == "2027-03-10"


def test_unmatched_person_becomes_anyone():
    chores = importer.parse("room,chore,frequency_days,assignee\nKitchen,Dishes,1,Pat\n")
    plan = importer.plan(chores, room_map={"Kitchen": "k"}, people_map={"Pat": ""}, existing=set(),
                         known_areas={"k"}, known_people=["person.a"], today=date(2027, 3, 10))
    assert plan.tasks[0]["assign"] == {"mode": "anyone"}
