# Activation analytics browser check

Manual verification companion to
`docs/operations/posthog-activation-analytics.md` §6 (live-debugger
checklist). Automated suites (Vitest, pytest, both production builds) prove
the consent gate, event contract, and instrumentation wiring are *correct
code*; they run against jsdom, not a real browser, and cannot see actual
network requests, real `localStorage`/cookie writes, or cross-viewport
layout. This checklist is what closes that gap before the two
`VITE_POSTHOG_*` build variables are ever set in a real deployment (see the
production blocker in the runbook).

## Viewports and appearances

Same matrix as `docs/operations/readability-browser-check.md`: 390×844,
768×1024, 1024×768, 1440×900, each in Premium / Classic light / Classic
dark where the page in question is themeable.

## Pages in scope

Landing in all three languages (`/`, `/en/`, `/de/`) with its five mini
demos, Register (direct, and a landing CTA so `source_surface` is a landing
value), Onboarding, Import, Dashboard, Settings (Connections and Data &
Privacy sections), and logout.

The public `/demo` no longer exists (retired 2026-11-18 or later); the server
answers `/demo` and `/demo/*` with a 301 to `/`. Check once that
`/demo/allocation?utm_source=x` ends on `/?utm_source=x` and that no request
to `eu.i.posthog.com` fires on the way.

## Mini demos on the landing page

Repeat on `/`, `/en/` and `/de/` (the `language` property must match the
page) with PostHog's live debugger open. The five mini demos are
`allocation`, `stock`, `performance`, `dividends` and `portfolios`; the event
is `landing_minidemo_used` with exactly the properties `minidemo` and
`language` (see `docs/operations/posthog-activation-analytics.md` §4).

- [ ] **Accepted consent.** Accept the banner, scroll to each mini demo and
      use its control (for example switch a `SegmentedControl` option). Each
      mini demo produces exactly one `landing_minidemo_used`, five in total
      per language, each with its own `minidemo` value.
- [ ] **Second interaction sends nothing.** Using the same mini demo again
      (other options, repeated clicks) sends no further event until the page
      is reloaded; after a reload the first interaction sends it once more.
- [ ] **No event without interaction.** Scrolling a mini demo into view,
      which loads it lazily, sends nothing.
- [ ] **Rejected or untouched banner.** Use all five mini demos: zero
      requests to `eu.i.posthog.com`, no PostHog key in `localStorage` and no
      `portfyl_captured_once:*` entry (the mini demos must not mark anything
      as sent without consent).
- [ ] **Payload.** Open one `/e/` request body: only `minidemo` and
      `language` (plus PostHog's own envelope), no portfolio figures from the
      made-up data.

Visual, accessibility and bundle-size checks of the mini demos are a
separate checklist (`docs/operations/landing-minidemo-check.md`, added with
the mini-demo work).

## Per-page checks

For every page in scope:

- [ ] **Pending consent, no request.** With the consent banner untouched,
      the Network panel shows zero requests to `eu.i.posthog.com` on load
      or on any interaction that would otherwise capture an event.
- [ ] **Rejected consent, nothing sent.** After clicking Reject, the Network
      panel shows zero requests to `eu.i.posthog.com` (no cookieless mode —
      privacy review 2026-11-06, finding A1) and the PostHog SDK is never
      loaded; `localStorage` contains no PostHog keys and no
      `portfyl_captured_once:*` entries; `document.cookie` contains only
      `portfyl_analytics_consent=rejected.2026-12-19.<unix seconds>` (the
      decision, the consent-text version and the decision time; the older bare
      `rejected` is still read as a valid decision) plus Portfyl's own
      session/CSRF cookies — no PostHog cookie.
- [ ] **Accepted consent, first-party persistence.** After clicking Accept,
      a PostHog identity key appears in `localStorage`, and expected
      `portfyl_captured_once:*` keys appear for any once-per-session event
      already fired on that page.
- [ ] **No forbidden data in any request payload.** Inspect the request
      body of each `/e/` (capture) call in the Network panel; diff its
      `event`/`properties` against
      `docs/operations/posthog-activation-analytics.md` §4, and confirm none
      of the forbidden fields listed there appear anywhere in the payload.
- [ ] **Blocked PostHog does not change UI behavior.** With
      `eu.i.posthog.com` blocked at the network level, every button,
      navigation, and form on the page behaves identically to the unblocked
      case — no error state, no disabled control, no console error thrown
      from application code (a blocked/failed fetch inside the PostHog SDK
      itself is expected and fine).

## Recording results

Note the commit/build hash, date, browser/OS, and any deviations (with a
linked follow-up) here for the release under review.

### 2026-09-19 — worktree `worktree-demo-activation-readability`, commit range HEAD~2..HEAD (Tasks 5–7)

**What was verified in this session, with real command output:**

- `npx vitest run --mode edition-local` / `--mode edition-cloud`: full
  frontend suite green in both editions (651/651, 1 skipped in local only —
  see the Task 6 checkpoint commit for the exact count) after Tasks 5–7's
  changes, including the consent/identify/reset/workspace-transition
  behavior in `AuthProvider.test.jsx`, the signup funnel in
  `AuthPages.test.jsx`, and the full activation funnel in
  `useRegisteredActivation.test.jsx`/`activationState.test.js`.
- `npm run build` / `npm run build:cloud`: both editions build cleanly.
- `npm run audit:readability`: 0 violations.
- `python -m pytest tests/ -v --ignore=tests/postgres`: 685/685 passing,
  including the new `test_security_headers.py` (CSP exact-match, HTML-only
  scoping, pre-existing-header replacement, EU-only PostHog host allow-list,
  no wildcard script/connect sources).
- Source-level review of every `capture()`/`identify()` call site added in
  Tasks 3–6 confirmed each passes only allow-listed properties matching
  `eventContract.js`'s schema for that event (this is also mechanically
  enforced at runtime by `sanitizeEvent()`, which drops unknown properties
  and, in dev/test mode, throws on an unknown event name or property).

**What could not be verified in this session, and why:**

- **The manual per-page browser matrix above (network/storage panel
  inspection across viewports/appearances).** This session's Browser pane
  tool previews the shared main checkout, not this git worktree, and
  writing a worktree-scoped dev-server launch config outside the worktree
  is blocked by this session's isolation guard. There is no way from this
  session to preview *this worktree's* frontend build in a real browser.
  A human operator (or a session running directly in this worktree's
  checkout, e.g. after merge) must complete this matrix with `start.bat`
  and a real browser before the production blocker in the runbook is
  lifted.
- **PostHog live-debugger verification (runbook §6, all 9 items).** No live
  PostHog Cloud EU project exists yet — §1 of the runbook (project setup)
  is itself still unactioned, and `VITE_POSTHOG_KEY`/`VITE_POSTHOG_HOST` are
  correctly unset everywhere. Every non-dev/non-test build therefore uses
  the no-op adapter (`defaultAdapterFactory` in `AnalyticsProvider.jsx`),
  so there is nothing to observe in a live debugger yet by design.
- **Firebase-authenticated flows (Register → verify → Onboarding → Import →
  Dashboard → Settings → logout).** These need a real Firebase test account
  and a running backend against a migrated PostgreSQL database; no
  `DATABASE_URL` is configured and no Postgres instance is reachable in this
  session (Docker Desktop is not running here).
- **`python -m pytest tests/postgres/ -v`.** Same blocker — no disposable
  `TEST_DATABASE_URL` / Docker Desktop available in this session. Must be
  run before this work is considered release-ready; see
  `backend/tests/postgres/conftest.py` for the setup requirement and
  `deploy/docker-compose.postgres-test.yml`.

**Conclusion:** code-level correctness (automated suites, both builds, CSP
unit tests, event-contract enforcement) is fully green. Real-browser manual
verification and the PostgreSQL integration suite remain outstanding and
are not claimed as done here — do not treat this session's work as
release-ready until a follow-up session with real preview/DB/PostHog access
completes the items above.

## Related

- Architecture: [[Frontend structure]] · [[Onboarding and CSV import]]
- Code: [[src.TrackerBootstrap]] · [[components.landing (folder)]]
- Docs: [[operations/posthog-activation-analytics]]


## Run of 2026-11-25 (partial)

Cloud edition on a throwaway database, Playwright, a made-up PostHog key
(`phc_browsercheck_fake`) with every request to `eu.i.posthog.com` answered
locally, so nothing left the machine.

- Landing `/`, `/en/`, `/de/` at 390×844, 768×1024, 1024×768 and 1440×900: no
  horizontal scroll; the only text under 12px was the footer copyright (11.2px),
  fixed to 13px. `/login` and `/register` showed no issue.
- Pending consent: 0 PostHog requests, no storage. Rejected: 0 requests, SDK not
  loaded, no `ph_*` or `portfyl_captured_once:*` keys, cookie only
  `portfyl_analytics_consent=rejected.2026-12-19.<unix seconds>`, including after
  using all five mini demos.
- Accepted: `landing_viewed` (`language`, `referrer_class`, `utm_*`) and exactly
  one `landing_minidemo_used` per mini demo with only `minidemo` and `language`;
  nothing on scrolling a demo into view. Onboarding demo path:
  `portfolio_created` (`creation_path`), `portfolio_data_imported`
  (`source_type`), `onboarding_step_viewed` (`step`). No forbidden properties.
- **Finding, fixed:** with consent the SDK tried to load
  `/array/<key>/config.js` from `eu-assets.i.posthog.com`, which `script-src 'self'`
  blocks on every load. `disable_external_dependency_loading: true` stops it.
- `/demo/allocation?utm_source=x` ends on `/?utm_source=x` with no PostHog request.
- Still open: Dashboard, Settings and Import emitted no events in this run (none
  are defined for page views, nothing to compare); the live-debugger check against
  the real PostHog project and the Premium / Classic matrix for these pages.

## Run of 2026-11-26 (closes the matrix)

Cloud edition on a throwaway PostgreSQL 16 container (migrated to
`0029_terms_acceptances`), backend :8010, test proxy :8020, Playwright, a made-up
PostHog key (`phc_browsercheck_fake`) with every request to `posthog.com`
answered or aborted locally, so nothing left the machine. The Turnstile test
site key was used for the bot check. The tester e-mail was invited in that
database only. Signing in with the real Firebase account was done by the owner.

- **Funnel while signed in (accepted).** Onboarding "explore with demo data"
  sent `onboarding_step_viewed` (`step`), `portfolio_created` (`creation_path`),
  `portfolio_data_imported` (`source_type`), then `dashboard_first_value_rendered`
  and `user_activation_reached` (`source_type`). Only allow-listed properties;
  `distinct_id` is Portfyl's opaque UUID, no e-mail, name or portfolio figure.
- **Matrix.** Premium, Classic light and Classic dark at 390×844, 768×1024,
  1024×768 and 1440×900 on `/dashboard`, `/import`, `/settings`: 36 loads with no
  horizontal scroll, no visible text under 12px and no PostHog request. The
  first pass ran on an account that was still in the empty-workspace onboarding,
  so those routes showed onboarding; after loading the demo data the real pages
  were covered by the Settings, Data & Privacy, Dashboard and logout checks below.
- **Settings → Data & Privacy.** Accept starts the SDK (one `ph_*` localStorage
  key and one cookie); Reject stops it, no request follows, and after a reload
  nothing is left.
- **Logout.** The identity resets to a new anonymous `distinct_id`, consent stays
  `accepted`, the app lands on `/login`, no request is made.
- **Blocked PostHog.** With `eu.i.posthog.com` aborted the landing and `/login`
  render and work, one `/e/` request is dropped, no application error.
- **Findings, fixed (`frontend/src/analytics`):**
  1. After consent the SDK POSTed `/flags/` (anonymous id, timezone, initial URL)
     and fetched `/array/<key>/config` on every load although the runbook says
     flags stay disabled. `advanced_disable_flags: true` removes both; only
     `POST /e/` remains.
  2. Accept → Reject left the SDK's `ph_*_posthog` localStorage key and cookie
     (with a new random id) behind. `clearPostHogStorage()` now runs whenever
     consent is not `accepted`, after the old adapter's reset/shutdown.
  3. The consent buttons were English in a Czech app: `getAnalyticsLanguage()`
     skipped the browser language that the app itself uses. It now follows the
     same order (saved, landing, browser).
- **Finding, not fixed (minor):** on the demo path `onboarding_step_viewed` with
  `step=choices` is sent twice in one batch (before and after the demo is
  created), so that funnel step is overcounted by one per demo start.
- **Not verifiable here:** the PostHog live debugger against the real project
  (no project exists, the two `VITE_POSTHOG_*` variables stay unset; they are
  empty in `.env`, `frontend/.env.local`, the workflows and the Dockerfile
  defaults) and the free-limit behaviour.

Release gates after these changes (2026-11-26): `npm test` 1823 passed / 6
skipped, `npm run test:cloud` 1828 passed, `npm run audit:readability` 0
violations, `npm run build` and `npm run build:cloud` OK, backend
`pytest tests/ --ignore=tests/postgres` 2553 passed (backend untouched since the
PostgreSQL suite run of 2026-11-25: 503 passed), `git diff --check` clean.
