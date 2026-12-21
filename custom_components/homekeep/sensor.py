"""Counters for home-screen widgets: chores due and done today.

Per person (their own tasks plus unassigned ones, the same list their Home
page shows) and for the whole household. They update on every change and at
local midnight.
"""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_UPDATED
from .store import HomekeepData

DUE = "due"
DONE = "done_today"


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    data: HomekeepData = hass.data[DOMAIN]["data"]
    added: set[str | None] = set()

    @callback
    def add_new_people() -> None:
        new = []
        for person in [None, *(p["entity_id"] for p in data.people())]:
            if person in added:
                continue
            added.add(person)
            new += [ChoreCount(data, entry, person, DUE), ChoreCount(data, entry, person, DONE)]
        if new:
            async_add_entities(new)

    add_new_people()
    # People added to Home Assistant later get their own counters too.
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_UPDATED, add_new_people))


class ChoreCount(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "chores"

    def __init__(
        self, data: HomekeepData, entry: ConfigEntry, person: str | None, kind: str
    ) -> None:
        self._data = data
        self._person = person
        self._kind = kind
        who = person.removeprefix("person.") if person else "household"
        self._attr_unique_id = f"{entry.entry_id}_{who}_{kind}"
        self._attr_translation_key = kind
        self._attr_icon = "mdi:broom" if kind == DUE else "mdi:check-circle-outline"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{who}")},
            name=f"Chores {self._person_name()}" if person else "Chores household",
            entry_type=DeviceEntryType.SERVICE,
        )
        self._attr_extra_state_attributes = {"person": person}

    def _person_name(self) -> str | None:
        for p in self._data.people():
            if p["entity_id"] == self._person:
                return p["name"]
        return self._person.removeprefix("person.") if self._person else None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._schedule_update)
        )
        await self._async_refresh()

    @callback
    def _schedule_update(self) -> None:
        self.hass.async_create_task(self._async_refresh())

    async def _async_refresh(self) -> None:
        if self._kind == DUE:
            value = len(self._data.due_tasks(self._person))
        else:
            done = await self._data.async_completed_today()
            value = len([r for r in done if self._person is None or r["person"] == self._person])
        if value != self._attr_native_value or self._attr_native_value is None:
            self._attr_native_value = value
            self.async_write_ha_state()
