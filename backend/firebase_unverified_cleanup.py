"""Remove unverified, unfinished Firebase sign-in accounts after 30 days.

The privacy notice promises that an e-mail sign-up that never confirmed its
address does not stay in Firebase. Portfyl only creates its own `users` row once
the identity is verified, so such an account exists in Firebase alone and
nothing else ever removes it.

A Firebase account is deleted only when ALL of these hold:

* its e-mail address is not verified;
* it was created more than `older_than` ago;
* it has not signed in (or refreshed a token) within `older_than`;
* no Portfyl `users` row carries its uid.

The last rule is checked against the database for every candidate, so a user
Portfyl knows is never deleted whatever Firebase says about them. Logs carry
counts only, never a uid or an e-mail address.

`admin` is the narrow Firebase boundary: any object with `iter_users()` (yields
`FirebaseUserInfo`) and `delete_user(uid)`. Tests pass a fake, so nothing here
touches the network unless the default `FirebaseUserAdmin` is used.

Plain synchronous code, like the rest of the database layer. It commits nothing
(it only reads the database).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import release_connection
from models import User

logger = logging.getLogger(__name__)

UNVERIFIED_ACCOUNT_RETENTION = timedelta(days=30)
DEFAULT_MAX_DELETES = 500
_BATCH = 500


@dataclass(frozen=True)
class FirebaseUserInfo:
    """The few Firebase fields the cleanup needs. No e-mail on purpose."""

    uid: str
    email_verified: bool
    created_at: datetime | None
    # Latest sign-in or token refresh; None when the account never signed in.
    last_active_at: datetime | None = None


class UserAdmin(Protocol):
    def iter_users(self) -> Iterable[FirebaseUserInfo]: ...

    def delete_user(self, uid: str) -> None: ...


def _from_millis(value: Any) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


class FirebaseUserAdmin:
    """Firebase Admin SDK implementation of `UserAdmin`."""

    def __init__(self, *, auth_client: Any = None, app: Any = None):
        # Imported here so importing this module needs no Firebase credentials.
        from firebase_admin import auth as firebase_auth

        from firebase_identity import _default_firebase_app

        self._auth = auth_client if auth_client is not None else firebase_auth
        self._app = app if app is not None else _default_firebase_app()

    def iter_users(self) -> Iterator[FirebaseUserInfo]:
        for record in self._auth.list_users(app=self._app).iterate_all():
            metadata = getattr(record, "user_metadata", None)
            created = _from_millis(getattr(metadata, "creation_timestamp", None))
            signed_in = _from_millis(getattr(metadata, "last_sign_in_timestamp", None))
            refreshed = getattr(metadata, "last_refresh_timestamp", None)
            refreshed_at = _from_millis(refreshed)
            active = max(
                (t for t in (signed_in, refreshed_at) if t is not None),
                default=None,
            )
            yield FirebaseUserInfo(
                uid=record.uid,
                email_verified=bool(record.email_verified),
                created_at=created,
                last_active_at=active,
            )

    def delete_user(self, uid: str) -> None:
        try:
            self._auth.delete_user(uid, app=self._app)
        except self._auth.UserNotFoundError:
            return  # already gone: the desired state


def _is_stale(user: FirebaseUserInfo, cutoff: datetime) -> bool:
    """Unverified, created before the cutoff and idle since before it."""
    if user.email_verified or not user.uid:
        return False
    if user.created_at is None or user.created_at >= cutoff:
        return False
    return user.last_active_at is None or user.last_active_at < cutoff


def _known_uids(db: Session, uids: list[str]) -> set[str]:
    if not uids:
        return set()
    return set(db.scalars(select(User.firebase_uid).where(User.firebase_uid.in_(uids))).all())


def _batches(items: Iterable[FirebaseUserInfo], size: int) -> Iterator[list[FirebaseUserInfo]]:
    batch: list[FirebaseUserInfo] = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def cleanup_unverified_firebase_users(
    db: Session,
    *,
    now: datetime,
    older_than: timedelta = UNVERIFIED_ACCOUNT_RETENTION,
    admin: UserAdmin | None = None,
    max_deletes: int = DEFAULT_MAX_DELETES,
    dry_run: bool = False,
) -> dict[str, int]:
    """Delete stale unverified Firebase accounts that Portfyl does not know.

    Returns `{"listed", "eligible", "deleted", "errors"}`. `listed` counts the
    Firebase users read, `eligible` those that met every rule, `deleted` those
    actually removed (always 0 with `dry_run`), `errors` failed lookups or
    deletions. At most `max_deletes` accounts are removed (or, in a dry run,
    counted as removable) per call; listing stops once that many are found, so
    `eligible` can exceed `deleted` by the rest of the last batch. Never raises
    for a Firebase failure: it is counted in `errors` and the run ends.
    """
    if max_deletes <= 0:
        raise ValueError("max_deletes must be positive")
    cutoff = now - older_than
    counts = {"listed": 0, "eligible": 0, "deleted": 0, "errors": 0}
    planned = 0

    # The listing and the deletions are slow outbound calls: do not hold a
    # pooled database connection across them.
    release_connection(db)
    try:
        if admin is None:
            admin = FirebaseUserAdmin()
        for batch in _batches(admin.iter_users(), _BATCH):
            counts["listed"] += len(batch)
            stale = [user for user in batch if _is_stale(user, cutoff)]
            if not stale:
                continue
            known = _known_uids(db, [user.uid for user in stale])
            release_connection(db)
            for user in stale:
                if user.uid in known:
                    continue
                counts["eligible"] += 1
                if planned >= max_deletes:
                    continue
                planned += 1
                if dry_run:
                    continue
                try:
                    admin.delete_user(user.uid)
                except Exception as exc:  # noqa: BLE001 - one bad account must not stop the pass
                    counts["errors"] += 1
                    logger.warning(
                        "firebase_unverified_cleanup delete_failed error=%s",
                        type(exc).__name__,
                    )
                else:
                    counts["deleted"] += 1
            if planned >= max_deletes:
                break
    except Exception as exc:  # noqa: BLE001 - a Firebase/DB outage ends the pass, never crashes the job
        counts["errors"] += 1
        logger.warning(
            "firebase_unverified_cleanup listing_failed error=%s", type(exc).__name__
        )
    logger.info(
        "firebase_unverified_cleanup listed=%d eligible=%d deleted=%d errors=%d dry_run=%s",
        counts["listed"], counts["eligible"], counts["deleted"], counts["errors"], dry_run,
    )
    return counts
