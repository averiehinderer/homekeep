"""Persistent storage for homekeep (rooms and tasks).

Completion history will live in separate per-year stores (see tasks/plan.md),
so saving tasks never rewrites history.
"""

from __future__ import annotations

from typing import Any

from homeassistant.util import dt as dt_util
from homeassistant.util.ulid import ulid_now

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .schedule import Recurrence, first_due, parse_date

STORAGE_KEY = f"{DOMAIN}.tasks"
STORAGE_VERSION = 1
MAX_NAME_LENGTH = 100


class HomekeepData:
    """In-memory data, saved to .storage/homekeep.tasks."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.enabled_rooms: list[str] = []
        # Every area seen so far. Areas created later are not in this set,
        # so they start out hidden until someone turns them on.
        self.known_rooms: set[str] = set()
        self.tasks: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data is None:
            # First run: show every area that exists today.
            area_ids = [a.id for a in ar.async_get(self.hass).async_list_areas()]
            self.enabled_rooms = sorted(area_ids)
            self.known_rooms = set(area_ids)
            await self.async_save()
            return
        self.enabled_rooms = list(data.get("enabled_rooms", []))
        self.known_rooms = set(data.get("known_rooms", []))
        self.tasks = {t["id"]: _upgrade_task(t) for t in data.get("tasks", [])}

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "enabled_rooms": self.enabled_rooms,
                "known_rooms": sorted(self.known_rooms),
                "tasks": list(self.tasks.values()),
            }
        )

    def rooms(self) -> list[dict[str, Any]]:
        """All current HA areas, sorted by name, with an enabled flag."""
        areas = ar.async_get(self.hass).async_list_areas()
        enabled = set(self.enabled_rooms)
        return [
            {
                "area_id": a.id,
                "name": a.name,
                "icon": a.icon,
                "enabled": a.id in enabled,
            }
            for a in sorted(areas, key=lambda a: a.name.casefold())
        ]

    async def async_set_enabled_rooms(self, area_ids: list[str]) -> None:
        existing = {a.id for a in ar.async_get(self.hass).async_list_areas()}
        unknown = set(area_ids) - existing
        if unknown:
            raise ValueError(f"Unknown areas: {', '.join(sorted(unknown))}")
        self.enabled_rooms = sorted(set(area_ids))
        self.known_rooms |= existing
        await self.async_save()

    # Tasks

    def tasks_in_room(self, area_id: str) -> list[dict[str, Any]]:
        """Open tasks in a room, soonest due first."""
        tasks = [
            t
            for t in self.tasks.values()
            if t["area_id"] == area_id and t["completed_at"] is None
        ]
        return sorted(tasks, key=lambda t: (t["due"] or "9999-12-31", t["name"].casefold()))

    async def async_create_task(
        self,
        *,
        name: str,
        area_id: str,
        recurrence: dict[str, Any] | None = None,
        deadline: str | None = None,
    ) -> dict[str, Any]:
        """Add a task.

        `recurrence` is {"type": "standard"|"fixed", "every": N, "unit": ...,
        "anchor": "YYYY-MM-DD" (fixed only)} or {"type": "once"}.
        Defaults to a one-off. `deadline` (YYYY-MM-DD) applies to one-offs only.
        """
        name = name.strip()
        if not name:
            raise ValueError("Task name can't be empty")
        if len(name) > MAX_NAME_LENGTH:
            raise ValueError(f"Task name is longer than {MAX_NAME_LENGTH} characters")
        if ar.async_get(self.hass).async_get_area(area_id) is None:
            raise ValueError(f"Unknown area: {area_id}")
        rec = Recurrence.from_dict(recurrence or {"type": "once"})
        deadline_date = None
        if deadline:
            if rec.type != "once":
                raise ValueError("Only one-off tasks take a deadline")
            deadline_date = parse_date(deadline, "deadline")

        due = first_due(rec, dt_util.now().date(), deadline_date)
        task = {
            "id": ulid_now(),
            "name": name,
            "area_id": area_id,
            "recurrence": rec.as_dict(),
            "due": due.isoformat() if due else None,
            "assignee": None,  # person entity id; Task 6
            "created_at": dt_util.utcnow().isoformat(),
            "last_completed": None,
            "completed_at": None,  # set when a one-off is finished
        }
        self.tasks[task["id"]] = task
        await self.async_save()
        return task


def _upgrade_task(task: dict[str, Any]) -> dict[str, Any]:
    """Tasks saved before task types existed were one-offs with a deadline."""
    if task.get("recurrence") is None:
        task["recurrence"] = {"type": "once"}
    task.setdefault("last_completed", None)
    return task
