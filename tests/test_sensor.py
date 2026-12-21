"""Task 8: due and done-today counters for widgets."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.homekeep.const import DOMAIN

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


def _val(hass, entity_id) -> int:
    state = hass.states.get(entity_id)
    assert state is not None, f"{entity_id} missing; have {hass.states.async_entity_ids('sensor')}"
    return int(state.state)


async def _ready(hass, hass_ws_client, hass_admin_user, freezer):
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie", "user_id": hass_admin_user.id})
    hass.states.async_set("person.jamie", "home", {"friendly_name": "Jamie", "user_id": "jamie-user"})
    kitchen = ar.async_get(hass).async_create("Kitchen")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, client, entry


async def _create(client, **kw):
    res = await _ws(client, {"type": "homekeep/task/create", **kw})
    assert res["success"], res
    return res["result"]["task"]


async def test_counters(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client, _ = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    assert _val(hass, "sensor.chores_averie_due") == 0
    assert _val(hass, "sensor.chores_household_done_today") == 0

    mine = await _create(client, name="Mine", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "person", "person": "person.averie"})
    await _create(client, name="Jamie's", area_id=kitchen.id, recurrence=DAILY,
                  assign={"mode": "person", "person": "person.jamie"})
    shared = await _create(client, name="Shared", area_id=kitchen.id, recurrence=DAILY)
    await hass.async_block_till_done()
    assert _val(hass, "sensor.chores_averie_due") == 2  # mine + unassigned
    assert _val(hass, "sensor.chores_jamie_due") == 2
    assert _val(hass, "sensor.chores_household_due") == 3

    await _ws(client, {"type": "homekeep/task/complete", "task_id": mine["id"]})
    await _ws(client, {"type": "homekeep/task/complete", "task_id": shared["id"]})
    await hass.async_block_till_done()
    assert _val(hass, "sensor.chores_averie_due") == 0
    assert _val(hass, "sensor.chores_jamie_due") == 1
    assert _val(hass, "sensor.chores_averie_done_today") == 2  # completed by Averie
    assert _val(hass, "sensor.chores_jamie_done_today") == 0
    assert _val(hass, "sensor.chores_household_done_today") == 2
    state = hass.states.get("sensor.chores_averie_due")
    assert state.attributes["person"] == "person.averie"
    assert state.attributes["unit_of_measurement"] == "chores"


async def test_midnight_reset(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client, _ = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    await hass.async_block_till_done()
    assert _val(hass, "sensor.chores_averie_done_today") == 1
    assert _val(hass, "sensor.chores_averie_due") == 0

    # 00:00:01 local on Mar 11 (still PST, UTC-8; DST starts Mar 14).
    freezer.move_to("2027-03-11 08:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _val(hass, "sensor.chores_averie_done_today") == 0
    assert _val(hass, "sensor.chores_averie_due") == 1


async def test_new_person_gets_counters(hass, hass_ws_client, hass_admin_user, freezer):
    await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    hass.states.async_set("person.grandma", "home", {"friendly_name": "Grandma"})
    await hass.async_block_till_done()
    assert _val(hass, "sensor.chores_grandma_due") == 0


async def test_unload_removes_counters(hass, hass_ws_client, hass_admin_user, freezer):
    _, _, entry = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.chores_averie_due").state == "unavailable"
