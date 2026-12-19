"""Cleanup of unverified, unfinished Firebase accounts (no network: fake admin)."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import pytest

import firebase_unverified_cleanup as cleanup
from firebase_unverified_cleanup import (
    FirebaseUserAdmin,
    FirebaseUserInfo,
    cleanup_unverified_firebase_users,
)
from models import User

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def days_ago(n: float) -> datetime:
    return NOW - timedelta(days=n)


class FakeAdmin:
    def __init__(self, users, *, fail_on=(), list_error=None):
        self.users = list(users)
        self.deleted: list[str] = []
        self.fail_on = set(fail_on)
        self.list_error = list_error

    def iter_users(self):
        for index, user in enumerate(self.users):
            if self.list_error is not None and index == self.list_error[0]:
                raise self.list_error[1]
            yield user

    def delete_user(self, uid):
        if uid in self.fail_on:
            raise RuntimeError(f"boom {uid}")
        self.deleted.append(uid)


def stale(uid="stale-1", **overrides):
    values = dict(
        uid=uid, email_verified=False, created_at=days_ago(45), last_active_at=None
    )
    values.update(overrides)
    return FirebaseUserInfo(**values)


def run(db, admin, **kwargs):
    return cleanup_unverified_firebase_users(db, now=NOW, admin=admin, **kwargs)


def test_a_stale_unverified_account_without_portfyl_user_is_deleted(db_session):
    admin = FakeAdmin([stale()])

    assert run(db_session, admin) == {"listed": 1, "eligible": 1, "deleted": 1, "errors": 0}
    assert admin.deleted == ["stale-1"]


def test_a_verified_account_is_never_deleted(db_session):
    admin = FakeAdmin([stale(email_verified=True)])

    assert run(db_session, admin)["eligible"] == 0
    assert admin.deleted == []


def test_a_young_account_is_kept_and_the_age_boundary_is_exclusive(db_session):
    admin = FakeAdmin([
        stale("young", created_at=days_ago(13)),
        stale("exactly", created_at=days_ago(14)),
        stale("older", created_at=days_ago(15)),
    ])

    run(db_session, admin)

    assert admin.deleted == ["older"]


def test_default_retention_is_14_days(db_session):
    assert cleanup.UNVERIFIED_ACCOUNT_RETENTION == timedelta(days=14)
    admin = FakeAdmin([
        stale("day-13", created_at=days_ago(13)),
        stale("day-15", created_at=days_ago(15)),
    ])

    run(db_session, admin)

    assert admin.deleted == ["day-15"]


def test_an_account_with_unknown_creation_time_is_kept(db_session):
    admin = FakeAdmin([stale(created_at=None)])

    assert run(db_session, admin)["eligible"] == 0
    assert admin.deleted == []


def test_a_recent_sign_in_keeps_the_account(db_session):
    admin = FakeAdmin([
        stale("recent", last_active_at=days_ago(5)),
        stale("exactly", last_active_at=days_ago(14)),
        stale("old-sign-in", last_active_at=days_ago(20)),
    ])

    run(db_session, admin)

    assert admin.deleted == ["old-sign-in"]


def test_an_account_with_a_portfyl_user_row_is_never_deleted(db_session):
    db_session.add(User(firebase_uid="known", email="known@example.com"))
    db_session.flush()
    admin = FakeAdmin([stale("known"), stale("unknown")])

    result = run(db_session, admin)

    assert admin.deleted == ["unknown"]
    assert result == {"listed": 2, "eligible": 1, "deleted": 1, "errors": 0}


def test_every_rule_must_hold_at_once(db_session):
    db_session.add(User(firebase_uid="has-user", email="has-user@example.com"))
    db_session.flush()
    admin = FakeAdmin([
        stale("verified", email_verified=True),
        stale("young", created_at=days_ago(1)),
        stale("active", last_active_at=days_ago(2)),
        stale("has-user"),
        stale("target"),
    ])

    result = run(db_session, admin)

    assert admin.deleted == ["target"]
    assert result == {"listed": 5, "eligible": 1, "deleted": 1, "errors": 0}


def test_dry_run_deletes_nothing_but_reports_eligible(db_session):
    admin = FakeAdmin([stale("a"), stale("b")])

    result = run(db_session, admin, dry_run=True)

    assert admin.deleted == []
    assert result == {"listed": 2, "eligible": 2, "deleted": 0, "errors": 0}


def test_max_deletes_caps_the_deletions(db_session):
    admin = FakeAdmin([stale(f"u{i}") for i in range(5)])

    result = run(db_session, admin, max_deletes=2)

    assert admin.deleted == ["u0", "u1"]
    assert result["deleted"] == 2
    assert result["eligible"] == 5  # all of the batch qualified, only two were done


def test_max_deletes_stops_listing_after_the_batch(db_session, monkeypatch):
    monkeypatch.setattr(cleanup, "_BATCH", 2)
    admin = FakeAdmin([stale(f"u{i}") for i in range(6)])

    result = run(db_session, admin, max_deletes=2)

    assert admin.deleted == ["u0", "u1"]
    assert result["listed"] == 2  # the listing stopped; later batches were not read


def test_dry_run_respects_max_deletes_for_the_stop_condition(db_session, monkeypatch):
    monkeypatch.setattr(cleanup, "_BATCH", 2)
    admin = FakeAdmin([stale(f"u{i}") for i in range(6)])

    result = run(db_session, admin, max_deletes=2, dry_run=True)

    assert result == {"listed": 2, "eligible": 2, "deleted": 0, "errors": 0}


def test_batches_are_walked_until_the_end(db_session, monkeypatch):
    monkeypatch.setattr(cleanup, "_BATCH", 2)
    admin = FakeAdmin([stale(f"u{i}") for i in range(5)])

    result = run(db_session, admin)

    assert result == {"listed": 5, "eligible": 5, "deleted": 5, "errors": 0}


def test_a_failing_delete_is_counted_and_the_rest_continue(db_session):
    admin = FakeAdmin([stale("a"), stale("b"), stale("c")], fail_on={"b"})

    result = run(db_session, admin)

    assert admin.deleted == ["a", "c"]
    assert result == {"listed": 3, "eligible": 3, "deleted": 2, "errors": 1}


def test_a_listing_failure_is_counted_not_raised(db_session):
    admin = FakeAdmin([stale("a"), stale("b")], list_error=(0, RuntimeError("down")))

    result = run(db_session, admin)

    assert result == {"listed": 0, "eligible": 0, "deleted": 0, "errors": 1}
    assert admin.deleted == []


def test_a_database_failure_deletes_nothing(db_session, monkeypatch):
    def broken(db, uids):
        raise RuntimeError("db down")

    monkeypatch.setattr(cleanup, "_known_uids", broken)
    admin = FakeAdmin([stale("a")])

    result = run(db_session, admin)

    assert admin.deleted == []
    assert result["errors"] == 1 and result["deleted"] == 0


def test_logs_carry_counts_only_never_uids(db_session, caplog):
    db_session.add(User(firebase_uid="secret-known-uid", email="known-person@example.com"))
    db_session.flush()
    admin = FakeAdmin(
        [stale("secret-bad-uid"), stale("secret-known-uid"), stale("secret-ok-uid")],
        fail_on={"secret-bad-uid"},
    )

    with caplog.at_level(logging.DEBUG):
        run(db_session, admin)

    text = caplog.text
    assert "listed=3" in text
    assert "secret-" not in text
    assert "example.com" not in text
    assert "boom" not in text  # the exception message can embed a uid


def test_rejects_a_non_positive_max_deletes(db_session):
    with pytest.raises(ValueError):
        run(db_session, FakeAdmin([]), max_deletes=0)


def test_custom_older_than(db_session):
    admin = FakeAdmin([stale("a", created_at=days_ago(10)), stale("b", created_at=days_ago(3))])

    run(db_session, admin, older_than=timedelta(days=7))

    assert admin.deleted == ["a"]


def test_the_default_admin_is_not_built_when_one_is_injected(db_session, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("must not build the Firebase client")

    monkeypatch.setattr(cleanup, "FirebaseUserAdmin", forbidden)

    assert run(db_session, FakeAdmin([]))["listed"] == 0


# --- the real Admin SDK adapter, against a fake auth client ------------------


class _Meta:
    def __init__(self, created, signed_in, refreshed):
        self.creation_timestamp = created
        self.last_sign_in_timestamp = signed_in
        self.last_refresh_timestamp = refreshed


class _Record:
    def __init__(self, uid, verified, meta):
        self.uid = uid
        self.email_verified = verified
        self.user_metadata = meta
        self.email = f"{uid}@example.com"


class _Page:
    def __init__(self, records):
        self._records = records

    def iterate_all(self):
        return iter(self._records)


class _UserNotFound(Exception):
    pass


class _FakeAuth:
    UserNotFoundError = _UserNotFound

    def __init__(self, records):
        self.records = records
        self.deleted = []
        self.missing = set()

    def list_users(self, app=None):
        return _Page(self.records)

    def delete_user(self, uid, app=None):
        if uid in self.missing:
            raise _UserNotFound()
        self.deleted.append(uid)


def _ms(dt):
    return None if dt is None else int(dt.timestamp() * 1000)


def test_adapter_maps_firebase_records_and_takes_the_latest_activity():
    records = [
        _Record("a", False, _Meta(_ms(days_ago(40)), _ms(days_ago(35)), _ms(days_ago(33)))),
        _Record("b", True, _Meta(_ms(days_ago(40)), None, None)),
        _Record("c", False, _Meta(None, None, None)),
    ]
    admin = FirebaseUserAdmin(auth_client=_FakeAuth(records), app=object())

    a, b, c = list(admin.iter_users())

    assert (a.uid, a.email_verified) == ("a", False)
    assert a.created_at == days_ago(40).replace(microsecond=0)
    assert a.last_active_at == days_ago(33).replace(microsecond=0)  # the refresh is later
    assert b.email_verified is True and b.last_active_at is None
    assert c.created_at is None
    assert not hasattr(a, "email")  # the e-mail address is never carried


def test_adapter_treats_an_already_deleted_account_as_done():
    auth = _FakeAuth([])
    auth.missing.add("gone")
    admin = FirebaseUserAdmin(auth_client=auth, app=object())

    admin.delete_user("gone")
    admin.delete_user("here")

    assert auth.deleted == ["here"]


def test_end_to_end_with_the_adapter(db_session):
    records = [
        _Record("old", False, _Meta(_ms(days_ago(60)), None, None)),
        _Record("new", False, _Meta(_ms(days_ago(2)), None, None)),
    ]
    auth = _FakeAuth(records)
    admin = FirebaseUserAdmin(auth_client=auth, app=object())

    result = run(db_session, admin)

    assert auth.deleted == ["old"]
    assert result == {"listed": 2, "eligible": 1, "deleted": 1, "errors": 0}
