"""Scheduling rules for homekeep tasks. Pure date math, no Home Assistant imports.

Three kinds of task:

* standard: repeats every N days/weeks/months, counted from the last time it
  was done (Tody style). Doing it early restarts the interval from that day.
* fixed:    anchored to a calendar: every N days/weeks/months from an anchor
  date, whenever it was last done. Missed occurrences don't stack up: doing
  it moves the due date to the next occurrence after today.
* once:     a one-off with an optional deadline.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Literal

TaskType = Literal["standard", "fixed", "once"]
Unit = Literal["days", "weeks", "months"]
TASK_TYPES: tuple[str, ...] = ("standard", "fixed", "once")
UNITS: tuple[str, ...] = ("days", "weeks", "months")
MAX_EVERY = 3650
MAX_NAME_LENGTH = 100


@dataclass(frozen=True)
class Recurrence:
    type: TaskType
    every: int | None = None
    unit: Unit | None = None
    anchor: date | None = None  # fixed only

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Recurrence:
        """Build and validate. `None` (tasks saved before types existed) is a one-off."""
        if data is None:
            return cls("once")
        kind = data.get("type")
        if kind not in TASK_TYPES:
            raise ValueError(f"Unknown task type: {kind}")
        if kind == "once":
            return cls("once")
        every = data.get("every")
        unit = data.get("unit")
        if not isinstance(every, int) or isinstance(every, bool) or not 1 <= every <= MAX_EVERY:
            raise ValueError("Repeat interval must be a whole number of at least 1")
        if unit not in UNITS:
            raise ValueError(f"Unknown repeat unit: {unit}")
        anchor = None
        if kind == "fixed":
            raw = data.get("anchor")
            if not raw:
                raise ValueError("Fixed-schedule tasks need a start date")
            anchor = parse_date(raw, "start date")
        return cls(kind, every, unit, anchor)

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": self.type}
        if self.type != "once":
            out["every"] = self.every
            out["unit"] = self.unit
        if self.anchor:
            out["anchor"] = self.anchor.isoformat()
        return out


def parse_date(raw: str, what: str = "date") -> date:
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid {what}: {raw}") from err


def add_months(start: date, months: int) -> date:
    """Same day-of-month `months` later, clamped to the month's last day."""
    total = start.month - 1 + months
    year, month = start.year + total // 12, total % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def advance(start: date, every: int, unit: str, times: int = 1) -> date:
    if unit == "days":
        return start + timedelta(days=every * times)
    if unit == "weeks":
        return start + timedelta(weeks=every * times)
    return add_months(start, every * times)


def _fixed_occurrence_after(rec: Recurrence, after: date) -> date:
    """First occurrence of a fixed schedule strictly after `after`.

    Occurrences are always counted from the anchor (anchor + k*interval), so
    monthly tasks on the 31st land on each month's last day without drifting.
    """
    assert rec.anchor is not None and rec.every is not None and rec.unit is not None
    if rec.anchor > after:
        return rec.anchor
    if rec.unit == "months":
        months = (after.year - rec.anchor.year) * 12 + after.month - rec.anchor.month
        k = max(months // rec.every, 0)
    else:
        step = rec.every * (7 if rec.unit == "weeks" else 1)
        k = (after - rec.anchor).days // step
    candidate = advance(rec.anchor, rec.every, rec.unit, k)
    while candidate <= after:
        k += 1
        candidate = advance(rec.anchor, rec.every, rec.unit, k)
    return candidate


def first_due(rec: Recurrence, today: date, deadline: date | None = None) -> date | None:
    """Due date for a newly created task."""
    if rec.type == "standard":
        return today  # never done yet, so it's due now
    if rec.type == "fixed":
        assert rec.anchor is not None
        return rec.anchor if rec.anchor >= today else _fixed_occurrence_after(rec, today - timedelta(days=1))
    return deadline


def next_due_after_completion(rec: Recurrence, done_on: date, due: date | None) -> date | None:
    """Due date after the task is done on `done_on`. One-offs return None (finished)."""
    if rec.type == "standard":
        assert rec.every is not None and rec.unit is not None
        return advance(done_on, rec.every, rec.unit)
    if rec.type == "fixed":
        # Skip to the next occurrence after both today and the occurrence just done.
        after = max(done_on, due) if due else done_on
        return _fixed_occurrence_after(rec, after)
    return None
