"""Task 6: assigning tasks to people, rotation, and the Mine/Everyone filter."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homekeep.const import DOMAIN

DAILY = {"type": "standard", "every": 1, "unit": "days"}


async def _ws(client, msg: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def _ready(hass, hass_ws_client, hass_admin_user, freezer):
    """Averie is the logged-in user; Jamie is the other person."""
    await hass.config.async_set_time_zone("America/Los_Angeles")
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie", "user_id": hass_admin_user.id})
    hass.states.async_set("person.jamie", "home", {"friendly_name": "Jamie", "user_id": "jamie-user"})
    hass.states.async_set("person.guest", "home", {"friendly_name": "Guest"})
    kitchen = ar.async_get(hass).async_create("Kitchen")
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    freezer.move_to("2027-03-10 18:00:00+00:00")
    return kitchen, client


async def _create(client, **kw):
    res = await _ws(client, {"type": "homekeep/task/create", **kw})
    assert res["success"], res
    return res["result"]["task"]


async def test_people_list(hass, hass_ws_client, hass_admin_user, freezer):
    _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = (await _ws(client, {"type": "homekeep/people"}))["result"]
    assert [p["entity_id"] for p in res["people"]] == ["person.averie", "person.guest", "person.jamie"]
    assert res["me"] == "person.averie"


async def test_home_shows_mine_and_unassigned(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    await _create(client, name="Mine", area_id=kitchen.id, recurrence=DAILY,
                  assign={"mode": "person", "person": "person.averie"})
    await _create(client, name="Jamie's", area_id=kitchen.id, recurrence=DAILY,
                  assign={"mode": "person", "person": "person.jamie"})
    await _create(client, name="Anyone's", area_id=kitchen.id, recurrence=DAILY)

    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["me"] == "person.averie"
    assert sorted(t["name"] for t in home["due"]) == ["Anyone's", "Mine"]

    home = (await _ws(client, {"type": "homekeep/home", "everyone": True}))["result"]
    assert sorted(t["name"] for t in home["due"]) == ["Anyone's", "Jamie's", "Mine"]


async def test_rotation_passes_to_next_person(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "rotate", "people": ["person.jamie", "person.averie"]})
    assert task["assign"] == {"mode": "rotate", "people": ["person.averie", "person.jamie"]}
    assert task["assignee"] == "person.averie"  # starts with whoever created it

    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    tasks = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"]
    assert tasks[0]["assignee"] == "person.jamie"

    # Averie does it even though it's Jamie's turn: it goes back to Jamie
    # (next after the person who actually did it).
    freezer.move_to("2027-03-11 18:00:00+00:00")
    await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    tasks = (await _ws(client, {"type": "homekeep/tasks/list", "area_id": kitchen.id}))["result"]["tasks"]
    assert tasks[0]["assignee"] == "person.jamie"


async def test_rotation_wraps(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "rotate", "person": "person.jamie",
                                 "people": ["person.averie", "person.jamie"]})
    assert task["assignee"] == "person.jamie"
    data = hass.data[DOMAIN]["data"]
    # Jamie completes (simulated directly, since the test client is Averie).
    await data.async_complete_task(task["id"], user_id="jamie-user", person="person.jamie")
    assert data.tasks[task["id"]]["assignee"] == "person.averie"


async def test_rejects_unknown_person(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    res = await _ws(client, {"type": "homekeep/task/create", "name": "X", "area_id": kitchen.id,
                             "assign": {"mode": "person", "person": "person.nobody"}})
    assert not res["success"]
    res = await _ws(client, {"type": "homekeep/task/create", "name": "X", "area_id": kitchen.id,
                             "assign": {"mode": "sometimes"}})
    assert not res["success"]


async def test_unlinked_user_sees_everything(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    await _create(client, name="Jamie's", area_id=kitchen.id, recurrence=DAILY,
                  assign={"mode": "person", "person": "person.jamie"})
    hass.states.async_set("person.averie", "home", {"friendly_name": "Averie"})  # unlink
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["me"] is None
    assert [t["name"] for t in home["due"]] == ["Jamie's"]


async def test_rotation_only_among_members(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "rotate", "people": ["person.averie", "person.jamie"]})
    data = hass.data[DOMAIN]["data"]
    seen = []
    for _ in range(4):
        seen.append(data.tasks[task["id"]]["assignee"])
        await data.async_complete_task(task["id"], user_id=None, person=data.tasks[task["id"]]["assignee"])
    assert seen == ["person.averie", "person.jamie", "person.averie", "person.jamie"]


async def test_non_member_completing_keeps_order(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "rotate", "people": ["person.averie", "person.jamie"]})
    data = hass.data[DOMAIN]["data"]
    # The guest helps out on Averie's turn: it moves on to Jamie, not to the guest's "next".
    await data.async_complete_task(task["id"], user_id=None, person="person.guest")
    assert data.tasks[task["id"]]["assignee"] == "person.jamie"


async def test_creator_outside_rotation_starts_with_first_member(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    task = await _create(client, name="Dishes", area_id=kitchen.id, recurrence=DAILY,
                         assign={"mode": "rotate", "people": ["person.jamie", "person.guest"]})
    assert task["assignee"] == "person.guest"  # first by name; Averie isn't in it


async def test_rotation_needs_members(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    for people, needle in [([], "at least one"), (["person.nobody"], "Unknown person")]:
        res = await _ws(client, {"type": "homekeep/task/create", "name": "X", "area_id": kitchen.id,
                                 "assign": {"mode": "rotate", "people": people}})
        assert not res["success"]
        assert needle in res["error"]["message"]
