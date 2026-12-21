"""Task 2: the configurable room list."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.store import STORAGE_KEY


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


def _names(rooms, *, enabled=None):
    return [r["name"] for r in rooms if enabled is None or r["enabled"] == enabled]


async def test_first_run_enables_existing_areas(hass: HomeAssistant, hass_ws_client) -> None:
    areas = ar.async_get(hass)
    areas.async_create("Kitchen")
    areas.async_create("bathroom")
    await _setup(hass)

    client = await hass_ws_client(hass)
    res = await _ws(client, {"type": "homekeep/rooms/list"})
    assert res["success"]
    rooms = res["result"]["rooms"]
    assert _names(rooms) == ["bathroom", "Kitchen"]  # sorted ignoring case
    assert all(r["enabled"] for r in rooms)


async def test_new_areas_start_hidden(hass: HomeAssistant, hass_ws_client) -> None:
    areas = ar.async_get(hass)
    areas.async_create("Kitchen")
    await _setup(hass)
    areas.async_create("Garage")

    client = await hass_ws_client(hass)
    rooms = (await _ws(client, {"type": "homekeep/rooms/list"}))["result"]["rooms"]
    assert _names(rooms, enabled=True) == ["Kitchen"]
    assert _names(rooms, enabled=False) == ["Garage"]


async def test_choices_persist_across_restart(
    hass: HomeAssistant, hass_ws_client, hass_storage
) -> None:
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen")
    garage = areas.async_create("Garage")
    entry = await _setup(hass)

    client = await hass_ws_client(hass)
    res = await _ws(client, {"type": "homekeep/rooms/set", "area_ids": [garage.id]})
    assert res["success"]
    assert _names(res["result"]["rooms"], enabled=True) == ["Garage"]
    assert hass_storage[STORAGE_KEY]["data"]["enabled_rooms"] == [garage.id]

    # Reload the integration: it must read the saved choice, not re-enable everything.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    rooms = (await _ws(client, {"type": "homekeep/rooms/list"}))["result"]["rooms"]
    assert _names(rooms, enabled=True) == ["Garage"]
    assert kitchen.id not in hass_storage[STORAGE_KEY]["data"]["enabled_rooms"]


async def test_loads_saved_data(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    areas = ar.async_get(hass)
    kitchen = areas.async_create("Kitchen")
    areas.async_create("Office")
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "key": STORAGE_KEY,
        "data": {"enabled_rooms": [kitchen.id], "known_rooms": [kitchen.id]},
    }
    await _setup(hass)
    client = await hass_ws_client(hass)
    rooms = (await _ws(client, {"type": "homekeep/rooms/list"}))["result"]["rooms"]
    assert _names(rooms, enabled=True) == ["Kitchen"]
    assert _names(rooms, enabled=False) == ["Office"]


async def test_deleted_area_disappears(hass: HomeAssistant, hass_ws_client) -> None:
    areas = ar.async_get(hass)
    attic = areas.async_create("Attic")
    areas.async_create("Kitchen")
    await _setup(hass)
    areas.async_delete(attic.id)

    client = await hass_ws_client(hass)
    rooms = (await _ws(client, {"type": "homekeep/rooms/list"}))["result"]["rooms"]
    assert _names(rooms) == ["Kitchen"]


async def test_unknown_area_rejected(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    res = await _ws(client, {"type": "homekeep/rooms/set", "area_ids": ["nope"]})
    assert not res["success"]
    assert "nope" in res["error"]["message"]
