# Portfyl private-test retention policy

Effective: 2026-09-09

> **Historical (2026-11-22).** This baseline covered only the private test.
> Some statements here are no longer true: account deletion is now immediate
> with no 30-day cancellable grace period (`backend/account_deletion.py`), and
> paid plans exist (Stripe Managed Payments). The current retention periods are
> in `data-processing-inventory.md` and in section 6 of the privacy policy
> (`../legal/zasady-ochrany-osobnich-udaju-cs.md`).

Scope: the free, invitation-only private test described in
`private-test-legal-status.md`. This is the implemented technical baseline for
the current operator-only environment. It is not a public privacy notice and
does not approve legal bases, public processing, payments, or retention for a
future commercial service.

## Approved technical periods

| Record | Retention and deletion rule |
| --- | --- |
| Live workspace and portfolio data | Retained while the workspace exists. An explicit, freshly reauthenticated sole-owner deletion request (`POST /api/settings/account/deletion`) erases the workspace and all cascading tenant data at once, in the same request; there has been no grace period or undo since 2026-11-18. Only requests scheduled earlier under the old 30-day rule are still finished by the daily cleanup. |
| Neon recovery history | The current six-hour PITR history (verified in the Neon console on 2026-12-06) is accepted for the private test; the public maximum stated to users for deleted data in backups is 7 days, and the same 7 days caps the retention of any backup export kept outside Neon (a longer retention needs a separate decision on per-user encryption keys first). Deleted rows can remain recoverable until that rolling history expires. Recovery branches are deleted immediately after a successful drill unless an active incident record requires otherwise. A public beta requires a separately approved recovery objective and at least seven days of recoverability where the selected Neon plan supports it. |
| Erasure records | `erasure_records` holds only random workspace and user UUIDs, the time of erasure and, until it is deleted at Stripe, the Stripe customer ID. Written in the same transaction as every erasure and removed by the daily `account_deletion_cleanup` job 30 days after the erasure, once no Stripe customer is pending. After a restore from a backup they are used to erase again the accounts deleted after the restore point (runbook step 6a). |
| Stripe customer | Deleted together with the account: at once after the deletion, otherwise by the daily `account_deletion_cleanup` job. |
| Portfyl authentication sessions | A session is valid for at most 30 days. Expired or revoked rows are deleted 30 days after they became invalid, in a bounded daily cleanup. |
| Rate-limit buckets | Retained until their configured window expires, then removed by the bounded hourly cleanup. Keys are HMAC digests rather than raw IP or workspace identifiers. |
| Usage reservations | Open reservations remain until finalized or released. Finalized and released rows are deleted after 90 days by the bounded daily cleanup. Usage counters remain for the workspace lifetime pending public billing/metrics design. |
| Notification outbox | Pending and retryable rows remain until resolved. Sent rows and terminal failures are deleted after 90 days. |
| Dividend notification deduplication | Deleted after 400 days, long enough to prevent repeat annual-date notifications. |
| Audit events | Retained for the user/workspace lifetime and removed by the existing user/workspace cascade. This event-based period preserves the current private-test security trail; public use requires legal review and may replace it with a fixed period. |
| Recurring-job health | One latest-success row per job; updates replace the previous timestamp, so history does not accumulate in the database. Scheduler execution logs follow Cloud Logging retention. |
| Migration records | Retained with the associated workspace and deleted by workspace cascade. They are bounded by explicit migration executions rather than request volume. |
| Cloud Logging `_Default` | 30 days, as verified in production on 2026-09-09. Application logging excludes request bodies, holdings, transaction payloads, and secrets. |
| Cloud Logging `_Required` | 400 days, provider-managed and locked for Google Cloud administrative audit records. |
| Support and incident records outside the application | Delete 365 days after closure, unless a documented legal claim or statutory duty requires a longer hold. Do not copy raw financial data or credentials into these records. |
| Artifact Registry images | Keep the five newest images, all images younger than seven days, and images carrying `production` or `rollback` tags. Move/remove protected tags as part of each release. |

The daily application cleanup processes at most 10,000 rows per category per
run. A remaining backlog is handled by later idempotent runs. Active sessions,
open usage reservations, pending/retryable notifications, customer financial
records, and audit evidence are excluded from age-only cleanup.

## Review triggers

Review and replace this private-test policy before any of these changes:

- admitting external beta users or relaxing Cloudflare Access;
- publishing a privacy notice or consumer terms;
- accepting payment or creating accounting records;
- adding marketing, analytics, session replay, support tooling, or a new
  processor/subprocessor;
- changing the Neon plan, recovery objective, log buckets, deletion workflow,
  or data model.

The public review must confirm controller identity, legal bases, processor
agreements, international transfers, data-subject request handling, recovery
needs, incident evidence, and statutory retention. The current six-hour PITR
acceptance applies only to the private test.

## Related

- Architecture: [[Account deletion and data lifecycle]] · [[Jobs and Cloud Scheduler]] · [[Secrets and security]]
- Code: [[data_retention]] · [[purge_account_deletions]] · [[jobs]] · [[routers.internal_jobs]]
- Docs: [[compliance/private-test-legal-status]]
