"""Operator CLI for private-beta invitations.

Run this with an administrative DATABASE_URL, normally through a one-off Cloud
Run Job. It deliberately exposes no public HTTP administration endpoint.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select, update

from audit import record_audit_event
from database import SessionLocal, set_rls_context
from firebase_identity import FirebaseIdentityVerifier
from models import AuthSession, BetaInvite, Membership, User, Workspace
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


def revoke(email: str) -> None:
    now = _utcnow()
    firebase_uid: str | None = None
    with SessionLocal() as db:
        row = db.scalar(select(BetaInvite).where(BetaInvite.email == email))
        if row is None:
            raise SystemExit(f"no beta invitation exists for {email}")
        row.status = "revoked"
        row.revoked_at = now
        user = db.scalar(select(User).where(User.email == email))
        if user is not None:
            user.disabled_at = now
            firebase_uid = user.firebase_uid
            db.execute(
                update(AuthSession)
                .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
                .values(revoked_at=now)
            )
        db.commit()
    if firebase_uid:
        FirebaseIdentityVerifier().revoke_refresh_tokens(firebase_uid)
    print(f"revoked {email}")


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

    revoke_parser = commands.add_parser("revoke", help="remove access and revoke Portfyl sessions")
    revoke_parser.add_argument("email", type=_email)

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
        revoke(args.email)
    elif args.command == "export":
        export_account(args.email, args.output_dir)
    else:
        list_invites()


if __name__ == "__main__":
    main()
