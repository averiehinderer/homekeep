"""Check-offs sent by a linked app: on someone's behalf, safe to repeat, and dated when done."""

import pytest

from homeassistant.auth.const import GROUP_ID_USER

from custom_components.homekeep.const import DOMAIN

from .test_people import DAILY, _create, _ready, _ws

FIXED_DAILY = {"type": "fixed", "every": 1, "unit": "days", "anchor": "2027-03-01"}
TURNS = {"mode": "rotate", "people": ["person.averie", "person.jamie"], "person": "person.averie"}


@pytest.fixture
async def linked(hass, hass_ws_client, hass_admin_user, hass_access_token, freezer):
    """Averie's client, and a client for an app's own login, linked to no person."""
    start = freezer.time_to_freeze
    kitchen, averie = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    user = await hass.auth.async_create_user("Linked app", group_ids=[GROUP_ID_USER])
    refresh = await hass.auth.async_create_refresh_token(user, "https://example.com")

    async def connect_at(when):
        """The app's connection at a given time. A jump in time drops open connections."""
        freezer.move_to(start)  # login tokens are only valid around the real time
        client = await hass_ws_client(hass, access_token=hass.auth.async_create_access_token(refresh))
        freezer.move_to(when)
        return client

    hass.data["connect_at"] = connect_at
    return kitchen, averie, await connect_at(freezer.time_to_freeze)


def _complete(task, **kw):
    return {"type": "homekeep/task/complete", "task_id": task["id"], **kw}


def _task(hass, task):
    return hass.data[DOMAIN]["data"].tasks[task["id"]]


async def _history(client, **kw):
    return (await _ws(client, {"type": "homekeep/history", **kw}))["result"]


async def test_app_checks_off_for_a_person(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY, assign=TURNS)
    res = await _ws(app, _complete(task, person="person.averie"))
    assert res["success"], res
    assert res["result"]["record"]["person"] == "person.averie"
    assert res["result"]["record"]["person_name"] == "Averie"
    assert _task(hass, task)["assignee"] == "person.jamie"


async def test_linked_login_can_only_name_itself(hass, linked):
    kitchen, averie, _ = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    res = await _ws(averie, _complete(task, person="person.jamie"))
    assert res["error"]["code"] == "unauthorized"
    assert _task(hass, task)["last_completed"] is None
    assert (await _ws(averie, _complete(task, person="person.averie")))["success"]


async def test_unknown_person_is_refused(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    res = await _ws(app, _complete(task, person="person.nobody"))
    assert res["error"]["code"] == "invalid_format"
    assert _task(hass, task)["last_completed"] is None


async def test_view_only_app_cannot_check_off(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    accounts = (await _ws(averie, {"type": "homekeep/accounts/list"}))["result"]["accounts"]
    (user_id,) = [a["user_id"] for a in accounts if a["name"] == "Linked app"]
    await _ws(averie, {"type": "homekeep/accounts/set", "user_id": user_id, "can_edit": False})
    res = await _ws(app, _complete(task, person="person.averie"))
    assert res["error"]["code"] == "unauthorized"


async def test_repeat_with_if_due_completes_once(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY, assign=TURNS)
    msg = _complete(task, person="person.averie", if_due="2027-03-10")
    assert (await _ws(app, msg))["success"]
    after = dict(_task(hass, task))
    assert (await _ws(app, msg))["error"]["code"] == "changed"
    assert _task(hass, task) == after
    assert len((await _history(app))["records"]) == 1


async def test_repeat_with_done_at_completes_once_even_if_due_is_unchanged(hass, linked):
    """A daily chore done a day early stays due tomorrow, so the due date alone can't tell."""
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY, assign=TURNS)
    await _ws(averie, _complete(task))
    app = await hass.data["connect_at"]("2027-03-10 19:00:00+00:00")
    msg = _complete(task, person="person.jamie", if_due="2027-03-11", done_at="2027-03-10T18:30:00+00:00")
    assert (await _ws(app, msg))["success"]
    assert _task(hass, task)["due"] == "2027-03-11"
    assert (await _ws(app, msg))["error"]["code"] == "changed"
    assert len((await _history(app))["records"]) == 2


async def test_if_due_none_means_no_deadline(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Buy sponges", area_id=kitchen.id)
    assert (await _ws(app, _complete(task, if_due="2027-03-10")))["error"]["code"] == "changed"
    assert (await _ws(app, _complete(task, if_due=None)))["success"]
    # Finished now: with if_due that's "changed"; without it, as it always was.
    assert (await _ws(app, _complete(task, if_due=None)))["error"]["code"] == "changed"
    assert (await _ws(app, _complete(task)))["error"]["code"] == "not_found"


async def test_paused_or_deleted_is_changed(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    _task(hass, task)["paused"] = True
    assert (await _ws(app, _complete(task, if_due="2027-03-10")))["error"]["code"] == "changed"
    await _ws(averie, {"type": "homekeep/task/delete", "task_id": task["id"]})
    assert (await _ws(app, _complete(task, if_due="2027-03-10")))["error"]["code"] == "changed"


async def test_done_yesterday_sent_after_midnight(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Bins", area_id=kitchen.id, recurrence=FIXED_DAILY, assign=TURNS)
    assert task["due"] == "2027-03-10"
    app = await hass.data["connect_at"]("2027-03-11 08:30:00+00:00")  # 00:30 on the 11th in Los Angeles
    res = await _ws(
        app, _complete(task, person="person.averie", if_due="2027-03-10", done_at="2027-03-10T21:15:00-08:00")
    )
    record = res["result"]["record"]
    assert record["date"] == "2027-03-10"
    assert record["completed_at"] == "2027-03-11T05:15:00+00:00"
    assert _task(hass, task)["due"] == "2027-03-11"  # the 11th isn't skipped
    assert _task(hass, task)["assignee"] == "person.jamie"
    assert (await _ws(app, {"type": "homekeep/home"}))["result"]["completed_today"] == []

    res = await _ws(app, {"type": "homekeep/task/undo", "record_id": record["id"], "date": record["date"]})
    assert res["success"], res
    assert _task(hass, task)["due"] == "2027-03-10"
    assert _task(hass, task)["assignee"] == "person.averie"


@pytest.mark.parametrize(
    "done_at",
    ["2027-03-08T23:59:00-08:00", "2027-03-10T12:00:00-08:00", "2027-03-10T09:00:00", "2027-03-10", "soon"],
    ids=["before yesterday", "in the future", "no time zone", "no time", "not a time"],
)
async def test_bad_done_at_is_refused(hass, linked, done_at):
    kitchen, averie, app = linked  # it is 10:00 on March 10
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    res = await _ws(app, _complete(task, done_at=done_at))
    assert res["error"]["code"] == "invalid_format"
    assert _task(hass, task)["last_completed"] is None


async def test_a_clock_slightly_ahead_is_fine(hass, linked):
    kitchen, averie, app = linked
    task = await _create(averie, name="Dishes", area_id=kitchen.id, recurrence=DAILY)
    res = await _ws(app, _complete(task, done_at="2027-03-10T10:01:00-08:00"))
    assert res["result"]["record"]["completed_at"].startswith("2027-03-10T18:00:0")


async def test_history_stays_in_order_over_new_year(hass, linked):
    kitchen, averie, app = linked
    names = ["Dishes", "Bins", "Floors", "Windows"]
    tasks = {n: await _create(averie, name=n, area_id=kitchen.id, recurrence=DAILY) for n in names}
    app = await hass.data["connect_at"]("2027-12-31 20:00:00+00:00")
    await _ws(app, _complete(tasks["Dishes"]))
    app = await hass.data["connect_at"]("2028-01-01 18:00:00+00:00")
    await _ws(app, _complete(tasks["Bins"]))
    # Done on December 31, sent on January 1 after others were checked off.
    await _ws(app, _complete(tasks["Floors"], done_at="2027-12-31T21:00:00-08:00"))
    await _ws(app, _complete(tasks["Windows"], done_at="2027-12-31T11:00:00-08:00"))

    seen, before = [], None
    while True:
        page = await _history(app, limit=1, before=before)
        seen += [r["task_name"] for r in page["records"]]
        if not page["more"]:
            break
        last = page["records"][-1]
        before = [last["completed_at"], last["id"]]
    assert seen == ["Bins", "Floors", "Dishes", "Windows"]
