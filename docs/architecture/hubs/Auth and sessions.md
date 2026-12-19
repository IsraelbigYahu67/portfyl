---
type: hub
layer: cross
tags: [arch/hub]
generated: false
---
# Auth and sessions

Portfyl does not keep passwords. Firebase Authentication proves who a person is (by e-mail and password, or by a Google popup), and then Portfyl hands the browser its own opaque, revocable session. Every later request uses that session, not Firebase. This split lets Portfyl end a session at any time (logout, password change) and keeps the identity provider behind one narrow door. In the cloud edition a new account also has to pass the private-beta invite check and, for new identities, a Cloudflare Turnstile bot check.

## How it works
- **Login in the browser.** [[auth.firebase]] signs in with e-mail and password, or with Google. Google uses Google Identity Services plus `signInWithCredential`, never a redirect and never Firebase's own `signInWithPopup`. Firebase state is `inMemoryPersistence`, so nothing survives a reload and Portfyl's session cookie is the only thing that keeps you logged in.
- **ID token to session.** The page posts the Firebase ID token to `POST /api/auth/session` in [[routers.auth]]. [[firebase_identity]] verifies it (`check_revoked=True`) and returns a `VerifiedIdentity`. An unverified e-mail gives `email_verification_required`.
- **Admission.** In the cloud edition [[beta_access]] (`require_active_invite`) runs before any user or workspace row is created. Operators manage invites with [[manage_beta]] and [[deploy.manage-beta-tester (ps1)]].
- **Bot check on demand.** Only an exchange that would create a new user needs a Turnstile token. [[turnstile]] does the server-side `siteverify` call and fails closed at startup in the cloud edition. The frontend side is [[auth.TurnstileWidget]], [[auth.BotCheckDialog]] and [[auth.turnstileConfig]].
- **Provisioning.** A first sign-in creates the `User`, a personal `Workspace` and an owner `Membership` in one transaction (see [[Tenancy and RLS]]), and in cloud grants the free trial (see [[Free trial]]).
- **The session.** [[auth]] creates a random 32-byte token, stores only its SHA-256 digest in [[auth_sessions (table)]] and sets the HttpOnly cookie `__Host-portfyl_session` (plain `portfyl_session` under `PORTFYL_TESTING`). Sessions last at most 30 days (`SESSION_MAX_AGE`) and are `SameSite=Lax`. An **idle timeout** also applies: a session whose last activity (`last_seen_at`, or `created_at` when null) is older than 14 days (`SESSION_IDLE_TIMEOUT`) is rejected by `resolve_session` and hidden from the device list.
- **CSRF.** The CSRF token is derived (HMAC-SHA256) from the session token, so every tab gets the same value and nothing is stored or rotated. `csrf_guard` and `require_csrf` in [[tenancy]] check the `X-CSRF-Token` header on every state-changing `/api` call. A legacy random-token branch still exists for old sessions.
- **Password change.** At sign-in (and in `/auth/email/password-reset-done`) Portfyl reads Firebase's "password last changed" time. If it moved forward, `record_password_change` revokes all the user's other sessions, writes an `auth.password_changed` audit row and sends a best-effort notice (see [[Emails]]). A compare-and-set on `users.password_changed_seen_at` makes this fire once per change; the first sighting never e-mails anyone ([[0028_password_changed_seen]]).
- **Change password and e-mail (Settings -> Security).** `AccountCredentialsCard` ([[components.settings (folder)]]) re-authenticates with the current password in a temporary Firebase session ([[auth.firebase]] `changePasswordWithReauth`, `requestEmailChange`; always signed out again), then for a password change exchanges the fresh token at `/auth/session` so the password-change detection above ends every other session and gives this browser a new one. An e-mail change is `verifyBeforeUpdateEmail`: the sign-in address changes only when the link sent to the new address is opened ([[pages.AuthAction]] mode `verifyAndChangeEmail`). The next `/auth/session` sees the same Firebase UID with a different verified e-mail and `_accept_email_change` in [[routers.auth]] updates `users.email` (409 `identity_conflict` if another user holds it), revokes all sessions and writes `auth.email_changed` (no address in the metadata). Google-only accounts have no password here.
- **Account deleted only in Firebase.** Deleting a user in the Firebase console leaves the Portfyl `users` row bound to the old `firebase_uid`; signing up again with the same e-mail gives a new uid. `/auth/session` then asks Firebase Admin ([[firebase_identity]] `identity_exists`, with the DB connection released) whether the old uid still exists. Only a definite "user not found" moves the user and all its data to the new uid (`_relink_identity` in [[routers.auth]]): all sessions are revoked and `auth.identity_relinked` is audited (no uid or address in the metadata). An existing old identity, a failed lookup or a disabled user keeps 409 `identity_conflict` / 401 (fail closed). The trial is not granted again (same workspace).
- **Return to the page after login.** A lost session sends the browser to `/login?next=<path>` ([[src.api]]), and so does `AuthGate` in [[src.App]] for a signed-out visit to an app address. `lib/postLoginRedirect.js` only accepts a relative path of a page the build serves (never a public or sign-in page), and [[pages.Login]] and the Google button navigate there after the exchange.
- **Form fields.** `FormField` / `PasswordField` in [[components.auth (folder)]]: "show password" toggle, the error under its field with `aria-invalid` + `aria-describedby`.
- **Logout.** `/auth/logout` revokes one session; `/auth/logout-all` revokes all of them and the Firebase refresh tokens.
- **Country, never the IP.** `/auth/session` stores the two-letter country in `auth_sessions.country`. The Cloudflare Worker ([[deploy.cloudflare (folder)]]) sets `X-Portfyl-Country` from `request.cf.country` for `app.portfyl.com` only (it deletes any client copy), because `CF-IPCountry` did not reach Cloud Run through the Worker. `session_devices.request_country` prefers that header and falls back to `CF-IPCountry`; it is trusted because [[cloud_gate]] already verified the edge token on every `/api` request. `normalize_country` keeps only `A-Z` pairs, `XX` and `T1` become null ([[0031_session_country]]). The IP address is not stored on the session. The row is removed by the retention job like any expired or revoked session. Locally (no Cloudflare) the country is null.
- **Sessions API.** `GET /api/auth/sessions` lists the caller's active sessions (not revoked, not expired, not idle) as `id`, `browser`, `os`, `country`, `created_at`, `last_seen_at`, `current`; the current session first, then newest activity. `DELETE /api/auth/sessions/{id}` (CSRF, rate limited) revokes one; revoking the current session also clears the cookie. `POST /api/auth/sessions/revoke-others` keeps the current session and returns `{"revoked": n}`. Both use `revoke_session_by_id` / `revoke_other_sessions` in [[auth]], whose `UPDATE` carries a `user_id` predicate, so an unknown, foreign or already-revoked id gets the same `404 session_not_found`. Audit rows: `auth.session.revoked`, `auth.session.revoked_others`.
- **Security section.** Settings -> Security (`/settings?section=security`) is `SessionsCard` in [[components.settings (folder)]] (opened from [[pages.Settings]]): device, country, last activity, a "This device" badge, "Sign out" per row and "Sign out all other devices". A revoked device gets 401 on its next request and the SPA sends it to `/login`.
- **Sign-in alert.** After the commit that creates the session, `/auth/session` calls [[sign_in_alerts]] `maybe_notify_new_sign_in` (after the password-changed notice, last before the response is built). It e-mails the user only when the new session's (country, browser family, OS family) matches none of their other session rows, and never on their first session. Best effort: any error is logged and the sign-in still answers 201. See [[Emails]].
- **Frontend state.** [[auth.AuthProvider]] holds the account, the current workspace and the CSRF token, and feeds them to [[src.api]].

## Key code
- [[routers.auth]]: session exchange, `/me`, logout, password-change detection, sessions list and revoke
- [[session_devices]], [[sign_in_alerts]]: device labels, country normalisation, new sign-in alert rule
- [[auth]]: session create/resolve/revoke, cookie policy, derived CSRF
- [[firebase_identity]]: the only Firebase Admin boundary (verify, user lookup, revoke, delete)
- [[tenancy]]: resolves the cookie to a `RequestContext`, CSRF dependencies
- [[beta_access]]: invite-only admission
- [[turnstile]]: bot check config and verification
- [[routers.auth_email]]: verification and password-reset e-mails
- [[auth.firebase]]: browser adapter for Firebase and the Google popup
- [[auth.AuthProvider]]: React context for the session
- [[auth.authEmail]]: Portfyl-first e-mail sending with Firebase fallback
- [[pages.Login]], [[pages.Register]], [[pages.ForgotPassword]], [[pages.VerifyEmail]], [[pages.AuthAction]]: the auth screens
- [[components.auth (folder)]]: Google button and divider

## Data
- [[users (table)]], [[auth_sessions (table)]], [[beta_invites (table)]]
- [[0013_private_beta_invites]], [[0028_password_changed_seen]], [[0031_session_country]]

**Operator panel:** `/api/admin/*` and `/admin` are cloud-only, gated by `PORTFYL_ADMIN_USER_IDS` (ids, not e-mails), answer 404 to everybody else, need a session younger than 12 h, and audit every view (`admin.view.*`). `is_admin` in `/api/auth/me` only shows the menu link; the server re-checks. See `backend/admin_access.py` and `deploy/cloudrun.md` (Operator panel).

## Related hubs
- [[Tenancy and RLS]]
- [[Emails]]
- [[Secrets and security]]
- [[Account deletion and data lifecycle]]
- [[Free trial]]
- [[Backend]]
- [[Frontend structure]]
- [[Portfyl]]

## Docs
- [[superpowers/plans/2026-10-12-portfyl-google-sign-in]]: why the Google popup is Google's own
- [[superpowers/specs/2026-09-01-portfyl-multiuser-foundation-design]]: identity and tenancy design
- [[superpowers/specs/2026-11-15-portfyl-own-emails-design]]: auth e-mails and password-change handling
- [[operations/private-beta-access]]: how invites are handed out
- [[security/tenant-isolation-matrix]]: what each session may reach
