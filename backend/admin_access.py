"""Who may open the read-only admin panel (cloud edition only).

The allowlist is the environment variable `PORTFYL_ADMIN_USER_IDS`: comma
separated `users.id` UUIDs. It is read at every call, so a change needs no
restart of the code path (only a new Cloud Run revision for the variable
itself). Empty or unset means nobody. Entries that are not UUIDs are ignored,
an e-mail address in the list grants nothing. A listed identity must also have
a verified e-mail, must not be disabled and must hold a session created within
`ADMIN_SESSION_MAX_AGE` (12 hours). The local edition never has an admin,
whatever the variable says.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Mapping
from uuid import UUID

from edition import edition_from_env, operator_surface_allowed

ADMIN_USER_IDS_ENV = "PORTFYL_ADMIN_USER_IDS"
SURFACE = "admin_panel"

# The panel needs a session created (by a sign-in) within this window, counted
# from `auth_sessions.created_at`; an older one answers 404 like a non-admin and
# the admin signs in again. Ordinary routes keep the 30-day / 14-day-idle rules.
ADMIN_SESSION_MAX_AGE = timedelta(hours=12)


def admin_user_ids(env: Mapping[str, str] | None = None) -> frozenset[UUID]:
    raw = (env if env is not None else os.environ).get(ADMIN_USER_IDS_ENV, "")
    ids: set[UUID] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ids.add(UUID(part))
        except ValueError:
            continue
    return frozenset(ids)


def is_admin(user, env: Mapping[str, str] | None = None) -> bool:
    """True when `user` (a models.User) may use the admin panel."""
    source = env if env is not None else os.environ
    try:
        if not operator_surface_allowed(edition_from_env(source), SURFACE):
            return False
    except RuntimeError:
        return False
    if user is None or user.disabled_at is not None or user.email_verified_at is None:
        return False
    return user.id in admin_user_ids(source)


def session_is_recent(auth_session, now: datetime) -> bool:
    """True when the `auth_sessions` row was created less than
    `ADMIN_SESSION_MAX_AGE` ago. A row without a creation time is not recent."""
    created = getattr(auth_session, "created_at", None)
    if created is None:
        return False
    if created.tzinfo is None:  # SQLite returns naive UTC
        created = created.replace(tzinfo=timezone.utc)
    return now - created <= ADMIN_SESSION_MAX_AGE
