"""Admins choose which accounts may change chores."""

import pytest

from homeassistant.auth.const import GROUP_ID_USER

from custom_components.homekeep.store import HomekeepData

from .test_import_api import _ready, _ws


@pytest.fixture
async def accounts(hass, hass_ws_client, hass_admin_user, hass_read_only_user, hass_access_token, freezer):
    """An admin client and an ordinary "Tablet" client."""
    start = freezer.time_to_freeze
    kitchen, admin = await _ready(hass, hass_ws_client, hass_admin_user, freezer)
    now = freezer.time_to_freeze
    freezer.move_to(start)  # login tokens are only valid around the real time
    tablet = await hass.auth.async_create_user("Tablet", group_ids=[GROUP_ID_USER])
    refresh = await hass.auth.async_create_refresh_token(tablet, "https://example.com")
    client = await hass_ws_client(hass, access_token=hass.auth.async_create_access_token(refresh))
    freezer.move_to(now)
    return kitchen, admin, tablet, client


async def test_admin_makes_an_account_view_only_and_back(hass, accounts, hass_admin_user, hass_read_only_user):
    kitchen, admin, tablet, client = accounts
    create = {"type": "homekeep/task/create", "name": "Bins", "area_id": kitchen.id}
    listed = {a["user_id"]: a for a in (await _ws(admin, {"type": "homekeep/accounts/list"}))["result"]["accounts"]}
    assert listed[tablet.id]["can_edit"] and not listed[tablet.id]["is_admin"]
    assert listed[hass_admin_user.id]["is_admin"] and listed[hass_admin_user.id]["can_edit"]
    assert listed[hass_read_only_user.id]["read_only"] and not listed[hass_read_only_user.id]["can_edit"]
    assert (await _ws(client, create))["success"]

    # Takes effect on a connection that's already open.
    res = await _ws(admin, {"type": "homekeep/accounts/set", "user_id": tablet.id, "can_edit": False})
    assert not next(a for a in res["result"]["accounts"] if a["user_id"] == tablet.id)["can_edit"]
    assert (await _ws(client, create))["error"]["code"] == "unauthorized"
    assert (await _ws(client, {"type": "homekeep/people"}))["result"]["can_edit"] is False
    assert (await _ws(client, {"type": "homekeep/home"}))["success"]

    # Survives a restart.
    reloaded = HomekeepData(hass)
    await reloaded.async_load()
    assert not reloaded.can_edit(tablet)

    await _ws(admin, {"type": "homekeep/accounts/set", "user_id": tablet.id, "can_edit": True})
    assert (await _ws(client, create))["success"]


async def test_only_admins_can_see_or_change_accounts(hass, accounts):
    _, _, tablet, client = accounts
    for msg in (
        {"type": "homekeep/accounts/list"},
        {"type": "homekeep/accounts/set", "user_id": tablet.id, "can_edit": True},
    ):
        assert (await _ws(client, msg))["error"]["code"] == "unauthorized"


async def test_admins_cannot_be_locked_out(hass, accounts, hass_admin_user):
    _, admin, _, _ = accounts
    for user_id in (hass_admin_user.id, "nobody"):
        res = await _ws(admin, {"type": "homekeep/accounts/set", "user_id": user_id, "can_edit": False})
        assert res["error"]["code"] == "invalid_format"
    assert not hass.data["homekeep"]["data"].view_only_users


async def test_deleted_accounts_are_forgotten(hass, accounts):
    _, admin, tablet, _ = accounts
    data = hass.data["homekeep"]["data"]
    data.view_only_users.add("long-gone")
    await _ws(admin, {"type": "homekeep/accounts/set", "user_id": tablet.id, "can_edit": False})
    assert data.view_only_users == {tablet.id}
