# Free-tier limits vs usage

Last updated: 2026-12-17 (audit item 66; vendor consoles read for Brevo, Firebase, Sentry, PostHog bundle, Neon, Cloud Run credit, Turnstile)

Portfyl runs on the free tier of several vendors. This page puts the limit, how
Portfyl consumes it, where to read the current usage, and what happens at the
limit side by side, so the founder can see a problem before a service stops.

Rules for this page:

- `Verified = code` means the row was derived from this repository.
- `Verified = vendor page (2026-12-06)` means the number was read from the
  vendor's official page on that date (see Sources).
- `Verified = UNVERIFIED - check vendor console` means the number could not be
  confirmed from the repo or a vendor page. Do not rely on it.
- Current usage is **not** stored anywhere in the repo. Every "usage" cell is a
  place to look, not a number.

## Summary table

| Service | Limit (free tier) | Where to see current usage | Action threshold (80%) | Verified |
|---|---|---|---|---|
| Neon, compute | 100 CU-hours per project per month; compute scales to zero after 5 minutes idle | Neon console, project, Billing / Usage ("Compute") | Warn at 80 CU-hours | vendor page (2026-12-06); the figure 100 also in `deploy/cloudrun.md` (code) |
| Neon, storage | 1 GB per project, 20 GB total across projects | Neon console, project dashboard, "Storage" | Warn at 0.8 GB | vendor page (2026-12-06) |
| Brevo, transactional e-mail | 300 e-mails per day including transactional (resets daily, no rollover); up to 1,000 more transactional e-mails wait in a retry queue, the rest are not delivered; a monthly cap is not stated by Brevo | Brevo, Transactional, Logs / Statistics; no in-app counter | Warn at 240 sends in a day | vendor console (Brevo, Campaign usage and plan, 2026-12-17): Free plan, 300 e-mails per day, no monthly cap shown in the console; usage 2026-11-10 to 2026-12-17: 14 transactional e-mails; HTTP status at the limit still unknown |
| Sentry (backend and frontend) | 5k errors, 5M spans, 50 replays (Developer plan); the reset period is not stated on the pricing page | Sentry, Settings, Subscription / Stats | Warn at 4k errors | vendor console (Settings, Subscription, 2026-12-17): Developer plan, 5,000 errors per month, usage period 2026-12-17 to 2027-01-16 (monthly), Business trial until 2026-12-31 with 995,000 gifted errors; backend `SENTRY_DSN` is set in production (Cloud Run revision `portfyl-00048-ckr`); frontend `VITE_SENTRY_DSN` not set: no `ingest.sentry.io` request on `portfyl.com` (owner, DevTools Network, 2026-12-17) |
| PostHog | 1,000,000 analytics events per month, shared across projects, resets monthly with or without a card | PostHog, Billing / Usage; the runbook's "Quota remaining" check | Warn at 800,000 events | vendor page (2026-12-06); same number recorded in `docs/operations/posthog-activation-analytics.md` section 2 (code) |
| Firebase Authentication | No hard MAU cap is stated on the limits page; it lists daily quotas instead (below). A free MAU allowance exists for Identity Platform but the pricing page did not load | Firebase console, Authentication, Usage; Google Cloud console, Quotas | Warn at 80% of any daily quota in the next table | daily quotas: vendor page (2026-12-06); plan Blaze, not upgraded to Identity Platform (Firebase console and Identity Toolkit config, 2026-12-17), 5 users; the MAU allowance for Identity Platform does not apply (not upgraded) |
| Cloud Run | Not recorded in the repo; free-tier numbers still to verify on Google's pricing page | Google Cloud console, Billing | not set | vendor console (Billing, Credits, 2026-12-17): welcome credit CZK 6,313.64 left of 6,314.33, expires in 23 days (about 2027-01-10); free-tier numbers UNVERIFIED |
| Cloudflare Turnstile | Not recorded in the repo; the console shows no limit | Cloudflare dashboard, Turnstile | not set | vendor console (2026-12-17): one widget "Portfyl sign-up", mode Managed, 1 hostname, no pre-clearance; the Free-plan limits are not shown in the console and stay UNVERIFIED |

Firebase Authentication daily quotas, from the Spark (free) plan section of
Firebase's limits page (vendor page, 2026-12-06):

| Quota | Free value |
|---|---|
| Daily active users (Tier 1) | 3,000 per day |
| Verification e-mails | 1,000 per day |
| Password-reset e-mails | 150 per day |
| New accounts per IP address | 100 per hour |
| Verification-code SMS | only on the pay-as-you-go (Blaze) plan; limits 3,000 per day |

Portfyl does not use phone or SMS sign-in (`KNOWN_SIGN_IN_PROVIDERS` in
`backend/firebase_identity.py` is `password` and `google.com`), so the SMS row
is not a risk today (code).

## Neon

- **How Portfyl consumes it.** Compute time is consumed whenever anything
  queries the database, because Neon suspends compute only after an idle
  period. Cloud Run runs with `--min-instances=0`, and the Cloud Scheduler jobs
  (`alerts`, `autosync`, `rate_limit_cleanup`, `broker_backfill` hourly,
  `dividends` every 12 hours, `account_deletion_cleanup` daily) each wake the
  database (code: `deploy/cloudrun.md`, `docs/operations/scheduler-monitoring.md`).
  Storage grows with imported transactions and price/market caches per
  workspace.
- **Incident history (code).** `deploy/cloudrun.md` and
  `docs/operations/scheduler-monitoring.md` record two causes of burnt compute:
  a 1-minute `portfyl-broker-backfill` cron kept Neon awake around the clock and
  exhausted the free 100 CU-hour quota (the Cloud Run runbook says 2026-10-19 in
  one place and 2026-10-27 as the date of the hourly fix in another); and the
  uptime check used to hit `/health`, whose `SELECT 1` every 5 minutes also
  prevented scale-to-zero. The uptime check now polls `/livez`, which touches
  no database (`backend/main.py`).
- **Where to see usage.** Neon console, Billing / Usage. In the app, `/health`
  shows the heartbeat of each hourly job; a stale job heartbeat is an early sign
  that the database was unreachable (see "What happens when exhausted").
- **What happens when exhausted.** Per Neon's pricing page, running out of
  CU-hours suspends compute until the next billing period, and exceeding 1 GB of
  storage blocks writes; no data is deleted. For Portfyl that means every
  database-backed request fails: `/livez` stays `ok`, `/health` returns
  `degraded` with `database: error` (code: `backend/main.py`), and the 5xx
  alert policy in `deploy/monitoring-policies.json` fires. The Cloudflare
  Worker outage page (`deploy/cloudrun.md`) is shown when the origin answers
  5xx.
- **Action threshold.** At 80 CU-hours (compute) or 0.8 GB (storage): look at
  the Neon usage graph for a flat, always-on line (something keeps compute
  awake), then check the scheduler cron schedules before paying for a plan.
- **Verified.** 100 CU-hours: vendor page (2026-12-06) and repo (code). The
  repo does not state the storage limit; 1 GB per project is vendor page only.
  The project memory says the quota resets 2026-11-01; Neon's page says the
  limit renews at the next billing period, so the exact reset day for this
  project is UNVERIFIED - check vendor console.

## Brevo (transactional e-mail)

- **How Portfyl consumes it.** One message per e-mail sent from
  `backend/emails/` through `BrevoTransport.send` (`POST /v3/smtp/email`). The
  kinds are in `EmailKind` (`backend/emails/catalog.py`): `verify_email`,
  `password_reset`, `password_changed`, `account_deleted`, `new_sign_in`, and
  `account_deletion_scheduled` (no longer sent). Volume therefore scales with
  sign-ups, password resets and one `new_sign_in` alert whenever a session comes
  from a new `(country, browser family, OS family)` (`backend/sign_in_alerts.py`).
  Rate limits per IP and per address cap abuse: `RATE_LIMIT_AUTH_EMAIL_LIMIT=10`
  per 600 s per IP and `RATE_LIMIT_AUTH_EMAIL_TARGET_LIMIT=3` per 900 s per
  address (`deploy/cloudrun.md`). A password reset that sends nothing calls
  `GET /v3/account` once instead (`BrevoTransport.probe`); that is an API call,
  not an e-mail.
- **Shared quota.** `deploy/cloudrun.md` says Firebase's own fallback e-mails
  "also go out through Brevo (SMTP)". The Portfyl mailer and Firebase's
  fallback therefore draw from the same Brevo account and the same daily limit.
- **Where to see usage.** Brevo, Transactional, Logs and Statistics (menu names
  change). In the app there is no counter.
- **What happens when exhausted.** Brevo's help center (2026-12-17) says up to
  1,000 transactional e-mails over the cap are held in a retry queue and anything
  beyond it is not delivered. So a verification or reset e-mail may arrive late,
  after its one-time code has expired. The code has no quota-specific handling.
  The HTTP status Brevo returns at that point is not documented; if it is
  HTTP 429 or 5xx, `BrevoTransport` counts it as an outage-type failure, and after
  3 in a row (`FAILURE_THRESHOLD`) the mailer reports unavailable for 300 s
  (`COOLDOWN_SECONDS`). Both e-mail endpoints then answer `503 email_unavailable`
  and the frontend falls back to Firebase's own e-mail, which goes through the
  same Brevo account (code: `backend/emails/transport.py`,
  `backend/routers/auth_email.py`). Any other 4xx counts as a refused single
  message and does not move the health flag. Best-effort notices
  (`password_changed`, `account_deleted`, `new_sign_in`) are not retried and have
  no outbox, so they are lost (`deploy/cloudrun.md`). A full outage has no
  fallback, so new users could not verify their address.
- **Action threshold.** 240 sends in one day (80% of 300). Also act when the
  logs show `Mailer switched off for 300 s`.
- **Verified.** Vendor console, Brevo "Campaign usage and plan" (2026-12-17): Free plan,
  300 e-mails left for the day (daily limit 300), 0 prepaid e-mail credits, no monthly
  cap shown. Usage from 2026-11-10 to 2026-12-17: 14 transactional e-mails. The HTTP
  status Brevo returns when the daily cap is hit is still UNVERIFIED (not in the console
  or the help center).
- **Way out.** Starter and higher have no daily limit; Starter costs USD 9 a month for
  5,000 e-mails a **month** (price list of this account, 2026-12-17), which is less than
  Free allows at full use. See `CHECK.md` 11.4. Mail sent by hand from
  `support@portfyl.com` through Brevo SMTP (`CHECK.md` 11.3) uses the same quota.

## Sentry

- **How Portfyl consumes it.** Both sides are opt-in and a no-op without a DSN.
  Backend: `backend/error_monitoring.py` initializes only when `SENTRY_DSN` is
  set and not under `PORTFYL_TESTING`; `SENTRY_TRACES_SAMPLE_RATE` defaults to
  `0`, so no performance spans are sent unless set. Frontend:
  `frontend/src/errorMonitoring.js` loads `@sentry/react` only when
  `VITE_SENTRY_DSN` is baked into the build, with `VITE_SENTRY_TRACES_SAMPLE_RATE`
  defaulting to `0`; it is initialized at startup in `frontend/src/main.jsx` and
  called from `RouteBoundary.jsx` for render errors. There is no session replay
  configuration, no `sampleRate` for errors, and no error rate limit in the repo
  (code), so one broken release on a busy page can burn the whole error quota
  quickly: each failing visitor can send an event.
- **Where to see usage.** Sentry, Settings, Subscription (or Stats).
- **What happens when exhausted.** Sentry's quota page says events over quota
  "will not be accepted". Nothing in Portfyl depends on Sentry: the SDK calls
  are fire-and-forget and the app keeps working. The loss is visibility: errors
  stop being recorded, and the log-based Cloud Monitoring policies in
  `deploy/monitoring-policies.json` still work.
- **Action threshold.** 4k errors in the period. First reaction: fix the noisy
  error or add a `sample_rate`, not a paid plan.
- **Verified.** 5k errors, 5M spans, 50 replays: vendor page (2026-12-06). Vendor
  console (2026-12-17): Developer plan, 5,000 errors per month, monthly period
  2026-12-17 to 2027-01-16, no payment method on file. A Business trial with 995,000
  gifted errors runs until 2026-12-31, after which only the 5,000 apply. Backend DSN is set in
  production (secret `portfyl-sentry-dsn`, revision `portfyl-00048-ckr`); the
  frontend `VITE_SENTRY_DSN` is baked into the build and is not set (no request to `ingest.sentry.io` on `portfyl.com`, DevTools Network, owner, 2026-12-17).

## PostHog

- **How Portfyl consumes it.** Only an allow-list of 13 analytics events, only
  after the visitor accepts the analytics banner, and only when the build has
  `VITE_POSTHOG_KEY` plus `VITE_POSTHOG_HOST=https://eu.i.posthog.com`
  (`frontend/src/analytics/analyticsClient.js`,
  `docs/operations/posthog-activation-analytics.md`). Autocapture, pageview
  capture, session recording, surveys, and feature flags are all off, so only
  the Analytics events resource is used. A pending or rejected choice gets a
  no-op adapter: nothing is sent.
- **Production state (code).** `deploy/cloudrun.md` and the runbook say the two
  variables are withheld from production builds until the privacy notice has
  legal review, so current production usage is expected to be 0 events. Whether
  that is still true on the live bundle is UNVERIFIED - check vendor console.
- **Where to see usage.** PostHog, Billing / Usage; the runbook lists "Quota
  remaining" in its first-month monitoring checks.
- **What happens when exhausted.** The runbook says with no card ingestion
  stops until the next cycle; PostHog's pricing page adds that the allowance
  "resets every month, whether or not you have a card on file", and that usage
  above 1,000,000 events is billed if a card is on file. In the code every
  `capture()` swallows adapter failures, so the product is unaffected.
- **Action threshold.** 800,000 events in the month. Do not add a card
  reactively (runbook rule).
- **Verified.** 1,000,000 events per month: vendor page (2026-12-06) and the
  runbook (code, recorded 2026-09-19). Production bundle (2026-12-17, owner, DevTools
  Network on `portfyl.com` in a private window): no request to `eu.i.posthog.com`, so the
  analytics key is still withheld. PostHog usage in the console was not read.

## Firebase Authentication

- **How Portfyl consumes it.** Firebase only verifies identity: the browser signs
  in by e-mail and password or Google popup, and the backend calls
  `verify_id_token(..., check_revoked=True)` once per session exchange
  (`backend/firebase_identity.py`), then issues its own opaque session
  (`backend/auth.py`). So a Firebase "active user" is counted per sign-in or
  token refresh, not per page view. The verification and reset e-mails are sent
  by Brevo first, and Firebase's own sender is only a fallback.
- **Where to see usage.** Firebase console, Authentication, Usage; Google Cloud
  console, Quotas. Also, unverified accounts accumulate: the runbook says an
  abandoned, never-verified Firebase account must be cleaned by hand
  (`deploy/cloudrun.md`, no automated purge), so a spam wave of registrations
  inflates the user list.
- **What happens when exhausted.** Not documented in the repo. Sign-in and
  e-mail requests would fail at the Firebase call, so users could not sign in or
  register; existing Portfyl sessions (opaque, server-side) would keep working
  until they expire. New identities also have to pass Cloudflare Turnstile
  (`backend/turnstile.py`), which limits automated sign-up volume, but Turnstile
  does not cover the Firebase account itself or the verification e-mail request
  (`deploy/cloudrun.md`).
- **Action threshold.** 80% of any daily quota in the Firebase table above, for
  example 2,400 daily active users or 120 password-reset e-mails per day.
- **Verified.** Daily quotas: vendor page (2026-12-06). Plan and users (2026-12-17):
  project `portfyl-cloud-fstxby` is on the Blaze plan (owner, Firebase console), has 5
  users, and is not upgraded to Identity Platform (Identity Toolkit config
  `subtype: FIREBASE_AUTH`, read-only), so the Identity Platform monthly-active-user
  allowance does not apply. The project is billed to the old billing account
  `01951C-ABDF80-E73236`, not to the production account used by Cloud Run. That old account is Active, spend in the last 30 days 1 CZK (owner, Google Cloud Billing, 2026-12-17); card and remaining credits not checked.

## Cloud Run and Cloudflare Turnstile

The repo has no free-tier numbers for these two. Facts that are in the repo:

- Cloud Run runs with `--min-instances=0 --max-instances=5 --cpu=1 --memory=1Gi`
  and request-based billing (`deploy/cloudrun.md`). The memory notes say prod
  runs on a GCP trial whose credit expires about 2027-01-10. Vendor console
  (Billing, Credits, 2026-12-17, production account `01FE9A-51DB4B-1D4009`): welcome
  credit CZK 6,313.64 left of CZK 6,314.33, status "expiring in 23 days". After it
  ends, the account bills the card normally.
- Cloudflare Turnstile is a managed widget on new sign-ups only; existing users
  never load it (`deploy/cloudrun.md`, "Sign-up bot check"). If Turnstile or
  Cloudflare is unavailable, `/auth/session` answers `403 bot_check_failed` and
  creates nothing, so new sign-ups fail closed. Vendor console (2026-12-17): one
  widget "Portfyl sign-up", mode Managed, 1 hostname, no pre-clearance. Turnstile's
  free limits are not shown in the console and are still UNVERIFIED (check Cloudflare's
  Turnstile documentation).

## How to refresh this table

Monthly, owner: the founder. Put a reminder on the first day of each month.

1. Open each console in the "Where to see current usage" column and note the
   used amount against the limit. Record the date and the percentage in the
   commit message or a short note; this page keeps limits, not readings.
2. Anything at or above 80% gets an owner and a decision (fix the cause, drop a
   feature, or pay) before the end of that week.
3. Re-read each vendor's pricing page. If a limit changed, update the table and
   the "vendor page" date. If you could not open the page, leave the cell as
   UNVERIFIED.
4. Check `/health` for stale job heartbeats and the Cloud Monitoring alerts for
   the month.
5. Update "Last updated" at the top.

## Things I could not verify

- What HTTP status Brevo returns when the daily cap is hit (the limit and plan were verified in the vendor console on 2026-12-17).
- Firebase Authentication monthly-active-user allowance for an Identity Platform upgrade (the project is not upgraded, so it is not in use; plan and users verified 2026-12-17).
- Sentry: what happens at the limit on the Developer plan (quota is monthly and production backend DSN is set, verified 2026-12-17).
- Neon storage limit as applied to this project, and the exact reset day of the
  compute quota. Console 2026-12-17: Free plan, History window 6 h, project list shows
  "Usage since Dec 1, 2026" (so the period starts on the 1st; the next reset is
  inferred as 2027-01-01, not written by Neon). The Cloud Run runbook gives both
  2026-10-19 and 2026-10-27 for the backfill-cron incident (history only).
- Cloud Run free-tier numbers (the remaining trial credit was read on 2026-12-17); Cloudflare Turnstile Free-plan limits (the widget itself was read on 2026-12-17).
- Current usage of every service. No usage number is stored in the repo.

## Sources

All read on 2026-12-06.

- Neon pricing: <https://neon.com/pricing>
- Sentry pricing: <https://sentry.io/pricing/>
- Sentry quotas: <https://docs.sentry.io/pricing/quotas/>
- PostHog pricing: <https://posthog.com/pricing>
- Firebase Authentication limits: <https://firebase.google.com/docs/auth/limits>
- Brevo: <https://www.brevo.com/features/email-api/> and
  <https://help.brevo.com/hc/en-us/articles/208580669> (the second one read in a
  browser on 2026-12-17: confirms 300 a day and the retry queue)
- Repo: `deploy/cloudrun.md`, `docs/operations/scheduler-monitoring.md`,
  `docs/operations/posthog-activation-analytics.md`, `backend/emails/transport.py`,
  `backend/error_monitoring.py`, `frontend/src/errorMonitoring.js`,
  `frontend/src/analytics/analyticsClient.js`, `backend/firebase_identity.py`,
  `backend/main.py`

## Related

- Architecture: [[Deploy and operations]] · [[Jobs and Cloud Scheduler]]
- Code: [[emails.transport]] · [[error_monitoring]] · [[firebase_identity]] · [[deploy.cloudrun (md)]]
- Docs: [[operations/scheduler-monitoring]] · [[operations/posthog-activation-analytics]] · [[operations/neon-backup-restore]]
