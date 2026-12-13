"""Operator CLI for private-beta invitations.

Run this with an administrative DATABASE_URL, normally through a one-off Cloud
Run Job. It deliberately exposes no public HTTP administration endpoint.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select, update

from audit import record_audit_event
from database import SessionLocal, set_rls_context
from emails.catalog import EmailKind, normalize_language
from emails.notify import send_account_notice
from firebase_identity import FirebaseIdentityVerifier, IdentityNotFoundError
from models import AuditLog, AuthSession, BetaInvite, Membership, Subscription, User, Workspace
from tenancy import RequestContext
from workspace_export import EXPORT_SCHEMA_VERSION, build_workspace_export
from workspace_export_csv import build_csv_archive


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _email(value: str) -> str:
    normalized = value.strip().casefold()
    if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
        raise argparse.ArgumentTypeError("enter a valid e-mail address")
    return normalized


def invite(email: str, expires_days: int | None) -> None:
    """Admit ``email``. ``expires_days=None`` means the invitation never expires.

    An already accepted tester keeps their accepted status (and so never
    expires); re-inviting only clears a revocation or disabled flag. No user,
    workspace, key or portfolio data is touched.
    """
    now = _utcnow()
    with SessionLocal() as db:
        row = db.scalar(select(BetaInvite).where(BetaInvite.email == email))
        if row is None:
            row = BetaInvite(email=email)
            db.add(row)
        if row.status != "accepted":
            row.status = "invited"
            row.accepted_at = None
            row.expires_at = (
                None if expires_days is None else now + timedelta(days=expires_days)
            )
        row.revoked_at = None
        user = db.scalar(select(User).where(User.email == email))
        if user is not None:
            user.disabled_at = None
        db.commit()
    print(f"invited {email}")


MAX_REASON_LENGTH = 2000


def _scope_to_user(db, user_id) -> None:
    """Personal audit rows (no workspace) are visible to their actor only, so on
    PostgreSQL the session takes that user's identity before writing one."""
    if db.get_bind().dialect.name == "postgresql":
        set_rls_context(db, user_id=user_id, workspace_id=None)


def _latest_restriction(db, user_id):
    """The newest `account.restricted` audit row of ``user_id`` (None if there is none)."""
    return db.scalar(
        select(AuditLog)
        .where(AuditLog.actor_user_id == user_id, AuditLog.action == "account.restricted")
        .order_by(AuditLog.created_at.desc())
        .limit(1)
    )


def _notice_sent_for(db, user_id, restriction_id) -> bool:
    """Whether a statement of reasons was sent for that block.

    The `sent` audit row names the block it belongs to (`restriction`), so a
    later block of the same account (after a re-invite) is owed its own notice.
    A `sent` row from before that field existed counts for any block.
    """
    rows = db.scalars(
        select(AuditLog).where(
            AuditLog.actor_user_id == user_id,
            AuditLog.action == "account.restriction_notice.sent",
        )
    ).all()
    return any(
        (row.event_metadata or {}).get("restriction") in (None, str(restriction_id))
        for row in rows
    )


def revoke(
    email: str,
    *,
    reason: str | None = None,
    lang: str = "en",
    notify: bool = True,
) -> bool:
    """Block ``email``: invitation revoked, account disabled, sessions ended.

    An account that is blocked or restricted is owed a statement of reasons by
    e-mail (Digital Services Act art. 17; Terms 10.3 and 15.2): what was
    restricted, the facts relied on, the ground, how to contest. ``reason`` is
    that statement of facts, written by the operator in the language ``lang``
    (the e-mail's own text is translated). When the e-mail has an account and
    ``notify`` is true, ``reason`` is required and the command refuses to change
    anything without it; ``notify=False`` (CLI ``--no-notice``) is for the cases
    where no notice is owed. The e-mail goes out after the block is committed,
    best effort: the block stands if it cannot be sent, and the command says so.

    The block does not need an invitation row: an account without one (the
    invitation was purged after its retention, or public sign-up is open) is
    blocked all the same. Only an e-mail with neither invitation nor account is
    refused.

    Running it again on an account this command already blocked is the way to
    finish the job: it keeps the original block time, ends any Portfyl session
    still open, retries the Firebase token revocation, and sends the statement
    of reasons if none was sent since the block (the stored reason and language
    are reused when ``reason`` is not given). A notice that was already sent is
    never sent twice.

    Returns False when the Firebase refresh tokens could not be revoked (the
    block and the notice still happened; run the command again to retry), True
    otherwise. A Firebase user that no longer exists counts as nothing to revoke.
    """
    now = _utcnow()
    firebase_uid: str | None = None
    user_id = None
    user_email: str | None = None
    send_notice = False
    notice_reason: str | None = None
    notice_lang = lang
    blocked_at = now
    restriction_id = None
    notice_already_sent = False
    reason = (reason or "").strip()[:MAX_REASON_LENGTH] or None
    with SessionLocal() as db:
        row = db.scalar(select(BetaInvite).where(BetaInvite.email == email))
        user = db.scalar(select(User).where(User.email == email))
        if row is None and user is None:
            raise SystemExit(f"no beta invitation or account exists for {email}")

        prior = None
        if user is not None and user.disabled_at is not None:
            _scope_to_user(db, user.id)  # personal audit rows: visible to their actor only
            prior = _latest_restriction(db, user.id)
        already_blocked = prior is not None
        if already_blocked:
            restriction_id = prior.id
        if user is not None and notify:
            if already_blocked:
                notice_already_sent = _notice_sent_for(db, user.id, prior.id)
                send_notice = not notice_already_sent
                if reason is None:
                    stored = prior.event_metadata or {}
                    reason = stored.get("reason") or None
                    notice_lang = stored.get("lang") or lang
            else:
                send_notice = True
            if send_notice and reason is None:
                raise SystemExit(
                    f"{email} has an account, which is owed a statement of reasons "
                    "(DSA art. 17): pass --reason \"<facts and grounds>\" (and --lang), "
                    "or --no-notice if no notice is owed. Nothing was changed."
                )
            notice_reason = reason

        if row is not None:
            row.status = "revoked"
            if row.revoked_at is None:
                row.revoked_at = now
        if user is not None:
            firebase_uid = user.firebase_uid
            user_id = user.id
            user_email = user.email
            if already_blocked:
                blocked_at = user.disabled_at or now
            else:
                user.disabled_at = now
            db.execute(
                update(AuthSession)
                .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
                .values(revoked_at=now)
            )
            if not already_blocked:
                _scope_to_user(db, user.id)
                restricted = record_audit_event(
                    db,
                    actor_user_id=user.id,
                    action="account.restricted",
                    target_type="user",
                    target_id=str(user.id),
                    metadata={
                        "via": "operator",
                        "restriction": "account_blocked",
                        "reason": reason,
                        "lang": normalize_language(lang),
                        "notice_owed": bool(notify),
                    },
                )
                restriction_id = restricted.id
        db.commit()

    # The block is committed. Neither step below may stop the other: a Firebase
    # outage must not keep the statement of reasons from going out.
    firebase_ok = True
    if firebase_uid:
        try:
            FirebaseIdentityVerifier().revoke_refresh_tokens(firebase_uid)
        except IdentityNotFoundError:
            print(
                f"WARNING: Firebase has no user for {email} (uid {firebase_uid}); "
                "nothing to revoke there."
            )
        except Exception as exc:  # noqa: BLE001 - outage, missing credentials, ...
            firebase_ok = False
            print(
                f"WARNING: the Firebase refresh tokens of {email} were NOT revoked "
                f"({type(exc).__name__}: {exc}). The account is blocked and its Portfyl "
                "sessions are ended; run the same command again to retry the Firebase "
                "revocation."
            )
    print(f"revoked {email}")
    if user_id is not None:
        _warn_about_paid_workspaces(user_id, email)
    if send_notice and user_id is not None and notice_reason is not None:
        _send_restriction_notice(
            user_id, user_email or email, notice_reason, notice_lang, blocked_at,
            restriction_id=restriction_id,
        )
    elif notice_already_sent:
        print(f"the statement of reasons to {email} was already sent; not sending it again")
    return firebase_ok


def _warn_about_paid_workspaces(user_id, email: str) -> list[str]:
    """Tell the operator when a blocked person has a live paid subscription.

    Terms 15.2: a block that is not a response to a material breach owes the
    price for the time of the block back (or an extended period), and a block
    that lasts unreasonably long ends the contract. Nothing here cancels or
    refunds: the payment is the operator's decision (Stripe dashboard or the
    billing screens), the command only makes sure it is not forgotten while
    the card keeps being charged. Returns the public ids of the workspaces
    named in the warning. Best effort: never raises."""
    found: list[str] = []
    try:
        with SessionLocal() as db:
            postgres = db.get_bind().dialect.name == "postgresql"
            if postgres:
                set_rls_context(db, user_id=user_id, workspace_id=None)
            memberships = db.scalars(
                select(Membership).where(
                    Membership.user_id == user_id, Membership.status == "active"
                )
            ).all()
            for membership in memberships:
                if postgres:
                    set_rls_context(db, user_id=user_id, workspace_id=membership.workspace_id)
                live = db.scalar(
                    select(Subscription.id).where(
                        Subscription.workspace_id == membership.workspace_id,
                        Subscription.ended_at.is_(None),
                        Subscription.status.in_(("active", "trialing", "past_due")),
                    )
                )
                workspace = db.get(Workspace, membership.workspace_id)
                if live is not None and workspace is not None:
                    found.append(str(workspace.public_id))
    except Exception as exc:  # noqa: BLE001 - the block itself is already committed
        print(f"WARNING: could not check {email} for a live paid subscription ({type(exc).__name__})")
        return found
    for public_id in found:
        print(
            f"WARNING: workspace {public_id} of {email} has a live paid subscription "
            "that is still being charged. If this block is not a response to a material "
            "breach of the Terms, return the price for the blocked time (or extend the "
            "period) and end the contract if the block lasts unreasonably long "
            "(Terms 15.2). Nothing was cancelled or refunded."
        )
    return found


def _send_restriction_notice(
    user_id, email: str, reason: str, lang: str, when: datetime, *, restriction_id=None
) -> bool:
    """The DSA art. 17 statement of reasons. Best effort: never raises; the
    outcome is audited and printed (the operator must act on a failure)."""
    sent = send_account_notice(
        EmailKind.ACCOUNT_RESTRICTED,
        to=email,
        lang=lang,
        params={"email": email, "date": when, "reason": reason},
    )
    try:
        with SessionLocal() as db:
            _scope_to_user(db, user_id)
            record_audit_event(
                db,
                actor_user_id=user_id,
                action="account.restriction_notice.sent" if sent else "account.restriction_notice.failed",
                target_type="user",
                target_id=str(user_id),
                metadata={
                    "lang": normalize_language(lang),
                    "restriction": str(restriction_id) if restriction_id else None,
                },
            )
            db.commit()
    except Exception as exc:  # noqa: BLE001 - the block itself is already committed
        print(f"WARNING: could not audit the restriction notice ({type(exc).__name__})")
    if sent:
        print(f"sent the statement of reasons to {email}")
    else:
        print(
            f"WARNING: the statement of reasons to {email} was NOT sent (mailer off or "
            "provider error). The block stands; send the reasons by hand from "
            "support@portfyl.com without delay (DSA art. 17)."
        )
    return sent


def export_account(email: str, output_dir: Path) -> list[Path]:
    """Write the data export of a person who can no longer sign in.

    A revoked tester has `users.disabled_at` set, so every session route (the
    export endpoint included) answers 401 for them. Terms 8.6 / 15.2 still owe
    them their data, so the operator produces the very same files the settings
    page would (JSON and the ZIP of CSV), one pair per active workspace, and
    sends them to the e-mail address on file. Nothing is changed or deleted.

    Run it from a workstation (`python manage_beta.py export <email>
    --output-dir <dir>` with the administrative DATABASE_URL), not as a Cloud
    Run Job: the files are written to local disk, which a job container loses.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            raise SystemExit(f"no account exists for {email}")
        postgres = db.get_bind().dialect.name == "postgresql"
        if postgres:
            set_rls_context(db, user_id=user.id, workspace_id=None)
        memberships = db.scalars(
            select(Membership)
            .where(Membership.user_id == user.id, Membership.status == "active")
            .order_by(Membership.created_at, Membership.id)
        ).all()
        exported_at = _utcnow()
        for membership in memberships:
            if postgres:
                set_rls_context(
                    db, user_id=user.id, workspace_id=membership.workspace_id
                )
            workspace = db.scalar(
                select(Workspace).where(
                    Workspace.id == membership.workspace_id,
                    Workspace.archived_at.is_(None),
                )
            )
            if workspace is None:
                continue
            # No browser session exists for a blocked account; the export never
            # reads it.
            context = RequestContext(
                user=user, workspace=workspace, membership=membership, session=None
            )
            payload = build_workspace_export(db, context, exported_at=exported_at)
            stem = f"portfyl-workspace-{workspace.public_id}-{exported_at:%Y%m%d}"
            json_path = output_dir / f"{stem}.json"
            json_path.write_text(
                json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
            zip_path = output_dir / f"{stem}.zip"
            zip_path.write_bytes(build_csv_archive(payload))
            written.extend([json_path, zip_path])
            record_audit_event(
                db,
                actor_user_id=user.id,
                workspace_id=workspace.id,
                action="account.data.exported",
                target_type="workspace",
                target_id=str(workspace.public_id),
                metadata={
                    "schema_version": EXPORT_SCHEMA_VERSION,
                    "format": "json+csv",
                    "via": "operator",
                },
            )
        db.commit()
    for path in written:
        print(f"wrote {path}")
    if not written:
        print(f"{email} has no active workspace to export")
    return written


def list_invites() -> None:
    with SessionLocal() as db:
        rows = db.scalars(select(BetaInvite).order_by(BetaInvite.email)).all()
        for row in rows:
            expiry = row.expires_at.isoformat() if row.expires_at else "-"
            print(f"{row.email}\t{row.status}\t{expiry}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage Portfyl private-beta testers")
    commands = parser.add_subparsers(dest="command", required=True)

    invite_parser = commands.add_parser("invite", help="allow a tester to create a Portfyl account")
    invite_parser.add_argument("email", type=_email)
    expiry = invite_parser.add_mutually_exclusive_group()
    expiry.add_argument("--expires-days", type=int, default=30)
    expiry.add_argument(
        "--no-expiry",
        action="store_true",
        help="invitation never expires (default: expires after --expires-days)",
    )

    revoke_parser = commands.add_parser(
        "revoke",
        help="block the account, revoke Portfyl sessions and e-mail the statement of reasons "
        "(run again to retry a failed Firebase revocation or a notice that was not sent)",
    )
    revoke_parser.add_argument("email", type=_email)
    revoke_parser.add_argument(
        "--reason",
        help="the facts and grounds for the block (the statement of reasons e-mailed to the "
        "user, DSA art. 17); required when the e-mail has an account unless --no-notice",
    )
    revoke_parser.add_argument(
        "--lang", default="en", help="language of the e-mail (cs, en, de, fr, es, it, pt, pl, nl)"
    )
    revoke_parser.add_argument(
        "--no-notice",
        action="store_true",
        help="do not e-mail a statement of reasons (only when none is owed)",
    )

    export_parser = commands.add_parser(
        "export",
        help="write the data export (JSON + CSV ZIP) of an account that cannot sign in",
    )
    export_parser.add_argument("email", type=_email)
    export_parser.add_argument("--output-dir", type=Path, default=Path("."))

    commands.add_parser("list", help="list private-beta invitations")
    args = parser.parse_args()

    if args.command == "invite":
        if args.no_expiry:
            invite(args.email, None)
        else:
            if args.expires_days < 1:
                parser.error("--expires-days must be at least 1")
            invite(args.email, args.expires_days)
    elif args.command == "revoke":
        done = revoke(args.email, reason=args.reason, lang=args.lang, notify=not args.no_notice)
        if done is False:  # Firebase tokens not revoked: tell the job runner to look
            sys.exit(1)
    elif args.command == "export":
        export_account(args.email, args.output_dir)
    else:
        list_invites()


if __name__ == "__main__":
    main()
