"""Completion history, one storage file per calendar year.

HA rewrites a whole Store file on every save, so history is kept apart from
tasks and split by year: .storage/homekeep.history_2027 etc. At roughly 5,000
completions a year (~1.3 MB), each save stays small and nothing needs pruning.
See tasks/plan.md for the estimate.
"""

from __future__ import annotations

import bisect
import os
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

HISTORY_VERSION = 1
_FILE_RE = re.compile(rf"^{DOMAIN}\.history_(\d{{4}})$")


def history_key(year: int) -> str:
    return f"{DOMAIN}.history_{year}"


class History:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._stores: dict[int, Store[dict[str, Any]]] = {}
        self._records: dict[int, list[dict[str, Any]]] = {}
        self._years: set[int] | None = None

    async def _year(self, year: int) -> list[dict[str, Any]]:
        if year not in self._records:
            store: Store[dict[str, Any]] = Store(self.hass, HISTORY_VERSION, history_key(year))
            data = await store.async_load()
            self._stores[year] = store
            self._records[year] = list((data or {}).get("records", []))
        return self._records[year]

    async def async_add(self, record: dict[str, Any]) -> None:
        """Add a record; its year comes from its local `date` (YYYY-MM-DD).

        Kept in the order things were done: a check-off can arrive a little late.
        """
        year = int(record["date"][:4])
        records = await self._year(year)
        bisect.insort(records, record, key=lambda r: (r["completed_at"], r["id"]))
        if self._years is not None:
            self._years.add(year)
        await self._stores[year].async_save({"records": records})

    async def async_get(self, record_id: str, day: str) -> dict[str, Any] | None:
        for r in await self._year(int(day[:4])):
            if r["id"] == record_id:
                return r
        return None

    async def async_remove(self, record_id: str, day: str) -> None:
        year = int(day[:4])
        records = await self._year(year)
        records[:] = [r for r in records if r["id"] != record_id]
        await self._stores[year].async_save({"records": records})

    async def async_on_date(self, day: str) -> list[dict[str, Any]]:
        """Records for one local date, newest first."""
        records = await self._year(int(day[:4]))
        return [r for r in reversed(records) if r["date"] == day]

    async def _all_years(self) -> list[int]:
        """Years that have a history file, newest first."""
        if self._years is None:
            path = self.hass.config.path(".storage")

            def scan() -> set[int]:
                try:
                    names = os.listdir(path)
                except FileNotFoundError:
                    return set()
                return {int(m.group(1)) for n in names if (m := _FILE_RE.match(n))}

            self._years = await self.hass.async_add_executor_job(scan)
            self._years |= set(self._records)
        return sorted(self._years, reverse=True)

    async def async_page(
        self,
        *,
        limit: int = 50,
        before: tuple[str, str] | None = None,
        area_id: str | None = None,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Newest-first page of records, optionally for one room.

        `before` is the (completed_at, id) of the last record already shown.
        Returns (records, more). Only loads as many yearly files as it needs.
        """
        out: list[dict[str, Any]] = []
        for year in await self._all_years():
            if before and year > int(before[0][:4]) + 1:
                continue  # newer than the cursor (local year can differ from UTC by a day)
            for r in reversed(await self._year(year)):
                if before and (r["completed_at"], r["id"]) >= before:
                    continue
                if area_id and r["area_id"] != area_id:
                    continue
                if len(out) == limit:
                    return out, True
                out.append(r)
        return out, False
