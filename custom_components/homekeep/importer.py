"""Import a chore list (CSV or YAML), e.g. one transcribed from another app.

CSV columns (header names, order doesn't matter):
    room, chore (or name), assignee, currently_with, status, next_due,
    frequency_days (or frequency_days_suggested), notes
YAML:
    rooms:
      - name: Kitchen
        chores:
          - {name: Wipe counters, frequency_days: 3, assignee: Averie,
             next_due: 2026-12-21, paused: false}

assignee: a person's name, "Anyone", or "Rotate (all)" / "Rotate" for taking
turns (currently_with says whose turn it is). status "paused" or paused: true
imports the chore paused. Every chore is imported as a repeating task.
"""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import yaml

from .schedule import MAX_NAME_LENGTH, Recurrence, first_due

ANYONE = {"", "anyone", "none", "unassigned"}
ROTATE = {"rotate", "rotate (all)", "take turns", "rotation"}
MAX_CHORES = 2000

# A spreadsheet runs a cell that starts with one of these as a formula, so
# export puts an apostrophe in front and import takes it off again. Cells that
# already start with apostrophes get one more, so nothing is lost on the way.
_FORMULA = re.compile(r"'*[=+\-@\t\r\n＝＋－＠]")
_ESCAPED = re.compile(r"'+[=+\-@\t\r\n＝＋－＠]")


def _escape_cell(value: Any) -> Any:
    return f"'{value}" if isinstance(value, str) and _FORMULA.match(value) else value


def _unescape_cell(value: str) -> str:
    return value[1:] if _ESCAPED.match(value) else value


class _Loader(yaml.SafeLoader):
    """SafeLoader without aliases: a tiny file can use them to expand into gigabytes."""

    def compose_node(self, parent: Any, index: Any) -> Any:
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases (*name) aren't supported in chore files")
        return super().compose_node(parent, index)


@dataclass
class Chore:
    room: str
    name: str
    every_days: int
    assignee: str  # "" (anyone), "rotate", or a person's name as written
    current: str | None  # whose turn, for rotating chores
    next_due: date | None
    paused: bool
    # Written by export; optional when importing from elsewhere.
    type: str = "standard"
    every: int | None = None
    unit: str | None = None
    anchor: date | None = None
    rotation: list[str] = field(default_factory=list)  # names; empty = everyone


def _norm(s: Any) -> str:
    return " ".join(str(s or "").split())


def _parse_days(raw: Any, where: str) -> int:
    try:
        days = int(float(str(raw).strip()))
    except (ValueError, OverflowError) as err:
        raise ValueError(f"{where}: frequency must be a number of days, got {raw!r}") from err
    if days < 1:
        raise ValueError(f"{where}: frequency must be at least 1 day")
    return days


def _parse_due(raw: Any, where: str) -> date | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, datetime):  # YAML reads "2026-12-21 10:00:00" as one
        return raw.date()
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw).strip())
    except ValueError as err:
        raise ValueError(f"{where}: next_due must be YYYY-MM-DD, got {raw!r}") from err


def _recurrence(kind: Any, every: Any, unit: Any, days: Any, anchor: Any, where: str) -> dict[str, Any]:
    """type/every/unit/anchor/frequency_days fields -> Chore keyword arguments."""
    kind = _norm(kind).casefold() or "standard"
    if kind not in ("standard", "fixed", "once"):
        raise ValueError(f"{where}: type must be standard, fixed or once, got {kind!r}")
    out: dict[str, Any] = {"type": kind, "every_days": 0}
    if kind == "once":
        return out
    if _norm(every) and _norm(unit):
        out["every"] = _parse_days(every, where)
        out["unit"] = _norm(unit).casefold()
        if out["unit"] not in ("days", "weeks", "months"):
            raise ValueError(f"{where}: unit must be days, weeks or months, got {unit!r}")
    else:
        out["every_days"] = _parse_days(days, where)
    if kind == "fixed":
        out["anchor"] = _parse_due(anchor, where)
        if out["anchor"] is None:
            raise ValueError(f"{where}: fixed-schedule chores need an anchor date")
    return out


def _names(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [_norm(x) for x in raw if _norm(x)]
    return [n for n in (_norm(x) for x in str(raw or "").split(";")) if n]


def _who(raw: Any) -> str:
    who = _norm(raw)
    if who.casefold() in ANYONE:
        return ""
    if who.casefold() in ROTATE:
        return "rotate"
    return who


def parse(text: str) -> list[Chore]:
    """Parse CSV or YAML text into chores. Raises ValueError with the row."""
    text = text.lstrip("\ufeff")
    first = next((line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")), "")
    chores = _parse_yaml(text) if first.strip().startswith("rooms:") else _parse_csv(text)
    if len(chores) > MAX_CHORES:
        raise ValueError(f"The file has {len(chores)} chores; {MAX_CHORES} at most can be imported at once")
    return chores


def _check_names(room: str, name: str, where: str) -> None:
    if not name or not room:
        raise ValueError(f"{where}: needs both a room and a chore name")
    for what, value in (("room", room), ("chore", name)):
        if len(value) > MAX_NAME_LENGTH:
            raise ValueError(f"{where[:80]}: {what} name is longer than {MAX_NAME_LENGTH} characters")


def _parse_csv(text: str) -> list[Chore]:
    try:
        return _read_csv(text)
    except csv.Error as err:
        raise ValueError(f"Couldn't read the CSV: {err}") from err


def _read_csv(text: str) -> list[Chore]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("The file is empty")
    cols = {c.strip().casefold(): c for c in reader.fieldnames}

    def col(row: dict[str, str], *names: str) -> str:
        for n in names:
            if n in cols:
                return _unescape_cell(row.get(cols[n]) or "")
        return ""

    if "room" not in cols or not ({"chore", "name"} & cols.keys()):
        raise ValueError("The CSV needs at least 'room' and 'chore' columns")
    chores = []
    for i, row in enumerate(reader, start=2):
        name = _norm(col(row, "chore", "name"))
        room = _norm(col(row, "room"))
        if not name and not room:
            continue
        where = f"Line {i} ({name or '?'})"
        _check_names(room, name, where)
        status = _norm(col(row, "status")).casefold()
        chores.append(
            Chore(
                room=room,
                name=name,
                assignee=_who(col(row, "assignee")),
                current=_norm(col(row, "currently_with")) or None,
                next_due=_parse_due(col(row, "next_due"), where),
                paused=status == "paused" or _norm(col(row, "paused")).casefold() in {"true", "yes", "1"},
                rotation=_names(col(row, "rotation")),
                **_recurrence(
                    col(row, "type"), col(row, "every"), col(row, "unit"),
                    col(row, "frequency_days", "frequency_days_suggested", "frequency"),
                    col(row, "anchor"), where,
                ),
            )
        )
    return chores


def _dicts(raw: Any, where: str) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, dict) for x in raw):
        raise ValueError(f"{where} must be a list of entries")
    return raw


def _parse_yaml(text: str) -> list[Chore]:
    try:
        data = yaml.load(text, Loader=_Loader)  # noqa: S506 - a SafeLoader
    except yaml.YAMLError as err:
        raise ValueError(f"Couldn't read the YAML: {err}") from err
    except RecursionError as err:
        raise ValueError("Couldn't read the YAML: it's nested too deeply") from err
    if not isinstance(data, dict):
        raise ValueError("Couldn't read the YAML: it should start with a rooms: list")
    chores = []
    for room in _dicts(data.get("rooms"), "rooms"):
        room_name = _norm(room.get("name"))
        for c in _dicts(room.get("chores"), f"{room_name or '?'} / chores"):
            name = _norm(c.get("name"))
            where = f"{room_name} / {name or '?'}"
            _check_names(room_name, name, where)
            chores.append(
                Chore(
                    room=room_name,
                    name=name,
                    assignee=_who(c.get("assignee")),
                    current=_norm(c.get("currently_with")) or None,
                    next_due=_parse_due(c.get("next_due"), where),
                    paused=bool(c.get("paused")),
                    rotation=_names(c.get("rotation")),
                    **_recurrence(
                        c.get("type"), c.get("every"), c.get("unit"),
                        c.get("frequency_days", c.get("frequency")), c.get("anchor"), where,
                    ),
                )
            )
    return chores


def interval(days: int) -> tuple[int, str]:
    """Express a day count the way a person would: 7 -> 1 week, 30 -> 1 month."""
    if days in (182, 183):
        return 6, "months"
    if days % 365 == 0:
        return 12 * (days // 365), "months"
    if days % 30 == 0:
        return days // 30, "months"
    if days % 7 == 0:
        return days // 7, "weeks"
    return days, "days"


def _key(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def suggest(name: str, options: dict[str, str]) -> str | None:
    """Best match for `name` among {id: label}, ignoring case and punctuation."""
    k = _key(name)
    for oid, label in options.items():
        if _key(label) == k:
            return oid
    for oid, label in options.items():  # "Kitchen/Dining" -> "Kitchen"
        lk = _key(label)
        if lk and (k.startswith(lk) or lk.startswith(k)):
            return oid
    return None


# Matching and planning (needs Home Assistant data)

CREATE = "create"
SKIP = "skip"


def _people_names(chores: list[Chore]) -> list[str]:
    names: dict[str, None] = {}
    for c in chores:
        if c.assignee not in ("", "rotate"):
            names.setdefault(c.assignee)
        if c.assignee == "rotate":
            for n in [*c.rotation, *([c.current] if c.current else [])]:
                names.setdefault(n)
    return list(names)


def _count(values: list[str]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    return list(counts.items())


def matches(
    chores: list[Chore], areas: dict[str, str], people: dict[str, str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Suggested area for each source room and person for each source name."""
    rooms = [
        {"name": name, "count": n, "match": suggest(name, areas) or CREATE}
        for name, n in _count([c.room for c in chores])
    ]
    counts: Counter[str] = Counter()
    for c in chores:
        counts.update({c.current, *c.rotation} if c.assignee == "rotate" else {c.assignee})
    persons = [
        {"name": name, "count": counts[name], "match": suggest(name, people) or ""}
        for name in _people_names(chores)
    ]
    return rooms, persons


@dataclass
class Plan:
    tasks: list[dict[str, Any]]  # arguments for HomekeepData.async_import
    create_areas: list[str]  # source room names that become new areas
    duplicates: int
    skipped: int  # chores in skipped rooms


def plan(
    chores: list[Chore],
    *,
    room_map: dict[str, str],
    people_map: dict[str, str],
    existing: set[tuple[str, str]],
    known_areas: set[str],
    known_people: list[str],
    today: date,
) -> Plan:
    """Turn parsed chores into tasks to add.

    room_map: source room -> area id, CREATE or SKIP.
    people_map: source name -> person entity id, or "" for anyone.
    existing: (area id, casefolded name) of open tasks, to skip duplicates.
    New areas are keyed "create:<room name>" until they exist.
    """
    for name, person in people_map.items():
        if person and person not in known_people:
            raise ValueError(f"Unknown person for {name}: {person}")
    tasks: list[dict[str, Any]] = []
    create: dict[str, None] = {}
    seen = set(existing)
    duplicates = skipped = 0
    for c in chores:
        target = room_map.get(c.room, CREATE)
        if target == SKIP:
            skipped += 1
            continue
        if target == CREATE:
            create.setdefault(c.room)
            area = f"{CREATE}:{c.room}"
        elif target in known_areas:
            area = target
        else:
            raise ValueError(f"Unknown area for {c.room}: {target}")
        key = (area, c.name.casefold())
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)

        if c.type == "once":
            recurrence: dict[str, Any] = {"type": "once"}
        else:
            every, unit = (c.every, c.unit) if c.every else interval(c.every_days)
            recurrence = {"type": c.type, "every": every, "unit": unit}
            if c.anchor:
                recurrence["anchor"] = c.anchor.isoformat()
        try:
            rec = Recurrence.from_dict(recurrence)
        except ValueError as err:
            raise ValueError(f"{c.room} / {c.name}: {err}") from err
        members = [people_map[n] for n in c.rotation if people_map.get(n)]
        if c.assignee == "rotate" and known_people:
            current = people_map.get(c.current or "") or None
            assign = {"mode": "rotate", "people": members or known_people, "person": current}
        elif c.assignee not in ("", "rotate") and people_map.get(c.assignee):
            assign = {"mode": "person", "person": people_map[c.assignee]}
        else:
            assign = {"mode": "anyone"}
        if c.next_due or c.type == "once":
            due = c.next_due  # a one-off's deadline
        elif c.paused:
            due = None
        elif c.type == "fixed":
            due = first_due(rec, today)
        else:
            due = today
        tasks.append(
            {
                "name": c.name,
                "area_id": area,
                "recurrence": recurrence,
                "due": due.isoformat() if due else None,
                "assign": assign,
                "paused": c.paused,
            }
        )
    return Plan(tasks=tasks, create_areas=list(create), duplicates=duplicates, skipped=skipped)


# Export

EXPORT_COLUMNS = [
    "room", "chore", "type", "every", "unit", "frequency_days", "assignee", "rotation",
    "currently_with", "status", "next_due", "anchor",
]
UNIT_DAYS = {"days": 1, "weeks": 7, "months": 30}


def export_tasks(tasks: list[dict[str, Any]], areas: dict[str, str], people: dict[str, str]) -> str:
    """Open tasks as CSV in the columns parse() reads back.

    areas: area id -> name; people: person entity id -> name.
    frequency_days is approximate, for other tools; every/unit are exact.
    """
    out = io.StringIO()
    writer = csv.DictWriter(out, EXPORT_COLUMNS, lineterminator="\r\n")
    writer.writeheader()
    rows = []
    for t in tasks:
        if t["completed_at"] is not None:
            continue
        rec = t.get("recurrence") or {"type": "once"}
        assign = t.get("assign") or {"mode": "anyone"}
        mode = assign.get("mode")
        if mode == "person":
            who = people.get(assign.get("person"), "Anyone")
        elif mode == "rotate":
            who = "Rotate"
        else:
            who = "Anyone"
        every = rec.get("every")
        rows.append(
            {
                "room": areas.get(t["area_id"], "No room"),
                "chore": t["name"],
                "type": rec["type"],
                "every": every or "",
                "unit": rec.get("unit") or "",
                "frequency_days": every * UNIT_DAYS[rec["unit"]] if every else "",
                "assignee": who,
                "rotation": "; ".join(people.get(p, p) for p in assign.get("people") or [])
                if mode == "rotate" else "",
                "currently_with": people.get(t.get("assignee"), "") if mode == "rotate" else "",
                "status": "paused" if t.get("paused") else "active",
                "next_due": t.get("due") or "",
                "anchor": rec.get("anchor") or "",
            }
        )
    rows.sort(key=lambda r: (r["room"].casefold(), r["chore"].casefold()))
    writer.writerows({k: _escape_cell(v) for k, v in r.items()} for r in rows)
    return out.getvalue()


HISTORY_COLUMNS = ["date", "time", "chore", "room", "person"]


def export_history(records: list[dict[str, Any]], to_local: Any) -> str:
    """Check-offs as CSV, in the order given. to_local: UTC ISO string -> local datetime."""
    out = io.StringIO()
    writer = csv.DictWriter(out, HISTORY_COLUMNS, lineterminator="\r\n")
    writer.writeheader()
    for r in records:
        when = to_local(r["completed_at"])
        writer.writerow(
            {
                "date": r.get("date") or when.date().isoformat(),
                "time": when.strftime("%H:%M"),
                "chore": _escape_cell(r.get("task_name") or ""),
                "room": _escape_cell(r.get("area_name") or ""),
                "person": _escape_cell(r.get("person_name") or ""),
            }
        )
    return out.getvalue()
