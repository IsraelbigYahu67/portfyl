---
plan_format: 1
title: "Portfyl session security: devices, sign-in alerts, idle timeout"
status: in-progress
created: 2026-12-01
approved: 2026-12-01
updated: 2026-12-04
branch: integrate/session-security
phases:
  - name: "Wave 1: schema a idle timeout (Task 1)"
    status: done
  - name: "Wave 2: API, sign-in alert, Settings UI (Tasks 2-4)"
    status: done
  - name: "Wave 3: integrace a dokumentace (Task 5)"
    status: in-progress
needs_user:
  - "Plán je v textu stále „DRAFT, awaiting owner approval“ a navržená rozhodnutí D1-D3 (idle timeout 14 dní, ukládat jen kód země bez IP, pravidlo pro e-mail o novém přihlášení) jsou implementována. Potvrdit, že je schvalujete."
  - "Zapnout v Cloudflare zónové nastavení IP Geolocation (aby chodil CF-IPCountry); je to nezbytné pro zemi u sessions."
  - "Task 5: provést ruční kontrolu přes dva profily prohlížeče (dvě sessions, odhlášení jedné) a nasadit: nejdřív migrační Job (0031), pak služba. Bylo nasazeno?"
---
# Portfyl session security: devices, sign-in alerts, idle timeout

Status: **DRAFT, awaiting owner approval** (2026-12-01).

## Why

A review of common token attacks (2026-12-01) found Portfyl's opaque,
revocable, `HttpOnly` sessions already block the JWT-style attacks (alg none,
forged claims, role or user-ID swaps, tokens in URLs or localStorage,
never-expiring tokens, refresh tokens, access after a ban or deletion). Three
gaps remain:

1. **No warning about a new sign-in.** A stolen session or password is used
   silently.
2. **The user cannot see or end their sessions.** There is only
   "log out everywhere" in the account menu.
3. **A session lives 30 days even when nobody uses it.** There is no idle
   limit.

A stolen cookie works anywhere until it expires or is revoked; that is inherent
to bearer sessions. This plan does not try to prevent it. It shortens the window
and makes it visible.

## Decisions (proposed, confirm before Wave 1)

| # | Decision | Proposal |
|---|---|---|
| D1 | Idle timeout | **14 days** without a request ends the session; the 30-day absolute limit stays. |
| D2 | What we store per session | **Country code only** (Cloudflare `CF-IPCountry`), plus the existing `user_agent`. **No IP address** is stored. |
| D3 | When a sign-in alert e-mail goes out | When a new session's (country, browser family, OS family) matches none of the user's existing session rows **and** the user has at least one earlier session (no alert on the very first sign-in). |
| D4 | What the e-mail lets you do | Shows device, country and time, links to **Settings → Security**, and tells the user to reset the password if it was not them. No one-click revoke link from the e-mail in v1 (it would need a new signed-token flow). |
| D5 | Where the list lives | New **Security** section in Settings: active sessions, "this device" marker, "Sign out" per session, "Sign out all other devices". |

## Facts this plan relies on (verified 2026-12-01)

- `backend/models.py` `AuthSession`: `id` (UUID), `user_id`, `token_digest`,
  `csrf_digest`, `created_at`, `expires_at`, `last_seen_at` (refreshed at most
  every 5 min), `revoked_at`, `user_agent` (already filled by
  `routers/auth.py` `/auth/session`).
- `backend/auth.py` `resolve_session` checks `revoked_at` and `expires_at`.
  `revoke_all_sessions(db, user_id)` exists; `/auth/logout-all` uses it.
- `backend/rate_limit.py` `client_ip()` already trusts `CF-Connecting-IP`;
  the country header comes from the same Cloudflare edge.
- `backend/data_retention.py` already purges expired or revoked
  `auth_sessions` rows, so the stored country goes away with the session.
- E-mails: `backend/emails/catalog.py` + `locales/` (9 languages), best-effort
  notices in `backend/emails/notify.py` (`password_changed` is the pattern to
  copy: send after commit, never fail the request).
- `/auth` is already in `PORTFOLIO_AGNOSTIC_PREFIXES` (`frontend/src/api.js`).
- Current Alembic head: `0030_referrals`.

## Waves and tasks

Each task runs on its own branch/worktree. Files in different tasks of the same
wave are disjoint.

### Wave 1: schema and idle timeout (one task, owns the hotspots)

**Task 1: `feat/session-security-schema`**

- Migration `0031_session_country`: add nullable `auth_sessions.country`
  (`String(2)`). Expand-only, safe while old instances run.
  *If another branch has already taken `0031`, renumber before merging.*
- `backend/database.py`: `EXPECTED_ALEMBIC_HEAD = "0031_session_country"`.
- `backend/models.py`: the column.
- `backend/auth.py`:
  - `create_session(..., country=None)` stores it.
  - `SESSION_IDLE_TIMEOUT = timedelta(days=14)`. `resolve_session` rejects a
    row whose `last_seen_at` (or `created_at` when null) is older than that.
  - New `revoke_session_by_id(db, user_id, session_id) -> bool` (only revokes a
    row with that `user_id`).
  - New `revoke_other_sessions(db, user_id, keep_session_id) -> int`.
- Tests: `tests/test_auth_sessions_idle.py` (fast suite) for idle expiry,
  null `last_seen_at`, revoke-by-id refusing another user's session.
- Verify: `alembic heads` equals the constant; `alembic upgrade head` on a
  **session-own** PostgreSQL database; fast suite green.

### Wave 2: three parallel tasks (start after Task 1 merges)

**Task 2: backend API (`feat/session-security-api`)**. Owns `backend/routers/auth.py`.

- `/auth/session`: read `CF-IPCountry` (accept only `^[A-Z]{2}$`; ignore `XX`
  and `T1`), pass it to `create_session`, and after the commit call
  `sign_in_alerts.maybe_notify_new_sign_in(db, user, new_session, lang)` from
  Task 3 (catch everything, log `outcome=failed`).
- `GET /api/auth/sessions`: the caller's active sessions:
  `id`, `device` (short label such as "Chrome on Windows"), `country`,
  `created_at`, `last_seen_at`, `current` (bool). Newest first.
- `DELETE /api/auth/sessions/{id}`: CSRF-protected, revokes only the caller's
  own session; 404 for an unknown or foreign id (same answer for both).
  Revoking the current session also clears the cookie.
- `POST /api/auth/sessions/revoke-others`: keeps the current session.
- Audit rows: `auth.session.revoked`, `auth.session.revoked_others`.
- Rate-limit the two mutating endpoints like the other `/auth` writes.
- Tests: fast suite for the routes; **PostgreSQL suite**: Alice cannot list or
  revoke Bob's session. Add the row to `docs/security/tenant-isolation-matrix.md`.

**Task 3: sign-in alert e-mail (`feat/session-security-email`)**. Owns
`backend/sign_in_alerts.py` (new), `backend/emails/catalog.py`,
`backend/emails/locales/*`, `backend/emails/notify.py`.

- `sign_in_alerts.py`:
  - `device_label(user_agent) -> str`: small, dependency-free parser (browser
    family + OS family; unknown means "Unknown device"). **No new package**,
    so the lockfile hotspot is untouched. Task 2 imports this for `device`.
  - `is_unfamiliar(db, user_id, new_session) -> bool` (rule D3).
  - `maybe_notify_new_sign_in(db, user, session, lang) -> None`: best effort,
    mailer-off aware, like `_on_password_changed`.
- E-mail `new_sign_in` in all 9 languages: device, country name, time (UTC
  plus the user's language format), button "Review your devices" to
  `/settings#security`, and the line "Not you? Reset your password now"
  linking to the reset flow.
- Tests: parser table test, rule D3 cases (first sign-in, same device, new
  country, new browser), notify does not raise when the mailer fails.

**Task 4: Settings → Security UI (`feat/session-security-ui`)**. Owns
`frontend/src/components/settings/SessionsCard.jsx` (+ test), the Settings
section registration, and the i18n strings for the 9 languages.

- Read `DESIGN.md` first. Card list: device, country flag + name, "last
  active 3 h ago", "This device" badge, "Sign out" button per row,
  "Sign out all other devices" at the bottom.
- react-query: `GET /auth/sessions`; mutations invalidate it. Revoking the
  current session sends the user to `/login`.
- Builds against the API contract above (mock it in tests; no need to wait for
  Task 2).
- Verify: `npm test`, `npm run test:cloud`, `npm run build`,
  `npm run build:cloud`.

### Wave 3: integration and docs (one task)

**Task 5: `integrate/session-security`**

- Merge Tasks 2–4; run fast suite, PostgreSQL suite, frontend tests and both
  builds.
- Privacy policy (`frontend/src/pages/Legal.jsx`, all languages): sessions
  store browser/OS and country, no IP address, deleted with the session.
- Hubs: update `docs/architecture/hubs/Auth and sessions.md` and `Emails.md`;
  run `python scripts/build_obsidian_architecture.py`.
- `deploy/cloudrun.md`: note that Cloudflare "IP Geolocation" must be on so
  `CF-IPCountry` arrives (it is a free zone setting; check it with the
  Cloudflare MCP).
- Browser check with Playwright: sign in from two browser profiles, see both
  sessions, sign one out, confirm it gets 401.
- Deploy order: migration Job first, then the service.

## Out of scope (v1)

- Blocking or challenging a sign-in from a new country (would need step-up
  auth); v1 only warns.
- One-click revoke from the e-mail.
- Binding a session to IP or device fingerprint (breaks mobile users whose IP
  changes all the time).
- Two-factor authentication (separate plan if wanted; Firebase supports TOTP).

## Related

- [[Auth and sessions]]
- [[Emails]]
- [[Secrets and security]]
