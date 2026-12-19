# Scheduler and monitoring operations

## Configuration

Use `deploy/operations.json` for the seven recurring jobs, UTC cron schedules,
five-minute attempt deadline, and bounded retries. The jobs are `alerts`,
`autosync`, `broker_backfill`, `dividends`, `rate_limit_cleanup`,
`account_deletion_cleanup` and `billing_reconcile`. In Cloud Scheduler each one
is named `portfyl-<job name with hyphens>` (for example
`portfyl-account-deletion-cleanup`) and posts to
`/internal/jobs/<job name>` (`backend/routers/internal_jobs.py`).
Use `deploy/monitoring-policies.json` for alert policies, substituting the created
uptime check ID for `__HEALTH_CHECK_ID__` and the operator notification-channel
resource name for `__NOTIFICATION_CHANNEL__` before submitting each policy
to the Monitoring API. The health-check template additionally needs an
`uptime_url` monitored resource with the actual project ID and origin host.

- Alerts: hourly (`0 * * * *`). The `/health` heartbeat limit for
  `alerts` in the cloud edition is 4 hours (`_JOB_MAX_AGES` in `backend/main.py`);
  change both together.
- Autosync: hourly; existing plan gates and per-connection opt-in still apply.
- T212 history backfill (`portfyl-broker-backfill`): hourly (was every minute
  until 2026-10-27, which kept Neon awake 24/7 and exhausted its free compute
  quota). It only drains history runs that a sync already created, so without
  it a newly connected account's history stays "Queued". `/health` reports it
  stale after 2 hours in the cloud edition (`_JOB_MAX_AGES["broker_backfill"]`).
- Dividends: every 12 hours; existing plan/notification preferences still apply.
- Expired rate-limit buckets: hourly, using the existing bounded cleanup.
- Due account deletion and technical retention cleanup: daily at 03:17 UTC.
  Account deletion itself is immediate since 2026-11-18, so the job now only
  finishes requests scheduled under the old 30-day rule (it rechecks the
  explicit request, the deadline, sole ownership, and Firebase identity state).
  It also applies the bounded periods in
  `docs/compliance/private-test-retention-policy.md` and purges expired trial
  records and unfinished registrations (`backend/jobs.py`). `/health` reports
  it stale after 26 hours in the cloud edition.
- Billing reconcile (`billing_reconcile`): daily at 04:43 UTC. Re-fetches every
  customer's Stripe subscriptions, the safety net for a lost webhook (see
  "Stripe Managed Payments" in `deploy/cloudrun.md`). `/health` reports it stale
  after 26 hours in the cloud edition.

Scheduler calls the direct service origin, with Google OIDC audience equal
to the exact service URL and caller equal to the dedicated `portfyl-scheduler`
service account. It does not use the public Cloudflare Access login route.
The caller has service-scoped Run Invoker access and no database secret access.
The Cloud Scheduler service agent retains its existing serviceAgent role.

The application needs all three settings together:

- `PORTFYL_SERVICE_URL`: exact origin URL.
- `PORTFYL_SCHEDULER_SERVICE_ACCOUNT`: expected OIDC caller e-mail.
- `JOB_DATABASE_URL`: Secret Manager reference to a **direct/unpooled** Neon
  URL for `portfyl_runtime`, which must remain NOSUPERUSER/NOBYPASSRLS.

The direct connection is necessary for the session-level advisory lock.
Ordinary web requests retain their existing pooled database connection.
Never give the scheduler an owner/BYPASSRLS connection or a production edge
token. Change environment with update flags so other settings are preserved.

## Monitoring semantics

The uptime check polls the origin `/livez` over verified HTTPS every five
minutes, with a 30-second timeout. `/livez` touches no database, so the check
does not keep Neon awake (the old `/health` target ran `SELECT 1` every five
minutes and prevented scale-to-zero). It requires `$.status` to equal the JSON
string `"ok"`. In the REST configuration, the `content` field must therefore
contain `"\"ok\""`, not plain `"ok"`.

Because of this, the check proves the web process is up but no longer proves
the database or scheduler heartbeats are healthy: open `/health` for that, and
rely on the 5xx and Cloud Scheduler error policies below for failures.

`deploy/monitoring-policies.json` holds more policies than the six described
here (consistency check and off-site backup have their own, see their docs). The
first three are the core ones:

1. Uptime check failing from at least two checkers for five minutes, or a
   series producing no observations for 15 minutes. Since the check now polls
   `/livez`, this covers only the web process; database failures and
   missing/stale job heartbeats are visible in `/health` but no policy alerts
   on them (see the paragraph above).
2. At least five HTTP 5xx responses in a five-minute aligned window across
   the `portfyl` Cloud Run service's revisions.
3. ERROR-or-higher Cloud Scheduler logs for `portfyl-*` jobs, with notification
   rate limiting of 15 minutes.

The other three are log-based alerts for specific failures: a Trading 212
history import stuck in `needs_review` ("T212 history import blocked"), a
Stripe subscription change that billing parked in quarantine ("Portfyl billing
sync quarantined"), and a Stripe webhook answered with 4xx/5xx ("Stripe webhook
rejected"). Each carries its own handling steps in the policy's
`documentation` field.

When the check polled `/health` (until the switch to `/livez`) it covered the
HTTP-200/degraded blind spot (HTTP 200 with JSON `status` `degraded`); since the
switch that blind spot is covered only by a manual look at `/health`. Either way
`/health` must not become a failing container startup/liveness probe when a
background job is stale.
Do not use dependency health as a container liveness check: restarting all
web instances cannot fix a missing scheduler.

The uptime probe verifies origin application dependencies. It does not prove
the full authenticated browser journey through Cloudflare/Firebase. Preserve
the private Access gate and check the public login route separately.

## Verification

1. Run the migration job with the exact candidate image digest; require a
   successful execution before deploying the service.
2. After deployment, confirm the revision is Ready and has the expected image,
   secret references, OIDC caller, and audience.
3. Unauthenticated POSTs to `/internal/jobs/rate_limit_cleanup` and
   `/internal/jobs/account_deletion_cleanup` must return 401. Direct-origin
   `/api/auth/me` must still return 403.
4. Invoke each configured job through Cloud Scheduler's `jobs.run` API or
   `gcloud scheduler jobs run`. The immediate acknowledgement is not proof of
   successful execution: wait for the corresponding heartbeat and successful
   execution status/log. Respect existing broker/notification preferences.
5. Require `/health` JSON status `ok`, database `ok`, and every job status
   `ok` with fresh timestamps: seven jobs in the cloud edition (`alerts`,
   `autosync`, `dividends`, `broker_backfill`, `rate_limit_cleanup`,
   `account_deletion_cleanup`, `billing_reconcile`; `_JOB_MAX_AGES` in
   `backend/main.py`), four in local. Also observe subsequent scheduled runs.
6. Inspect Monitoring time series for the exact uptime check ID. Require
   successful observations, not only accepted configuration. Confirm the
   notification channel and linked policies are enabled.
7. Record notification receipt separately: an enabled e-mail channel or a
   successful check alone does not prove delivery to the operator's inbox.

## Failure handling

- OIDC 401/403: check the caller and exact audience, service-agent permission,
  and service environment. Do not bypass endpoint authentication.
- Database/lock failure: check the runtime role, direct hostname, current
  schema, secret access and version; do not switch to an owner role.
- Stale heartbeat with successful HTTP acknowledgement: inspect actual job
  outcome and provider failures. Some per-workspace failures are isolated;
  a global heartbeat alone does not guarantee every broker connection synced.
- Missing source image: rebuild the reviewed source and run migrations from
  the new digest. Protect active/rollback digests with the registry tags below.
- Rollback: use an already verified revision/image, retain the database head
  compatibility check, and preserve scheduler identity/secrets. A failed
  candidate must not cause traffic to be moved to an unready revision.

## Artifact retention

`deploy/ar-cleanup-policy.json` keeps five recent image versions, seven days
of recent images, and tags prefixed `production` or `rollback`. On each
successful release, move the previous production digest to `rollback` before
tagging the new digest `production`. Keep tags are required even when the
service itself still runs: Cloud Run retaining an imported image does not
ensure the source remains available for a new migration job or redeployment.

## References

- [Cloud Scheduler OIDC authentication](https://docs.cloud.google.com/scheduler/docs/http-target-auth).
- [Uptime JSON response matching](https://docs.cloud.google.com/monitoring/uptime-checks/response-validation).
- [Monitoring policy examples](https://docs.cloud.google.com/monitoring/alerts/policies-in-json).
- [Artifact Registry cleanup policies](https://docs.cloud.google.com/artifact-registry/docs/repositories/cleanup-policy).

## Related

- Architecture: [[Jobs and Cloud Scheduler]] · [[Deploy and operations]]
- Code: [[jobs]] · [[routers.internal_jobs]] · [[job_runs (table)]] · [[deploy.operations (json)]] · [[deploy.monitoring-policies (json)]] · [[deploy.cloudrun (md)]]
- Docs: [[operations/operational-remediation-2026-09-09]]
