"""Persistent storage for homekeep (rooms and tasks).

Completion history will live in separate per-year stores (see tasks/plan.md),
so saving tasks never rewrites history.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util
from homeassistant.util.ulid import ulid_now

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .const import DOMAIN, NO_ROOM, SIGNAL_UPDATED
from .history import History
from .schedule import MAX_NAME_LENGTH, Recurrence, first_due, next_due_after_completion, parse_date

STORAGE_KEY = f"{DOMAIN}.tasks"
STORAGE_VERSION = 1
ANY_DUE: Any = object()  # the caller didn't say which due date it saw
CLOCK_SKEW = timedelta(minutes=5)


class TaskChanged(ValueError):
    """The chore is no longer as the caller last saw it."""


class HomekeepData:
    """In-memory data, saved to .storage/homekeep.tasks."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.enabled_rooms: list[str] = []
        # Every area seen so far. Areas created later are not in this set,
        # so they start out hidden until someone turns them on.
        self.known_rooms: set[str] = set()
        # Home Assistant user ids an admin has limited to looking.
        self.view_only_users: set[str] = set()
        self.tasks: dict[str, dict[str, Any]] = {}
        self.history = History(hass)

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
        self.view_only_users = set(data.get("view_only_users", []))
        self.tasks = {t["id"]: _upgrade_task(t) for t in data.get("tasks", [])}

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "enabled_rooms": self.enabled_rooms,
                "known_rooms": sorted(self.known_rooms),
                "view_only_users": sorted(self.view_only_users),
                "tasks": list(self.tasks.values()),
            }
        )
        # Every change goes through here: tell open Chores pages to refresh.
        async_dispatcher_send(self.hass, SIGNAL_UPDATED)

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

    def orphaned_count(self) -> int:
        return len(self.tasks_in_room(NO_ROOM))

    async def async_set_enabled_rooms(self, area_ids: list[str]) -> None:
        existing = {a.id for a in ar.async_get(self.hass).async_list_areas()}
        unknown = set(area_ids) - existing
        if unknown:
            raise ValueError(f"Unknown areas: {', '.join(sorted(unknown))}")
        self.enabled_rooms = sorted(set(area_ids))
        self.known_rooms |= existing
        await self.async_save()

    # Who may change chores

    def can_edit(self, user: User | None) -> bool:
        """Admins always can. Others can unless an admin made them view-only here,
        or Home Assistant only lets them look at entities, not control them."""
        if user is None:
            return False
        if user.is_admin:
            return True
        return user.id not in self.view_only_users and user.permissions.access_all_entities(
            POLICY_CONTROL
        )

    async def async_accounts(self) -> list[dict[str, Any]]:
        """Logins people use, for the settings page."""
        users = [
            u for u in await self.hass.auth.async_get_users() if u.is_active and not u.system_generated
        ]
        accounts = [
            {
                "user_id": u.id,
                "name": u.name or "Unnamed account",
                "can_edit": self.can_edit(u),
                "is_admin": u.is_admin,
                # Read-only in Home Assistant itself, so it can't be allowed here.
                "read_only": not u.is_admin
                and not u.permissions.access_all_entities(POLICY_CONTROL),
            }
            for u in users
        ]
        return sorted(accounts, key=lambda a: (a["name"].casefold(), a["user_id"]))

    async def async_set_can_edit(self, user_id: str, can_edit: bool) -> None:
        users = {u.id: u for u in await self.hass.auth.async_get_users()}
        user = users.get(user_id)
        if user is None or user.system_generated:
            raise ValueError("That account doesn't exist")
        if user.is_admin:
            raise ValueError("Administrators can always change chores")
        if can_edit:
            self.view_only_users.discard(user_id)
        else:
            self.view_only_users.add(user_id)
        self.view_only_users &= users.keys()  # forget deleted accounts
        await self.async_save()

    # Tasks

    def _area_ids(self) -> set[str]:
        return {a.id for a in ar.async_get(self.hass).async_list_areas()}

    def tasks_in_room(self, area_id: str) -> list[dict[str, Any]]:
        """Open tasks in a room, soonest due first.

        NO_ROOM lists tasks whose area has been deleted from Home Assistant,
        so they can be moved somewhere else.
        """
        if area_id == NO_ROOM:
            existing = self._area_ids()
            match = lambda t: t["area_id"] not in existing  # noqa: E731
        else:
            match = lambda t: t["area_id"] == area_id  # noqa: E731
        tasks = [t for t in self.tasks.values() if match(t) and t["completed_at"] is None]
        # Paused tasks go last.
        return sorted(
            tasks, key=lambda t: (t["paused"], t["due"] or "9999-12-31", t["name"].casefold())
        )

    def today(self) -> str:
        """Today's date in Home Assistant's time zone."""
        return dt_util.now().date().isoformat()

    # People

    def people(self) -> list[dict[str, Any]]:
        """Home Assistant persons, in rotation order (by name)."""
        people = [
            {
                "entity_id": st.entity_id,
                "name": st.attributes.get("friendly_name") or st.entity_id,
                "user_id": st.attributes.get("user_id"),
            }
            for st in self.hass.states.async_all("person")
        ]
        return sorted(people, key=lambda p: (p["name"].casefold(), p["entity_id"]))

    def _name_of(self, person: str | None) -> str | None:
        for p in self.people():
            if p["entity_id"] == person:
                return p["name"]
        return None

    def _area_name(self, area_id: str) -> str | None:
        area = ar.async_get(self.hass).async_get_area(area_id)
        return area.name if area else None

    def person_for_user(self, user_id: str | None) -> str | None:
        if user_id is None:
            return None
        for p in self.people():
            if p["user_id"] == user_id:
                return p["entity_id"]
        return None

    def _next_in_rotation(self, current: str | None, members: list[str] | None) -> str | None:
        """Next member after `current`, in name order. `members=None` means everyone."""
        order = [p["entity_id"] for p in self.people()]
        if members is not None:
            order = [e for e in order if e in members]
        if not order:
            return None
        if current not in order:
            return order[0]
        return order[(order.index(current) + 1) % len(order)]

    def _resolve_assign(
        self, assign: dict[str, Any] | None, creator: str | None
    ) -> tuple[dict[str, Any], str | None]:
        """Validate an assignment; return (assign, current assignee)."""
        assign = assign or {"mode": "anyone"}
        mode = assign.get("mode")
        if mode == "anyone":
            return {"mode": "anyone"}, None
        known = [p["entity_id"] for p in self.people()]
        if mode == "person":
            person = assign.get("person")
            if person not in known:
                raise ValueError(f"Unknown person: {person}")
            return {"mode": "person", "person": person}, person
        if mode == "rotate":
            members = assign.get("people")
            if members is None:
                members = known
            if not isinstance(members, list) or not members:
                raise ValueError("Pick at least one person to take turns")
            unknown = [m for m in members if m not in known]
            if unknown:
                raise ValueError(f"Unknown person: {', '.join(unknown)}")
            members = [k for k in known if k in members]  # dedupe, rotation order
            start = assign.get("person") or creator
            return {"mode": "rotate", "people": members}, start if start in members else members[0]
        raise ValueError(f"Unknown assignment: {mode}")

    def due_tasks(self, person: str | None = None) -> list[dict[str, Any]]:
        """Open tasks due today or earlier, plus one-offs with no deadline.

        With `person`, only that person's tasks and unassigned ones.
        """
        today = self.today()
        due = [
            t
            for t in self.tasks.values()
            if t["completed_at"] is None
            and not t["paused"]
            and (t["due"] is None or t["due"] <= today)
            and (person is None or t["assignee"] in (None, person))
        ]
        return sorted(due, key=lambda t: (t["due"] or today, t["name"].casefold()))

    def parse_done_at(self, raw: str) -> datetime:
        """When a chore was really done: yesterday or today, in UTC."""
        done = dt_util.parse_datetime(raw)
        if done is None or done.tzinfo is None:
            raise ValueError("done_at must be a date and time with a time zone")
        now = dt_util.now()
        if done > now + CLOCK_SKEW:
            raise ValueError("done_at is in the future")
        if dt_util.as_local(done).date() < now.date() - timedelta(days=1):
            raise ValueError("done_at can't be before yesterday")
        return dt_util.as_utc(min(done, now))

    async def async_complete_task(
        self,
        task_id: str,
        *,
        user_id: str | None,
        person: str | None,
        if_due: str | None = ANY_DUE,
        done_at: datetime | None = None,
    ) -> dict[str, Any]:
        """Check a task off: record it in history and move its schedule on.

        With `if_due` (the due date the caller saw, None for no deadline) or
        `done_at`, a task that has moved on since raises TaskChanged, so
        sending the same check-off again never counts twice.
        """
        task = self.tasks.get(task_id)
        problem = None
        if task is None or task["completed_at"] is not None:
            problem = "That task doesn't exist or is already finished"
        elif task["paused"]:
            problem = "That task is paused"
        if problem:
            raise ValueError(problem) if if_due is ANY_DUE else TaskChanged(problem)
        if if_due is not ANY_DUE and task["due"] != if_due:
            raise TaskChanged("That task's due date has changed")
        last = task["last_completed"]
        if done_at and last and done_at <= dt_util.parse_datetime(last):
            raise TaskChanged("That task has been checked off since")
        done_at = done_at or dt_util.utcnow()
        done_on = dt_util.as_local(done_at).date()
        rec = Recurrence.from_dict(task["recurrence"])
        due = parse_date(task["due"]) if task["due"] else None
        next_due = next_due_after_completion(rec, done_on, due)

        record = {
            "id": ulid_now(),
            "task_id": task_id,
            "task_name": task["name"],
            "area_id": task["area_id"],
            "user_id": user_id,
            "person": person,
            "person_name": self._name_of(person),
            "area_name": self._area_name(task["area_id"]),
            "completed_at": done_at.isoformat(),
            "date": done_on.isoformat(),
            # Enough to put the task back exactly as it was if this is undone.
            "was_due": task["due"],
            "was_assignee": task["assignee"],
            "was_last_completed": task["last_completed"],
        }
        # Update the task before any await, so a double tap can't complete it twice.
        task["last_completed"] = record["completed_at"]
        task["due"] = next_due.isoformat() if next_due else None
        if rec.type == "once":
            task["completed_at"] = record["completed_at"]
        elif task["assign"]["mode"] == "rotate":
            # Pass it on to whoever is next after the person who did it.
            members = task["assign"].get("people")
            # Next after whoever did it; if they're not in the rotation, after whose turn it was.
            base = person if person and (members is None or person in members) else task["assignee"]
            task["assignee"] = self._next_in_rotation(base, members)
        await self.history.async_add(record)
        await self.async_save()
        self._log(record)
        return record

    async def async_undo(self, record_id: str, day: str, *, person: str | None) -> None:
        """Undo a check-off: drop it from history and restore the task.

        Only a task's most recent check-off can be undone, since later ones
        built on it.
        """
        record = await self.history.async_get(record_id, day)
        if record is None:
            raise ValueError("That check-off doesn't exist")
        task = self.tasks.get(record["task_id"])
        if task is not None:
            if task["last_completed"] != record["completed_at"]:
                raise ValueError("Only the most recent check-off of a task can be undone")
            task["due"] = record["was_due"]
            task["last_completed"] = record.get("was_last_completed")
            if "was_assignee" in record:
                task["assignee"] = record["was_assignee"]
            task["completed_at"] = None
        await self.history.async_remove(record_id, day)
        await self.async_save()
        self._log(record, f"marked not done by {self._name_of(person)}" if person else "marked not done")

    async def async_delete_record(self, record_id: str, day: str, *, person: str | None) -> None:
        """Delete a check-off from history, leaving the task's schedule alone."""
        record = await self.history.async_get(record_id, day)
        if record is None:
            raise ValueError("That check-off doesn't exist")
        task = self.tasks.get(record["task_id"])
        if task is not None and task["completed_at"] == record["completed_at"]:
            # A finished one-off is only kept so its check-off can be undone.
            del self.tasks[task["id"]]
        await self.history.async_remove(record_id, day)
        await self.async_save()
        by = f" by {self._name_of(person)}" if person else ""
        self._log(record, f"check-off deleted from history{by}")

    def _log(self, record: dict[str, Any], what: str | None = None) -> None:
        """Logbook line, so check-offs also show on HA's Activity page."""
        if "logbook" not in self.hass.config.components:
            return
        from homeassistant.components import logbook  # noqa: PLC0415

        where = f" ({record['area_name']})" if record.get("area_name") else ""
        if what is None:
            who = f" by {record['person_name']}" if record.get("person_name") else ""
            what = f"completed{who}"
        logbook.async_log_entry(self.hass, "Chores", f"{record['task_name']}{where} {what}", DOMAIN)

    async def async_completed_today(self) -> list[dict[str, Any]]:
        return await self.history.async_on_date(self.today())

    async def async_create_task(
        self,
        *,
        name: str,
        area_id: str,
        recurrence: dict[str, Any] | None = None,
        deadline: str | None = None,
        assign: dict[str, Any] | None = None,
        creator: str | None = None,
    ) -> dict[str, Any]:
        """Add a task.

        `recurrence` is {"type": "standard"|"fixed", "every": N, "unit": ...,
        "anchor": "YYYY-MM-DD" (fixed only)} or {"type": "once"}.
        Defaults to a one-off. `deadline` (YYYY-MM-DD) applies to one-offs only.
        """
        name, rec, deadline_date = self._validate(name, area_id, recurrence, deadline)

        assign, assignee = self._resolve_assign(assign, creator)
        due = first_due(rec, dt_util.now().date(), deadline_date)
        task = self._new_task(
            name, area_id, rec, due.isoformat() if due else None, assign, assignee
        )
        self.tasks[task["id"]] = task
        await self.async_save()
        return task


    async def async_import(self, tasks: list[dict[str, Any]], new_areas: list[str]) -> int:
        """Add many tasks in one save, creating areas first.

        A task's area_id may be "create:<name>" for an area in `new_areas`.
        Created areas are enabled on the Chores page, as are the areas the
        imported tasks land in.
        """
        registry = ar.async_get(self.hass)
        created: dict[str, str] = {}
        for name in new_areas:
            area = registry.async_get_area_by_name(name) or registry.async_create(name)
            created[f"create:{name}"] = area.id
        built = []
        for t in tasks:
            area_id = created.get(t["area_id"], t["area_id"])
            name, rec, _ = self._validate(t["name"], area_id, t["recurrence"], None)
            assign, assignee = self._resolve_assign(t["assign"], None)
            built.append(
                self._new_task(name, area_id, rec, t["due"], assign, assignee, paused=t["paused"])
            )
        for task in built:
            self.tasks[task["id"]] = task
        self.known_rooms |= self._area_ids()
        self.enabled_rooms = sorted(set(self.enabled_rooms) | {t["area_id"] for t in built})
        await self.async_save()
        return len(built)

    def open_task_keys(self) -> set[tuple[str, str]]:
        """(area id, casefolded name) of every open task, to spot duplicates."""
        return {
            (t["area_id"], t["name"].casefold())
            for t in self.tasks.values()
            if t["completed_at"] is None
        }

    @staticmethod
    def _new_task(
        name: str,
        area_id: str,
        rec: Recurrence,
        due: str | None,
        assign: dict[str, Any],
        assignee: str | None,
        *,
        paused: bool = False,
    ) -> dict[str, Any]:
        return {
            "id": ulid_now(),
            "name": name,
            "area_id": area_id,
            "recurrence": rec.as_dict(),
            "due": due,
            "assign": assign,  # {"mode": "anyone" | "person" | "rotate", ...}
            "assignee": assignee,  # whose turn it is now (person entity id), or None
            "created_at": dt_util.utcnow().isoformat(),
            "last_completed": None,
            "completed_at": None,  # set when a one-off is finished
            "paused": paused,
        }

    def _validate(
        self, name: str, area_id: str, recurrence: dict[str, Any] | None, deadline: str | None
    ) -> tuple[str, Recurrence, date | None]:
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
        return name, rec, deadline_date

    async def async_update_task(
        self,
        task_id: str,
        *,
        name: str,
        area_id: str,
        recurrence: dict[str, Any] | None,
        deadline: str | None = None,
        due: str | None = None,
        assign: dict[str, Any] | None = None,
        paused: bool | None = None,
    ) -> dict[str, Any]:
        """Replace a task's settings. `due` (YYYY-MM-DD) is the next due date
        for repeating and fixed-schedule tasks; one-offs use `deadline`."""
        task = self.tasks.get(task_id)
        if task is None or task["completed_at"] is not None:
            raise ValueError("That task doesn't exist or is already finished")
        name, rec, deadline_date = self._validate(name, area_id, recurrence, deadline)

        if rec.type == "once":
            new_due = deadline_date
        elif due:
            new_due = parse_date(due, "due date")
        else:
            new_due = first_due(rec, dt_util.now().date())

        current = task["assignee"]
        assign, assignee = self._resolve_assign(assign, current)
        if assign["mode"] == "rotate" and current in assign["people"]:
            assignee = current  # keep whose turn it is

        task.update(
            name=name,
            area_id=area_id,
            recurrence=rec.as_dict(),
            due=new_due.isoformat() if new_due else None,
            assign=assign,
            assignee=assignee,
        )
        if paused is not None:
            task["paused"] = paused
        if not task["paused"] and rec.type != "once" and task["due"] is None:
            task["due"] = dt_util.now().date().isoformat()  # unpaused with no date: due now
        await self.async_save()
        return task

    async def async_delete_task(self, task_id: str) -> None:
        """Remove a task. Its past check-offs stay in History."""
        if self.tasks.pop(task_id, None) is None:
            raise ValueError("That task doesn't exist")
        await self.async_save()


def _upgrade_task(task: dict[str, Any]) -> dict[str, Any]:
    """Tasks saved before task types existed were one-offs with a deadline."""
    if task.get("recurrence") is None:
        task["recurrence"] = {"type": "once"}
    task.setdefault("last_completed", None)
    task.setdefault("assign", {"mode": "anyone"})
    task.setdefault("paused", False)
    return task

