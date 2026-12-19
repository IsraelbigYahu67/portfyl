# Portfyl

Portfolio analytics for a Trading 212 / IBKR investor. Import broker CSVs (or
sync via API), then view performance, allocation, dividends, and tax
reports across one or more portfolios. (The DeepSeek AI assistant was removed
on 2026-10-18; any future AI feature needs a new DPA/transfer review first.) Now multi-tenant
(Firebase-verified identities, workspace-scoped PostgreSQL data) —
**a multi-user SaaS conversion is in progress**, with tenant isolation and the
edition boundary, first-run onboarding and Stripe checkout done (payments stay off until enabled); see below.
(Formerly "Snowball Analytics" — some internal identifiers still carry the
`sb_` prefix for backwards compatibility; see the naming notes below.)

## In-progress: multi-user SaaS conversion

Portfyl is being converted from a single-user self-hosted app into a two-edition
product. Full spec, market research, architecture, tier pricing, and phased
rollout plan:
**`docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md`** — read it
before starting any auth, tenancy, database, or billing work.

- `PORTFYL_EDITION=local` — the owner's private instance. Keeps Tax Report. No billing.
  The Screener and Options pages were removed from the frontend on 2026-11-04 and
  the Screener backend on 2026-12-08 (git history has them); the `options` router
  remains on purpose (Pro-plan capability, tenancy matrix, IBKR `options_trades`).
- `PORTFYL_EDITION=cloud` — multi-tenant SaaS with Free / Investor EUR 5.99 /
  Pro EUR 9.99 plans (monthly only, VAT included, 10-day Pro trial without a card (`backend/trials.py`)). Payments use
  **Stripe Managed Payments** (Stripe/Link is the merchant of record):
  `backend/routers/billing.py` (Checkout, Customer Portal, signed webhook),
  `backend/billing_sync.py` (projects the re-fetched Stripe Subscription into
  `subscriptions`; daily `billing_reconcile` job) and `entitlements.py`, which
  lets a live subscription win. Billing is off until `PORTFYL_BILLING_ENABLED=1`
  (see "Stripe Managed Payments" in `deploy/cloudrun.md`); until then the
  pricing page's no-payment `/api/test-plans` switch is mounted, and once on it
  is unmounted and ignored. Managed Payments checkout cannot show custom text,
  so the immediate-start / 14-day-withdrawal consent is collected on the
  pricing page and audited (`billing.checkout.created`). The trial is
  Portfyl-owned state, not Stripe: `trial_grants` (tenant, RLS) plus global HMAC
  guard tables `trial_identities` / `trial_ip_marks` / `trial_broker_marks`
  (migration `0027_free_trial`); env `PORTFYL_TRIAL_DAYS` (default 10, `0` = off)
  and secret `PORTFYL_TRIAL_FINGERPRINT_KEY` (required while on; see
  `deploy/cloudrun.md`). `resolve_entitlements` order: live subscription,
  private test selection, active trial, active referral grant, Free. The
  **referral program** (plan `2026-11-28-portfyl-growth-channels` §G5, in
  progress behind `PORTFYL_REFERRALS_ENABLED`, default off, applied only after
  `PORTFYL_BILLING_ENABLED=1`) is Portfyl-owned like the trial: an invited
  user gets the normal trial and the code only assigns the referrer; the
  referrer earns 1 month of Pro (an entitlement grant, not a Stripe coupon)
  when the invited workspace first pays an invoice, at most 12 rewarded
  referrals a year, and sees only counts, never who joined. It uses global
  tables `referral_codes` / `referrals` / `referral_rewards` (user IDs only, no
  portfolio data; RLS treatment pending security review) and reuses the trial
  fingerprints as abuse guards, rejecting a match silently. A referrer who
  already pays gets their next monthly invoice free: a 100 % once-coupon put on
  their Stripe subscription (`backend/referral_credit.py`), applied only with
  `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1` and `PORTFYL_REFERRAL_COUPON_ID`
  (otherwise the reward stays `earned`); Managed Payments behaviour is
  unverified until the sandbox check in `deploy/cloudrun.md`. A reward is
  revoked when the invitee gets the money back (withdrawal, deletion inside the
  14 days, a full refund in Stripe; `backend/referrals.py`
  `revoke_for_referred_workspace`); an already consumed discount is kept.
  Tax Report and
  Screener are **permanently excluded from cloud** — not deferred, a deliberate
  product decision (see plan §2, §7, §12).
- **Workstreams B (PostgreSQL/Alembic foundation), C (Firebase identity,
  `User → Membership → Workspace` tenancy, UUID API IDs, forced PostgreSQL
  RLS), and D (KMS/Fernet encrypted secrets, external Cloud Scheduler jobs,
  redacted logging, dead-letter state, audit log, and subsystem health) are
  DONE** — the finished plans were deleted on 2026-11-18; see
  `docs/finished.md` and git history
  (`git log --diff-filter=D -- docs/superpowers/plans/<file>`) for the B/C
  (`2026-09-01-portfyl-multiuser-foundation`) and D
  (`2026-09-04-portfyl-secrets-jobs`) records. The **technical
  edition/capability boundary is also DONE**
  (`2026-09-03-portfyl-edition-boundary`, same place). Cloud does not register or bundle Tax Report/Screener; local keeps Tax Report.
  **Everything in the rest of this file now describes
  that implemented state**, not the old single-user SQLite one. What's
  **still pending**: Workstream A's external product/data validation and
  commercial market-data rights, and switching live payments on. Empty workspaces
  now receive unified demo/import/broker onboarding, and CSV imports require a
  duplicate-aware preview before commit with a guarded 24-hour undo point. Don't
  reintroduce single-user/`owner_id="default"`/SQLite-primary
  assumptions anywhere in this codebase — that state is gone, not deferred.
- Deploy stack for the cloud edition: **Google Cloud Run + Neon (managed
  PostgreSQL) + Cloudflare** (domain + DNS for portfyl.com) — see
  `deploy/cloudrun.md` for the runbook, `docs/operations/sqlite-to-neon-migration.md`
  for the one-off owner data import, and
  `docs/operations/neon-backup-restore.md` for the PITR restore drill.
- The kickoff prompt for the now-completed Workstreams B + C work
  (`2026-09-01-portfyl-multiuser-foundation-prompt`) was deleted with the other
  finished plans; it is in git history (historical reference — useful for
  *why* a given file looks the way it does, not a to-do list).

## Pre-launch verification: `CHECK.md`

Everything that has to be checked or done **by hand before launch** (public
cloud sign-up, switching on `PORTFYL_BILLING_ENABLED=1`, a new paid or
legally required feature) goes into **`CHECK.md`** in the repo root, not
into a plan, a hub or the final message only.

- Write it **step by step** for a beginner: each item has **Proč** (why, with
  the law or risk), **Postup** (numbered steps: exact pages, buttons, commands,
  test cards, SQL), **Má vyjít** (the concrete expected result, so a pass or a
  fail is obvious) and **Stav** (left empty; the owner fills in date, who and the
  actual result). Czech, like the existing items.
- Add an item **in the same change** that creates the need for it (code that can
  only be proven in Stripe test mode, an e-mail, a legal text placeholder, a
  test suite that could not run here). Put it in the matching section; never
  delete checked items (they are the evidence).
- When reporting work as done, name the `CHECK.md` items that still have to be
  run, instead of calling the feature verified.

## Fixing a mechanic: check portfyl.com too

When you change or fix a mechanic (a calculation, what a field means, an API
response, a shared component's behavior or look), check whether the public
site **portfyl.com** uses it too, and fix it there **in the same change**.
The public pages reuse app components with their own data and texts, so a fix
made only in the app leaves the website wrong. Grep `frontend/src` for the
component, function and field names, not only the app pages. Places to check:

- **Landing mini demos and their data:** `frontend/src/demo/demoPortfolio.js`,
  `frontend/src/components/showcase/` (`showcaseMath.js`, the panels) and
  `frontend/src/components/landing/minidemo/`. They render the same charts and
  tables as the app (e.g. `PerformanceChart`) from synthetic data, which must
  carry the same fields with the same meaning.
- **Public content pages that explain how it works:** methodology, TWR vs XIRR,
  help articles and calculators in `frontend/src/pages/content/bodies/`,
  `frontend/src/lib/calculators/` and `frontend/src/seo/pages/` (bump the
  page's `lastmod`, in every language version).
- **Screenshots of the app:** `frontend/public/landing/*.webp` and
  `frontend/public/og/`. If the UI they show changed, re-shoot them, or name
  them in your final report as still showing the old UI.

Example (2026-12-18): the performance tooltip got MWRR/TWRR, and the landing
demo, which uses the same chart, had no MWRR and counted deposits as gains.

## Frontend changes: read `DESIGN.md` first

**Before making any frontend change** — new or edited page, component, chart,
color, spacing, animation, theme token or CSS — read **`DESIGN.md`** in the
repo root and follow it. It is the source of truth for the live look: the warm
organic palette (including the exact chart series colors and their order),
rounded shapes, Clay depth/shadows, typography floors, hover/motion rules
(`hover-pop-zone`, `pie-pop`, the sliding `SegmentedControl`) and a checklist.
Do not hardcode hex colors or invent new chart colors; use the tokens it names.
If your change alters the look (palette, radii, motion), update `DESIGN.md` in
the same change. The older `.stitch/DESIGN.md` is historical (periwinkle
mockup) and does not override it.

## Architecture map (Obsidian graph): read it, keep it current

`docs/` is an Obsidian vault that maps the whole codebase
(`docs/architecture/README.md`).

- **Finding things:** before searching the code blind, look at the map.
  Start at `docs/architecture/hubs/Portfyl.md` (root hub), then the area hub
  (Auth, Billing, Tenancy, Jobs, Importers, ...), then the generated note for
  a file: `docs/architecture/generated/<backend|frontend|db|ops>/<name>.md`
  (names like `routers.billing`, `pages.Pricing`, `users (table)`,
  `0027_free_trial`). Each note lists imports, importers, frontend callers,
  endpoints, tables and the docs that mention it. To answer "what uses X?",
  grep `docs/architecture/` for `[[X]]`. The code wins if a note disagrees.
- **After changing code:** generated notes come from
  `python scripts/build_obsidian_architecture.py`. A Stop hook
  (`.claude/settings.json`) runs it automatically when you finish a reply.
  Still run it (or `--verify`, which exits 1 when stale) before committing,
  and commit the `docs/architecture/generated/` changes with your code.
  Never edit generated notes by hand. On a merge conflict inside
  `generated/`, take either side and rerun the script.
- **Hand-written parts you update yourself:** the hub in
  `docs/architecture/hubs/` when you change how its area works (flow, rules,
  key files). For a new feature area, add a hub and a regex in `HUB_RULES`
  in the script. A new doc ends with a `## Related` section linking at least
  one hub. `--report` lists orphans and broken links.

## Stack

- **Backend**: FastAPI + SQLAlchemy 2.0, **PostgreSQL (Neon in prod) via
  Alembic** — there is no SQLite runtime path any more except the
  `PORTFYL_TESTING=1` in-memory fixture the fast unit suite uses (see
  `backend/database.py`'s `DatabaseSettings.from_env`, which fails closed on
  a non-PostgreSQL `DATABASE_URL` otherwise). Market data via `yfinance`;
  `pandas`/`numpy` for calcs; `httpx` for outbound calls.
- **Frontend**: React 18 + Vite 6, TailwindCSS, `recharts`, `@tanstack/react-query`,
  `axios`, `react-router-dom` 7. SPA in `frontend/src` (pages + components).
  Visual design: see **`DESIGN.md`** (warm organic Premium/Clay palette plus
  the Classic themes). Token source of truth is `frontend/src/lib/themeTokens.js`
  (applied by `App.jsx`'s `applyAppearance`) and `frontend/src/index.css`.
- **Deploy**: multi-stage `Dockerfile` → Cloud Run (multi-instance; PostgreSQL
  has no single-writer constraint). Database is Neon, reached via
  `DATABASE_URL` — nothing DB-related is baked into the image or mounted as a
  volume. See `deploy/cloudrun.md`.

## Run it

- **Dev (Windows)**: `start.bat` bootstraps the backend venv with **uv** on first
  run (`uv venv .venv --python 3.12`, then
  `uv pip install --require-hashes -r requirements.lock`),
  launches backend (`uvicorn main:app --reload`, port **8000**) + frontend
  (`npm run dev`, port **5173**) and opens the browser. Use **http://localhost:5173**
  — Vite proxies `/api` → :8000. (Install uv from
  https://docs.astral.sh/uv/ if the bootstrap step errors out.) A local
  `DATABASE_URL` pointing at PostgreSQL is required — see
  `backend/alembic.ini` / `alembic upgrade head`.
- **Backend only**: activate the `.venv` uv created, then from `backend/`,
  `python -m uvicorn main:app --reload --port 8000`.
- **Python runtime & dependency lock**: production runs `python:3.14-slim` and
  `node:22-alpine` (`Dockerfile`); CI runs the backend jobs as a matrix on
  Python **3.12** (dev) and **3.14** (prod) and the frontend on Node 22. Dev
  stays on 3.12 until the matrix has been green for two weeks, then `start.bat`
  and CI move to 3.14 (plan R2). `backend/requirements.txt` and
  `requirements-dev.txt` are the input specs (lower bounds only);
  `backend/requirements.lock` / `requirements-dev.lock` are the universal,
  hashed lock (valid on 3.12 and 3.14) that the Dockerfile, CI and `start.bat`
  install with `--require-hashes`. After changing a spec file, or to pick up
  newer versions, regenerate from the repo root (dev lock second, it is
  constrained to the prod lock) and commit both:
  `uv pip compile backend/requirements.txt --universal --generate-hashes --python-version 3.12 -o backend/requirements.lock`
  then
  `uv pip compile backend/requirements-dev.txt --universal --generate-hashes --python-version 3.12 -c backend/requirements.lock -o backend/requirements-dev.lock`
  (add `--upgrade` to the first to bump pins). The `backend-lock` CI job fails
  when the committed locks no longer match the specs. `requirements*.txt` and
  `requirements*.lock` are a **hotspot**: only one task at a time may change
  them (see "Parallel session safety").
- **Prod build**: `npm run build` emits `frontend/dist`, which FastAPI serves as a
  same-origin local-edition SPA; `npm run build:cloud` emits the cloud edition
  and then prerenders the public pages listed in `frontend/src/seo/publicPages.js`
  (`scripts/prerender.mjs` → `dist/prerendered/`, `robots.txt`, `sitemap.xml`).
  `backend/spa_serving.py` decides which file a path gets and what is
  `noindex`; see `docs/superpowers/plans/2026-11-09-portfyl-seo.md`. A new
  public page goes in `publicPages.js`, nowhere else; a content page (guide,
  explainer) is registered in `frontend/src/seo/pages/index.js` (its header
  comment is the contract) and reaches `publicPages.js` from there.
  The Dockerfile always uses the cloud build. See the SPA fallback at the
  bottom of `main.py`.
- **Login**: Firebase Authentication verifies identity, by e-mail/password or
  by a Google **popup**. Never use a redirect: `inMemoryPersistence` cannot
  survive one. The popup is Google's own (Google Identity Services, then
  `signInWithCredential`), not Firebase's `signInWithPopup`, which showed a
  `firebaseapp.com` helper window. Portfyl then issues its own opaque, revocable session
  (`backend/auth.py`, `backend/routers/auth.py`). There is no shared
  `APP_PASSWORD`/`SESSION_SECRET` any more. The verification and
  password-reset e-mails are sent by `backend/emails/` through Brevo
  (`backend/routers/auth_email.py`), with the Firebase client call as the
  fallback (`frontend/src/auth/authEmail.js`); their copy lives in
  `backend/emails/catalog.py` + `locales/`. Wave 2 adds best-effort
  `password_changed` and `account_deleted` notices (and
  `account_deletion_scheduled`, no longer sent: see below)
  (`backend/emails/notify.py`), and `/auth/session` now detects a
  password change (`users.password_changed_seen_at`) and revokes the user's
  other sessions. See
  `docs/superpowers/specs/2026-11-15-portfyl-own-emails-design.md` and
  "Portfyl e-mails" in `deploy/cloudrun.md`. **Account deletion is immediate** (since 2026-11-18): `POST
  /api/settings/account/deletion` re-authenticates, checks the typed workspace
  name, then erases the workspace (and the user and Firebase identity with its
  last workspace) in the same request, `backend/account_deletion.py`
  `delete_workspace_now`. There is no grace period or undo; the UI shows a
  warning with a 10 s countdown first. Only requests scheduled under the old
  30-day rule are still finished by the daily purge job, and
  `DELETE .../deletion` cancels those. Unauthenticated `/api` calls get
  401, and the SPA routes to `/login`/`/register` (`frontend/src/auth/`).
  A brand-new identity also passes Cloudflare Turnstile **on demand**:
  `/auth/session` answers `bot_check_required` only when it would create a
  user, and `AuthProvider` shows `auth/BotCheckDialog.jsx` once and retries
  (`backend/turnstile.py`). The cloud image fails closed at startup without
  `PORTFYL_TURNSTILE_SECRET` or an explicit `PORTFYL_TURNSTILE_DISABLED=1`; see
  "Sign-up bot check" in `deploy/cloudrun.md`.
  Three settings control the Google button: the build flag
  `VITE_FIREBASE_GOOGLE_SIGN_IN=true`, the build value
  `VITE_GOOGLE_OAUTH_CLIENT_ID`, and the runtime
  `PORTFYL_FIREBASE_AUTH_DOMAIN`, which the CSP in `security_headers.py`
  needs. See `docs/superpowers/plans/2026-10-12-portfyl-google-sign-in.md`
  and the "Google sign-in" section of `deploy/cloudrun.md`.

## Architecture & conventions (read before editing)

- **All API routes are under `/api`** (mounted with that prefix in `main.py`).
  Routers live in `backend/routers/`: portfolio(s), market, analytics, broker,
  ibkr, etoro, watchlists, benchmarks, options, polymarket, discord, notes.
- **Broker file imports are plugins.** Each broker export format is one module
  in `backend/importers/formats/` exposing `FORMAT` (detect + parse to ledger
  row dicts); `importers/registry.py` discovers them, and
  `/portfolio/import-csv/preview|commit` try them before the native/T212 CSV
  path. Today: IBKR Flex XML, Degiro (Transactions + Account CSV), XTB XLSX.
  US-only brokers (Charles Schwab, Fidelity) were removed on 2026-11-15 and sit
  in the onboarding `UNSUPPORTED_BROKERS` list until US demand grows and real
  exports can be verified; git history has the importers. Shared helpers: `numbers.py` (locale numbers),
  `ids.py` (stable event ids), `dividends.py` (one net dividend row after
  withholding tax), `instruments.py` + `openfigi.py` (ISIN/venue → Yahoo ticker;
  unresolved = preview error, never an ISIN as ticker). These imports append
  (only T212 CSV forces replace) and dedupe by `(source, source_event_stream,
  source_event_id)`; `Transaction.source` is `ibkr`, `etoro`, `degiro` or
  `xtb`, shared by file upload and API sync of the same broker.
  API syncs (IBKR Flex, eToro) write through `ledger_import.insert_new_provider_rows`.
  eToro needs Portfyl's app key in `PORTFYL_ETORO_APP_KEY` (see `deploy/cloudrun.md`).
  All broker fixtures are synthetic until real exports are collected (plan Task 0).
  Plan: `docs/superpowers/plans/2026-10-16-portfyl-broker-integrations.md`.
- **Portfolio scoping is implicit.** The axios interceptor in `frontend/src/api.js`
  auto-injects `portfolio_id` (a UUID `public_id`, not an integer) from the
  active portfolio into every request — call sites never pass it.
  **Exceptions**: prefixes in `PORTFOLIO_AGNOSTIC_PREFIXES` (`/portfolios`,
  `/market`, `/watchlists`, `/settings`, `/auth`, `/capabilities`,
  `/test-plans`, `/billing`) must NOT receive it. If you add a cross-portfolio endpoint,
  add its prefix there or it will 404/mis-route.
  The same interceptor also attaches `X-Workspace-ID` (once a workspace is
  resolved) and `X-CSRF-Token` (on mutating methods) — see `AuthProvider`
  (`frontend/src/auth/AuthProvider.jsx`) and `configureRequestContext` in `api.js`.
- **Every request is workspace-scoped, not single-owner.** `backend/tenancy.py`'s
  `get_request_context()` resolves the opaque session cookie, the `X-Workspace-ID`
  header, and the caller's `Membership` into a `RequestContext`; routers use
  `require_portfolio()` (or an equivalent workspace-filtered query) instead of a
  global owner sentinel. **All public API IDs are UUID `public_id` values** —
  raw integer primary/foreign keys are never accepted or serialized (see
  `backend/models.py`). PostgreSQL **row-level security is forced** on every
  tenant table (`backend/alembic/versions/0002_tenant_rls.py`) as defense in
  depth on top of these application-level predicates — both layers are
  mandatory; RLS does not replace the application check, and vice versa.
- **Edition availability is backend-owned and fail-closed.** `backend/edition.py`
  is the central capability registry. `PORTFYL_EDITION` must be exactly
  `local` or `cloud`; `start.bat` declares local and the Docker image declares
  cloud. `backend/routers/local_features.py` is mounted only in local, while
  Vite resolves `@edition-manifest` to `frontend/src/editions/local.jsx` or
  `cloud.jsx` at build time. Shared UI additionally reads `/api/capabilities`.
  Never re-add Tax Report/Screener to shared routers, `App.jsx`, `Sidebar.jsx`,
  or `api.js`.
- **DB migrations are Alembic, run explicitly — never at web startup.**
  `backend/main.py`'s startup hook only *asserts* the DB's `alembic_version`
  matches the code's expected head (`database.py`'s `assert_alembic_head`) and
  fails closed on a mismatch; it performs no `CREATE TABLE`/`ALTER TABLE`
  itself. **Every change under `backend/alembic/versions/` must update
  `backend/database.py`'s `EXPECTED_ALEMBIC_HEAD` to the exact current
  `alembic heads` revision in the same change.** A migration is not complete
  until Alembic has exactly one head, that head equals the constant, and backend
  startup passes `assert_alembic_head()`. Run `cd backend && alembic upgrade
  head` (see `backend/alembic.ini`) with the migration-owner credential, never
  the restricted runtime credential, after adding a migration. Run the Cloud
  Run migration Job (`deploy/run-migrations.ps1`) before every service deploy
  — see `deploy/cloudrun.md`. Never commit, deploy, or report migration work
  complete while the two revisions differ.
- **Never run database work on the event loop.** SQLAlchemy is synchronous
  here, so an endpoint or dependency that touches a `Session` is a plain
  `def` (FastAPI runs it in the threadpool); an `async def` one froze the
  whole Cloud Run instance on 2026-10-11. Async helpers shared with the job
  passes (`alerts.run_check`, `ibkr._run_ibkr_sync`, the `jobs.py` passes)
  are driven from sync code via `private_loop.run_on_private_loop`. Call
  `database.release_connection` before slow outbound calls.
  `tests/test_event_loop_not_blocked.py` enforces this.
- **Money / FX**: transactions carry `fx_to_czk`; values are normalized to **CZK**.
  There is no startup backfill. A missing rate is filled when the row is
  written, via `fx.bulk_fetch_fx` / `fx.fetch_fx_to_czk`: file imports and the
  IBKR/eToro API syncs (`portfolio._prepare_import_transactions`), the Trading
  212 sync (`t212_sync`), and manually added transactions and cash entries.
  A row still without a rate is valued at today's rate when read
  (`portfolio._DisplayFx`). Preserve this when touching valuation/performance
  code. The rules themselves (rounding places, fill-on-write, the T212
  exchange-rate conventions, `DisplayFx`) live in one module, `backend/money.py`;
  add new rounding/FX rules there, not inline.
- **Valuation uses the 5-year average P/E, not the current P/E.** This is a
  deliberate methodology choice for fair-value / valuation calcs.
- **yfinance is noisy.** "possibly delisted" / "no earnings dates" errors are
  expected for thin tickers; logging is suppressed to CRITICAL and missing data
  is handled with empty/null checks. Don't "fix" these by adding noise back.

## Gotchas

- Build artifacts (`frontend/dist`, `node_modules`, `__pycache__`, `*.db`, `.venv`)
  are **git-ignored** — don't commit them. (They were tracked in an earlier import
  and scrubbed on export; see `.gitignore`.)
- Pages: `frontend/src/pages/` (Dashboard, Allocation, Analytics, Dividends,
  Cash, TaxReport, Transactions, Watchlists, Import, Settings, Stock,
  Search, Pricing, Welcome, Onboarding).
  Reusable charts/widgets in `frontend/src/components/`.
- Sample import data: `sample_portfolio.csv` at the project root.

## Naming (Snowball → Portfyl)

The product was renamed from "Snowball Analytics" to **Portfyl**. User-visible
strings are all Portfyl, but `sb_*` localStorage keys (theme/palette/currency
prefs, `sb_portfolio_id`) deliberately keep the old prefix because renaming
them would silently drop existing users' preferences/selection — don't
"finish" the rename on these. The old shared-password auth (the `sb_session`
cookie, the `snowball.auth` logger name, the `snowball-dev` dev-password
fallback) is gone, not renamed — it was fully replaced by Firebase identity
plus Portfyl's own opaque sessions (`__Host-portfyl_session` /
`portfyl_session`, `backend/auth.py`) in the multi-user conversion.

## Tests

### Backend (`backend/tests/`)

- **Fast unit suite** (`backend/tests/*.py`, not the `postgres/` subdir): runs
  against an in-memory SQLite session under the explicit `PORTFYL_TESTING=1`
  test-only switch (`tests/conftest.py` sets it, and `DATABASE_URL`, via
  `setdefault` before anything imports `database.py`) — most tests call
  router functions directly (see `tests/helpers.py`), bypassing HTTP/session
  middleware entirely; a few build a real `TestClient` app (e.g.
  `tests/postgres/conftest.py`'s `matrix_client`) for full-stack cases. Run
  from `backend/`: `python -m pytest tests/ -v` (or add `--ignore=tests/postgres`
  to skip the suite below).
- **PostgreSQL integration suite** (`backend/tests/postgres/`): exercises
  real Alembic migrations, forced RLS, and the complete Alice/Bob tenant
  isolation matrix (`docs/security/tenant-isolation-matrix.md`) against a
  disposable PostgreSQL 16 database — **this is the beta go/no-go gate**, not
  optional coverage. Requires Docker Desktop
  (`docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait`)
  or an explicit disposable `TEST_DATABASE_URL` (must contain `test` in the
  database name — `tests/postgres/conftest.py` refuses anything else). Run:
  `cd backend && python -m pytest tests/postgres/ -v`. Never replace these
  with SQLite-only assertions — RLS and real-role behavior don't exist in
  SQLite.
- **Neither pytest nor the PostgreSQL-test extras are in `requirements.txt`**
  — install the hashed lock `backend/requirements-dev.lock` into the venv
  (`uv pip install --require-hashes -r requirements-dev.lock`, which includes
  the runtime lock) before running either suite. Run the fast suite on both 3.12
  and 3.14 (`uv venv --python 3.14`) when touching dependencies — CI does.

### Frontend (`frontend/src/**/*.test.{js,jsx}`)

- **Vitest** suite, configured in `vite.config.js`'s `test` block
  (`environment: "jsdom"`, `setupFiles: "./src/test/setup.js"`). Uses
  `@testing-library/react` + `@testing-library/jest-dom`.
- Run from `frontend/`: `npm test` for a single run, `npm run test:watch` for
  watch mode.
- Over 170 test files exist today, e.g. `src/pages/Welcome.test.jsx`,
  `src/components/ui/primitives.test.jsx`, `src/lib/format.test.js` — a
  reasonable starting point for existing patterns.
- Run `npm test`, `npm run test:cloud`, `npm run build`, and
  `npm run build:cloud` for edition-sensitive frontend changes. For ordinary
  shared UI changes, the local test/build pair remains the minimum.

## Verifying UI changes

Playwright MCP is installed. To check a frontend change, ensure a local
`DATABASE_URL` (PostgreSQL, migrated to head) is set and the dev servers are
running (`start.bat`), then drive **http://localhost:5173** — register or log
in with a Firebase test account — and screenshot/inspect rather than guessing
from the diff.

## Parallel session safety

Every plan must be built so multiple agent sessions can work in this
repository concurrently without blocking or corrupting each other:

1. **Isolated work areas.** Each session uses its own git branch (or git
   worktree) and never commits directly to the shared integration branch.
   Migrations and resource-mutating steps are isolated or explicitly ordered
   in the plan (per-session DB names, distinct ports) so sessions never write
   the same resource at the same time.
2. **Disjoint files per task.** Split the plan into independent tasks that
   touch disjoint sets of files. Shared hotspots — `backend/database.py`
   (`EXPECTED_ALEMBIC_HEAD`), `backend/alembic/versions/`, `.env`/config,
   lockfiles (`requirements*.txt`, `requirements*.lock`, `package.json`) — are owned by at most one
   concurrent task; tasks that need them are sequenced into later waves, not
   run in parallel.
3. **No shared resource-mutating steps.** Dev servers (backend :8000,
   frontend :5173), the test-postgres container, `alembic upgrade head`, and
   the Cloud Run migration Job against shared Neon are resource-mutating:
   each session runs them on its own instance (distinct ports/DB names) or
   the steps are explicitly sequenced in the plan. Never apply migrations to
   a database another session is actively using without coordination.
4. **Produce forward-compatible migrations.** Cloud Run serves the cloud
   edition from multiple instances, so every migration must be safe to apply
   while older instances are still running (no destructive in-place column
   changes; expand-then-migrate). Sequence any destructive step as a separate,
   explicitly-ordered follow-up wave.
5. **Re-integrate and re-verify before done.** After merging/rebasing shared
   upstream changes, re-run the affected verification (tests, `alembic heads`
   vs `EXPECTED_ALEMBIC_HEAD`, lint/test suites) and fix conflicts caused by
   concurrent sessions locally before reporting a task complete.
