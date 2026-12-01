"""Sign-in alert e-mail: tell the user about a sign-in from an unfamiliar place.

Rule (owner decision D3): a new session is *unfamiliar* when the user has at
least one other ``auth_sessions`` row and none of those rows has the same
``(country, browser family, OS family)``. The very first session of a user
never alerts. Rows in any state count (active, revoked, expired), as long as
they still exist; ``data_retention`` purges old ones.

Privacy: only a two-letter country code is stored and shown, never an IP
address. No User-Agent, address or link reaches a log line.

``maybe_notify_new_sign_in`` is best effort, like the ``password_changed``
notice: call it after the commit that created the session. It never raises.
This module must not import ``routers`` (``routers.auth`` imports it).
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import release_connection
from edition import edition_from_env
from emails.catalog import EmailKind, locale_for, normalize_language
from emails.notify import send_account_notice
from emails.transport import load_mailer_settings
from models import AuthSession, User
from session_devices import device_family, device_label

log = logging.getLogger("portfyl.auth")

# Bound the comparison: the most recent rows are what a user would recognise.
_MAX_COMPARED_SESSIONS = 200


def is_unfamiliar(db: Session, user_id: UUID, new_session: AuthSession) -> bool:
    """True when ``new_session`` matches none of the user's other sessions.

    False when it is the user's only session (first sign-in, no alert).
    ``country=None`` is its own value: None matches None.
    """
    rows = db.execute(
        select(AuthSession.country, AuthSession.user_agent)
        .where(AuthSession.user_id == user_id, AuthSession.id != new_session.id)
        .order_by(AuthSession.created_at.desc())
        .limit(_MAX_COMPARED_SESSIONS)
    ).all()
    if not rows:
        return False
    fingerprint = (new_session.country, device_family(new_session.user_agent))
    return all((country, device_family(agent)) != fingerprint for country, agent in rows)


def maybe_notify_new_sign_in(
    db: Session, user: User, new_session: AuthSession, lang: str | None
) -> None:
    """Send the ``new_sign_in`` e-mail when the session is unfamiliar.

    Best effort: never raises. ``lang`` is the app language the client sent
    (the same value the password-changed notice uses); unknown or ``None``
    falls back to English.
    """
    try:
        _notify(db, user, new_session, lang)
    except Exception as exc:  # noqa: BLE001 - an alert must never break sign-in
        log.warning("new_sign_in_notice outcome=failed error=%s", type(exc).__name__)


def _notify(db: Session, user: User, new_session: AuthSession, lang: str | None) -> None:
    settings = load_mailer_settings(os.environ, edition_from_env(os.environ))
    address = user.email
    if settings is None or not address:
        log.info("new_sign_in_notice outcome=mailer_off")
        return
    if not is_unfamiliar(db, user.id, new_session):
        log.info("new_sign_in_notice outcome=skipped_familiar")
        return

    code = normalize_language(lang)
    locale = locale_for(code)
    label = device_label(new_session.user_agent)
    device = locale.unknown_device if label == "Unknown device" else label
    country = new_session.country or locale.unknown_country
    signed_in_at = new_session.created_at or datetime.now(timezone.utc)
    # Everything needed is read; hand the connection back before the (up to
    # 5 s) outbound call.
    release_connection(db)
    sent = send_account_notice(
        EmailKind.NEW_SIGN_IN,
        to=address,
        lang=code,
        params={"device": device, "country": country, "datetime": signed_in_at},
        action_url=f"{settings.app_url}/settings?section=security",
        link_url=f"{settings.app_url}/forgot-password",
    )
    # The helper logs the detail (reason code, never an address or link).
    log.info("new_sign_in_notice outcome=%s", "sent" if sent else "not_sent")
