# Provider daily caps and provider status in /health

Two small guards against outside services (audit items 55, 63, 64, 71). Both
need no new mandatory setting and no migration.

## Daily call caps (`backend/provider_budget.py`)

Every real outbound request to a paid or small-quota API first counts against a
per-day cap (UTC day). Past the cap the call is refused and the caller shows its
normal "unavailable" error (Alpha Vantage: HTTP 502 on the politician-trades
route; OpenFIGI: an import preview error "try the import again tomorrow").
Cache hits cost nothing.

| Provider | Setting (optional) | Default per UTC day | Where it is counted |
|---|---|---|---|
| Alpha Vantage | `PORTFYL_DAILY_CAP_ALPHAVANTAGE` | 25 (the free tier) | `alphavantage_client._get`, after the key check |
| OpenFIGI | `PORTFYL_DAILY_CAP_OPENFIGI` | 2000 requests (each carries 10 lookups, 100 with a key) | `OpenFigiClient.map_isins`, per HTTP request |
| FMP | `PORTFYL_DAILY_CAP_FMP` | 250 (the free tier) | nothing yet: there is no FMP client in the code, the cap is ready for one |

Rules:

- Unset uses the default. A value that is not a non-negative integer logs a
  warning and uses the default.
- `0` blocks the provider completely. This is also the quickest kill switch if a
  provider bill or quota looks wrong (set the variable and deploy a revision).
- Cloud: one counter shared by all instances, kept in the existing
  `rate_limit_buckets` table (rule name `provider_<name>_daily`, one-day window).
  If the counter cannot be read or written, the call is refused (fail closed).
  The rows expire and are removed by the existing `rate_limit_cleanup` job.
- Local edition and tests: a counter inside the process.
- Raise the Alpha Vantage cap together with the paid plan: the default 25 matches
  the free tier and would otherwise throttle a paid key.
- Per workspace limits (audit 20) are a separate, later task.

### Note for `deploy/cloudrun.md` (integrator)

Add to the optional settings list, next to `OPENFIGI_API_KEY`: the three
`PORTFYL_DAILY_CAP_*` variables above (plain env vars, not secrets, all optional)
and a sentence pointing here. Nothing else in the deploy changes.

## Provider status in /health (`backend/provider_health.py`)

`/health` now has `checks.providers` with `yahoo`, `brevo`, `stripe` and
`firebase`. It never calls a provider. Each real call site records its outcome
in memory, and `/health` reads that:

| Status | Meaning |
|---|---|
| `ok` | the most recent call succeeded |
| `degraded` | the most recent call failed with an outage-type failure (timeout, network error, HTTP 429 or 5xx, Firebase unavailable); for Brevo also when its health flag switched sending off |
| `unknown` | nothing finished in the last 15 minutes (no traffic is not an outage); also right after a new instance starts |
| `disabled` | not configured: no Brevo mailer or console transport, billing off (`PORTFYL_BILLING_ENABLED` not 1) |

Things to know when reading it:

- It is per Cloud Run instance. Two requests to `/health` can hit different
  instances and show different states. Treat `degraded` as a hint, then look at
  Cloud Run logs.
- The overall `status` is deliberately NOT affected by providers. It still
  depends only on the database and the scheduler heartbeats, so the existing
  "Dependency health" alert does not page for someone else's outage. Do not
  add providers to that alert without deciding that on purpose.
- Yahoo: an empty answer for one ticker is not counted as an outage (delisted
  tickers are normal). Yahoo failing in a way yfinance hides (it often returns
  empty data instead of raising) shows as `unknown`, not `degraded`.
- Firebase: only outage-type errors count. A rejected, expired or revoked token
  does not.
- Stripe: only when billing is on. The daily `billing_reconcile` heartbeat in
  `scheduler` also covers it.
- The output holds only the status and two ISO timestamps per provider: no
  keys, addresses, URLs or error text.

## Related

- Architecture: [[Deploy and operations]] · [[Jobs and Cloud Scheduler]]
- Code: [[main]] · [[provider_health]] · [[provider_budget]] · [[emails.transport]] · [[market_data]]
- Docs: [[operations/scheduler-monitoring]] · [[operations/free-tier-limits]]
