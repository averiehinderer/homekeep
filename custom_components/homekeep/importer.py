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
from dataclasses import dataclass
from datetime import date
from typing import Any

import yaml

ANYONE = {"", "anyone", "none", "unassigned"}
ROTATE = {"rotate", "rotate (all)", "take turns", "rotation"}


@dataclass
class Chore:
    room: str
    name: str
    every_days: int
    assignee: str  # "" (anyone), "rotate", or a person's name as written
    current: str | None  # whose turn, for rotating chores
    next_due: date | None
    paused: bool


def _norm(s: Any) -> str:
    return " ".join(str(s or "").split())


def _parse_days(raw: Any, where: str) -> int:
    try:
        days = int(float(str(raw).strip()))
    except ValueError as err:
        raise ValueError(f"{where}: frequency must be a number of days, got {raw!r}") from err
    if days < 1:
        raise ValueError(f"{where}: frequency must be at least 1 day")
    return days


def _parse_due(raw: Any, where: str) -> date | None:
    if raw in (None, ""):
        return None
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw).strip())
    except ValueError as err:
        raise ValueError(f"{where}: next_due must be YYYY-MM-DD, got {raw!r}") from err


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
    if first.strip().startswith("rooms:"):
        return _parse_yaml(text)
    return _parse_csv(text)


def _parse_csv(text: str) -> list[Chore]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("The file is empty")
    cols = {c.strip().casefold(): c for c in reader.fieldnames}

    def col(row: dict[str, str], *names: str) -> str:
        for n in names:
            if n in cols:
                return row.get(cols[n]) or ""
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
        if not name or not room:
            raise ValueError(f"{where}: needs both a room and a chore name")
        status = _norm(col(row, "status")).casefold()
        chores.append(
            Chore(
                room=room,
                name=name,
                every_days=_parse_days(col(row, "frequency_days", "frequency_days_suggested", "frequency"), where),
                assignee=_who(col(row, "assignee")),
                current=_norm(col(row, "currently_with")) or None,
                next_due=_parse_due(col(row, "next_due"), where),
                paused=status == "paused" or _norm(col(row, "paused")).casefold() in {"true", "yes", "1"},
            )
        )
    return chores


def _parse_yaml(text: str) -> list[Chore]:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as err:
        raise ValueError(f"Couldn't read the YAML: {err}") from err
    chores = []
    for room in (data or {}).get("rooms") or []:
        room_name = _norm(room.get("name"))
        for c in room.get("chores") or []:
            name = _norm(c.get("name"))
            where = f"{room_name} / {name or '?'}"
            if not room_name or not name:
                raise ValueError(f"{where}: needs both a room and a chore name")
            chores.append(
                Chore(
                    room=room_name,
                    name=name,
                    every_days=_parse_days(c.get("frequency_days", c.get("frequency")), where),
                    assignee=_who(c.get("assignee")),
                    current=_norm(c.get("currently_with")) or None,
                    next_due=_parse_due(c.get("next_due"), where),
                    paused=bool(c.get("paused")),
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
        if c.assignee == "rotate" and c.current:
            names.setdefault(c.current)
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
    names = _people_names(chores)
    persons = [
        {"name": name,
         "count": sum(1 for c in chores if name == c.assignee or (c.assignee == "rotate" and name == c.current)),
         "match": suggest(name, people) or ""}
        for name in names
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

        every, unit = interval(c.every_days)
        if c.assignee == "rotate" and known_people:
            current = people_map.get(c.current or "") or None
            assign = {"mode": "rotate", "people": known_people, "person": current}
        elif c.assignee not in ("", "rotate") and people_map.get(c.assignee):
            assign = {"mode": "person", "person": people_map[c.assignee]}
        else:
            assign = {"mode": "anyone"}
        due = c.next_due or (None if c.paused else today)
        tasks.append(
            {
                "name": c.name,
                "area_id": area,
                "recurrence": {"type": "standard", "every": every, "unit": unit},
                "due": due.isoformat() if due else None,
                "assign": assign,
                "paused": c.paused,
            }
        )
    return Plan(tasks=tasks, create_areas=list(create), duplicates=duplicates, skipped=skipped)
