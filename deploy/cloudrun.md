# Cloud Run deploy — Neon PostgreSQL + Firebase identity, multi-instance

> Production domain routing, verified 2026-10-16: both `portfyl.com` and
> `app.portfyl.com` reach the `portfyl` service in project
> `portfyl-prod-f6shqb`, **europe-west1**, through the Cloudflare Worker
> `portfyl-beta-proxy` (`deploy/cloudflare/`). No Cloud Run domain mapping is
> in use; the old one in `portfyl-cloud-fstxby` is obsolete. Only the
> `app.portfyl.com` route sends the edge token, so `/api` on the apex fails
> closed with `403 untrusted_edge`.

The shared backend (this repo's `backend/`, with the built SPA baked in by the
root `Dockerfile`) runs on **Cloud Run**. The database is **Neon** (managed
serverless PostgreSQL) — there is no GCS-mounted SQLite volume and no
`--max-instances=1` constraint any more. PostgreSQL is single-writer-safe
across many concurrent instances, so the service scales normally.
Authentication is **Firebase** (verified e-mail identities); Portfyl itself
only stores opaque, revocable sessions (`backend/auth.py`) — there is no
shared `APP_PASSWORD` or `SESSION_SECRET` to configure any more.

This deploys into a GCP project you've already created (or a brand-new one —
see step 1). The only step you must do by hand (a browser + a payment card)
is **linking a billing account**; everything else is copy-paste `gcloud`
plus a few clicks in the Neon and Firebase consoles.

Decisions baked in here (see `docs/superpowers/plans/2026-09-01-portfyl-multiuser-foundation.md`
Task 11 and `docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md`):
request-based billing with **`--min-instances=0`** (scale to zero; accept a
few-second cold start) and an initial **`--max-instances=5`** (raise later if
traffic needs it — nothing here makes a higher number unsafe), a Cloud Run
**migration Job** that must succeed before every service deploy, Neon's
**pooled connection string** for the runtime `DATABASE_URL`, and its **direct
connection string** for scheduler `JOB_DATABASE_URL` sessions. The region below
is a variable, not baked in — pick whatever's closest to your users; for
Central Europe, GCP **`europe-west3`** (Frankfurt) paired with a Neon project
in AWS **`eu-central-1`** (also Frankfurt) keeps both legs of every request
in the same metro.

---

## 0. Fill these in once

PowerShell (your primary shell):

```powershell
$PROJECT_ID = "portfyl-cloud-xxxx"     # <- your GCP project id
$REGION     = "europe-west3"           # <- Frankfurt; e.g. europe-west1 (Belgium) or us-central1 also work
$SERVICE    = "portfyl"
$MIGRATE_JOB = "portfyl-migrate"
```

(Git Bash equivalent: `PROJECT_ID=portfyl-cloud-xxxx; REGION=europe-west3; SERVICE=portfyl; MIGRATE_JOB=portfyl-migrate`.)

---

## 1. Create the project and link billing

```powershell
gcloud projects create $PROJECT_ID
gcloud config set project $PROJECT_ID
```

**Link billing** (the one manual, card-gated step):

```powershell
gcloud billing accounts list          # copy the ACCOUNT_ID (looks like 0X0X0X-0X0X0X-0X0X0X)
gcloud billing projects link $PROJECT_ID --billing-account=ACCOUNT_ID
```

If `gcloud billing accounts list` is empty, create one at
<https://console.cloud.google.com/billing> (add a card), then re-run the link.

## 2. Enable the APIs

```powershell
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com cloudscheduler.googleapis.com cloudkms.googleapis.com iamcredentials.googleapis.com
```

Firebase Authentication is enabled and configured from the
[Firebase console](https://console.firebase.google.com/) against this same
GCP project (Firebase projects and GCP projects are the same resource) —
add the **Email/Password** sign-in provider there. No extra `gcloud services
enable` call is needed for Firebase Auth itself.

## 3. Create the Neon project and roles

Create a Neon project (pick the Neon region closest to `$REGION` — e.g.
AWS `eu-central-1`/Frankfurt for GCP `europe-west3`) at
<https://console.neon.tech>. Neon gives you one owner role (e.g.
`neondb_owner`) — it is **not** a Postgres superuser, but Neon *does*
provision it with `BYPASSRLS` (and `CREATEROLE`/`CREATEDB`) already, by
default, on every new project (verified directly against a real Neon
project on Postgres 18, 2026-09-03: `SELECT rolbypassrls FROM pg_roles
WHERE rolname = 'neondb_owner'` → `true`). **No `ALTER ROLE ... BYPASSRLS`
step is needed or possible** — Postgres 16+ actually refuses a role's own
attempt to `ALTER` an attribute it doesn't already independently hold, so
if your project's owner role is somehow missing it, granting it yourself
isn't an option; open a Neon support request instead of fighting Postgres's
privilege-escalation guard.

This is what makes the migration role usable at all — the migration role
must bypass RLS to create the policies and (later) to run the SQLite owner
import; `backend/alembic/versions/0002_tenant_rls.py` refuses to run as
`portfyl_runtime` and checks the connecting role has `BYPASSRLS` or
superuser (`_assert_migration_role` in
`backend/migrations/sqlite_to_postgres.py` enforces the same rule for the
data import). It's also exactly what `backend/tests/postgres/conftest.py`
sets up by hand for the local disposable test database, where nothing
provisions it automatically the way Neon does.

`0002_tenant_rls.py` itself creates the **`portfyl_runtime`** role (the one
every request runs as, `NOSUPERUSER NOBYPASSRLS`, no table ownership, no
schema-wide grants beyond exactly the tenant tables) — but it creates it
`NOLOGIN`, and the application issues no `SET ROLE`, so the deployed
service's `DATABASE_URL` must authenticate **directly as `portfyl_runtime`**.
PostgreSQL roles are cluster-wide, so another database in the same Neon
project may already have this role. On managed PostgreSQL the migration
validates that such an existing role is unprivileged; it does not attempt the
superuser-only `ALTER ROLE ... NOSUPERUSER/NOBYPASSRLS` operation. If the
validation reports unsafe attributes, stop and correct the role through the
provider instead of weakening the migration.
After running migrations once (step 5), give it login credentials:
Neon console → **Roles** → `portfyl_runtime` → **Reset password** (this only
adds `LOGIN` + a password; it does not touch `NOSUPERUSER`/`NOBYPASSRLS`/
`NOCREATEDB`/`NOCREATEROLE`).

For a brand-new Neon project this makes the first deployment a short loop:
create the migration secret/account from step 4, run step 5 once, return here
to reset the newly created runtime role's password, then create the runtime
and job secrets before step 6. Later deploys follow the numbered flow directly.

You now need **three** connection strings from Neon (Dashboard → Connection
Details):

- **Migration URL (direct/unpooled)** — role `neondb_owner`, used only by
  `alembic upgrade head` and the one-off SQLite importer. Never set as the
  running service's `DATABASE_URL`.
- **Runtime URL (pooled)** — role `portfyl_runtime`, set as the Cloud Run
  service's `DATABASE_URL` secret in step 4 and injected in step 6.
- **Job URL (direct/unpooled)** — the same `portfyl_runtime` role and
  database, but with the direct Neon hostname (no `-pooler`). It is injected
  as `JOB_DATABASE_URL` and used only by Cloud Scheduler endpoints. Their
  session-level advisory lock must survive commits inside a pass; Neon uses
  PgBouncer transaction pooling on pooled endpoints, where session-level
  advisory locks are unsupported.

## 4. Store secrets

There is no `APP_PASSWORD` or `SESSION_SECRET` to generate any more —
Firebase issues and verifies its own tokens. Store the three Neon connection
strings from step 3 as separate secrets (paste each URL at the prompt so it
never appears in shell history):

```powershell
gcloud secrets create portfyl-database-url --replication-policy=automatic
gcloud secrets versions add portfyl-database-url --data-file=- # paste the portfyl_runtime pooled URL, then Ctrl+Z, Enter

gcloud secrets create portfyl-migration-database-url --replication-policy=automatic
gcloud secrets versions add portfyl-migration-database-url --data-file=- # paste the direct neondb_owner URL, then Ctrl+Z, Enter

gcloud secrets create portfyl-job-database-url --replication-policy=automatic
gcloud secrets versions add portfyl-job-database-url --data-file=- # paste the direct portfyl_runtime URL (no -pooler), then Ctrl+Z, Enter

gcloud secrets create portfyl-edge-token --replication-policy=automatic
python -c "import secrets; print(secrets.token_urlsafe(32))" | gcloud secrets versions add portfyl-edge-token --data-file=-

gcloud secrets create portfyl-rate-limit-key-secret --replication-policy=automatic
python -c "import secrets; print(secrets.token_urlsafe(32))" | gcloud secrets versions add portfyl-rate-limit-key-secret --data-file=-

gcloud secrets create portfyl-account-fingerprint-key --replication-policy=automatic
python -c "import secrets; print(secrets.token_urlsafe(32))" | gcloud secrets versions add portfyl-account-fingerprint-key --data-file=-
```

Keep `portfyl-account-fingerprint-key` stable. Portfyl uses it to bind each
portfolio to one upstream Trading 212 account without storing that provider's
raw account ID; rotating it would make existing bindings unverifiable.

**Cloudflare must inject the edge token.** `PORTFYL_EDGE_TOKEN` (above) is
only half the contract — in the Cloudflare dashboard for portfyl.com,
create a Transform Rule (Rules → Transform Rules → Modify Request Header)
that runs on every request to the Cloud Run origin: **Set static** header
`X-Portfyl-Edge-Token` to the exact value stored in `portfyl-edge-token`,
overwriting any client-supplied value. Without this rule every request gets
403 `untrusted_edge` (see `backend/edge_trust.py`); a client-supplied
`X-Portfyl-Edge-Token` reaching the origin directly (bypassing Cloudflare)
must never be trusted, which is exactly why the middleware only accepts
this header, never falls back to anything else.

Two separate service accounts, so the *running service* can never read the
owner-level migration credential even via IAM (not just because
`DATABASE_URL` isn't set to it):

```powershell
gcloud iam service-accounts create portfyl-runtime --display-name="Portfyl Cloud Run runtime"
gcloud iam service-accounts create portfyl-migrator --display-name="Portfyl Alembic migration job"

gcloud secrets add-iam-policy-binding portfyl-database-url --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding portfyl-job-database-url --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding portfyl-edge-token --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding portfyl-rate-limit-key-secret --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding portfyl-account-fingerprint-key --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding portfyl-migration-database-url --member="serviceAccount:portfyl-migrator@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"

gcloud projects add-iam-policy-binding $PROJECT_ID --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/firebaseauth.admin"
```

Create the KMS key used for cloud-edition secret encryption and grant only the
runtime identity encrypt/decrypt access:

```powershell
gcloud kms keyrings create portfyl --location=$REGION
gcloud kms keys create secrets --keyring=portfyl --location=$REGION --purpose=encryption
$KMS_KEY = "projects/$PROJECT_ID/locations/$REGION/keyRings/portfyl/cryptoKeys/secrets"
gcloud kms keys add-iam-policy-binding secrets --keyring=portfyl --location=$REGION --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/cloudkms.cryptoKeyEncrypterDecrypter"
```

`portfyl-runtime` only ever gets the two `portfyl_runtime` database URLs plus
KMS encrypt/decrypt and **Firebase Authentication Admin** so
`firebase_admin.initialize_app()` can verify and revoke tokens using
Application Default Credentials — no key file is needed on Cloud Run.
`portfyl-migrator` only ever gets `portfyl-migration-database-url` (the
`neondb_owner` URL) — it's the service account the migration Job in step 5
runs as, and it never touches the deployed service.

## 5. Migrate before you deploy

Never let the web service start against a schema Alembic hasn't reached yet
— `backend/main.py`'s startup hook calls `assert_alembic_head()` and refuses
to serve traffic on a mismatch, but a migration Job run *before* the service
deploy keeps that from ever happening in normal operation:

```powershell
.\deploy\run-migrations.ps1 -ProjectId $PROJECT_ID -Region $REGION -Image "$REGION-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/${SERVICE}:latest" -ServiceAccount "portfyl-migrator@$PROJECT_ID.iam.gserviceaccount.com" -DatabaseUrlSecret "portfyl-migration-database-url"
```

The script deploys (or updates) a Cloud Run **Job** running `alembic -c
alembic.ini upgrade head` (the image's runtime `WORKDIR` is already
`/app/backend`, so no `backend/` prefix) against the image you're about to serve,
executes it, and waits — it exits non-zero (and prints where to find the
job's logs) if the migration fails, so a CI/CD pipeline or you, by hand,
should treat a non-zero exit here as a hard stop before step 6. Store the
`neondb_owner` migration URL as its own secret
(`portfyl-migration-database-url`) — keep it separate from the runtime
secret so the running service never holds owner-level credentials.

On the very first deploy, run `deploy/migrate-sqlite.ps1` once afterward (see
`docs/operations/sqlite-to-neon-migration.md`) to import the owner's existing
`portfyl.db`, then claim that migrated user by signing in with the matching
verified Firebase e-mail.

## 6. Deploy the service

Run from the **repo root** (where the `Dockerfile` is). `--source .` builds
the image in the cloud and pushes it to Artifact Registry; accept the offer
to create the `cloud-run-source-deploy` repo on the first run.

```powershell
gcloud run deploy $SERVICE --source . --region $REGION --allow-unauthenticated --service-account "portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --set-secrets="DATABASE_URL=portfyl-database-url:latest,JOB_DATABASE_URL=portfyl-job-database-url:latest,PORTFYL_EDGE_TOKEN=portfyl-edge-token:latest,RATE_LIMIT_KEY_SECRET=portfyl-rate-limit-key-secret:latest,PORTFYL_ACCOUNT_FINGERPRINT_KEY=portfyl-account-fingerprint-key:latest,PORTFYL_BREVO_API_KEY=portfyl-brevo-api-key:latest" --set-env-vars="PORTFYL_EDITION=cloud,PORTFYL_KMS_KEY_NAME=$KMS_KEY,RATE_LIMIT_GLOBAL_LIMIT=120,RATE_LIMIT_GLOBAL_WINDOW_SECONDS=60,RATE_LIMIT_AUTH_SESSION_LIMIT=10,RATE_LIMIT_AUTH_SESSION_WINDOW_SECONDS=60,RATE_LIMIT_BROKER_SYNC_LIMIT=5,RATE_LIMIT_BROKER_SYNC_WINDOW_SECONDS=60,RATE_LIMIT_AUTH_EMAIL_LIMIT=10,RATE_LIMIT_AUTH_EMAIL_WINDOW_SECONDS=600,RATE_LIMIT_AUTH_EMAIL_TARGET_LIMIT=3,RATE_LIMIT_AUTH_EMAIL_TARGET_WINDOW_SECONDS=900,PORTFYL_EMAIL_APP_URL=https://app.portfyl.com" --min-instances=0 --max-instances=5 --cpu=1 --memory=1Gi
```

Why these flags:
- `--set-secrets` injects both database URLs from Secret Manager at container
  start — neither is ever a plain `--set-env-vars` value or logged.
- `PORTFYL_KMS_KEY_NAME` is a resource name, not secret material. Missing KMS
  configuration fails closed when a cloud user first stores or reads a secret.
- `--allow-unauthenticated` = Cloud Run itself is public; Firebase-verified
  sessions are the real lock (there is no separate app-level password gate).
- `--max-instances=5`: safe to raise further at any time — PostgreSQL, unlike
  the old GCS-mounted SQLite file, has no single-writer constraint. Start
  conservative and watch Neon connection-pool usage before raising it a lot.
  Each instance opens at most `DB_POOL_SIZE + DB_MAX_OVERFLOW` (default
  10 + 5) connections to the pooled `DATABASE_URL` and fails a request after
  `DB_POOL_TIMEOUT` (default 10s) without a free one; tune them with
  `--update-env-vars` (`backend/database.py`'s `DatabaseSettings`).
- `--memory=1Gi` gives pandas/numpy/yfinance headroom.
- `PORTFYL_BREVO_API_KEY` and `PORTFYL_EMAIL_APP_URL` switch on Portfyl's own
  verification and password-reset e-mails; see "Portfyl e-mails" below. Leave
  the secret out and the app sends Firebase's e-mails instead.
- The ten `RATE_LIMIT_*` values (a limit and a window for each of the five
  rules in `backend/rate_limit.py`; every one is required, a missing one stops
  the service from starting) are the spec's defaults, not
  evidence-based constants — the spec's own rollout gate requires a
  production-shaped load test before enforcement is trusted; raise any of
  them here (redeploy with `--update-env-vars`) if that load test or real
  traffic shows normal usage would otherwise trip a rule.

Optional: `--set-env-vars=FRONTEND_ORIGIN=https://your-extra-origin` if a
separately hosted frontend needs CORS beyond the same-origin SPA baked into
the image (see `backend/main.py`'s `_cors_origins`).

Optional: `--set-env-vars=SENTRY_DSN=https://<key>@<org>.ingest.sentry.io/<project>`
(or `--set-secrets` if you'd rather keep it out of plain env vars) turns on
backend error monitoring (`backend/error_monitoring.py`); unset, it's a
no-op. `SENTRY_ENVIRONMENT`/`SENTRY_RELEASE`/`SENTRY_TRACES_SAMPLE_RATE` are
optional overrides. The frontend side is separate: bake `VITE_SENTRY_DSN`
into the build (`frontend/src/errorMonitoring.js`, lazy-loaded, same no-op
default) since Vite env vars are compiled in, not read at Cloud Run runtime.

**Activation analytics (PostHog Cloud EU) — wired, but withheld: leave both
variables out of `frontend/.env.local` for now.** Like `VITE_SENTRY_DSN`,
`VITE_POSTHOG_KEY` and `VITE_POSTHOG_HOST` (must be exactly
`https://eu.i.posthog.com`) are Vite build-time variables baked into the
frontend bundle by `npm run build:cloud`
(`frontend/src/analytics/AnalyticsProvider.jsx`'s `defaultAdapterFactory`) —
setting or changing a Cloud Run *service's* runtime `--set-env-vars` has no
effect on them at all, since Vite has already compiled them into static JS
by the time the container starts; they can only be changed by rebuilding
and redeploying the image. The `Dockerfile` accepts both as build args
(default empty) and the build command below reads them from
`frontend/.env.local`; **while they are absent from that file the build is a
no-op for PostHog. Do not add them to that file yet**: per `docs/compliance/data-processing-inventory.md`'s analytics
baseline and `docs/operations/posthog-activation-analytics.md`'s production
blocker, both must stay unset in every deployed environment until the
public privacy notice/subprocessor disclosure for PostHog Cloud EU has
received qualified Czech/EU legal review and is published. Leaving them
unset is the current, correct state — `AnalyticsProvider.jsx` falls back to
a no-op adapter whenever the key is absent, so the consent banner still
renders but nothing is ever sent.

The command prints a **Service URL** (`https://portfyl-….a.run.app`) when
done.

**Broker integrations (optional secrets).** Both are read at runtime, so add
them after the first deploy with `--update-secrets`; never commit or log the
values.

- `PORTFYL_ETORO_APP_KEY`: Portfyl's own eToro Public API app key
  (`backend/routers/etoro.py`). Users still paste their personal Read key in
  Settings; this key identifies Portfyl to eToro. Unset, `/api/broker/etoro/*`
  reports "not configured" (status) and 503 (connect/sync); nothing else breaks.
- `OPENFIGI_API_KEY`: raises the OpenFIGI rate limit for ISIN → ticker lookups
  in broker imports (`backend/importers/openfigi.py`). Unset, imports still work
  on the anonymous limit; when OpenFIGI throttles or is down, the import
  preview returns 503 and the user retries later.
- `PORTFYL_DAILY_CAP_ALPHAVANTAGE` (default 25), `PORTFYL_DAILY_CAP_OPENFIGI`
  (default 2000), `PORTFYL_DAILY_CAP_FMP` (default 250): optional daily call
  caps for paid market-data APIs (`backend/provider_budget.py`; `0` blocks the
  provider, an invalid value falls back to the default). Shared across
  instances through `rate_limit_buckets`, fails closed. Raise the AlphaVantage
  cap together with any paid plan. See `docs/operations/provider-daily-caps.md`.
  `PORTFYL_WORKSPACE_DAILY_CAP_ALPHAVANTAGE` (5), `..._OPENFIGI` (200) and
  `..._FMP` (25) are the same caps per workspace, optional, cloud only: one
  tenant cannot burn the shared quota.
- `PORTFYL_IMPORT_FX_BUDGET_SECONDS` (default 15) and
  `PORTFYL_OPENFIGI_REQUEST_BUDGET_SECONDS` (default 25): wall-clock bounds of
  the Yahoo FX lookup and of all OpenFIGI lookups inside one file-import
  request; past them the import continues without the rates (the hourly
  `broker_backfill` job fills them, `PORTFYL_FX_BACKFILL_MAX_PAIRS` default 200
  per workspace and `PORTFYL_FX_BACKFILL_BUDGET_SECONDS` default 60 per run) or
  fails with "try again" and keeps what it learned. All optional.
  `/health` also reports a `checks.providers` block (Yahoo, Brevo, Stripe,
  Firebase: status only, no outbound call).

```powershell
gcloud secrets create portfyl-etoro-app-key --replication-policy=automatic
gcloud secrets versions add portfyl-etoro-app-key --data-file=- # paste the key, then Ctrl+Z, Enter
gcloud secrets add-iam-policy-binding portfyl-etoro-app-key --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud run services update $SERVICE --region $REGION --update-secrets="PORTFYL_ETORO_APP_KEY=portfyl-etoro-app-key:latest"
# Same pattern for OpenFIGI: secret portfyl-openfigi-api-key -> OPENFIGI_API_KEY.
```

## 7. Verify

Open the Service URL → register or sign in with Firebase → the dashboard
should load. Check Cloud Run logs for the `assert_alembic_head` startup line
if anything 500s immediately — that means step 5 didn't run against the
same database this service is now pointed at.

**Rate limiting deployment acceptance** (per the rate limiting spec):
- A direct request to the printed Cloud Run URL (bypassing Cloudflare) to
  any `/api/*` path must get 403 `untrusted_edge`, even when the request
  forges `CF-Connecting-IP` and/or `X-Forwarded-For` headers — the origin
  must never be reachable without Cloudflare's injected
  `X-Portfyl-Edge-Token`.
- The same request through the normal Cloudflare hostname (portfyl.com)
  must reach the API, and two requests with distinct real client IPs must
  not share a bucket (confirm via two different networks, or Cloudflare's
  own IP for a WARP/VPN client vs. a plain connection).
- After running `portfyl-rate-limit-cleanup` at least once (see section 9),
  `/health`'s `checks.scheduler.jobs.rate_limit_cleanup` must read `"ok"`
  with a recent `last_success_at`; leaving it un-run for over two hours
  must flip it to `"stale"` and `checks.scheduler.status` to `"degraded"`.
- Before flipping enforcement on for real traffic, run the spec's
  production-shaped load test (20 concurrent distinct-IP clients, a
  30-request burst behind one shared IP, concurrent requests against one
  workspace) and confirm every numeric gate in the spec's "Observability
  and rollout" section — this is an operational validation step, not
  something any automated test in this repo can substitute for.

## 8. Cost guards (one-time, recommended)

**Small budget alert** — via `gcloud` (or the console: Budgets & alerts →
Create budget → scope to this project → alert thresholds 50/90/100%):

```powershell
gcloud services enable billingbudgets.googleapis.com --project=$PROJECT_ID
gcloud billing accounts describe BILLING_ACCOUNT_ID --format="value(currencyCode)"   # budget-amount's currency MUST match this
gcloud billing budgets create --billing-account=BILLING_ACCOUNT_ID --display-name="Portfyl cloud budget alert" --budget-amount=25CZK --filter-projects="projects/$PROJECT_ID" --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0
```

`--budget-amount`'s currency must exactly match the billing account's own
currency (`billingbudgets.googleapis.com` rejects a mismatch with a generic
`INVALID_ARGUMENT`, no mention of currency in the error) — check with the
`describe` command above before picking an amount; a CZK-currency billing
account cannot take a `USD` budget.

**Artifact Registry — preserve deployable and rollback images**:

`deploy/ar-cleanup-policy.json` retains the five most recent versions, all
versions younger than seven days, and versions tagged with `production` or
`rollback` prefixes. Keep policies override deletion. The previous keep-one
policy left the running revision's source image unavailable on 2026-09-09.
After a successful deployment, tag its exact digest `production`; before
moving that tag on a later deployment, tag the previous production digest
`rollback`. Deploy using immutable digests and keep both tags current.

Use the **registry's region**, which may differ from the Cloud Run region
(current registry: `europe-west3`; service: `europe-west1`).

```powershell
gcloud artifacts repositories set-cleanup-policies cloud-run-source-deploy --project=$PROJECT_ID --location=$REGION --policy=deploy/ar-cleanup-policy.json --no-dry-run
```

`--dry-run` (and `--no-dry-run`) is a **persistent setting on the
repository**, not a one-time preview flag — omitting it entirely leaves
whatever dry-run state was last set (verified: a prior `--dry-run` call
stays in effect on every later call, including ones that only pass
`--policy`, until you explicitly pass `--no-dry-run`). Preview first with
`--dry-run --policy=...`, then apply for real with `--no-dry-run` (the
policy from the last `--policy=...` call stays applied either way).

## 9. Cloud Scheduler jobs (background work)

Cloud Run scales this service to multiple instances (step 6's
`--max-instances`); `backend/main.py` only runs its in-process
alerts/autosync/dividends pollers in the **local** edition (always
single-instance) for exactly that reason — an in-process timer here would
fire redundantly on every instance. `PORTFYL_EDITION=cloud` instead mounts
`backend/routers/internal_jobs.py`'s `/internal/jobs/{alerts,autosync,
dividends}` endpoints, which Cloud Scheduler calls on a cron schedule; a
Postgres advisory lock inside each endpoint makes an overlapping second
call a safe no-op instead of a duplicate run (see
`docs/superpowers/plans/2026-09-04-portfyl-secrets-jobs.md` Task 5).

A dedicated service account, `roles/run.invoker` only — it never touches
Secret Manager or the database directly, unlike `portfyl-runtime`/
`portfyl-migrator`:

```powershell
gcloud iam service-accounts create portfyl-scheduler --display-name="Portfyl Cloud Scheduler caller"
gcloud run services add-iam-policy-binding $SERVICE --region=$REGION --member="serviceAccount:portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/run.invoker"
```

Give the running service its own identity (`PORTFYL_SERVICE_URL`) and the
expected caller identity (`PORTFYL_SCHEDULER_SERVICE_ACCOUNT`) so
`verify_scheduler_token` can check both the OIDC token's audience and its
`email` claim — redeploy step 6's command with these two vars added to
`--set-env-vars` once you know the Service URL it printed:

```powershell
gcloud run services update $SERVICE --region=$REGION --update-env-vars="PORTFYL_SERVICE_URL=https://portfyl-xxxxx.a.run.app,PORTFYL_SCHEDULER_SERVICE_ACCOUNT=portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com"
```

Use `--update-env-vars` here: `--set-env-vars` replaces the whole environment
map and would remove the KMS settings from step 6.

Then create the seven scheduler jobs. Cron expressions mirror today's
poller intervals except autosync: the old 60-second in-process heartbeat
only existed so `jobs.sync_due()` could catch a due schedule within a
minute — Cloud Scheduler's minimum useful resolution is coarser than that
and `sync_due()` already gates the real work, so an hourly trigger is
enough to catch every configured per-workspace daily-time/interval
schedule promptly without the wasted invocations a 1-minute cron would
cost. `portfyl-broker-backfill` is the exception -- it drains T212
`BrokerSyncRun` history backfills (docs/superpowers/plans/2026-09-20-t212-snapshot-first-sync.md,
Task 3), independent of auto_sync/schedule. Since 2026-10-27 it runs hourly
like the rest: a 1-minute cron kept the Neon compute awake around the clock
and exhausted the free 100 CU-hour quota (a freshly connected account's
history now waits up to an hour between steps). `alerts` runs hourly for the
same reason:

```powershell
gcloud scheduler jobs create http portfyl-alerts --location=$REGION --schedule="0 * * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/alerts" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-autosync --location=$REGION --schedule="0 * * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/autosync" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-dividends --location=$REGION --schedule="0 */12 * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/dividends" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-rate-limit-cleanup --location=$REGION --schedule="0 * * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/rate_limit_cleanup" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-account-deletion-cleanup --location=$REGION --schedule="17 3 * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/account_deletion_cleanup" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-broker-backfill --location=$REGION --schedule="0 * * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/broker_backfill" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

gcloud scheduler jobs create http portfyl-billing-reconcile --location=$REGION --schedule="43 4 * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/billing_reconcile" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s

# Optional, off until PORTFYL_CONSISTENCY_CHECK=1 (see "Daily consistency check" below).
gcloud scheduler jobs create http portfyl-consistency-check --location=$REGION --schedule="37 5 * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/consistency_check" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s
```

### Lifecycle e-mails (`lifecycle_emails`)

Optional tips and reminders (`welcome_tips`, `import_nudge`, `trial_ending`;
`backend/lifecycle_emails.py`, plan `2026-12-10-portfyl-w10-lifecycle-emails`),
sent only to users with `email_preferences.lifecycle_emails = true`. Daily at
08:11 UTC, endpoint `POST /internal/jobs/lifecycle_emails`:

```
gcloud scheduler jobs create http portfyl-lifecycle-emails --location=$REGION --schedule="11 8 * * *" --uri="https://portfyl-xxxxx.a.run.app/internal/jobs/lifecycle_emails" --http-method=POST --oidc-service-account-email="portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-xxxxx.a.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s
```

| Variable | Meaning |
|---|---|
| `PORTFYL_LIFECYCLE_EMAILS_ENABLED` | `1` switches sending on. Default off: the job does nothing (0 events, one log line) and `/health` does not expect its heartbeat. |
| `PORTFYL_LIFECYCLE_EMAILS_MAX_PER_RUN` | Cap on e-mails per run, default 200. |

It needs the mailer (`PORTFYL_BREVO_API_KEY`, `PORTFYL_EMAIL_APP_URL`) and the
existing `PORTFYL_ACCOUNT_FINGERPRINT_KEY`, which signs the unsubscribe links.
Do not rotate that key: links in e-mails already sent would stop working.
If every send of a run fails, the job raises and keeps its heartbeat stale.

### Daily consistency check (`consistency_check`)

A read-only job (`backend/consistency_check.py`, endpoint
`POST /internal/jobs/consistency_check`, daily 05:37 UTC) that compares, per
workspace and portfolio, sums that must agree: the open shares of the
transaction ledger against the broker's position snapshot, the cash balance the
ledger implies against the broker's cash snapshot, and oversells inside the
ledger (a sell larger than the position, which points at a lost or doubled
row). It writes nothing and repairs nothing. It needs no table and no
migration: its heartbeat is the existing `job_runs` row.

Tolerances (documented in the module, change both together): positions
`0.0001` shares (the holdings epsilon); cash `max(1.00, 1 % of the broker
balance)` in the account currency. A portfolio is compared only when its
broker snapshot is fresh (positions 25 h, the balance today or yesterday) and
the latest history run of its connection is `completed`; cash is compared only
for a ledger that has deposit/withdrawal rows. Otherwise it is skipped, never
flagged.

What it reports: one `WARNING` log line per workspace with a finding,
`consistency_check_mismatch workspace=<workspace public id> portfolios=N
flagged_portfolios=N position_mismatches=N cash_mismatches=N
negative_positions=N`. Counts and the workspace public id only: no ticker,
amount, name or e-mail. The job's response lists the same counts.

How a failure shows: if any workspace cannot be checked, the pass logs
`consistency_check_failed workspace=<public id> error_type=<class>` at `ERROR`,
raises, answers HTTP 500 (Scheduler retries, the "scheduler execution error"
alert fires) and does **not** record the heartbeat, so `/health` reports
`consistency_check: stale` and the scheduler subsystem `degraded`.

Rollout order (the flag keeps `/health` green until you are ready):
1. Deploy the code. Nothing changes: the endpoint answers
   `{"job":"consistency_check","skipped":"disabled"}` and `/health` does not
   list the job.
2. Create the Scheduler job above (the command is safe while the flag is off).
3. Set `PORTFYL_CONSISTENCY_CHECK=1` on the service (`gcloud run services
   update $SERVICE --region=$REGION --update-env-vars=PORTFYL_CONSISTENCY_CHECK=1`)
   and run the job once: `gcloud scheduler jobs run portfyl-consistency-check
   --location=$REGION`. `/health` then lists `consistency_check` (limit 26 h);
   the first run must put a fresh `last_success_at` there. Until that first run,
   `/health` shows `missing` for it, so run it right after setting the flag.
4. Read the first findings in Cloud Run logs (filter
   `jsonPayload.message:"consistency_check_mismatch"` or the text equivalent)
   before relying on the alert: a Trading 212 cash figure that includes pies or
   reserved orders can legitimately differ from the ledger, and the tolerance
   may need to be widened.

Alerts: two log-based Cloud Monitoring policies, "Portfyl consistency check
mismatch" (the `consistency_check_mismatch` warning) and "Portfyl consistency
check failed" (the `consistency_check_failed` error), are defined in
`deploy/monitoring-policies.json`, built like "Portfyl billing sync
quarantined". Each extracts the `workspace` public id as a label (the failed
one also `error_type`) and says in its documentation what to inspect: the
workspace's logs and the affected portfolio's transactions against the latest
broker snapshot and import/sync run. Never paste raw portfolio data (tickers,
amounts, names, e-mails) into an incident or ticket, only the workspace public
id and the counts. A defined policy is not an applied one: apply them like the
other policies (see `docs/operations/scheduler-monitoring.md`: substitute the
operator notification channel resource name for `__NOTIFICATION_CHANNEL__`, then
submit each of the two policies to the Monitoring API, for example `gcloud alpha
monitoring policies create --policy-from-file=<substituted policy file>` per
policy). The scheduler schedule is recorded in `deploy/operations.json`
(`consistency_check`, `37 5 * * *`).

Verify: `gcloud scheduler jobs run portfyl-alerts --location=$REGION` should
return success and produce an `alerts pass: N event(s)` (or nothing, if
there was nothing to do) line in Cloud Run logs tagged with a `job-alerts-…`
correlation id; a bare `curl -X POST` to the same URL with no token must
get 401. For the overlap drill, deliberately hold the job's advisory lock from
a second direct PostgreSQL session while invoking the endpoint; the response
must be `{"job":"alerts","skipped":"already running"}` and Cloud Run must log
`alerts: skipped, already running`. Two merely rapid triggers are not a
deterministic test when an empty job completes in milliseconds.
For `portfyl-rate-limit-cleanup`, `gcloud scheduler jobs run
portfyl-rate-limit-cleanup --location=$REGION` should log a
`rate_limit_cleanup pass: 1 event(s)` line (or nothing, if nothing was
expired) tagged with a `job-rate_limit_cleanup-…` correlation id, and the
same overlap drill must produce
`{"job":"rate_limit_cleanup","skipped":"already running"}`.
Before enabling `portfyl-account-deletion-cleanup`, inspect production for due
requests without mutating them and test the purge state machine on disposable
fixtures. Its first forced run must report a healthy heartbeat in `/health`;
never infer completion from Scheduler's run acknowledgement alone.
The same daily job also removes *unfinished registrations*: a pending Terms
acceptance (`terms_acceptances` row with `user_id` NULL, written at e-mail
sign-up before the address is verified) that was never linked to a Portfyl
user is deleted once it is older than 14 days
(`legal_acceptance.PENDING_ACCEPTANCE_MAX_AGE_DAYS`; the Privacy Policy states
this period, so change both together). It needs no Scheduler entry of its own,
no migration and no env flag, logs `terms_acceptance_pending_purge deleted=N`,
and never touches a row linked to a user. The Firebase identity of such an
unverified registration is removed by a separate step of the same daily job,
described next.

#### Four retention steps in the daily job (migration 0034)

The same `account_deletion_cleanup` job now also does four small clean-ups.
Each runs on its own, so one failing never stops the others or fails the job;
a failure shows in the log by error class only.

1. **Stripe receipts.** Finished webhook receipts (`stripe_events` with status
   `processed` or `ignored`) older than 180 days are deleted. Open or failed
   ones are never touched.
2. **Audit User-Agent.** The browser/OS label is removed from audit-log rows
   older than 90 days. The audit event itself (who, what, when) stays.
3. **Beta invites.** A finished invitation (`beta_invites` revoked, expired
   unused, or accepted by someone whose account no longer exists) is deleted
   90 days after it ended. An open invitation, and the accepted invitation of
   someone who still has an account, is never deleted, because the cloud login
   checks it on every sign-in.
4. **Unverified Firebase accounts.** Firebase accounts whose e-mail was never
   confirmed, that are older than 14 days, have not signed in during those 14
   days and have no Portfyl user are deleted (cloud edition only). This step
   obeys `PORTFYL_FIREBASE_UNVERIFIED_CLEANUP`:
   - `dry_run` (the default when unset): counts only, deletes nothing;
   - `on`: really deletes (at most 500 per run);
   - `off`: skips the step.

   Start with the default. After the first deploy read the log line
   `retention_expiry ... firebase_unverified_eligible=N` (and
   `firebase_unverified_cleanup listed=... eligible=...`); if N looks like
   the abandoned sign-ups you expect, set the variable to `on`
   (`gcloud run services update $SERVICE --region=$REGION --update-env-vars=PORTFYL_FIREBASE_UNVERIFIED_CLEANUP=on`).
   A misspelt value counts as `dry_run`. Logs carry counts only, never uids or
   e-mail addresses.

**Order of work:** migration `0034_retention_grants` must run **before** the
service deploy, via the migration Job in step 5. It only adds two database
rights for the runtime role (delete on `stripe_events`, update of the
`metadata` column of `audit_logs`) and is safe while older instances still
serve. The new service version refuses to start until the database is at
this revision, so skipping the migration shows up at once, not as a silent
failure.

Deleting an account (its last workspace) also deletes the user's private-beta
invite row (`beta_invites`, matched by e-mail). Other invites are not purged by
age: that retention is still an open owner decision.
For `portfyl-broker-backfill`, connect a disposable T212 demo account and
confirm `gcloud scheduler jobs run portfyl-broker-backfill --location=$REGION`
logs a `broker_backfill pass: N event(s)` line tagged with a
`job-broker_backfill-…` correlation id once a `BrokerSyncRun` exists (created
by a `POST /api/broker/trading212/sync` call, not by this job), and that
`GET /api/broker/trading212/history-status` eventually reports
`"state": "completed"` across several ticks without the browser staying open.

### Immediate broker backfill (Cloud Tasks)

`portfyl-broker-backfill` runs only hourly (a minutely job kept Neon awake
and exhausted its quota, 2026-10-19). So a Trading 212 history import does not
wait for it, `backend/backfill_trigger.py` enqueues a Cloud Tasks task to the
same `/internal/jobs/broker_backfill` endpoint, with the same
`portfyl-scheduler` OIDC identity: right after `POST /api/broker/trading212/sync`
or `/history/retry` creates a run, and after every pass that leaves a run
unfinished (at its rate-limit reset, at least 20 s later). The chain stops
when no run is open; the hourly job is the safety net. Without
`PORTFYL_BACKFILL_TASKS_QUEUE` the trigger is a no-op.

```
gcloud services enable cloudtasks.googleapis.com
gcloud tasks queues create portfyl-backfill --location=$REGION --max-concurrent-dispatches=1 --max-dispatches-per-second=1 --max-attempts=3 --min-backoff=30s --max-backoff=300s
# The runtime SA enqueues, and may mint the scheduler SA's OIDC token for the task.
gcloud tasks queues add-iam-policy-binding portfyl-backfill --location=$REGION --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/cloudtasks.enqueuer"
gcloud iam service-accounts add-iam-policy-binding "portfyl-scheduler@$PROJECT_ID.iam.gserviceaccount.com" --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/iam.serviceAccountUser"
gcloud run services update $SERVICE --region=$REGION --update-env-vars="PORTFYL_BACKFILL_TASKS_QUEUE=projects/$PROJECT_ID/locations/$REGION/queues/portfyl-backfill"
```

Verify: press Sync on a connected T212 portfolio; within seconds Cloud Run
logs `POST /internal/jobs/broker_backfill` from a Cloud Tasks caller and the
history-status card starts counting loaded orders.

---

## Off-site database backup (daily pg_dump to Cloud Storage)

Prepared, not active until you run it once. A Cloud Run Job `portfyl-offsite-backup`
(official `postgres:18-alpine` image) dumps Neon every day at 04:05 UTC into a private
EU bucket; dumps are deleted after about 6 days (self-pruning plus a 6-day lifecycle
rule, soft delete off) to keep the "erased data leaves backups within 7 days" promise.
It runs as its own service account `portfyl-backup` (read one secret, write one bucket)
and uses the migration owner secret `portfyl-migration-database-url`.

```powershell
.\deploy\setup-offsite-backup.ps1 -ProjectId $PROJECT_ID -WhatIf   # look first, changes nothing
.\deploy\setup-offsite-backup.ps1 -ProjectId $PROJECT_ID           # idempotent; runs the job once before scheduling
```

Everything else (what a run does, retention, alert policy "Portfyl off-site backup
failed", restore drill, the limit for erasures after the newest dump) is in
`docs/operations/offsite-backup.md`. Pre-launch check: CHECK.md 7.11.

## Routine redeploy (current production layout)

Since 2026-10-11 production is the `portfyl` service in project
**`portfyl-prod-f6shqb`**, region **europe-west1**, behind
`app.portfyl.com` (Cloudflare Worker + Access). Images live in that
project's `europe-west1 .../cloud-run-source-deploy` Artifact Registry
repository, tagged with the short commit SHA; there is no `:latest`, so the
step 5 and step 6 commands above do not apply to a redeploy. Firebase Auth
and the KMS key stay in the old project `portfyl-cloud-fstxby`
(cross-project IAM); do not deploy anything to that project.

Build from a clean `git archive` of `main`, not the working tree. The four
`VITE_FIREBASE_*` values are compiled into the SPA at build time and
`.dockerignore` excludes `.env*`, so they must be passed as build args (an
image built without them serves a login page that cannot sign anyone in).
Use the same image digest for the migration Job and the service; existing
secrets and env vars persist because no `--set-*` flags are passed. Set the
gcloud configuration per shell, never with
`gcloud config configurations activate` (other sessions share the default
configuration, which still points at the old project):

```powershell
$env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"
$PROJECT = "portfyl-prod-f6shqb"; $REGION = "europe-west1"
$SHA = git rev-parse --short main
$REPO = "$REGION-docker.pkg.dev/$PROJECT/cloud-run-source-deploy/portfyl"
$SRC = Join-Path $env:TEMP "portfyl-build-$SHA"
New-Item -ItemType Directory -Force $SRC | Out-Null
# Windows PowerShell 5.1 pipes native output as text and corrupts a tar stream,
# so write the archive to a file instead of piping `git archive | tar`.
git archive --format=tar -o "$SRC.tar" main
tar -x -f "$SRC.tar" -C $SRC
Remove-Item "$SRC.tar"
$fb = @{}
Get-Content frontend/.env.local | Where-Object { $_ -match '^(VITE_(?:(?:FIREBASE|POSTHOG|GOOGLE|TURNSTILE)_\w+|PUBLIC_SIGNUP))=(.*)$' } | ForEach-Object { $fb[$Matches[1]] = $Matches[2].Trim().Trim('"') }
# A missing flag silently builds Google sign-in off; prod has it on, so require an explicit true/false.
if ($fb.VITE_FIREBASE_GOOGLE_SIGN_IN -notin @("true", "false")) { throw "frontend/.env.local needs VITE_FIREBASE_GOOGLE_SIGN_IN=true (or =false to turn Google sign-in off)" }
# Without the client ID the button is hidden even when the flag is true.
if ($fb.VITE_FIREBASE_GOOGLE_SIGN_IN -eq "true" -and -not $fb.VITE_GOOGLE_OAUTH_CLIENT_ID) { throw "frontend/.env.local needs VITE_GOOGLE_OAUTH_CLIENT_ID (see 'Google sign-in' in deploy/cloudrun.md)" }
@"
steps:
- name: gcr.io/cloud-builders/docker
  args: ['build', '-t', '${REPO}:$SHA',
         '--build-arg', 'VITE_FIREBASE_API_KEY=$($fb.VITE_FIREBASE_API_KEY)',
         '--build-arg', 'VITE_FIREBASE_AUTH_DOMAIN=$($fb.VITE_FIREBASE_AUTH_DOMAIN)',
         '--build-arg', 'VITE_FIREBASE_PROJECT_ID=$($fb.VITE_FIREBASE_PROJECT_ID)',
         '--build-arg', 'VITE_FIREBASE_APP_ID=$($fb.VITE_FIREBASE_APP_ID)',
         '--build-arg', 'VITE_FIREBASE_GOOGLE_SIGN_IN=$($fb.VITE_FIREBASE_GOOGLE_SIGN_IN)',
         '--build-arg', 'VITE_GOOGLE_OAUTH_CLIENT_ID=$($fb.VITE_GOOGLE_OAUTH_CLIENT_ID)',
         '--build-arg', 'VITE_TURNSTILE_SITE_KEY=$($fb.VITE_TURNSTILE_SITE_KEY)',
         '--build-arg', 'VITE_POSTHOG_KEY=$($fb.VITE_POSTHOG_KEY)',
         '--build-arg', 'VITE_POSTHOG_HOST=$($fb.VITE_POSTHOG_HOST)',
         '--build-arg', 'VITE_PUBLIC_SIGNUP=$($fb.VITE_PUBLIC_SIGNUP)',
         '.']
images: ['${REPO}:$SHA']
"@ | Set-Content -Encoding ascii (Join-Path $SRC "cloudbuild.yaml")
# cmd /c: gcloud streams build logs to stderr, which PowerShell would treat as an error.
cmd /c "gcloud builds submit --region=$REGION --project=$PROJECT --config=$SRC\cloudbuild.yaml $SRC"
$DIGEST = gcloud artifacts docker images describe "${REPO}:$SHA" --project $PROJECT --format "value(image_summary.digest)"
$IMAGE = "${REPO}@$DIGEST"
.\deploy\run-migrations.ps1 -ProjectId $PROJECT -Region $REGION -Image $IMAGE -ServiceAccount "portfyl-migrator@$PROJECT.iam.gserviceaccount.com" -DatabaseUrlSecret "portfyl-migration-database-url"
gcloud run deploy portfyl --image $IMAGE --region $REGION --project $PROJECT --quiet
```

Stop if the build or the migration Job fails. `app.portfyl.com` sits behind
Cloudflare Access and the `run.app` URL answers 403 without the edge token,
so verify a deploy by logging in through `app.portfyl.com` and by reading
the new revision's Cloud Run logs, not with an anonymous `curl`.

### Google sign-in

"Continue with Google" is off unless the image is built with
`VITE_FIREBASE_GOOGLE_SIGN_IN=true` and `VITE_GOOGLE_OAUTH_CLIENT_ID`. The
redeploy above passes whatever `frontend/.env.local` holds and stops if either
line is missing, so the button can no longer disappear by accident. Prod has
had it on since 2026-10-13. See
`docs/superpowers/plans/2026-10-12-portfyl-google-sign-in.md`.

Since 2026-11-14 the button opens Google's own popup (Google Identity
Services) straight on `accounts.google.com`, and Firebase then exchanges
Google's access token for the Firebase user. Firebase's `signInWithPopup` is
not used: it showed a blank `portfyl-cloud-fstxby.firebaseapp.com/__/auth/handler`
window first and made Google name that host as the app. To turn it on:

1. Check that the Firebase console prerequisites are in place in
   `portfyl-cloud-fstxby` (plan T0):
   - the Google provider is enabled;
   - `app.portfyl.com` is an Authorized domain;
   - "one account per e-mail address" is on;
   - the OAuth consent screen is configured;
   - every private tester is a consent-screen Test user, in addition to
     Cloudflare Access and `beta_invites`.
2. In the Google Cloud console of `portfyl-cloud-fstxby` (APIs & Services →
   Credentials → "Web client (auto created by Google Service)"), add every
   origin that shows the button to **Authorized JavaScript origins**:
   `https://app.portfyl.com` and, for local dev, `http://localhost:5173`. An
   origin that is missing makes Google's popup show `origin_mismatch`. That
   client's ID (public, ends with `.apps.googleusercontent.com`) is the value
   of `VITE_GOOGLE_OAUTH_CLIENT_ID`; it must be the client the Firebase Google
   provider is configured with.
3. One time only, switch on the CSP sources Google's popup needs
   (`https://accounts.google.com/gsi/`). Any valid hostname in this variable
   turns them on; the value itself is no longer put into the policy:
   ```powershell
   gcloud run services update portfyl --region $REGION --project $PROJECT --update-env-vars="PORTFYL_FIREBASE_AUTH_DOMAIN=portfyl-cloud-fstxby.firebaseapp.com"
   ```
4. Add `VITE_FIREBASE_GOOGLE_SIGN_IN=true` and
   `VITE_GOOGLE_OAUTH_CLIENT_ID=<client id>` to `frontend/.env.local`. The same
   lines also enable the button in local dev. Then run the routine redeploy.
5. On `app.portfyl.com`, sign in with Google and check the browser console:
   there must be no Content-Security-Policy violations, and the popup must
   open directly on `accounts.google.com`.

To roll back, remove the line or set it to `false` and redeploy. No data
changes are involved. Leaving `PORTFYL_FIREBASE_AUTH_DOMAIN` set is harmless.

### E-mail action links

The links in Firebase's e-mails (verify e-mail, reset password, undo an e-mail
change) open Portfyl's own page, `frontend/src/pages/AuthAction.jsx` at
`/auth/action`, instead of Firebase's generic page on
`portfyl-cloud-fstxby.firebaseapp.com/__/auth/action`. The page applies the
code, then replaces the long address in the address bar with `/auth/action`.
It takes its parameters from the URL fragment (`/auth/action#mode=…`, the form
Portfyl's own e-mails use, see the next section) or, when the fragment holds
none, from the query (`/auth/action?mode=…`, the form Firebase's e-mails use).

The project has one action URL for all e-mails, dev included. Switch it
**only after** a deploy that contains `/auth/action` is live **and** the
Cloudflare Access bypass below is in place, or every link breaks until it is:

1. Run the routine redeploy and open
   `https://app.portfyl.com/auth/action?mode=verifyEmail&oobCode=x` in a
   browser with no Access session: it must show Portfyl's "This link didn't
   work" page (verified anonymously on 2026-11-15). The fragment form,
   `https://app.portfyl.com/auth/action#mode=verifyEmail&oobCode=x`, must show
   the same page.
2. **Cloudflare Access bypass** (done 2026-11-15). `app.portfyl.com` is
   covered by the Access application `Portfyl private beta`, so a person who
   opens the e-mail link on a phone without an Access session would be sent to
   the Cloudflare login. A second, more specific self-hosted application,
   `Portfyl public auth action` (`c8492312-38ef-45b2-a015-2ac6a9672db3`, policy
   `e8e5aef0-d53a-44d9-bf25-5ff48db90164`, decision **Bypass**, include
   Everyone), covers only these paths on `app.portfyl.com`:
   `/auth/action`, `/assets/*`, `/theme-init.js`, `/portfyl-mark.svg`,
   `/logo.png`. They are the page itself plus every static file it loads (the
   SPA shell, its hashed JS/CSS/font chunks under `/assets/`, the theme script,
   the logo). `/api/*`, `/`, `/login`, `/register` and everything else stay
   behind the private-beta Access application (checked anonymously: `/`,
   `/register`, `/api/auth/me`, `/favicon.ico` all still `302` to Access). The
   page does call `/api/auth/me` on boot; anonymously that is redirected, the
   call fails, and `AuthAction` renders regardless (it is mounted before the
   auth checks). `/assets/*` makes the public JS bundle readable without
   Access; it contains no secrets (same files the cloud SPA serves to every
   visitor). If a new root file becomes necessary for the page, add its path to
   this application; keep it to the minimum.
3. Firebase console → Authentication → Templates → any template → pencil →
   **Customize action URL** → `https://app.portfyl.com/auth/action` → Save.
   This must be done in the console: the Identity Toolkit API
   (`PATCH …/admin/v2/projects/portfyl-cloud-fstxby/config` with
   `updateMask=notification.sendEmail.callbackUri`) answers
   `400 EMAIL_TEMPLATE_UPDATE_NOT_ALLOWED` for this project, the same as for
   template subject/body (checked 2026-11-15; config was left unchanged).
   The current value is
   `https://portfyl-cloud-fstxby.firebaseapp.com/__/auth/action`.
4. Register a test account and click the e-mail link, ideally from a device
   with no Access session: Portfyl's "Your e-mail is verified" page must show.

To roll back the action URL, set it back to
`https://portfyl-cloud-fstxby.firebaseapp.com/__/auth/action` in the same
console field. To roll back the bypass, delete the Access application
`Portfyl public auth action` (Zero Trust → Access → Applications, or
`DELETE /accounts/3916fe593a206440d1e59cc339abff7f/access/apps/c8492312-38ef-45b2-a015-2ac6a9672db3`);
the `Portfyl private beta` application is untouched and covers the whole host
again. Delete the bypass only after the action URL is back on Firebase's page,
or links opened without an Access session break.

Firebase lets this project change only the sender name of these e-mails
(set to `Portfyl`), not their subject or text
(`EMAIL_TEMPLATE_UPDATE_NOT_ALLOWED`). That is why Portfyl sends the branded,
translated e-mail with a button itself (next section); Firebase's plain e-mail
is now only the fallback, and it is the reason the action URL switch above is
still worth doing.

### Portfyl e-mails

The verification and password-reset e-mails are written and sent by the
backend (`backend/emails/`, endpoints in `backend/routers/auth_email.py`):
the Admin SDK issues the one-time code, Portfyl builds its own
`/auth/action` link from it (parameters in the URL fragment,
`/auth/action#mode=…&oobCode=…`, which a browser never sends to a server, so
the code stays out of request logs), renders the e-mail in the user's app language
(9 languages, copy in `backend/emails/catalog.py` and `locales/`) and posts it
to Brevo's HTTP API from `Portfyl <noreply@mail.portfyl.com>`. The frontend
asks the backend first and falls back to Firebase's own e-mail on any failure
except `429`. Design:
`docs/superpowers/specs/2026-11-15-portfyl-own-emails-design.md`.

**Order.** The routine redeploy passes no `--set-*` flags, and the code
refuses to start in the cloud edition without every `RATE_LIMIT_*` value. So
the four `RATE_LIMIT_AUTH_EMAIL_*` values must be on the service **before or
with** the first revision that contains this code; a revision deployed without
them does not start (Cloud Run keeps serving the previous one, but nothing new
ships). `/auth/action` (the section above, including the Cloudflare Access
bypass) must be live before any Portfyl-built link is sent.

**Secret.** `portfyl-brevo-api-key` in `portfyl-prod-f6shqb` holds the Brevo
v3 API key (`xkeysib-…`); it was created on 2026-11-15 and `portfyl-runtime`
can read it. It is not the SMTP key Firebase uses, and it has no scopes: treat
it as full access to the Brevo account, keep it in Secret Manager only, rotate
it if it is ever exposed. In a new project:

```powershell
gcloud secrets create portfyl-brevo-api-key --replication-policy=automatic
gcloud secrets versions add portfyl-brevo-api-key --data-file=- # paste the Brevo v3 API key, then Ctrl+Z, Enter
gcloud secrets add-iam-policy-binding portfyl-brevo-api-key --member "serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role roles/secretmanager.secretAccessor
```

**One-off update of the running service** (run it before the routine redeploy
that ships the code; it makes a new revision of the current image, which
ignores settings it does not know):

```powershell
gcloud run services update $SERVICE --region $REGION --update-secrets="PORTFYL_BREVO_API_KEY=portfyl-brevo-api-key:latest" --update-env-vars="RATE_LIMIT_AUTH_EMAIL_LIMIT=10,RATE_LIMIT_AUTH_EMAIL_WINDOW_SECONDS=600,RATE_LIMIT_AUTH_EMAIL_TARGET_LIMIT=3,RATE_LIMIT_AUTH_EMAIL_TARGET_WINDOW_SECONDS=900,PORTFYL_EMAIL_APP_URL=https://app.portfyl.com"
```

In production `$SERVICE` is `portfyl` and `$REGION` is `europe-west1`; add
`--project portfyl-prod-f6shqb` and set the gcloud configuration per shell as
in the routine redeploy.

| Setting | Value | Notes |
|---|---|---|
| `PORTFYL_BREVO_API_KEY` | secret `portfyl-brevo-api-key` | no key = mailer off |
| `PORTFYL_EMAIL_APP_URL` | `https://app.portfyl.com` | origin of the links in the e-mails; must be `https` in the cloud edition, or the mailer stays off. Not billing's `PORTFYL_APP_URL`. |
| `RATE_LIMIT_AUTH_EMAIL_LIMIT` / `_WINDOW_SECONDS` | `10` / `600` | per client IP, shared by the two e-mail endpoints and `/auth/email/password-reset-done`; **required** |
| `RATE_LIMIT_AUTH_EMAIL_TARGET_LIMIT` / `_WINDOW_SECONDS` | `3` / `900` | per account (verification) or per address (reset, and separately reset-done); **required** |
| `PORTFYL_EMAIL_FROM`, `PORTFYL_EMAIL_FROM_NAME`, `PORTFYL_EMAIL_REPLY_TO` | optional | default `noreply@mail.portfyl.com`, `Portfyl`, `support@portfyl.com` |

Only the four rate-limit values can stop a start. A missing key, or a key
with a missing or non-`https` `PORTFYL_EMAIL_APP_URL`, logs one ERROR at
startup and leaves the mailer off: both e-mail endpoints answer
`503 email_unavailable` and the app sends Firebase's e-mails
(`/auth/email/password-reset-done`, wave 2 below, still ends sessions; it
needs no mailer).
`PORTFYL_EMAIL_TRANSPORT=console` (prints the e-mail to the backend console
instead of sending it) works outside the cloud edition only.

**Brevo: keep "block unknown IP addresses" off** (in Brevo's security
settings for authorised IPs; switched off on 2026-11-15). Cloud Run has no fixed outbound IP, so with the block on
every send is refused with `401`, and the mailer switches itself off.

**When it fails.** A failed send is logged at ERROR as
`auth_email kind=… lang=… outcome=failed error=…` (a reason code or an
exception class, never an address, link or code). After a Brevo `401`/`403`,
or three outage-type failures in a row (timeout, network error, `429`, `5xx`),
that instance logs `Mailer switched off for 300 s` and answers
`503 email_unavailable` for five minutes, during which the frontend uses
Firebase. A full Brevo outage has no fallback: Firebase's e-mails also go out
through Brevo (SMTP).

A password reset that sends nothing (unknown or malformed address, per-address
limit hit, Firebase error) makes one health probe instead, `GET /v3/account`
with the same key and timeouts. A failed probe moves the flag exactly like a
failed send, so the mailer can also switch off with no failed send in the
logs: the `Mailer switched off` line then follows resets logged as
`outcome=no_account`, `invalid_address` or `target_limited`. A successful
probe never switches the mailer back on. This keeps `202` turning into `503`
from revealing whether an account exists.

**Rollback** (the kill switch; no code change, registration and reset keep
working with Firebase's plain e-mails):

```powershell
gcloud run services update $SERVICE --region $REGION --remove-secrets=PORTFYL_BREVO_API_KEY
```

Leave the four `RATE_LIMIT_AUTH_EMAIL_*` values in place: removing them stops
the next revision from starting.

**Unblock an address.** If someone says the e-mails stopped coming: Brevo →
the transactional logs show what happened to the message; an address that
bounced hard, marked the mail as spam or unsubscribed is on the transactional
blocked-contacts list (menu names in Brevo change; search its help for
"blocked contacts"). Remove it there, then have the person ask for the e-mail
again.

**First real send: checklist** (spec section 11; do it once after the first
deploy with the key, with a real inbox):

1. Register a test account → the e-mail arrives from `Portfyl
   <noreply@mail.portfyl.com>`, in the app's language, the button works,
   `/auth/action` shows "Your e-mail is verified". This also proves the
   production service account can generate links in the Firebase project
   (`portfyl-cloud-fstxby`, cross-project).
2. In the raw message: is the button's `href` Portfyl's URL or a Brevo
   tracking URL? Is there a `List-Unsubscribe` header? Do SPF, DKIM and DMARC
   show `pass`?
3. Forgot password → e-mail → new password → log in.
4. Leave a reset link for 61 minutes, then open it: if it still works, remove
   the "1 hour" sentence from the reset e-mail (preheader and text, all nine
   languages).
5. Forgot password for an address with no account: same page message, no
   e-mail.
6. Remove the secret on a test revision: registration still sends Firebase's
   e-mail.
7. Gmail (web and phone), Outlook, Seznam: layout holds, readable with images
   off and in the client's dark mode.
8. The link in the received e-mail has `#` after `/auth/action` and opens the
   page from Gmail web, Gmail on a phone, Outlook and Seznam, and the new
   revision's Cloud Run request log shows `/auth/action` **without** a code.
9. If a mail client or Brevo's click tracking drops the fragment (the page
   then shows "This link didn't work"), revert the commit
   `fix(emails): one-time code in the link's fragment, out of request logs`
   and redeploy. The page still reads query links, so nothing else changes.

**Result of the first real send (2026-11-17, production, one test account):**

- Delivered in under a second to the main inbox, in Czech, from `Portfyl
  <noreply@mail.portfyl.com>`. SPF, DKIM (`mail.portfyl.com`) and DMARC all
  `pass`. Verify, reset, `password_changed` and `account_deletion_scheduled`
  all arrived and worked.
- **Brevo does rewrite the links** for click tracking (tracking domain
  `sendibt2.com`), so checklist item 2 is answered: the `href` is a Brevo URL,
  not Portfyl's. The fragment (`#`) survived that redirect in Chrome on a PC
  (the page opened and showed "Your e-mail is verified"). It is **not yet
  checked** in Gmail or Outlook on a phone, Outlook or Seznam (items 7 and 8).
  The support ticket was sent on 2026-12-17 and answered the same day (see
  "Brevo support answer" below, `CHECK.md` 11.4). The fallback in item 9 stays
  valid.
- Still open: the "1 hour" check (item 4), the no-account reset (item 5) and the
  other mail clients (items 7 and 8).
- **`support@portfyl.com`** is not a mailbox: it is a Cloudflare Email Routing
  address that forwards to the owner's own inbox. It is the Reply-To of these
  e-mails. When testing a reply, do not send it from the same address it is
  forwarded to: Gmail de-duplicates a message you sent to yourself and it
  appears not to arrive. Use another sender. Cloudflare only receives and
  forwards, so sending *from* this address needs its own set-up (Gmail "Send
  mail as" through Brevo SMTP, with `portfyl.com` authenticated in Brevo):
  `CHECK.md` 11.3.

**What Brevo's documentation says (read 2026-12-17; the account is on Free):**

- **Click tracking / link rewriting:** no setting and no parameter of
  `POST /v3/smtp/email` turns it off. Brevo staff said on the community forum
  (2024-10-18) that disabling it is possible only on request and only for
  Enterprise. Not confirmed by the help center.
- **Anonymous tracking** (Settings > Automations > Transactional emails >
  Tracking) is available to every plan, but forum users report that the links
  are still rewritten.
- **Open pixel:** `removeTrackingPixel: true` per recipient, Enterprise only;
  other plans have the field silently ignored.
- **Per-contact pixel tracking consent:** answered by support, see "Brevo
  support answer" below: it affects only the open pixel, the links are still
  rewritten.
- **`List-Unsubscribe`:** Brevo adds it to every transactional e-mail (item 2).
  Replacing it with `List-Help` is Enterprise only and reviewed case by case.
  A click on it blocks later password resets: see "Brevo support answer".
- **Daily cap:** Free is 300 e-mails a day including transactional ones, shared
  with the Firebase fallback. Up to 1,000 more wait in a retry queue, the rest
  are not delivered. Starter and higher have no daily limit (Starter from USD 9
  a month for 5,000 e-mails a month). Move to a paid plan before public sign-up
  opens.
- Sources: help.brevo.com articles 11643306229906 (anonymous tracking),
  37114679474706 (tracking consent), 19100260472850 (`List-Unsubscribe`),
  208580669 (Free plan limits), 208589409 (plans);
  <https://developers.brevo.com/reference/sendtransacemail>;
  <https://community.brevo.com/t/why-no-custom-domain-for-click-tracking/710>.

**Brevo support answer (ticket sent and answered 2026-12-17; written by
Brevo's AI agent, not a person, so treat it as unconfirmed until it is seen in
practice):**

- **Click tracking:** the answer says disabling it is *not* limited to
  Enterprise and does not depend on the plan, which contradicts the 2024 forum
  post above. Support will review disabling it for the account on request,
  after the owner confirms (a) the scope (transactional e-mails only; whether
  open tracking is also meant), (b) an example of an affected link and what
  happens on click, and (c) that the loss of click statistics, automations and
  segments is accepted. It first recommends a one-time code (OTP) the user
  types, or verification on a landing page. The owner has not replied yet
  (`CHECK.md` 11.4).
- **`contactPixelTrackingConsent: false`:** affects only the 1x1 open pixel
  (opens are anonymised, 0 recorded). **Links are still rewritten.** Available
  on Free and Starter (Settings > Contacts > Per-contact pixel tracking
  consent, or the API field). Changing `backend/emails/transport.py` for it
  would not fix the links, so it is not done.
- **`List-Unsubscribe`:** mandatory on every e-mail sent through Brevo,
  transactional ones included, and cannot be removed. If a recipient uses the
  mail client's unsubscribe button, the address goes to the transactional
  blocklist and later e-mails (password reset too) show as Blocked. A person who
  did it by mistake is unblocked under Settings > Transactional emails >
  Blocked or Unsubscribed contacts. Support article 19100260472850.

#### Wave 2: account notices

Wave 2 adds three more e-mails through the same sender, key, switch-off flag
and logging as above (design: spec sections 7 and 8; plan:
`docs/superpowers/plans/2026-11-16-portfyl-own-emails-wave2.md`). No new
secret and no new environment variable.
This section describes the intended behaviour from the plan and spec; it was
written before the real-send check below was run.

| E-mail | Sent | Button |
|---|---|---|
| `password_changed` | when Portfyl sees that Firebase's "password last changed" time moved: right after a reset on Portfyl's own page (`/auth/email/password-reset-done`), otherwise at the next `/auth/session` (see below) | "That wasn't me" → `/forgot-password` |
| `account_deletion_scheduled` | in the request that schedules the deletion, after it is committed, to the requesting owner; shows the account address and the deletion date (request time + `DELETION_GRACE_DAYS`, 30 days) | "Keep my account" → Settings, where deletion is cancelled |
| `account_deleted` | by the daily purge job right after the purge committed (address and language are read before the user is deleted), in the language stored with the deletion request; no button | none |

**Best effort.** A notice is attempted only after the state change is
committed. A missing key, a switched-off mailer or a failed send never fails,
delays beyond Brevo's 5 s timeout, or rolls back the sign-in, the deletion
request or the purge; the cost is only that the notice is not sent. Failures
are logged with a kind and a reason code, never an address or link. There is
no outbox and no retry: a notice that was not accepted by Brevo is not sent
later.

**One shared mailer and health flag.** The three notices use the same mailer
object as the verification and password-reset endpoints (`main.py` hands
`app.state.portfyl_mailer` to `emails.notify.set_default_mailer`). When Brevo
fails and the 5-minute health flag switches the mailer off, it is off for all
five e-mails at once. A process that does not import `main` (a standalone
purge CLI) builds its own mailer from the environment and has its own flag.

**Language.** The backend stores none. `account_deletion_scheduled` takes the
app language from the request and keeps it inside the workspace deletion state
for the purge job; a deletion scheduled before this release has no stored
language, so its `account_deleted` goes out in English. `password_changed`
takes an optional `lang` from the `/auth/session` or
`/auth/email/password-reset-done` request (the reset page sends the language
the page is shown in); missing or unrecognised is English.

**Password change detection and session revocation.** A password reset does
not end Portfyl sessions on its own, because the page that sets the password is
not the trigger (a Firebase code can be used directly against Firebase).
Instead, at every `/auth/session` Portfyl reads Firebase's "password last
changed" time for the user and compares it with
`users.password_changed_seen_at`. When it moved forward, Portfyl revokes the
user's **other** Portfyl sessions (the one being created stays), writes the
audit event `auth.password_changed` (a count of revoked sessions, no address)
and sends `password_changed`. This is now live: after a password reset or
change, every other signed-in browser or device of that user is signed out and
has to sign in again. Details that matter in operation:

- The first sight of a user stores the current value and does nothing else, so
  the deploy does not e-mail or sign out anyone. A user without a password
  (Google only) is skipped.
- Detection is skipped for that sign-in, never failed, when Firebase's lookup
  fails (logged `password_change_detection outcome=lookup_failed`).
- Two sign-ins racing on the same change revoke, audit and notify once.

**Right after a reset: `POST /api/auth/email/password-reset-done`.** Waiting
for the next sign-in left a gap: between a reset and the user's next sign-in,
an existing Portfyl session (say, an attacker's) stayed valid, because Portfyl
sessions are server-side and not tied to Firebase tokens. Now, once Firebase
has accepted the new password, Portfyl's reset page (`/auth/action`) makes one
fire-and-forget call with the account address and the page language.

- **The call is not trusted.** The backend finds the Portfyl user by the
  normalised address, asks Firebase (Admin `get_user`) for the "password last
  changed" time and runs the same detection as `/auth/session` (shared code,
  `routers/auth.py` `record_password_change`). Only a time newer than
  `users.password_changed_seen_at` ends sessions, and then it ends **all** of
  the user's sessions (the caller has none), writes `auth.password_changed`
  with `trigger: password_reset` (a sign-in writes `trigger: sign_in`) and
  sends `password_changed`. The later sign-in finds nothing new: no second
  e-mail, its own new session stays. A first sight (stored value NULL) stores
  the time and does nothing else, exactly as at sign-in. A Google-only
  account, a disabled user and a user that never signed in are skipped.
- **One answer for everyone.** `202 {"status":"accepted"}` for an existing,
  unknown, Google-only, unchanged or malformed address, a hit per-address
  limit, a limiter outage, a Firebase error and any other failure, and never
  sooner than the reset endpoint's floor (1.5 s, then 0.5 s steps). It does
  not need the mailer: with the mailer off, sessions still end. Only the
  per-IP limit (`429`, before the body is read) and a body that is not JSON
  (`422`) differ, and neither depends on an account.
- **Rate limits: no new variable.** Per IP it shares the existing
  `auth_email` rule (`RATE_LIMIT_AUTH_EMAIL_*`) with the two e-mail
  endpoints; per address it uses the existing `auth_email_target` rule
  (`RATE_LIMIT_AUTH_EMAIL_TARGET_*`) in its own bucket (`reset-done:` plus the
  address, stored as an HMAC). This release needs no new environment variable,
  secret or migration.
- **Logs** carry an outcome code only:
  `password_reset_done outcome=sessions_revoked|no_change|no_tracked_account|no_password_time|invalid_address|target_limited|limiter_unavailable|failed`.

Residual risks, all of which fall back to the sign-in check above:

- The call is best effort. If it never arrives (the browser closes first, an
  older cached page, a reset made directly against Firebase's own page or
  API), an existing session stays valid until the user's next sign-in, as
  before this release.
- A user whose stored value is still NULL (has not signed in since `0028` was
  deployed) gets first-sight treatment: the reset is recorded, but no session
  ends and no e-mail goes out, as at sign-in.
- Anyone who knows an address can use up its per-address budget (3 calls per
  15 minutes) so that the page's call is skipped; the
  sessions then end at the next sign-in. The call can never end sessions or
  send an e-mail without a real password change.
- Timing: a call that finds a real change does more work (revocation and one
  Brevo send) and can answer one 0.5 s step later. It only shows that this
  address's password was just changed, and the same call has already ended
  the sessions.

**Migration `0028_password_changed_seen`.** One nullable timestamp column,
`users.password_changed_seen_at`: additive, no default, no backfill, safe next
to old instances. As always, run the migration Job
(`deploy/run-migrations.ps1`, step 5) with the same image **before** the
service deploy that contains this code; the service refuses to start on a
mismatch with `EXPECTED_ALEMBIC_HEAD` (`backend/database.py`). Rollback is the
kill switch above plus the previous image; the extra column is harmless to old
code.

**First real send, wave 2** (spec section 11; once, with a real inbox, after
the wave 1 checklist above has passed). Use a throwaway password account:

1. Sign in once, so Portfyl records the current password time. Sign in again
   in a second browser, so there are two live sessions. No e-mail is sent in
   either case (first sight).
2. Forgot password → e-mail → choose a new password, and **do not sign in
   yet**. Right after "Password changed" appears, both browsers' sessions are
   signed out (their next `/api` call is `401`), and `password_changed` arrives
   from `Portfyl <noreply@mail.portfyl.com>` in the page's language with the
   right time; "That wasn't me" opens `/forgot-password`. The audit log has one
   `auth.password_changed` row with `trigger: password_reset` and no address in
   it, and the request log shows `POST /api/auth/email/password-reset-done`
   answered `202`. Now sign in: no second e-mail, no second audit row.
3. Settings → delete account. `account_deletion_scheduled` arrives, shows the
   account address and a date 30 days ahead, and "Keep my account" opens
   Settings, where the deletion can be cancelled. Request deletion twice: only
   one e-mail.
4. `account_deleted`: wait for the purge, or run the `account_deletion_cleanup`
   job against a throwaway account whose grace period you have shortened
   (never against a real account). It arrives once, has no button, names the
   deleted address and is in the language the deletion was requested in.
5. The same checks as wave 1 for the raw message: the button `href` (Brevo
   tracking or Portfyl's URL), headers, SPF/DKIM/DMARC `pass`, and the layout in
   Gmail, Outlook and Seznam including dark mode.
6. With the mailer switched off (remove the secret on a test revision), repeat
   steps 2 and 3: the password change still signs out the other sessions, the
   deletion is still scheduled and cancellable, nothing fails, and the logs
   show a reason code only.

Not verified at the time of writing: none of the wave 2 sends has been made
against real Brevo, and nothing above has been checked on a deployed revision.

## Stripe Managed Payments (paid plans)

Paid plans use **Stripe Managed Payments**: Stripe, under the Link brand, is
the merchant of record. It handles VAT, receipts, refunds, disputes and
payment support; customers manage orders on link.com or through the Stripe
Customer Portal. Portfyl creates hosted Checkout / Portal sessions
(`backend/routers/billing.py`), receives the signed webhook, re-fetches the
Subscription from the Stripe API, and projects it into `subscriptions`
(`backend/billing_sync.py`), from which `entitlements.resolve_entitlements`
derives the plan. Billing is **off by default** (`PORTFYL_BILLING_ENABLED`
unset): then the no-payment `/api/test-plans` switch is mounted instead. Once
billing is on, that switch is unmounted and ignored.

Billing alerts: two Cloud Monitoring policies, "Portfyl billing sync
quarantined" (the `*_quarantined` and `stripe_webhook_unmapped` log lines from
`routers/billing.py` and `billing_sync.py`) and "Stripe webhook rejected" (a
4xx/5xx on `/api/billing/webhook`), live in `deploy/monitoring-policies.json`.
They are applied like the other policies (see
`docs/operations/scheduler-monitoring.md`: substitute the notification channel,
submit each policy to the Monitoring API). Apply them before setting
`PORTFYL_BILLING_ENABLED=1`.

Live catalog (account `acct_1USLIhDx44VQOSF8`, EUR, VAT included, tax code
`txcd_10103000`):

| Plan | Product | Price | Lookup key |
| --- | --- | --- | --- |
| Investor €5.99 / month | `prod_VWaDqFn0Jghxz4` | `price_1UVX3XDx44VQOSF8UAJ2VYid` | `investor_monthly` |
| Pro €9.99 / month | `prod_VWaPatDxMDu6B0` | `price_1UVXEJDx44VQOSF8UJys5WwI` | `pro_monthly` |

Test the whole flow in the **sandbox** first (test card
`4242 4242 4242 4242`, Link passcode `000000`). The sandbox
`acct_1USLItDkvgExbOX4` mirrors the live catalog (created 2026-10-28):

| Plan | Product | Price | Lookup key |
| --- | --- | --- | --- |
| Investor €5.99 / month | `prod_VWcru0EFqvmRIG` | `price_1UVZbSDkvgExbOX4MFv16uvh` | `investor_monthly` |
| Pro €9.99 / month | `prod_VWcr8xWYWsuIGA` | `price_1UVZbUDkvgExbOX4OERrUjGw` | `pro_monthly` |

Its default Customer Portal configuration is `bpc_1UVZbrDkvgExbOX4ueVGRGYR`
(same settings as live, step 3 below). Sandbox keys (`rk_test_...`) and the
sandbox webhook secret go into their own Secret Manager secrets; never reuse
the live ones for testing.

1. **Restricted API key** (Dashboard → Developers → API keys → Create
   restricted key, "Building your own integration", "Custom permissions").
   Eight permissions, everything else None (the current Stripe UI groups them:
   *Subscriptions* Write also covers subscription schedules, *Invoices* Read
   also covers invoice payments): Customers Write, Checkout Sessions Write,
   Customer portal Write, Subscriptions Write (incl. Subscription schedules),
   Subscription schedules Write, Invoices Read (incl. Invoice payments),
   Refunds Write. Prices and Products are not read by the backend
   (`backend/stripe_client.py`). The live key `portfyl-backend-live` was created
   2026-12-17 and stored in Secret Manager as `portfyl-stripe-secret-key` through the
   console (Create secret), not the CLI. Store it (never paste it into chat or a shell history):

   ```powershell
   gcloud secrets create portfyl-stripe-secret-key --replication-policy=automatic
   gcloud secrets versions add portfyl-stripe-secret-key --data-file=- # paste rk_live_..., then Ctrl+Z, Enter
   ```

2. **Webhook endpoint** `https://app.portfyl.com/api/billing/webhook` (decided
   2026-11-17; **not** the apex: `portfyl.com/api` fails closed with `403
   untrusted_edge` because only the `app.portfyl.com` route sends the edge
   token, and the Access application `Portfyl testing` also covers
   `portfyl.com/api`). `app.portfyl.com` is behind Cloudflare Access, which
   Stripe cannot log in to, so a third, narrow Access application, `Portfyl
   Stripe webhook` (`ad1ed928-ec66-4113-9c10-9f045b4bea2f`, policy
   `d4159aa9-4f78-491b-b3d4-9856f7a7a2da`, decision **Bypass**, include
   Everyone), covers only `app.portfyl.com/api/billing/webhook`. What protects
   that path is Stripe's `Stripe-Signature` check in `stripe_webhook`
   (`backend/routers/billing.py`; no session, no CSRF, the secret lives in
   `STRIPE_WEBHOOK_SECRET`). Checked anonymously after creating it: a POST there
   reaches the app (`503` while billing is off), while `/api/auth/me` and
   `/api/billing/checkout` still `302` to Access. Never widen this application
   beyond that one path. Roll back by deleting it (Zero Trust → Access →
   Applications). Events to select:
   `checkout.session.completed`,
   `customer.subscription.created`, `customer.subscription.updated`,
   `customer.subscription.deleted`, `customer.subscription.paused`,
   `customer.subscription.resumed`, `invoice.paid`,
   `invoice.payment_failed`, `subscription_schedule.updated`,
   `subscription_schedule.released`, `subscription_schedule.canceled`.
   Store its signing secret:

   ```powershell
   gcloud secrets create portfyl-stripe-webhook-secret --replication-policy=automatic
   gcloud secrets versions add portfyl-stripe-webhook-secret --data-file=- # paste whsec_..., then Ctrl+Z, Enter
   ```

   Grant `portfyl-runtime` `roles/secretmanager.secretAccessor` on both
   secrets, like the others in step 4.

3. **Customer Portal** (Dashboard → Settings → Billing → Customer portal).
   Live default configuration `bpc_1UVZVgDx44VQOSF8IseOXs9Y` (created
   2026-10-28): cancel at period end with an optional reason; **plan
   switching off** (`subscription_update.enabled=false`) because the portal
   can only defer downgrades, while Portfyl books every switch for the
   period end with no proration through `POST /api/billing/change-plan`
   (a two-phase subscription schedule); payment method, name and address
   updates and invoice history on; return URL `https://app.portfyl.com/pricing`
   (the app's own origin, as `PORTFYL_APP_URL` below; the session cookie exists
   only on `app.`, and the app itself sends this URL when it opens a portal
   session); terms and privacy
   URLs `https://portfyl.com/terms` and `/privacy`. The app creates portal
   sessions without a `configuration`, so whichever configuration is the
   default is used; a sandbox needs its own copy.

4. **Deploy with billing on** (add to the `gcloud run deploy` in step 6):

   ```powershell
   --update-secrets="STRIPE_SECRET_KEY=portfyl-stripe-secret-key:latest,STRIPE_WEBHOOK_SECRET=portfyl-stripe-webhook-secret:latest" --update-env-vars="PORTFYL_BILLING_ENABLED=1,PORTFYL_APP_URL=https://app.portfyl.com,PORTFYL_STRIPE_PRICE_INVESTOR=price_1UVX3XDx44VQOSF8UAJ2VYid,PORTFYL_STRIPE_PRICE_PRO=price_1UVXEJDx44VQOSF8UJys5WwI"
   ```

   `BillingConfig.from_env` (`backend/billing_config.py`) refuses to start
   with an incomplete configuration. `STRIPE_API_VERSION` optionally overrides
   the pinned API version (`2026-09-30.endive`). Apply migration
   `0025_stripe_billing` (step 5) first.

5. **Scheduler**: `billing_reconcile` runs daily (`deploy/operations.json`)
   and re-fetches every customer's subscriptions, the safety net for a lost
   webhook. Events that cannot be applied automatically (unknown price, a
   second live subscription, an unmapped customer) are marked `quarantined`
   in `stripe_events` and logged as `stripe_webhook_quarantined`; resolve
   them by hand in the Stripe Dashboard.

Before the first paid customer: the checkout consent (the customer's express
request that the service starts immediately) is collected on Portfyl's pricing
page because Managed Payments checkout cannot show custom text, and the audit
log records it as `billing.checkout.created` with `consent_version`. The
consent does **not** waive the 14-day withdrawal right: the pricing page keeps
a "Withdraw from contract" button (`POST /api/billing/withdraw`, EU
2023/2673) open for 14 days after the order, which cancels the subscription,
refunds through Stripe the **full price paid** (rule of 2026-12-08, replacing
the pro-rata "variant A" of 2026-12-07; nothing is retained for the time used,
whatever the consent version; terms section 6.3),
keeps the workspace on Free, audits `billing.withdrawal.requested` /
`.completed` (with `amount_cents` and `consent_version`) and
e-mails a confirmation (`withdrawal_confirmed`: contract, date and time and
the refunded amount). Deleting the workspace inside the 14 days is the same
withdrawal, also when the subscription already ended (cancelled in the Customer
Portal) inside the window: it uses the same withdrawable-order lookup as the
button, refunds that order and records `billing.withdrawal.completed`, so a
later withdrawal or deletion never refunds it twice.

How the refund is made (`billing_withdrawal`, one function for the withdrawal
button and the account deletion): for every paid invoice of the subscription
the payment is refunded with `POST /v1/refunds` **without `amount`**, so Stripe
returns whatever is still refundable of it (an earlier partial refund is topped
up). The refund is created in the same request, never batched later. A payment
that is already fully refunded counts as success (`charge_already_refunded`).
The consent version (`2026-12-08`, `CHECKOUT_CONSENT_VERSION`) is read from the
audit event `billing.checkout.created` only for the audit trail; it no longer
changes the amount. `GET /api/billing/withdrawal-preview` returns the refund
cents for "now" and is what the withdrawal and deletion dialogs show before they
can be confirmed.

Check in Stripe **test mode** before going live: a refund without `amount`
under Managed Payments (is the tax share included, and does the Link receipt
show the full refund?). Details: `docs/operations/withdrawal-refund.md`.

### Payment readiness test-mode checklist (roadmap W6, before `PORTFYL_BILLING_ENABLED=1`)

The code paths below are covered by mocked unit tests
(`backend/tests/test_billing_w6.py`, `test_billing.py`); the steps that need a
real Stripe **test-mode** account (`sk_test_...`, test Price IDs, a test webhook
secret) are run by the owner once and the result is written here.

| Step | How | Result |
| --- | --- | --- |
| SCA on renewal (item 128) | Dashboard, test mode: Settings > Billing > Subscriptions and emails: turn on "Send emails when card payments require 3D Secure" and set Smart Retries. Subscribe with test card `4000 0025 0000 3155`, then advance the test clock past the renewal: the subscription goes `past_due`, Stripe e-mails the authentication link, Portfyl sends `payment_failed` once and shows the in-app banner. Pay the invoice: status returns to `active`, banner disappears. | not run |
| Withdrawal refund (item 130) | Subscribe with `4242 4242 4242 4242`, press "Withdraw from the contract here" on the Plans page. Expect: a refund of the full amount paid in the Stripe test Dashboard (whatever the consent version in the checkout audit row), subscription `canceled`, workspace on Free, `billing.withdrawal.requested` and `.completed` in `audit_logs`, a `withdrawal_confirmed` e-mail with the amount. Press it again: 409 `withdrawal_already_done`. Step-by-step owner version: `CHECK.md` section 3. | 2026-12-13, Claude, local cloud edition against the Stripe sandbox (key with Refunds): full refund of 599 EUR (`re_3UmAl6DkvgExbOX41brwBFL4`, VAT of 104 included in the 599, no credit note), subscription `canceled`, workspace on Free, `billing.withdrawal.requested` and `.completed` (`amount_cents` 599), second press 409 `withdrawal_already_done`; same full refund whatever the consent version (`2026-12-07`, `2026-11-24`, none) and after an earlier partial refund (200 then 399). The `withdrawal_confirmed` e-mail is not verified (no Brevo locally). Earlier the same day a key without Refunds gave 503 `subscription_refund_failed` and changed nothing. |
| Paused and refunded states (item 133) | Pause the subscription in the test Dashboard (Pause payment collection): this sets `pause_collection`, not a `paused` status, so no `customer.subscription.paused` arrives and the workspace stays on the paid plan by owner decision (2026-12-17: pausing is a manual operator exception, never offered to customers, Portfyl does not react to it; a customer who wants to stop cancels). The `paused` status only appears when a trial ends without a payment method, and that one falls to Free. Resume it: nothing changes. Refund a charge in the Dashboard without cancelling: nothing changes in Portfyl (only the subscription status counts); alerting on `stripe_events` failures comes from W1. | 2026-12-13, Claude, local cloud edition against the Stripe sandbox: matches the rule above (Dashboard pause leaves `active`, resume and partial refund change nothing, `stripe_events` without errors); owner accepted this on 2026-12-17 (`CHECK.md` 8.2). |
| Cancellation reason (item 190) | Cancel from the pricing page with a reason: the subscription shows `cancel_at_period_end` and the reason appears under Stripe's cancellation details and as `billing.cancellation.requested` (code only) in `audit_logs`. | not run |
| Dunning e-mail language | `billing_customers.notice_email` / `notice_lang` are set at checkout, cancel and withdraw. A customer whose checkout predates migration `0032_billing_notice_state` has no address, so no `payment_failed` e-mail goes out until they next use a billing action (Stripe's own e-mails still do). | n/a |

## Operator panel (read-only admin, cloud only)

`/admin` and `/api/admin/{overview,users,health,first-value}` exist only in the
cloud edition and answer 404 to everybody until the allowlist is set.

- `PORTFYL_ADMIN_USER_IDS` (runtime env, not a secret): comma-separated `users.id`
  UUIDs of the operators. Unset or empty = nobody gets in. E-mail addresses in the
  list are ignored on purpose (ids only). The user must have a verified e-mail, must
  not be disabled, and the session must be younger than 12 hours.
- Find your id: `SELECT id, email_verified_at FROM users WHERE email = '<e-mail>';`
  in the Neon SQL editor, then redeploy with the variable set.
- Every view is audited (`admin.view.<page>`, metadata only `page` and `page_size`).
  Limits: 30 requests per minute per admin, a 60 second cache of the cross-workspace
  walk, at most 2000 workspaces per walk (`truncated` flag), `statement_timeout` 15 s.
- No migration, role or SECURITY DEFINER function: the panel reads tenants with the same
  job-context mechanism as the Cloud Scheduler jobs (read-only, transaction-local).
- Roadmap W10 item 195; manual checks are in `CHECK.md` 10.3 to 10.5.

## Free trial (10 days of Pro, no card)

Every new cloud workspace created by registration gets `PORTFYL_TRIAL_DAYS`
days (default 10) of Pro without a card and without any Stripe object
(`backend/trials.py`, tables `trial_grants`, `trial_identities`,
`trial_ip_marks`, `trial_broker_marks`; migration `0027_free_trial`). A live
subscription always wins; when the trial ends the workspace is Free and
nothing is deleted.

| Variable | Where | Notes |
| --- | --- | --- |
| `PORTFYL_TRIAL_DAYS` | env var | Default `10`; `0` switches the trial off. A negative or non-integer value stops the first registration with an error. |
| `PORTFYL_TRIAL_FINGERPRINT_KEY` | Secret Manager | **Required while the trial is on** (at least 32 characters): without it registration fails closed. It keys the HMACs of the canonical e-mail and of the client IP, so the trial tables never hold a raw e-mail or IP. Keep it stable: rotating it forgets every used mailbox. **Also required whenever `PORTFYL_BILLING_ENABLED=1`**, even with `PORTFYL_TRIAL_DAYS=0`: it keys the `subject_ref` HMAC of the `legal_evidence` table (proof of terms acceptance and of withdrawals/refunds that outlives the account), and the cloud edition refuses to start with billing on and no usable key. Alert on the log event `legal_evidence_write_skipped` / `legal_evidence_retention_skipped` (proof was not written or its retention clock did not start). |

```powershell
gcloud secrets create portfyl-trial-fingerprint-key --replication-policy=automatic
python -c "import secrets; print(secrets.token_urlsafe(32))" | gcloud secrets versions add portfyl-trial-fingerprint-key --data-file=-
gcloud secrets add-iam-policy-binding portfyl-trial-fingerprint-key --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
# Deploy with the new secret added to the existing ones (and PORTFYL_TRIAL_DAYS only if you change the default):
gcloud run services update $SERVICE --region $REGION --update-secrets="PORTFYL_TRIAL_FINGERPRINT_KEY=portfyl-trial-fingerprint-key:latest"
```

Set the secret **before** deploying the image that contains this feature.

Rules the code applies (the withheld cases still create a normal Free
account, so a false positive costs a real user only the trial): one trial per
mailbox within 90 days (the canonical e-mail drops `+tags` and, for Gmail, dots and
`googlemail.com`); no trial for a domain on `backend/data/disposable_domains.txt`
(CC0 list from `disposable-email-domains`, refreshed by hand); no trial when 5
trials were already granted from the same client IP (`CF-Connecting-IP`, IPv6
by /64) within 30 days. Every withheld trial writes a `trial.withheld` audit
event with only the reason (`email_reused`, `disposable_domain`, `ip_limit`);
count them to decide whether a card-required trial is ever needed.
`trial_identities` and `trial_broker_marks` rows are purged after 90 days and
`trial_ip_marks` after 30 days by the daily `account_deletion_cleanup` job.
`/api/billing/status` and `/api/test-plans` carry `trial_ended_reason`:
`null` (running, or never had one), `"expired"`, `"broker_account_reused"` and
`"history_reused"` (cut short by the broker check), and `"not_eligible"` (a
guard withheld the trial at registration; the workspace setting
`trial_withheld` = `1` records it, and the app tells the visitor without
saying which guard fired).

> **Production on 2026-11-19:** `PORTFYL_TRIAL_DAYS=0` and no
> `PORTFYL_TRIAL_FINGERPRINT_KEY` (no `portfyl-trial-fingerprint-key` secret
> exists yet). That is harmless while the value is `0`. **Raising
> `PORTFYL_TRIAL_DAYS` above 0 (or unsetting it, which means 10) without the
> secret makes every new registration fail with a 500.** Create the secret
> first.

**Go-live order for public sign-up:** (1) the trial fingerprint key, (2) the
Turnstile secret and site key ("Sign-up bot check" below), (3)
`PORTFYL_TRIAL_DAYS` unset or `10`, (4) build with `VITE_PUBLIC_SIGNUP=true`,
(5) only then open Cloudflare Access.

**Legal-text guard (fail closed).** `npm run build:cloud` first runs
`frontend/scripts/check-legal-ready.mjs` (also `npm run check:legal`). With
`VITE_PUBLIC_SIGNUP` not `true` it prints one notice line and passes, so the
invite-only beta keeps building. With `VITE_PUBLIC_SIGNUP=true` it reads the six
`docs/legal/` files that `Legal.jsx` bundles and fails the build, listing every
`file:line`, while any of them still has a `[[...]]` marker or draft wording in
its header (`DRAFT`, `DO NOT PUBLISH`, `NÁVRH`, `NEZVEŘEJŇOVAT`). It reads the
value the way Vite does: the Dockerfile's `ARG VITE_PUBLIC_SIGNUP` (default
`false`) becomes `ENV`, so pass `--build-arg VITE_PUBLIC_SIGNUP=true` to the
image build; it also reads `frontend/.env.local`. The routine redeploy copies the
line from `frontend/.env.local`, so go-live is that one line plus finished legal
texts.

## Referral program switches

The referral program (plan `docs/superpowers/plans/2026-11-28-portfyl-growth-channels.md`
section G5; decision D1) is built behind three env vars. **All are off in
production and stay off until the conditions below are met.** The program is
Portfyl-owned state like the trial: an invited user gets the normal trial, and
the referrer earns one reward when the invited workspace first pays an invoice:
1 month (30 days) of Pro as an entitlement grant, not a Stripe coupon, or, for a
referrer who already pays, the **next monthly invoice free** (a Stripe coupon,
see "Free invoice for a referrer who already pays"). It adds three global
tables (`referral_codes`, `referrals`, `referral_rewards`), and migration
`0038_referral_revocation` widens them (new statuses and columns, expand only),
so **run the migration Job (step 5, Alembic head `0039_legal_evidence`; `0038`
is the referral change, `0039` adds the global `legal_evidence` table)
before deploying the image that contains it.**

| Variable | Where | Notes |
| --- | --- | --- |
| `PORTFYL_REFERRALS_ENABLED` | env var | Default `0` (off). Off means no code is issued, `referral_code` at registration is ignored, and nothing is written. Applied only after `PORTFYL_BILLING_ENABLED=1`: the reward needs a paying customer, so do not set it earlier. |
| `PORTFYL_REFERRAL_LINK_BASE` | env var | Optional. Base of the personal referral link; default `https://portfyl.com` (the link is `<base>/?ref=<code>`). Set it only if the public site moves. |
| `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED` | env var | Default `0`. Switch for the free-invoice credit for a referrer who already pays (`backend/referral_credit.py`). Works only together with `PORTFYL_REFERRAL_COUPON_ID`; with either missing, such a reward stays recorded as `earned` and is never put on Stripe. Turn it on only after the sandbox check below. |
| `PORTFYL_REFERRAL_COUPON_ID` | env var | The id of the Stripe coupon the owner creates once (100 % off, duration once; see below). Not a secret. Without it the credit switch does nothing. |

`PORTFYL_REFERRALS_ENABLED` also needs a valid `PORTFYL_TRIAL_FINGERPRINT_KEY` (at least 32 characters): the referral codes and guards use the same key as the trial guards, so with no key the program stays off (fail closed). Rotating the key invalidates referral links already in circulation.

### Free invoice for a referrer who already pays

A live subscription already gives the referrer Pro, so a 30-day grant would add
nothing. Instead their NEXT monthly invoice is free: a Stripe coupon
(`percent_off` 100, `duration` once) is put on their subscription through a
Subscription update with `discounts` (existing discounts are kept). Status flow
of such a reward (`referral_rewards`, kind `stripe_credit`): `earned` ->
`applied` (the discount is on the subscription) -> `consumed` (only when a
Stripe invoice shows the discount reduced it; never from elapsed time alone).
Rules:

- One credit at a time per subscription; further credits stay `earned` and wait.
- It is not applied while the subscription is cancelling (`cancel_at_period_end`)
  or a plan change is scheduled (the schedule would replace the discount); it
  waits. If the referrer's subscription ends before the credit is consumed, the
  reward becomes the normal 30-day `pro_grant` instead of being lost.
- Applying needs `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1` AND
  `PORTFYL_REFERRAL_COUPON_ID`. With either missing the reward stays `earned`.
- A Stripe failure never fails a webhook, a withdrawal or a deletion; the daily
  `billing_reconcile` job retries.

**Create the coupon once (sandbox first, then live):**

1. Stripe Dashboard (switch to the sandbox first) -> Product catalog ->
   Coupons -> New coupon. Type: percentage, **100 % off**. Duration: **Once**.
   Name: `Portfyl referral - one free month`. No redemption limit, no
   expiry. Create it.
2. Copy the coupon id and set it as `PORTFYL_REFERRAL_COUPON_ID` (plain env
   var; sandbox and live have different coupons and different ids).
3. Restricted key: no new permission is expected. *Subscriptions* Write covers
   updating `discounts`, *Invoices* Read is how Portfyl sees that an invoice used
   the discount, and *Refunds* Write already includes read (the daily check
   lists refunds). **To verify, not confirmed:** if the sandbox test returns a
   permission error when the coupon is applied, add *Coupons* Read to the key.
4. Set `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1` only after the sandbox check.

**Verify in sandbox before switching on (what Managed Payments does with a
subscription discount is unverified):** Stripe's Managed Payments documentation
neither confirms nor rules out a discount on a subscription (checked
2026-11-29), so nothing here has been proven yet. In the **sandbox** account,
with a paying test referrer: put the coupon on the subscription, advance the
test clock to the next renewal and check that the invoice total is 0, the
discount shows on the invoice (reward becomes `consumed`), the receipt and the
VAT treatment are correct, and the following invoice is full price again. Never
test it with the live account first.

**Rollback:** unset `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED`. Discounts already
on subscriptions (`applied`) stay and are consumed normally by the next invoice;
rewards still `earned` stay `earned`. Nothing is removed from Stripe by turning
the switch off.

### Reward cancelled when the invitee gets the money back

A reward is cancelled at once (`referrals.revoke_for_referred_workspace`) when
the invited workspace's money goes back: a withdrawal (`/api/billing/withdraw`),
deleting the workspace inside the 14 days with a refund, or a full refund made
in Stripe (the daily job checks the refunds of referrals that qualified in the
last 16 days). Effect: a pending or qualified referral can never be rewarded
later; a running 30-day grant ends now and grants stacked behind it move
forward; an `applied` discount is taken off the subscription again (retried
daily until Stripe agrees); a discount an invoice already used is **kept**,
never charged back (`revoked_late`). A revoked referral still counts toward the
12-per-year cap, and subscribing again after a withdrawal earns nothing. An
invitee who deletes their workspace after the 14 days without a refund leaves
the reward in place. The referrer is never told who was refunded.

**Daily order** (`referral_credit.run_credit_maintenance`, from
`billing_reconcile`): refunds made in Stripe, settle revocations, sync applied
credits (applied -> consumed), convert orphaned credits to Pro grants, apply
the next credits.

**Turn `PORTFYL_REFERRALS_ENABLED` on only when all of these are true:**

1. `PORTFYL_BILLING_ENABLED=1` is deployed and a real first payment has gone
   through (see "Stripe Managed Payments").
2. A lawyer has reviewed the new article 4a of the terms and the referral
   parts of the privacy policy (`docs/legal/poznamky-pro-pravnika.md`,
   point 11), and `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION` were raised.
3. The security review has confirmed the RLS treatment and grants of the
   three referral tables and the isolation-matrix rows for referrals are
   backed by passing PostgreSQL tests (`docs/security/tenant-isolation-matrix.md`).
4. The trial guards are on (`PORTFYL_TRIAL_DAYS` above 0 and
   `PORTFYL_TRIAL_FINGERPRINT_KEY` set, see "Free trial"), because the referral
   abuse guards reuse their fingerprints.

**What to check before and after switching it on:** the migration head matches
`EXPECTED_ALEMBIC_HEAD`; `GET /api/referrals/me` returns only the caller's own
code and counts; a registration with an unknown `referral_code` behaves like
one without it; a self-referral and a referral that matches the referrer's
guard fingerprints earns no reward and nothing visible tells the referrer why;
the first paid invoice of an invited workspace (sandbox first) creates exactly
one reward and a second invoice creates none; the 12-per-year limit holds.
**Roll back** by unsetting `PORTFYL_REFERRALS_ENABLED`; no new code or
referral is recorded afterwards. Rewards already granted keep working (a 30-day
grant runs out, an `applied` discount is consumed by its invoice): the switch
stops earning, applying and revoking, it does not undo anything. Nothing is
revoked while the program is off, so a withdrawal made in that time does not
cancel the reward. To stop only the Stripe part, unset
`PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED` (see above).

## Sign-up bot check (Cloudflare Turnstile)

A brand-new Portfyl identity must pass a Cloudflare Turnstile challenge.
It is **on demand**: `/auth/session` (`backend/routers/auth.py`) asks for a
token only when the exchange would create a new user, answering
`403 bot_check_required`; the SPA (`AuthProvider` + `auth/BotCheckDialog.jsx`)
then shows the widget once and retries with `turnstile_token`. Existing users
never load Turnstile. A rejected token or a Cloudflare outage answers
`403 bot_check_failed` and **creates nothing**. The Firebase account itself and
the verification e-mail request are not covered (see the trial plan's "Open
risks").

| Variable | Where | Notes |
| --- | --- | --- |
| `PORTFYL_TURNSTILE_SECRET` | Secret Manager | Cloudflare's secret key for the widget. Setting it turns the check on and adds `https://challenges.cloudflare.com` to the CSP `script-src` and `frame-src` (`backend/security_headers.py`). Needs `PORTFYL_APP_URL` (the siteverify answer must name that hostname and the action `signup`). |
| `PORTFYL_TURNSTILE_DISABLED` | env var | `1` runs the cloud edition **without** the check (one WARNING at startup). Use it only until the secret exists. |
| `PORTFYL_TURNSTILE_TEST_KEYS` | env var | `1` allows Cloudflare's dummy secrets (`1x0000...`, `2x0000...`, `3x0000...`) for local and test runs. Never set it in production. |
| `VITE_TURNSTILE_SITE_KEY` | build arg | The public site key, compiled into the SPA. Empty: the dialog says the check is unavailable and new sign-ups cannot finish. |

**The cloud image refuses to start** without `PORTFYL_TURNSTILE_SECRET` or an
explicit `PORTFYL_TURNSTILE_DISABLED=1` (and with both set). Cloud Run then
keeps the previous revision serving, so nothing goes down, but the deploy
fails. **Before the first deploy of an image that contains this feature, set
one of the two** (the disable flag is the interim choice).

1. In the Cloudflare dashboard (Turnstile), create a widget in **managed**
   mode for the hostname `app.portfyl.com` (owner action). Keep the site key
   and the secret key.
2. Store the secret and let the runtime account read it:

```powershell
gcloud secrets create portfyl-turnstile-secret --replication-policy=automatic
"<secret key from the Cloudflare dashboard>" | gcloud secrets versions add portfyl-turnstile-secret --data-file=-
gcloud secrets add-iam-policy-binding portfyl-turnstile-secret --member="serviceAccount:portfyl-runtime@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
# Add it to the existing secrets and drop the interim flag:
gcloud run services update $SERVICE --region $REGION --update-secrets="PORTFYL_TURNSTILE_SECRET=portfyl-turnstile-secret:latest" --remove-env-vars=PORTFYL_TURNSTILE_DISABLED
```

3. Put `VITE_TURNSTILE_SITE_KEY=<site key>` in `frontend/.env.local` and
   redeploy with the "Routine redeploy" commands above (the regex and the
   `--build-arg` already carry it).

**Local development:** use Cloudflare's dummy keys. In the backend shell set
`PORTFYL_TURNSTILE_SECRET=1x0000000000000000000000000000000AA` and
`PORTFYL_TURNSTILE_TEST_KEYS=1` (cloud edition only; local never checks), and
build the frontend with `VITE_TURNSTILE_SITE_KEY=1x00000000000000000000AA`
(always passes; `2x00000000000000000000AB` always blocks,
`3x00000000000000000000FF` forces an interactive challenge). Dummy tokens skip
the action and hostname comparison.

**Cloudflare Access is unaffected:** the widget runs in the browser against
`challenges.cloudflare.com`, and siteverify is an outbound call from Cloud
Run. But Access must not be opened for public sign-up before Turnstile is on:
check `GET /health` for `checks.turnstile.status` = `ok` (`disabled` means no
check; `test` means dummy keys).

## Cloudflare IP Geolocation (country in the device list and sign-in alert)

Portfyl stores the two-letter country of each session (never the IP address).
The country comes from the `portfyl-beta-proxy` Worker: for `app.portfyl.com`
only, `deploy/cloudflare/proxy.js` sets `X-Portfyl-Country` from Cloudflare's
`request.cf.country` (two letters A-Z; `XX` unknown and `T1` Tor are not
forwarded, so the country stays null). The Worker deletes any client-sent copy
of that header on every hostname, like `X-Portfyl-Edge-Token`. The backend
(`session_devices.request_country`) prefers `X-Portfyl-Country` and falls back
to `CF-IPCountry`. It trusts the header because `cloud_gate.py` rejects every
`/api` request without a valid edge token with `403 untrusted_edge` before any
route runs; portfyl.com (no token) never reaches the auth route.

Why the Worker sets its own header (2026-12-17, `CHECK.md` 11.2): with the
Managed Transform "Add visitor location headers" on, `GET /api/auth/sessions`
still returned `country: null`, while `/cdn-cgi/trace` on app.portfyl.com
showed `loc=CZ`. Cloudflare knew the country but `CF-IPCountry` did not reach
the backend through the Worker. If `request.cf.country` is missing (for
example in local tests) the country is null: the Settings -> Security list
shows no country and the new sign-in alert compares on browser and operating
system only.

**Deploy order does not matter.** A new backend with the old Worker simply sees
no `X-Portfyl-Country` and falls back to `CF-IPCountry` (null, as before). The
new Worker with an old backend sends a header the old code ignores; nothing
rejects unknown headers. The country appears once both are live, for sessions
created after that. The backend deploys as usual; the owner deploys the Worker
with `npm run deploy` in `deploy/cloudflare/` (run `npm run check` first). Note
that this Worker deploy also ships the outage page below.

## Outage page (our own page when the backend is down)

> **CODE READY, NOT DEPLOYED.** Option A below is implemented in
> `deploy/cloudflare/` and tested, but the live Worker still runs the old code.
> Nothing in Cloudflare or GCP has been changed. Until the owner reviews it and
> runs `npm run deploy`, visitors still see Cloud Run's plain `503` or the
> Worker's JSON `502` when Cloud Run is completely down.

**The page.** `frontend/public/errors/outage.html` (the app also serves it at
`/errors/outage.html`, because Vite copies `public/` into `dist/`). One
self-contained file of about 5 KB: Czech and English, `noindex`, no request to
anything else, a "Try again" pill that reloads, `support@portfyl.com` as
contact. A tiny inline script picks the language from the browser. Where
scripts are blocked (our own CSP is `script-src 'self'`, so a copy served by the
backend runs without it) both languages are shown. Raw hex colors are allowed in
this file only. `frontend/public/errors/outage-cloudflare.html` is the same page
plus the `::CLOUDFLARE_ERROR_500S_BOX::` token, for option C only.
`frontend/src/errors/outagePage.test.js` guards both files: `noindex`, no
external loads, under 10 KB, the token exactly once, AA contrast, and the two
files differ only by the token block.

### What was found (read-only checks, 2026-12-03)

- **The portfyl.com zone is on the Free plan.**
- **Both hostnames are proxied** (orange cloud). The apex has four Google A and
  four AAAA records and `app` is a CNAME to `ghs.googlehosted.com`, but they are
  only placeholders: the **Worker routes** `portfyl.com/*` and
  `app.portfyl.com/*` (script `portfyl-beta-proxy`) answer every request and
  fetch `https://portfyl-812512242326.europe-west1.run.app` themselves. So
  Cloudflare never connects to an origin of its own, the Cloudflare `52x`
  errors cannot come from this zone, and what visitors get in an outage is
  whatever the **Worker** returns: Cloud Run's own `5xx` passed through (Cloud
  Run answers `503` or `504` when it has no healthy instance), or
  `{"code":"origin_unavailable"}` with status 502 when the fetch itself throws.
- No custom error page, Custom Error Rule or custom error asset exists yet
  (`custom_pages/*` all `default`, no `http_custom_errors` ruleset). Always
  Online is off, and would not help anyway: it only acts on Cloudflare `52x`.
- `app.portfyl.com` is behind Cloudflare Access, which runs before the Worker,
  so signed-out visitors there see the Access login, not the outage page.
- **What an outage page cannot catch.** The SPA shell is a static file. When
  only **Neon** is down the Worker still gets `200` and the app loads, and the
  in-app error screens handle that case. The outage page covers Cloud Run being
  down, out of quota, crashing or suspended (for example for billing).

### Options compared

| | Mechanism | Plan | Catches | Verdict |
| --- | --- | --- | --- | --- |
| **A (recommended)** | Our Worker returns the page when the origin fetch throws or answers `5xx` | Free (Workers free tier, already in use) | Everything from Cloud Run: a failed fetch, `500`, `502`, `503`, `504` | Simplest and most reliable here. No new Cloudflare feature, no plan change, the page is bundled in the Worker so it needs nothing from Cloud Run, and it covers both hostnames. |
| B | Custom Error Rule (`serve_error`, inline HTML or an asset) | **Pro or higher** | Any response code from 400 up, including a `5xx` the Worker passes through | Works, and also covers a bug in our Worker. Costs a plan upgrade (roughly USD 20 to 25 a month, check Cloudflare's pricing page). |
| C | Legacy Error Pages, "500 class errors" (`custom_pages/500_errors`) | Paid plans | `502`, `504`, `52x` only | Not suitable. The docs say Error Pages "do not apply to responses with an HTTP status code of 500, 501, 503, or 505", and Cloud Run's usual outage answer is `503`. Needs the token `::CLOUDFLARE_ERROR_500S_BOX::` (file `outage-cloudflare.html`), a `<head>`, at most 1.5 MB. |

Where this comes from (Cloudflare docs): Custom Errors replace error content
"whether the error comes from your origin server, a Cloudflare product
(including Cloudflare Workers), or a security challenge" and need proxied DNS
([Custom Errors](https://developers.cloudflare.com/rules/custom-errors/));
rules live in the `http_custom_errors` phase with action `serve_error`
([Create rules](https://developers.cloudflare.com/rules/custom-errors/create-rules/));
an asset is fetched once from a URL you give, stored at the edge (the URL "no
longer needs to be available" afterwards) and may be 1.5 MB, while an inline
response may be 10 KB
([Parameters](https://developers.cloudflare.com/rules/custom-errors/reference/parameters/));
the token each error page type requires is in
[Error tokens](https://developers.cloudflare.com/rules/custom-errors/reference/error-tokens/),
the page rules in
[Edit Error Pages](https://developers.cloudflare.com/rules/custom-errors/edit-error-pages/),
and Always Online's limits in
[Always Online](https://developers.cloudflare.com/cache/troubleshooting/always-online/).
That Custom Error Rules need a paid plan comes from the changelog ("generally
available for all paid plans", 2025-04-24, quotas listed for Pro, Business and
Enterprise only); the API was not probed for it, since that needs a write.

### Option A: the Worker fallback (implemented, switch on with one deploy)

Code in `deploy/cloudflare/`:

- `portfyl-beta-proxy.js` is the Worker entry. It imports the page from its
  single source, `../../frontend/public/errors/outage.html`, and hands it to
  `createProxy`. There is no second copy of the page. wrangler bundles the
  `.html` import as a text module with its default rule, from outside its own
  folder too (`wrangler deploy --dry-run --outdir <dir>` writes the page as a
  separate module next to the Worker), so no build step or `rules` entry was
  needed.
- `proxy.js` holds the proxy logic (the previous behaviour, unchanged, plus the
  fallback) so it can be tested offline with a mocked `fetch`.
- `proxy.test.mjs` (`npm test`, `node:test`, no dependencies) covers it.
  `npm run check` now runs the tests and then `wrangler deploy --dry-run`.

Behaviour: when the origin fetch throws, or Cloud Run answers `5xx`, and the
request is a page load (GET or HEAD, `Accept` contains `text/html`, path not
`/api`, `/health` or `/assets` or below them), the visitor gets the outage page
as **503** with `Retry-After: 120`, `Cache-Control: no-store` and
`X-Robots-Tag: noindex` (that keeps search engines from indexing it or dropping
real pages). Everything else is unchanged: a healthy response is passed through
untouched, `4xx` are passed through, API calls and other non-page requests keep
the origin's status, and a failed fetch on them is still
`{"code":"origin_unavailable"}` with `502`. Two log events mark it:
`origin_5xx_outage_page` and `origin_fetch_failed`.

To switch it on:

1. Review the diff of `deploy/cloudflare/` and the page itself.
2. `cd deploy/cloudflare && npm ci && npm run check` (tests plus a dry run,
   deploys nothing; checked offline-safe on 2026-12-03: 13 tests pass, 8.10 KiB
   upload).
3. `npm run deploy`. That is all: same step as any Worker change (see
   `deploy/cloudflare/README.md`), the `PORTFYL_EDGE_TOKEN` secret stays.
4. Right after: `https://portfyl.com/` and `https://app.portfyl.com/` load as
   before and `/api` behaves as before (a healthy origin is untouched), and
   `Workers & Pages -> portfyl-beta-proxy -> Logs` shows no new errors.
5. Do not drill it in production by stopping the service. After go-live watch
   the two log events above. To look at the Worker locally without touching
   Cloudflare use only `npx wrangler dev --local`.

**Roll back:** `git revert` the Worker change and `npm run deploy`, or in the
dashboard `Workers & Pages -> portfyl-beta-proxy -> Deployments`, roll back to
the previous version. It takes seconds, needs no DNS change and leaves nothing
else to undo.

### Option B: Custom Error Rule (only after upgrading the zone to Pro)

Use it if you want a second layer that also covers a failure of the Worker
itself. It does not need the Worker diff.

1. Dashboard, `portfyl.com -> Billing`, upgrade to **Pro** (owner action, it
   costs money).
2. `Rules -> Overview -> Create rule -> Custom Error Rule`, name `Outage page`,
   Edit expression:
   `(http.response.code ge 500 and http.response.code le 599 and not starts_with(http.request.uri.path, "/api/") and any(http.request.headers["accept"][*] contains "text/html"))`.
   Response type **HTML response** (inline: the file is under the 10 KB limit),
   paste the whole of `frontend/public/errors/outage.html`, response code `503`,
   then Deploy. The API equivalent (token with *Custom Error Rules > Edit*) is
   `PUT /zones/229f36f4679011c026f59c805aea1c12/rulesets/phases/http_custom_errors/entrypoint`
   with one rule: `action: "serve_error"`, `action_parameters: {content_type:
   "text/html", status_code: 503, content: "<the page>"}`, the same expression.
   Do not use the Error Page `500_errors` for this: it ignores `500` and `503`.
3. Test: there is no safe way to make production answer `5xx`, so do not try.
   Save the rule as a **Draft** first and check the page in a browser, deploy it
   only after the owner approves, then confirm
   `curl -i -H "Accept: text/html" https://portfyl.com/` is still `200` and
   `/api` is untouched. The real behaviour shows at the first outage.
4. **Roll back:** disable or delete the rule in `Rules -> Overview`, or `PUT`
   the entrypoint with an empty `rules` list. Nothing else changed.

### Decision for the owner

Approve **Option A**: free, review plus `npm run deploy`. Option B costs a Pro
plan and is only worth it as a second, independent layer.

## Public /pricing on portfyl.com (Cloudflare Access path list)

Roadmap W9, item 177. The Access application `Portfyl testing`
(`035de1d7-6186-4ba5-b240-4602b54d264d`, account
`3916fe593a206440d1e59cc339abff7f`, policy `Only me`) protects `portfyl.com`
path by path, and `/pricing` is one of its destinations. Anonymous visitors
and search bots therefore get a `302` to `portfyl.cloudflareaccess.com`
(measured 2026-11-22, `docs/operations/2026-11-22-seo-baseline.md` finding 2).
The path list lives **only in the Cloudflare dashboard**, not in this repo
(`docs/operations/portfyl-access-before-public-home.json` is a
pre-2026-09-11 snapshot, not the live list), so this is a manual step. Nothing
in the code or Worker adds Access to `/pricing`; the app serves it as the
`noindex` SPA shell (`backend/spa_serving.py`).

Do it **when payments go live or the pricing page is meant to be public**, not
before: until then Access hides an unfinished page. The page itself needs
`/api` for plans and the signed-in state, and `/api` stays behind Access, so
check first that an anonymous visitor sees a usable page (and make the page
degrade for signed-out users) before removing the path.

1. Save the application as it is now, for rollback:
   `GET /accounts/3916fe593a206440d1e59cc339abff7f/access/apps/035de1d7-6186-4ba5-b240-4602b54d264d`
   (dashboard: Zero Trust, Access, Applications, `Portfyl testing`, Edit).
2. Remove only the `portfyl.com/pricing` destination (dashboard: Edit,
   Application domain, delete that row, Save). By API, `PUT` the same URL with
   the saved body minus the `{"type": "public", "uri": "portfyl.com/pricing"}`
   entry in `destinations` (and the `portfyl.com/pricing` entry in
   `self_hosted_domains` if present); keep policies, IdP and session fields as
   saved. Do **not** add a wildcard or apex bypass: a path inherits to its
   descendants, so everything else in the list must stay as it is.
3. Check anonymously (no cookies):
   `curl -sI https://portfyl.com/pricing` must answer `200` with
   `x-robots-tag: noindex, nofollow` (still not indexable until the page is
   added to `frontend/src/seo/publicPages.js`), while `/dashboard`, `/login`,
   `/api/auth/me` and `/settings` still answer `302` to Access.
4. Roll back by putting the destination back (dashboard row, or `PUT` the
   saved body).

## Static asset caching

`/assets/*` is served by `spa_serving.ImmutableStaticFiles` with
`Cache-Control: public, max-age=31536000, immutable` (Vite hashes every file
name there). `index.html`, prerendered pages and other root files stay
`no-cache` and revalidate through their ETag. Cloudflare's "Browser Cache TTL:
4 h" zone setting should only raise a TTL that the origin sets lower, not
shorten this header (unverified); after a deploy confirm with
`curl -sI https://portfyl.com/assets/<a hashed file>` (a hashed file name is in
`view-source:https://portfyl.com/`).

## Unknown URLs answer 404

`dist/app-routes.json`, written by the build from
`frontend/src/routes/appPaths.js`, is the list of paths the SPA serves. Any
other path gets the app shell (`noindex`) with a real HTTP `404`
(`spa_serving.is_unknown_app_path`). When a new page is added, `appPaths.js`
must list it (`appPaths.test.jsx` fails otherwise); an older build without the
file keeps answering `200`.

## Ongoing rules

- Scheduler schedules, retry limits, and JSON health matching are versioned
  in `deploy/operations.json`; alert policy templates are in
  `deploy/monitoring-policies.json`. See
  `docs/operations/scheduler-monitoring.md` for verification and recovery.

- **Always migrate before you deploy** (step 5) — never redeploy the service
  image without first running `deploy/run-migrations.ps1` against the same
  database.
- **Redeploy after backend or frontend changes**: follow "Routine redeploy"
  above (secrets and other settings persist across redeploys unless you
  change them).
- **Back up / restore**: Neon takes continuous WAL-based backups
  automatically (point-in-time recovery); see
  `docs/operations/neon-backup-restore.md` for the recovery-branch drill and
  `deploy/validate-restore.py` for verifying a restored branch before you'd
  ever trust it.

## Notes / risks

- **Cold start**: the first request after idle spins the container up. The
  paid escape hatch is `--min-instances=1`, which you almost certainly don't
  want at low traffic.
- **Region**: whatever you pick for `$REGION`, keep the Cloud Run service and
  the Neon project in matching metros to minimize latency — `europe-west3`
  (GCP) + `eu-central-1` (Neon/AWS), both Frankfurt, is the pairing for a
  Central European audience.
- Paid plans use Stripe Managed Payments (see "Stripe Managed Payments"
  above); they stay off until `PORTFYL_BILLING_ENABLED=1` is deployed. The
  product plan is `docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md`.
