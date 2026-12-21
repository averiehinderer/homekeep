"""Completion history, one storage file per calendar year.

HA rewrites a whole Store file on every save, so history is kept apart from
tasks and split by year: .storage/homekeep.history_2027 etc. At roughly 5,000
completions a year (~1.3 MB), each save stays small and nothing needs pruning.
See tasks/plan.md for the estimate.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

HISTORY_VERSION = 1


def history_key(year: int) -> str:
    return f"{DOMAIN}.history_{year}"


class History:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._stores: dict[int, Store[dict[str, Any]]] = {}
        self._records: dict[int, list[dict[str, Any]]] = {}

    async def _year(self, year: int) -> list[dict[str, Any]]:
        if year not in self._records:
            store: Store[dict[str, Any]] = Store(self.hass, HISTORY_VERSION, history_key(year))
            data = await store.async_load()
            self._stores[year] = store
            self._records[year] = list((data or {}).get("records", []))
        return self._records[year]

    async def async_add(self, record: dict[str, Any]) -> None:
        """Append a record; its year comes from its local `date` (YYYY-MM-DD)."""
        year = int(record["date"][:4])
        records = await self._year(year)
        records.append(record)
        await self._stores[year].async_save({"records": records})

    async def async_on_date(self, day: str) -> list[dict[str, Any]]:
        """Records for one local date, newest first."""
        records = await self._year(int(day[:4]))
        return [r for r in reversed(records) if r["date"] == day]
