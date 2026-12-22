"""Deleting single check-offs from History."""

from unittest.mock import patch

import pytest

from custom_components.homekeep.const import DOMAIN
from custom_components.homekeep.history import history_key

from .test_history import DAILY, _create, _ready, _ws


@pytest.fixture
async def ready(hass, hass_ws_client, hass_admin_user, freezer):
    kitchen, _, client = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    return kitchen, client


async def _complete(client, task):
    res = await _ws(client, {"type": "homekeep/task/complete", "task_id": task["id"]})
    assert res["success"], res
    return res["result"]["record"]


async def _delete(client, record):
    return await _ws(
        client,
        {"type": "homekeep/history/delete", "record_id": record["id"], "date": record["date"]},
    )


async def _history_ids(client):
    return [r["id"] for r in (await _ws(client, {"type": "homekeep/history"}))["result"]["records"]]


async def test_deletes_one_record_and_keeps_the_schedule(hass, ready, freezer, hass_storage):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    first = await _complete(client, task)
    freezer.move_to("2027-03-11 18:00:00+00:00")
    second = await _complete(client, task)
    before = dict(hass.data[DOMAIN]["data"].tasks[task["id"]])

    assert (await _delete(client, second))["success"]
    assert await _history_ids(client) == [first["id"]]
    assert hass.data[DOMAIN]["data"].tasks[task["id"]] == before
    stored = hass_storage[history_key(2027)]["data"]["records"]
    assert [r["id"] for r in stored] == [first["id"]]
    home = (await _ws(client, {"type": "homekeep/home"}))["result"]
    assert home["completed_today"] == []


async def test_latest_check_off_can_still_be_undone(hass, ready, freezer):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    first = await _complete(client, task)
    freezer.move_to("2027-03-11 18:00:00+00:00")
    second = await _complete(client, task)
    assert (await _delete(client, first))["success"]
    res = await _ws(
        client, {"type": "homekeep/task/undo", "record_id": second["id"], "date": second["date"]}
    )
    assert res["success"], res
    assert hass.data[DOMAIN]["data"].tasks[task["id"]]["due"] == "2027-03-11"
    assert await _history_ids(client) == []


async def test_finished_one_off_is_removed_too(hass, ready):
    kitchen, client = ready
    task = await _create(client, name="Buy sponges", area_id=kitchen.id)
    record = await _complete(client, task)
    assert (await _delete(client, record))["success"]
    assert task["id"] not in hass.data[DOMAIN]["data"].tasks


async def test_record_of_a_deleted_task(hass, ready):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    record = await _complete(client, task)
    await _ws(client, {"type": "homekeep/task/delete", "task_id": task["id"]})
    assert (await _delete(client, record))["success"]
    assert await _history_ids(client) == []


@pytest.mark.parametrize("change", [{"id": "nope"}, {"date": "2020-01-01"}, {"date": "soon"}])
async def test_unknown_record(hass, ready, change):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    record = await _complete(client, task)
    res = await _delete(client, record | change)
    assert not res["success"] and res["error"]["code"] == "not_found"
    assert await _history_ids(client) == [record["id"]]


async def test_view_only_account_cannot_delete(hass, ready, hass_ws_client, hass_read_only_access_token):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    record = await _complete(client, task)
    viewer = await hass_ws_client(hass, hass_read_only_access_token)
    res = await _delete(viewer, record)
    assert not res["success"] and res["error"]["code"] == "unauthorized"
    assert await _history_ids(client) == [record["id"]]


async def test_logbook_says_who_deleted_it(hass, ready):
    kitchen, client = ready
    task = await _create(client, name="Wipe", area_id=kitchen.id, recurrence=DAILY)
    record = await _complete(client, task)
    hass.config.components.add("logbook")
    with patch("homeassistant.components.logbook.async_log_entry") as log:
        await _delete(client, record)
    log.assert_called_once_with(
        hass, "Chores", "Wipe (Kitchen) check-off deleted from history by Averie", DOMAIN
    )
