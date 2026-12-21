"""Persistent storage for homekeep (rooms and tasks).

Completion history will live in separate per-year stores (see tasks/plan.md),
so saving tasks never rewrites history.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_KEY = f"{DOMAIN}.tasks"
STORAGE_VERSION = 1


class HomekeepData:
    """In-memory data, saved to .storage/homekeep.tasks."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.enabled_rooms: list[str] = []
        # Every area seen so far. Areas created later are not in this set,
        # so they start out hidden until someone turns them on.
        self.known_rooms: set[str] = set()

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

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "enabled_rooms": self.enabled_rooms,
                "known_rooms": sorted(self.known_rooms),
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
