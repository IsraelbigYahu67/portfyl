---
type: hub
layer: cross
tags: [arch/hub]
generated: false
---
# Account deletion and data lifecycle

This area decides how long data lives and how a person can take it with them or erase it. A user can export their whole workspace as JSON, undo the latest CSV import for 24 hours, and delete their workspace immediately. Operational records (old sessions, outbox rows and so on) are cleaned by a daily job with fixed retention periods. Since 2026-11-18 deletion is instant: there is no grace period and no undo.

## How it works
- **Export.** `GET /api/account/export` in [[routers.account]] calls [[workspace_export]], which builds a versioned, allow-listed JSON file of the workspace (portfolios, transactions, watchlists, notes, alerts and so on; schema 10 adds `account`, `billing` and `sessions` blocks). It never includes secrets such as broker keys, token digests or raw user agents. `?format=csv` returns a ZIP of one CSV per table built from the same payload by [[workspace_export_csv]] (formula-looking text cells are prefixed with an apostrophe). Both are audited as `account.data.exported` with the format.
- **Delete now.** `POST /api/account/deletion` checks a fresh Firebase re-authentication, then [[account_deletion]] `delete_workspace_now` validates the guards and erases the data in the same request.
  - The caller must be the workspace owner, the only active member, and must type the exact workspace name.
  - The re-authentication must be at most 5 minutes old and match the signed-in user.
  - A renewing paid subscription blocks deletion; it must be cancelled in the Customer Portal first (see [[Billing and Stripe]]).
  - If it was the user's last workspace, the user row and the Firebase identity go too, the session cookie is cleared, and a best-effort `account_deleted` e-mail is sent after the commit (see [[Emails]]). A Firebase failure rolls everything back so the user can retry.
  - No audit row is written, because audit rows belong to the workspace and user being deleted.
  - **Erasure record.** In the same transaction [[erasure_records]] `record_erasure` writes one global ID-only row (random workspace and user UUIDs, time of erasure, the Stripe customer id if there was one). It survives the erasure so a database restore from a backup can repeat it: after a restore, runbook step 6a in [[operations/neon-backup-restore]] runs `deploy/reapply-erasures.py` to erase again the accounts deleted after the restore point before the restored database goes live. The daily job purges records 30 days after the erasure, once no Stripe customer is pending.
  - **Stripe customer.** The Stripe customer is deleted together with the account: right after the deletion commits, or otherwise by the daily `account_deletion_cleanup` job, which retries any record whose customer is still pending ([[stripe_erasure]]). Stripe (Link) as merchant of record keeps the payment records it must keep by law.
- **UI.** [[components.DataPrivacySettings]] (in [[pages.Settings]]) shows the JSON and CSV export buttons and the delete flow, with the typed name, re-login and a 10 second countdown. The warning also says that database backups can hold deleted data for up to 7 days (Neon keeps 6 hours today, verified 2026-12-06; 7 days is the promised cap, which also limits any future backup export kept outside Neon) and that the payment partner, e-mail provider and (with consent) analytics keep their own records.
- **Legacy requests.** Requests scheduled under the old 30-day rule are still finished by `purge_due_workspace_deletions`, run by the daily `account_deletion_cleanup` job ([[jobs]], [[routers.internal_jobs]]) and also available as the command [[purge_account_deletions]]. `DELETE /api/account/deletion` cancels such a request. Nothing creates new ones.
- **Retention.** The same daily job calls [[data_retention]] `cleanup_retained_operational_data`: invalid sessions after 30 days, usage reservations and notification outbox rows after 90 days, dividend notifications after 400 days, sync staging after 14 days (review details 90 days), at most 10,000 rows per category per run. It also purges trial guard records (see [[Free trial]]).
- **Time-limited records.** After the retention sweep the same job runs three independent steps ([[jobs]] `_run_retention_expiry_steps`, each in its own try/except): [[retention]] `purge_stripe_events` (finished receipts after 180 days), [[retention]] `purge_audit_user_agents` (User-Agent removed from audit rows after 90 days; needs the grants of migration 0034 and walks workspaces and users under forced RLS) and [[firebase_unverified_cleanup]] (unverified Firebase accounts after 30 days, cloud only, mode set by `PORTFYL_FIREBASE_UNVERIFIED_CLEANUP`: `off`, `dry_run` default, `on`). Erasing a user's last workspace also deletes their `beta_invites` row.
- **Demo cleanup.** [[demo_cleanup]] removes the onboarding sample portfolio once a real broker account is connected, unless the user added their own data to it.
- **Import undo.** [[import_undo]] saves a workspace-scoped, single-use snapshot of the portfolio before each CSV import and restores it within `UNDO_WINDOW` (24 hours). See [[Onboarding and CSV import]].

## Key code
- [[account_deletion]]: guards, `delete_workspace_now`, legacy purge state machine
- [[routers.account]]: export and deletion endpoints
- [[workspace_export]]: export builder (schema version 10)
- [[workspace_export_csv]]: the CSV archive of the same payload
- [[purge_account_deletions]]: command for due legacy deletions
- [[erasure_records]]: ID-only erasure records, written with every erasure and purged after 30 days
- [[stripe_erasure]]: deletes the Stripe customer of an erased account
- [[data_retention]]: bounded operational cleanup
- [[retention]]: Stripe receipt and audit User-Agent time limits
- [[firebase_unverified_cleanup]]: unverified Firebase account cleanup
- [[demo_cleanup]]: sample-data removal
- [[import_undo]]: 24-hour undo snapshots
- [[firebase_identity]]: `delete_user` for the identity side
- [[components.DataPrivacySettings]]: export and delete UI
- [[jobs]]: `account_deletion_cleanup_pass`

## Data
- [[workspaces (table)]], [[users (table)]], [[memberships (table)]]
- [[workspace_settings (table)]]: holds the import undo snapshots and legacy deletion state
- [[notification_outbox (table)]], [[auth_sessions (table)]]: swept by retention
- [[erasure_records (table)]]: global, outside RLS, only UUIDs and a Stripe customer id

## Related hubs
- [[Auth and sessions]]
- [[Tenancy and RLS]]
- [[Jobs and Cloud Scheduler]]
- [[Emails]]
- [[Onboarding and CSV import]]
- [[Billing and Stripe]]
- [[Backend]]
- [[Portfyl]]

## Docs
- [[superpowers/specs/2026-09-07-portfyl-data-export-account-deletion-design]]: original export and deletion design (the 30-day rule is superseded)
- [[superpowers/specs/2026-09-07-portfyl-onboarding-import-safety-design]]: preview and undo for imports
- [[compliance/private-test-retention-policy]]: the retention periods
- [[compliance/data-processing-inventory]]: what data is held where
- [[operations/neon-backup-restore]]: backups, which outlive deletion for a while
- [[legal/privacy-policy-en]]: what users are told
