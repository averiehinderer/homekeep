"""Schedule rules for the three task types. Pure date math."""

from datetime import date

import pytest

from custom_components.homekeep.schedule import (
    Recurrence,
    add_months,
    first_due,
    next_due_after_completion,
)

D = date.fromisoformat


def std(every, unit):
    return Recurrence.from_dict({"type": "standard", "every": every, "unit": unit})


def fixed(every, unit, anchor):
    return Recurrence.from_dict({"type": "fixed", "every": every, "unit": unit, "anchor": anchor})


@pytest.mark.parametrize(
    ("start", "months", "expected"),
    [
        ("2027-01-31", 1, "2027-02-28"),
        ("2028-01-31", 1, "2028-02-29"),  # leap year
        ("2027-01-31", 2, "2027-03-31"),
        ("2027-11-15", 3, "2028-02-15"),  # crosses year
        ("2027-08-31", 1, "2027-09-30"),
    ],
)
def test_add_months_clamps(start, months, expected):
    assert add_months(D(start), months) == D(expected)


# Standard: Tody style, counted from completion


def test_standard_new_task_is_due_today():
    assert first_due(std(1, "weeks"), D("2027-03-10")) == D("2027-03-10")


@pytest.mark.parametrize(
    ("rec", "done", "due", "expected"),
    [
        (std(3, "days"), "2027-03-10", "2027-03-10", "2027-03-13"),
        (std(1, "weeks"), "2027-03-08", "2027-03-10", "2027-03-15"),  # early: restarts from done day
        (std(1, "weeks"), "2027-03-20", "2027-03-10", "2027-03-27"),  # late: counts from done day
        (std(1, "months"), "2027-01-31", "2027-01-31", "2027-02-28"),
        (std(1, "days"), "2027-03-14", "2027-03-14", "2027-03-15"),  # US DST starts Mar 14 2027
    ],
)
def test_standard_next_due(rec, done, due, expected):
    assert next_due_after_completion(rec, D(done), D(due)) == D(expected)


# Fixed: anchored to the calendar


def test_fixed_future_anchor_is_first_due():
    assert first_due(fixed(1, "weeks", "2027-03-15"), D("2027-03-10")) == D("2027-03-15")


def test_fixed_past_anchor_rolls_forward_to_today_or_later():
    rec = fixed(1, "weeks", "2027-03-01")  # Mondays
    assert first_due(rec, D("2027-03-10")) == D("2027-03-15")
    assert first_due(rec, D("2027-03-15")) == D("2027-03-15")  # due today counts


@pytest.mark.parametrize(
    ("rec", "done", "due", "expected"),
    [
        # Done on time -> next occurrence.
        (fixed(1, "weeks", "2027-03-01"), "2027-03-15", "2027-03-15", "2027-03-22"),
        # Done early: still skips past the occurrence it was due for, not shifted.
        (fixed(1, "weeks", "2027-03-01"), "2027-03-13", "2027-03-15", "2027-03-22"),
        # Done very late: missed occurrences don't stack up.
        (fixed(1, "weeks", "2027-03-01"), "2027-04-02", "2027-03-15", "2027-04-05"),
        # Every 2 weeks keeps its cadence from the anchor.
        (fixed(2, "weeks", "2027-03-01"), "2027-03-20", "2027-03-15", "2027-03-29"),
        # Monthly on the 31st: no drift to the 28th after February.
        (fixed(1, "months", "2027-01-31"), "2027-02-28", "2027-02-28", "2027-03-31"),
        (fixed(1, "months", "2027-01-31"), "2027-03-31", "2027-03-31", "2027-04-30"),
        # Quarterly.
        (fixed(3, "months", "2027-01-15"), "2027-02-01", "2027-01-15", "2027-04-15"),
        # Yearly-ish via 12 months across a leap day.
        (fixed(12, "months", "2028-02-29"), "2028-02-29", "2028-02-29", "2029-02-28"),
        (fixed(12, "months", "2028-02-29"), "2029-02-28", "2029-02-28", "2030-02-28"),
    ],
)
def test_fixed_next_due(rec, done, due, expected):
    assert next_due_after_completion(rec, D(done), D(due)) == D(expected)


# One-off


def test_once_deadline_optional():
    rec = Recurrence.from_dict({"type": "once"})
    assert first_due(rec, D("2027-03-10")) is None
    assert first_due(rec, D("2027-03-10"), D("2027-04-01")) == D("2027-04-01")
    assert next_due_after_completion(rec, D("2027-03-10"), None) is None


def test_legacy_none_is_one_off():
    assert Recurrence.from_dict(None).type == "once"


@pytest.mark.parametrize(
    ("data", "needle"),
    [
        ({"type": "weekly"}, "Unknown task type"),
        ({"type": "standard", "every": 0, "unit": "days"}, "at least 1"),
        ({"type": "standard", "every": "2", "unit": "days"}, "whole number"),
        ({"type": "standard", "every": True, "unit": "days"}, "whole number"),
        ({"type": "standard", "every": 2, "unit": "years"}, "Unknown repeat unit"),
        ({"type": "fixed", "every": 1, "unit": "weeks"}, "start date"),
        ({"type": "fixed", "every": 1, "unit": "weeks", "anchor": "2027-02-30"}, "Invalid start date"),
    ],
)
def test_invalid_recurrence(data, needle):
    with pytest.raises(ValueError, match=needle):
        Recurrence.from_dict(data)
