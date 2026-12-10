"""Optional lifecycle e-mails (roadmap W10, item 192) and their one-click unsubscribe.

Three e-mails, each sent at most once, only to people who opted in
(`email_preferences.lifecycle_emails` is true; a missing row means false):

* ``welcome_tips``  1 to 3 days after sign-up;
* ``import_nudge``  3 to 7 days after sign-up, while the workspace has no real
  transaction (demo rows do not count);
* ``trial_ending``  once per Portfyl-owned trial, when at most 2 days are left
  and the workspace is still on that trial (a live subscription wins).

The recipient must also have a verified address, must not be blocked, and must
be the active owner of a non-archived workspace. Cloud edition only. The windows
are bounded on purpose: switching the flag on never mails anyone about an old
account, and a message that could not be sent for the whole window is dropped.

Idempotence: ``INSERT ... ON CONFLICT (user_id, kind, period_key) DO NOTHING``
claims the message and it is sent only when the claim inserted a row. The claim
is committed before the single outbound call; a failed send deletes it so the
next run retries (the table has no UPDATE grant). A crash between claim and send
loses that one message, never duplicates it.

The pass is a no-op returning ``[]`` unless ``PORTFYL_LIFECYCLE_EMAILS_ENABLED=1``
and caps its claims per run (``PORTFYL_LIFECYCLE_EMAILS_MAX_PER_RUN``, default
200), so a bug cannot mail everyone. No address, token or link reaches a log.

Unsubscribe token: ``<user id hex>.<HMAC-SHA256 hex>`` keyed by the existing
``PORTFYL_ACCOUNT_FINGERPRINT_KEY`` with its own purpose label. It never
expires (a link in an old e-mail must keep working), cannot be forged and names
exactly one user. Without the key nothing is sent (fail closed).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping
from urllib.parse import quote
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app_settings import get_workspace_setting
from audit import record_audit_event
from edition import Edition, edition_from_env
from emails.catalog import EmailKind, normalize_language
from emails.notify import send_account_notice
from models import (
    EmailPreference,
    LifecycleEmailLog,
    Membership,
    Transaction,
    User,
)

log = logging.getLogger("portfyl.lifecycle_emails")

ENABLED_ENV = "PORTFYL_LIFECYCLE_EMAILS_ENABLED"
MAX_PER_RUN_ENV = "PORTFYL_LIFECYCLE_EMAILS_MAX_PER_RUN"
DEFAULT_MAX_PER_RUN = 200
KEY_ENV = "PORTFYL_ACCOUNT_FINGERPRINT_KEY"
APP_URL_ENV = "PORTFYL_EMAIL_APP_URL"
LANGUAGE_SETTING = "email_language"  # workspace setting; English when unset
UNSUBSCRIBE_PATH = "/api/email/unsubscribe"
AUDIT_UNSUBSCRIBED = "email.unsubscribed"

ONCE = "once"
WELCOME_WINDOW = (timedelta(days=1), timedelta(days=3))
NUDGE_WINDOW = (timedelta(days=3), timedelta(days=7))
TRIAL_ENDING_LEAD = timedelta(days=2)
_NON_IMPORT_SOURCES = frozenset({"demo"})

_PURPOSE = "lifecycle-unsubscribe-v1"
_MIN_KEY_LENGTH = 32
_logged_off = False


# --- configuration -----------------------------------------------------------


def lifecycle_emails_enabled(env: Mapping[str, str] | None = None) -> bool:
    env = os.environ if env is None else env
    return env.get(ENABLED_ENV, "").strip() == "1"


def max_per_run(env: Mapping[str, str] | None = None) -> int:
    env = os.environ if env is None else env
    raw = env.get(MAX_PER_RUN_ENV, "").strip()
    if not raw:
        return DEFAULT_MAX_PER_RUN
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_MAX_PER_RUN


# --- unsubscribe token ---------------------------------------------------------


def _key(env: Mapping[str, str]) -> bytes | None:
    secret = env.get(KEY_ENV, "").strip()
    return secret.encode("utf-8") if len(secret) >= _MIN_KEY_LENGTH else None


def _mac(key: bytes, user_hex: str) -> str:
    message = b"".join(
        len(part).to_bytes(4, "big") + part
        for part in (_PURPOSE.encode(), user_hex.encode())
    )
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def make_unsubscribe_token(user_id: UUID, env: Mapping[str, str] | None = None) -> str | None:
    """The signed token for one user; ``None`` when the key is not configured."""
    key = _key(os.environ if env is None else env)
    if key is None:
        return None
    user_hex = UUID(str(user_id)).hex
    return f"{user_hex}.{_mac(key, user_hex)}"


def verify_unsubscribe_token(token: object, env: Mapping[str, str] | None = None) -> UUID | None:
    """The user a valid token names, else ``None``. Never raises."""
    try:
        if not isinstance(token, str) or len(token) > 200:
            return None
        key = _key(os.environ if env is None else env)
        user_hex, separator, signature = token.partition(".")
        if key is None or not separator or len(user_hex) != 32:
            return None
        if not hmac.compare_digest(_mac(key, user_hex), signature):
            return None
        return UUID(hex=user_hex)
    except Exception:  # noqa: BLE001 - any malformed token is simply invalid
        return None


def unsubscribe_url(app_url: str, token: str, lang: str) -> str:
    return f"{app_url}{UNSUBSCRIBE_PATH}?token={quote(token, safe='')}&lang={normalize_language(lang)}"


def unsubscribe_user(db: Session, user_id: UUID) -> bool:
    """Switch the lifecycle e-mails off for exactly ``user_id``. True when
    something changed. Stages the change and the audit row; the caller commits.
    A user without a preference row already gets nothing, so none is created."""
    preference = db.scalar(select(EmailPreference).where(EmailPreference.user_id == user_id))
    if preference is None or not preference.lifecycle_emails:
        return False
    preference.lifecycle_emails = False
    record_audit_event(
        db,
        actor_user_id=user_id,
        action=AUDIT_UNSUBSCRIBED,
        target_type="email_preference",
        metadata={"kind": "lifecycle"},
    )
    return True


# --- the pass ----------------------------------------------------------------


@dataclass(frozen=True)
class _Candidate:
    user_id: UUID
    to: str
    kind: EmailKind
    period_key: str
    lang: str
    params: dict[str, Any]
    action_path: str


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _has_real_transactions(db: Session, workspace_id: UUID) -> bool:
    return db.scalar(
        select(Transaction.id)
        .where(
            Transaction.workspace_id == workspace_id,
            Transaction.source.not_in(_NON_IMPORT_SOURCES) | Transaction.source.is_(None),
        )
        .limit(1)
    ) is not None


def _candidates(
    db: Session, workspace_id: UUID, now: datetime, env: Mapping[str, str]
) -> list[_Candidate]:
    owners = db.execute(
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .join(EmailPreference, EmailPreference.user_id == User.id)
        .where(
            Membership.workspace_id == workspace_id,
            Membership.role == "owner",
            Membership.status == "active",
            EmailPreference.lifecycle_emails.is_(True),
            User.email_verified_at.is_not(None),
            User.disabled_at.is_(None),
        )
        .order_by(Membership.created_at)
    ).scalars().all()
    if not owners:
        return []

    lang = normalize_language(get_workspace_setting(db, workspace_id, LANGUAGE_SETTING))
    found: list[_Candidate] = []

    # Trial state is per workspace; compute it once.
    from entitlements import resolve_entitlements
    from trials import active_trial

    trial = active_trial(db, workspace_id, now)
    trial_ending = None
    if trial is not None and _aware(trial.ends_at) - now <= TRIAL_ENDING_LEAD:
        access = resolve_entitlements(
            db, edition=Edition.CLOUD, workspace_id=workspace_id, now=now, env=dict(env)
        )
        if access.source == "trial":
            trial_ending = (f"trial-{trial.public_id}", _aware(trial.ends_at))
    empty = None  # computed lazily, only a nudge window needs it

    for user in owners:
        age = now - _aware(user.created_at)
        if WELCOME_WINDOW[0] <= age < WELCOME_WINDOW[1]:
            found.append(_Candidate(user.id, user.email, EmailKind.WELCOME_TIPS, ONCE, lang, {}, "/"))
        if NUDGE_WINDOW[0] <= age < NUDGE_WINDOW[1]:
            if empty is None:
                empty = not _has_real_transactions(db, workspace_id)
            if empty:
                found.append(
                    _Candidate(user.id, user.email, EmailKind.IMPORT_NUDGE, ONCE, lang, {}, "/import")
                )
        if trial_ending is not None:
            period, ends_at = trial_ending
            found.append(
                _Candidate(
                    user.id, user.email, EmailKind.TRIAL_ENDING, period, lang,
                    {"date": ends_at}, "/pricing",
                )
            )
    return found


def _claim(db: Session, user_id: UUID, kind: EmailKind, period_key: str) -> bool:
    """Insert the claim row; True only when this call inserted it. Commits."""
    insert = postgresql_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    result = db.execute(
        insert(LifecycleEmailLog)
        .values(user_id=user_id, kind=kind.value, period_key=period_key)
        .on_conflict_do_nothing(index_elements=["user_id", "kind", "period_key"])
    )
    claimed = result.rowcount == 1
    db.commit()
    return claimed


def _release_claim(db: Session, user_id: UUID, kind: EmailKind, period_key: str) -> None:
    db.execute(
        delete(LifecycleEmailLog).where(
            LifecycleEmailLog.user_id == user_id,
            LifecycleEmailLog.kind == kind.value,
            LifecycleEmailLog.period_key == period_key,
        )
    )
    db.commit()


async def lifecycle_emails_pass(
    db: Session,
    now: datetime | None = None,
    *,
    mailer: Any = None,
    env: Mapping[str, str] | None = None,
) -> list[dict]:
    """One run. Returns one entry per e-mail handed to the provider."""
    global _logged_off
    env = os.environ if env is None else env
    if not lifecycle_emails_enabled(env):
        if not _logged_off:
            _logged_off = True
            log.info("lifecycle_emails: skipped, %s is not 1", ENABLED_ENV)
        return []
    if edition_from_env(env) is not Edition.CLOUD:
        return []
    app_url = env.get(APP_URL_ENV, "").strip().rstrip("/")
    if not app_url or _key(env) is None:
        log.error("lifecycle_emails: not sending, %s or %s is missing", APP_URL_ENV, KEY_ENV)
        return []
    cap = max_per_run(env)
    now = now or datetime.now(timezone.utc)

    from jobs import _active_workspace_ids, _set_job_workspace_context

    sent: list[dict] = []
    attempts = failed = 0
    for workspace_id in _active_workspace_ids(db):
        if attempts >= cap:
            break
        _set_job_workspace_context(db, workspace_id)
        try:
            candidates = _candidates(db, workspace_id, now, env)
        except Exception:  # noqa: BLE001 - one workspace must not stop the pass
            db.rollback()
            log.exception("lifecycle_emails: candidate lookup failed")
            continue
        db.commit()  # end the read transaction before the outbound calls
        for item in candidates:
            if attempts >= cap:
                break
            if not _claim(db, item.user_id, item.kind, item.period_key):
                continue
            attempts += 1
            token = make_unsubscribe_token(item.user_id, env)
            link = unsubscribe_url(app_url, token or "", item.lang)
            ok = send_account_notice(
                item.kind,
                to=item.to,
                lang=item.lang,
                params=item.params,
                action_url=f"{app_url}{item.action_path}",
                link_url=link,
                mailer=mailer,
                headers={
                    "List-Unsubscribe": f"<{link}>",
                    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                },
            )
            if ok:
                sent.append({"kind": item.kind.value})
            else:
                failed += 1
                _release_claim(db, item.user_id, item.kind, item.period_key)

    log.info(
        "lifecycle_emails sent=%d failed=%d cap=%d %s",
        len(sent), failed, cap,
        " ".join(f"{k.value}={sum(1 for e in sent if e['kind'] == k.value)}"
                 for k in (EmailKind.WELCOME_TIPS, EmailKind.IMPORT_NUDGE, EmailKind.TRIAL_ENDING)),
    )
    if failed and not sent:
        # Every attempt failed: a provider outage. Keep the heartbeat stale so
        # monitoring and Scheduler's retry see it; the claims were released.
        raise RuntimeError(f"lifecycle_emails: all {failed} send(s) failed")
    return sent
