"""Task 7: open pages are told when anything changes."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _setup(hass: HomeAssistant):
    kitchen = ar.async_get(hass).async_create("Kitchen")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return kitchen


async def _subscribe(client) -> int:
    res = await _ws(client, {"type": "homekeep/subscribe"})
    assert res["success"]
    return res["id"]


async def _expect_event(client, sub_id: int) -> None:
    msg = await client.receive_json()
    assert msg["type"] == "event"
    assert msg["id"] == sub_id


async def test_other_device_sees_added_and_completed(hass, hass_ws_client):
    kitchen = await _setup(hass)
    phone_a = await hass_ws_client(hass)
    phone_b = await hass_ws_client(hass)
    sub = await _subscribe(phone_b)

    res = await _ws(phone_a, {"type": "homekeep/task/create", "name": "Mop", "area_id": kitchen.id})
    await _expect_event(phone_b, sub)

    await _ws(phone_a, {"type": "homekeep/task/complete", "task_id": res["result"]["task"]["id"]})
    await _expect_event(phone_b, sub)

    await _ws(phone_a, {"type": "homekeep/rooms/set", "area_ids": []})
    await _expect_event(phone_b, sub)


async def test_area_and_person_changes_notify(hass, hass_ws_client):
    await _setup(hass)
    client = await hass_ws_client(hass)
    sub = await _subscribe(client)

    ar.async_get(hass).async_create("Garage")
    await hass.async_block_till_done()
    await _expect_event(client, sub)

    hass.states.async_set("person.jamie", "home", {"friendly_name": "Jamie"})
    await hass.async_block_till_done()
    await _expect_event(client, sub)


async def test_person_moving_does_not_notify(hass, hass_ws_client):
    hass.states.async_set("person.jamie", "home", {"friendly_name": "Jamie", "latitude": 1})
    kitchen = await _setup(hass)
    client = await hass_ws_client(hass)
    sub = await _subscribe(client)

    hass.states.async_set("person.jamie", "not_home", {"friendly_name": "Jamie", "latitude": 2})
    await hass.async_block_till_done()
    # The next message must be the event from this create, not from Jamie moving.
    other = await hass_ws_client(hass)
    await _ws(other, {"type": "homekeep/task/create", "name": "Mop", "area_id": kitchen.id})
    msg = await client.receive_json()
    assert msg["type"] == "event" and msg["id"] == sub
    # And nothing else is queued.
    res = await _ws(client, {"type": "homekeep/people"})
    assert res["type"] == "result"


async def test_unsubscribe(hass, hass_ws_client):
    kitchen = await _setup(hass)
    client = await hass_ws_client(hass)
    sub = await _subscribe(client)
    res = await _ws(client, {"type": "unsubscribe_events", "subscription": sub})
    assert res["success"]
    await _ws(client, {"type": "homekeep/task/create", "name": "Mop", "area_id": kitchen.id})
    res = await _ws(client, {"type": "homekeep/people"})
    assert res["type"] == "result"  # no stray event before it
