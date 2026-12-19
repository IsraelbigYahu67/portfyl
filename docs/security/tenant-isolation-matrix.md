# Portfyl tenant isolation matrix

**Status: this document is executable.** Every row below is backed by a named
test. If a row and its test ever disagree, the test is right and this file is
stale — fix the file, never the assertion.

## The go/no-go gate

No multi-user beta ships until this command passes, with no failures and
**no skips**:

```bash
cd backend && python -m pytest tests/postgres/test_alice_bob_matrix.py tests/postgres/test_runtime_role.py -v
```

It requires a disposable PostgreSQL 16 (`docker compose -f
deploy/docker-compose.postgres-test.yml up -d --wait`, or an explicit
`TEST_DATABASE_URL` whose database name contains `test`). SQLite has no
row-level security, so the fast unit suite can neither prove nor disprove
anything in this document — it is not a substitute and must never be treated
as one.

The full backend suite (`cd backend && python -m pytest tests/ -v`) must also
be green; it adds the calculation regressions and the task-scoped tenancy
suites from Tasks 5–8 around this gate.

## The two layers, and why both are required

| Layer | Where | What it stops | What it would miss alone |
| --- | --- | --- | --- |
| Application predicates | `tenancy.py` + every router query | A request that asks for another tenant's row | One forgotten `WHERE workspace_id = …` |
| Forced PostgreSQL RLS | `alembic/versions/0002_tenant_rls.py`, enforced against the `portfyl_runtime` role | Any statement — including one from a future, buggy handler | A code path that legitimately sets the RLS context to a workspace the caller is not a member of |

RLS is a **filter on the transaction's context**, not an authorization system:
`test_runtime_role.py::test_the_database_would_serve_bobs_rows_to_bobs_context`
proves the database serves Bob's rows to any session whose
`portfyl.workspace_id` is Bob's. The membership check inside
`tenancy.get_request_context` is therefore the only thing standing between a
forged `X-Workspace-ID` header and another customer's data — which is what
`test_runtime_role.py::test_forged_workspace_context_is_still_blocked_by_membership_endpoint`
asserts.

Consequently: **application-level workspace predicates remain mandatory even
though RLS is active.** Removing one is not "covered by RLS"; it is one
context-setting bug away from a breach.

## Status contract

| Condition | Status | Body |
| --- | --- | --- |
| No session cookie | **401** | `{"code": "authentication_required"}` |
| Valid session, missing/incorrect `X-CSRF-Token` on any state-changing `/api` request (central `tenancy.csrf_guard`; `/api/auth/*` checks it itself) | **403** | `{"code": "csrf_failed"}` |
| Foreign resource UUID (another tenant's row) | **404** | identical to a random UUID |
| Nonexistent UUID | **404** | identical to the foreign case |
| Foreign `portfolio_id` query parameter | **404** | identical to a random UUID |
| Forged / unknown / malformed `X-Workspace-ID` | **404** | `{"code": "resource_not_found"}` |
| Duplicate name **inside** one workspace | **409** | — |
| Same name in **another** workspace | **2xx** | it is a different customer's data |
| Business-rule refusal on the caller's own row (e.g. deleting the last portfolio) | **400** | never confused with the 404 tenancy contract |

Foreign resources return the *same* 404 as nonexistent ones on purpose. A
distinguishable 403 would confirm that some other tenant owns that ID and turn
the API into an enumeration oracle. `FOREIGN_STATUS` in
`backend/tests/postgres/matrix_cases.py` is a single constant for this reason,
and every foreign case is paired with a random-UUID case asserting the two
responses are byte-identical.

Public API identifiers are UUID strings only. Internal integer primary keys are
neither accepted nor serialized anywhere in the table below.

## Resource matrix

Route inventory: `backend/tests/postgres/matrix_cases.py` (literal data).
Assertions: `backend/tests/postgres/test_alice_bob_matrix.py` (application layer)
and `backend/tests/postgres/test_runtime_role.py` (raw SQL, `portfyl_runtime`).

Application test names are abbreviated below; each is parametrized by the
`resource` id in the first column, e.g.
`test_own_list_returns_2xx_and_never_a_foreign_uuid[watchlists]`.

| Resource | Routes | Own (Alice) | Foreign (Bob) | Application test | RLS test |
| --- | --- | --- | --- | --- | --- |
| `portfolios` | `GET/POST /api/portfolios`, `PATCH/DELETE /api/portfolios/{uuid}` | list 200, create 200, update 200, delete 200 (400 on the last one) | 404 | `test_own_list_…`, `test_own_create_…`, `test_own_update_succeeds`, `test_own_portfolio_delete_succeeds_once_a_second_one_exists`, `test_deleting_the_last_portfolio_is_refused_with_400_not_404`, `test_foreign_resource_uuid_update_…`, `test_foreign_resource_uuid_delete_…` | `test_alice_runtime_role_cannot_update_bob`, `test_alice_runtime_role_cannot_delete_bob`, `test_alice_runtime_role_reads_only_her_own_workspace_rows[portfolios]` |
| `transactions` | `GET/POST /api/portfolio/transactions`, `DELETE /api/portfolio/transactions/{uuid}`, `DELETE /api/portfolio/transactions` | list 200, create 200, delete 200, delete-all 200 | 404 | `test_own_list_…[transactions]`, `test_own_create_…[transactions]`, `test_own_delete_succeeds[transactions]`, `test_own_mutation_succeeds[transactions-delete-all]`, `test_foreign_resource_uuid_delete_…[transactions]`, `test_foreign_portfolio_mutation_…[transactions-delete-all]` | `…reads_only_her_own_workspace_rows[transactions]`, `test_alice_runtime_role_cannot_plant_a_child_under_bobs_parent` |
| `notes` | `GET/PUT/DELETE /api/notes/transaction/{uuid}`, `GET /api/notes/all` | read 200, upsert 200, delete 200 | 404 | `test_own_list_…[notes]`, `test_own_update_succeeds[notes]`, `test_own_delete_succeeds[notes]`, `test_foreign_resource_uuid_update_…[notes]`, `test_foreign_resource_uuid_delete_…[notes]` | `…reads_only_her_own_workspace_rows[trade_notes]` |
| `benchmarks` | `GET/POST /api/analytics/benchmarks`, `PATCH/DELETE /api/analytics/benchmarks/{uuid}` | list 200 (own + shared presets), create 200, update 200, delete 200 | 404 | `test_own_list_…[benchmarks]`, `test_own_create_…[benchmarks]`, `test_own_update_succeeds[benchmarks]`, `test_own_delete_succeeds[benchmarks]`, `test_foreign_resource_uuid_*[benchmarks]` | `…reads_only_her_own_workspace_rows[benchmarks]` (presets excluded from the strict count — they are shared, workspace-less rows) |
| `cash` | `GET/POST /api/cash`, `PUT/DELETE /api/cash/{uuid}` | list 200, create 200, update 200, delete 200 | 404 | `test_own_list_…[cash]`, `test_own_create_…[cash]`, `test_own_update_succeeds[cash]`, `test_own_delete_succeeds[cash]`, `test_foreign_resource_uuid_*[cash]` | `…reads_only_her_own_workspace_rows[transactions]` (cash rows live in `transactions`) |
| `cash-interest-rates` | `GET/PUT /api/cash/interest-rates` | read 200, write 200 | 404 | `test_own_list_…[cash-interest-rates]`, `test_own_mutation_succeeds[cash-interest-rates]`, `test_foreign_portfolio_read_…[cash-interest-rates]`, `test_foreign_portfolio_mutation_…[cash-interest-rates]` | `…reads_only_her_own_workspace_rows[cash_interest_rates]` |
| `allocation-targets` | `GET/PUT /api/allocation-targets` | read 200, write 200 | 404 | `test_own_portfolio_scoped_read_succeeds[allocation-targets]`, `test_own_mutation_succeeds[allocation-targets]`, `test_foreign_portfolio_read_…[allocation-targets]`, `test_foreign_portfolio_mutation_…[allocation-targets]` | `…reads_only_her_own_workspace_rows[allocation_targets]` |
| `allocation-target-drift` | `GET /api/allocation-targets/drift` | read 200 | 404 | `test_own_portfolio_scoped_read_succeeds[allocation-target-drift]`, `test_foreign_portfolio_read_…[allocation-target-drift]` | — |
| `broker-requests` | `POST /api/broker-requests` | create 201, repeat of the same name (any case) 200 | not addressable (no id in the API); another workspace's identical name is a separate row, never reported as existing | `test_alices_request_is_invisible_to_bob`, `test_deleting_the_workspace_removes_its_requests` (`tests/postgres/test_broker_requests_rls.py`) | `…reads_only_her_own_workspace_rows[broker_requests]`, `test_alice_cannot_write_a_row_into_bobs_workspace`, `test_unscoped_runtime_session_sees_nothing` |
| `trial-grants` | not addressable; only surfaced as `source: "trial"` / `trial_ended_reason` in `GET /api/billing/status` and `/api/test-plans` | own plan only | not addressable (no id in the API); the grant is created server-side at registration, never from client input | `test_alice_sees_only_her_own_trial_grant`, `test_alice_cannot_insert_a_trial_for_bobs_workspace`, `test_the_second_trial_per_workspace_is_rejected`, `test_deleting_a_workspace_removes_its_grant_but_keeps_the_guards` (`tests/postgres/test_trial_rls.py`) | `…reads_only_her_own_workspace_rows[trial_grants]`, `test_a_session_without_context_sees_no_trial_grants` |
| `feedback-messages` (**write-only; written 2026-12-10, postgres run pending**) | `POST /api/feedback` (never lists or reads rows back) | create 201 `{ok, public_id}` | not addressable (no id in the API); a row is created server-side with the caller's `workspace_id` and `user_id` | `test_alice_sees_only_her_own_feedback`, `test_a_runtime_session_without_context_sees_no_feedback`, `test_alice_cannot_write_feedback_into_bobs_workspace`, `test_alice_cannot_update_or_delete_bobs_feedback`, `test_account_deletion_erases_alices_feedback_and_user_level_rows_and_leaves_bob` (`tests/postgres/test_w10_notifications_feedback.py`), `test_alices_feedback_lands_in_her_workspace_only`, `test_each_tenant_sees_only_their_own_rows_under_rls`, `test_the_body_cannot_choose_the_workspace_or_user`, `test_a_workspace_header_for_another_tenant_is_refused` (`tests/postgres/test_feedback_rls.py`) | `…reads_only_her_own_workspace_rows[feedback_messages]`, `test_all_tenant_tables_enable_and_force_rls` |
| `referrals` (**tests written 2026-11-29; the RLS treatment still needs the security review**) | `GET /api/referrals/me` (the caller's own code and summary counts); registration accepts an optional `referral_code` (`POST /api/auth/session`) | own code and own summary counts only: 200; with `PORTFYL_REFERRALS_ENABLED` off: nothing is stored and no code is issued | not addressable (no id in the API). Alice never sees Bob's code or counts; an invitee never sees the referrer; the referrer never sees who joined; `rejected` counts and reasons are never returned | `backend/tests/postgres/test_referrals_rls.py` `test_alice_never_sees_bobs_code_or_counts`, `test_the_invited_user_sees_nothing_about_the_referrer_and_the_referrer_only_counts`, `test_the_switch_off_answers_disabled_under_real_rls` | `backend/tests/postgres/test_referrals_rls.py` `test_qualification_reward_and_entitlement_across_tenants`, `test_registration_stores_a_pending_referral_for_the_referrer_only`; RLS treatment of the referral tables (global, no row-level security) **to be confirmed by the security review** |
| `auth-sessions` (user-scoped, not workspace-scoped; no RLS on `auth_sessions`, the `user_id` predicate is the control) | `GET /api/auth/sessions`, `DELETE /api/auth/sessions/{uuid}`, `POST /api/auth/sessions/revoke-others` | list 200 (own active sessions only, no token/digest/raw user agent, no IP), delete own 204, revoke-others 200 `{"revoked": n}` keeping the current session | 404 `session_not_found`, identical for a foreign, an unknown, a malformed and an already-revoked id | `backend/tests/postgres/test_auth_sessions_isolation.py` `test_alice_lists_only_her_own_sessions`, `test_alice_cannot_revoke_bobs_session_and_it_looks_like_an_unknown_id`, `test_alice_revoke_others_never_touches_bob`, `test_alice_can_revoke_her_own_other_session_under_the_runtime_role`, `test_revoking_the_current_session_ends_it_for_real`, `test_the_session_routes_need_a_session_and_a_csrf_token`; fast suite `backend/tests/test_auth_sessions_api.py` | `test_alice_revoke_others_never_touches_bob` (Bob's rows stay unrevoked) |
| `admin-panel` (cloud only, read-only operator panel; **tests written 2026-12-10; the PostgreSQL file was not run in that wave, see CHECK.md**) | `GET /api/admin/{overview,users,health,first-value}` | not a tenant resource: only a user id listed in `PORTFYL_ADMIN_USER_IDS` (verified e-mail, not disabled) gets 200 and one `admin.view.<page>` audit row in their own workspace; only GET and HEAD are routed, every other method answers 405 with the same `Allow: GET, HEAD` as an unknown `/api` path; the session must be younger than 12 hours (`auth_sessions.created_at`); per-admin rate limit (30 per minute), a 60 s shared cache of the cross-workspace walk (at most 2000 workspaces, `truncated` otherwise) and a 15 s PostgreSQL `statement_timeout` on the data session | every other caller (not allowlisted, older session, signed out, bad or foreign `X-Workspace-ID`, the local edition) gets the same 404 as an unknown address, never 403. The data is read with no new policy, role or function: workspaces are enumerated through the jobs' `portfyl.job_context` (migration 0003) and read one workspace scope at a time, a user's memberships under that user's own context, tables without RLS directly. **Note:** the `portfyl.job_context` flag is therefore not job-only: besides the scheduler jobs, this panel and `billing_sync`'s webhook workspace lookup also set it from an HTTP request, read-only, transaction-local (`set_config(..., true)`) and cleared again right after the enumeration query. No portfolio data, transactions, broker credentials, full e-mails or IPs are returned | `backend/tests/test_admin_panel.py` (`test_a_signed_in_user_outside_the_allowlist_gets_404_not_403`, `test_anonymous_gets_the_same_404_as_an_unknown_address`, `test_an_allowlisted_admin_gets_200_and_exactly_one_audit_row`, `test_every_non_get_method_is_405_even_for_an_admin`, `test_local_edition_has_no_admin_route`, `test_responses_never_contain_secrets_ips_or_full_emails`), `backend/tests/test_auth_coverage.py` (the four routes are allow-listed because `require_admin` resolves the session itself) | `backend/tests/postgres/test_admin_panel_rls.py` (`test_an_unscoped_runtime_session_sees_no_tenant_rows`, `test_the_panel_reads_every_workspace_one_scope_at_a_time`, `test_overview_counts_both_tenants_and_the_user_list_is_masked`) |
| `watchlists` | `GET/POST /api/watchlists`, `PATCH/DELETE /api/watchlists/{uuid}` | list 200, create 200, update 200, delete 200; duplicate name **409** | 404 | `test_own_list_…[watchlists]`, `test_own_create_…[watchlists]`, `test_own_update_succeeds[watchlists]`, `test_own_delete_succeeds[watchlists]`, `test_foreign_resource_uuid_*[watchlists]`, `test_duplicate_watchlist_name_is_409_inside_one_workspace`, `test_the_same_watchlist_name_already_lives_in_both_workspaces` | `…reads_only_her_own_workspace_rows[watchlists]` |
| `watchlist-items` | `POST /api/watchlists/{uuid}/items`, `DELETE /api/watchlists/{uuid}/items/{uuid}` | create 200, delete 200 | 404 | `test_own_create_…[watchlist-items]`, `test_own_delete_succeeds[watchlist-items]`, `test_foreign_resource_uuid_delete_…[watchlist-items]` | `…reads_only_her_own_workspace_rows[watchlist_items]` |
| `alerts` | `GET/POST /api/alerts`, `PATCH/DELETE /api/alerts/{uuid}` | list 200, create 200, update 200, delete 200 | 404 | `test_own_list_…[alerts]`, `test_own_create_…[alerts]`, `test_own_update_succeeds[alerts]`, `test_own_delete_succeeds[alerts]`, `test_foreign_resource_uuid_*[alerts]` | `…reads_only_her_own_workspace_rows[price_alerts]` |
| `workspace-settings` | `GET/PUT /api/settings/sync-schedule` | read 200, write 200 | reached only via `X-Workspace-ID` → 404 for a non-member | `test_own_list_…[workspace-settings]`, `test_own_update_succeeds[workspace-settings]`, `test_workspace_settings_never_surface_another_workspaces_value`, `test_forged_workspace_header_is_404_for_a_non_member` | `…reads_only_her_own_workspace_rows[workspace_settings]` |
| `broker-connections` (T212) | `GET /api/broker/trading212/status`, `POST /connect`, `POST /auto-sync`, `POST /sync`, `DELETE /connect` | status 200, auto-sync 200, disconnect 200 | 404 | `test_own_list_…[broker-connections]`, `test_own_mutation_succeeds[broker-auto-sync]`, `test_own_mutation_succeeds[broker-disconnect]`, `test_foreign_portfolio_read_…[broker-connections]`, `test_foreign_portfolio_mutation_…[broker-sync\|broker-auto-sync\|broker-disconnect]` | `…reads_only_her_own_workspace_rows[broker_connections]` |
| `broker-connections` (IBKR) | `GET /api/broker/ibkr/status`, `POST /connect`, `POST /auto-sync`, `POST /sync`, `DELETE /connect` | status 200, auto-sync 200, disconnect 200 | 404 | `test_own_portfolio_scoped_read_succeeds[broker-ibkr-status]`, `test_own_mutation_succeeds[ibkr-auto-sync\|ibkr-disconnect]`, `test_foreign_portfolio_mutation_…[ibkr-sync\|ibkr-auto-sync\|ibkr-disconnect]` | `…reads_only_her_own_workspace_rows[broker_connections]` |
| `broker-balances` | `GET /api/broker/ibkr/balance` | 200 | 404 | `test_own_list_…[broker-balances]`, `test_foreign_portfolio_read_…[broker-balances]` | `…reads_only_her_own_workspace_rows[broker_balances]` |
| `options` | `GET /api/options/{trades,summary,by-underlying,calendar}` | 200 | 404 | `test_own_portfolio_scoped_read_succeeds[options-*]`, `test_foreign_portfolio_read_…[options-*]` | `…reads_only_her_own_workspace_rows[options_trades]` |
| `polymarket` | `GET /api/polymarket/{positions,summary}`, `GET /api/broker/polymarket/status`, `POST /sync`, `DELETE /connect` | reads 200, disconnect 200 | 404 | `test_own_portfolio_scoped_read_succeeds[polymarket-*]`, `test_own_mutation_succeeds[polymarket-disconnect]`, `test_foreign_portfolio_read_…[polymarket-*]`, `test_foreign_portfolio_mutation_…[polymarket-sync\|polymarket-disconnect]` | `…reads_only_her_own_workspace_rows[polymarket_positions]` |
| `discord` | `GET/POST/PATCH/DELETE /api/discord/webhook`, `POST /api/discord/webhook/test` | read 200, create 200, update 200, delete 200 | 404 | `test_own_list_…[discord]`, `test_own_create_…[discord]`, `test_own_update_succeeds[discord]`, `test_own_delete_succeeds[discord]`, `test_foreign_portfolio_mutation_…[discord-create\|discord-update\|discord-delete\|discord-test]` | `…reads_only_her_own_workspace_rows[discord_webhooks]` |
| `imports` | `POST /api/portfolio/import-csv` | replaces only `(workspace_id, portfolio_id)` rows | 404 before the file is parsed | `test_foreign_portfolio_mutation_is_not_addressable[import]` | `…reads_only_her_own_workspace_rows[transactions]` |
| `combined-scope` (`portfolio_id=all`, read-only, **tests written 2026-12-03; the endpoints move to it in Tasks 3-5 of the combined-view plan**) | `GET /api/portfolio/holdings?portfolio_id=all` (and every other read endpoint that takes `require_portfolio_scope`); every write route keeps `require_portfolio` | `all` = the caller's own active portfolios (default first, a portfolio still pending its first import excluded): 200 | Bob's portfolios and tickers never appear. `X-Workspace-ID` = Bob's workspace: 404 `resource_not_found`, identical to a random-UUID request. A write with `portfolio_id=all`: 400 `combined_view_unsupported`, nothing written | `backend/tests/postgres/test_combined_scope_isolation.py` `test_alice_all_never_includes_bob` (`xfail(strict)` until Task 3 moves `/holdings` to the scope), `test_scope_dependency_resolves_only_alices_portfolios`, `test_all_with_bobs_workspace_header_is_the_foreign_status`, `test_all_on_a_write_is_400_and_writes_nothing`; `backend/tests/test_portfolio_scope.py` `test_write_routes_reject_all` (every POST/PUT/PATCH/DELETE route that depends on `require_portfolio`) | uses the existing tenant tables, so `…reads_only_her_own_workspace_rows[portfolios\|transactions]` apply unchanged; the application predicate is `Portfolio.workspace_id == context.workspace.id` in `tenancy.require_portfolio_scope` |
| workspace-dependent jobs | `POST /api/alerts/check` (same coroutine the poller runs) | 200 | 404 | `test_own_mutation_succeeds[jobs-alert-check]`, `test_foreign_portfolio_mutation_…[jobs-alert-check]` | `tests/postgres/test_job_workspace_isolation.py` (the whole file: explicit workspace enumeration + RLS context survival across the passes' internal commits) |

### Cross-cutting cases

| Case | Expected | Test |
| --- | --- | --- |
| Any list endpoint with no session | 401 `authentication_required` | `test_unauthenticated_request_is_401[*]` |
| CSRF-gated write with no CSRF token | 403 `csrf_failed` | `test_missing_csrf_token_is_403_not_a_silent_success[*]` |
| State-changing /api route without a CSRF guard | none may exist (local and cloud edition) | 	ests/test_csrf_coverage.py |
| Mutation on the real app with no CSRF header (alerts, ledger clear) | 403 csrf_failed, nothing written | 	est_main_app_rejects_mutation_without_csrf_header, 	est_main_app_clear_ledger_requires_csrf_header |
| `X-Workspace-ID` = another tenant's workspace | 404 `resource_not_found` | `test_forged_workspace_header_is_404_for_a_non_member` |
| `X-Workspace-ID` unknown / not a UUID | 404, identical bodies | `test_unknown_and_malformed_workspace_headers_match_the_foreign_contract` |
| Foreign UUID vs random UUID | identical status **and** body | `test_foreign_resource_uuid_is_indistinguishable_from_a_random_uuid[*]`, `test_foreign_portfolio_read_is_not_addressable[*]`, `test_foreign_portfolio_mutation_is_not_addressable[*]` |
| Nothing of Bob's changed after a rejected mutation | transaction count, webhook URL, alert status unchanged | assertions inside `test_foreign_portfolio_mutation_is_not_addressable` |
| Referral (**tested, to be confirmed by the security review**): Alice's `GET /api/referrals/me` never returns Bob's code or counts | own data only | `backend/tests/postgres/test_referrals_rls.py` `test_alice_never_sees_bobs_code_or_counts` (including 404 for a foreign `X-Workspace-ID` and 401 without a session), `backend/tests/test_referrals.py` `test_alice_never_sees_bobs_code_or_counts` |
| Referral (**tested**): an invitee's responses never name the referrer; the referrer's response has counts only, never who joined | no identity of the other side in any response | `backend/tests/postgres/test_referrals_rls.py` `test_the_invited_user_sees_nothing_about_the_referrer_and_the_referrer_only_counts`, `backend/tests/test_referrals.py` `test_me_shows_counts_only_never_who_joined_or_rejections` |
| Referral (**tested**): `referral_code` at registration does not reveal whether a code exists | the response for an unknown, malformed, own or valid code is identical in status and body | `backend/tests/postgres/test_referrals_rls.py` `test_a_bad_code_leaves_registration_untouched_under_real_rls`, `backend/tests/test_referrals.py` `test_session_exchange_ignores_a_bad_code_without_a_difference`, `test_a_rejected_invitee_sees_exactly_what_an_accepted_one_sees` |
| Referral (**tested**): `PORTFYL_REFERRALS_ENABLED` off | no code issued and no referral or reward row written; `GET /api/referrals/me` stores nothing | `backend/tests/test_referrals.py` `test_off_by_default_nothing_is_stored_or_rewarded`, `test_session_exchange_stores_nothing_while_the_switch_is_off`, `test_me_says_disabled_while_the_switch_is_off`; `backend/tests/postgres/test_referrals_rls.py` `test_the_switch_off_answers_disabled_under_real_rls` |
| Referral (**tested**): rejected referrals (a silent abuse-guard match) | `rejected` counts and reasons are never returned to either user, in any response or export | `backend/tests/test_referrals.py` `test_a_rejected_invitee_does_not_change_what_the_referrer_sees_beyond_joined` (`joined` includes silently rejected referrals so no number reveals a rejection), `test_me_shows_counts_only_never_who_joined_or_rejections` |
| Referral (**tested**): revocation (invitee refunded: withdrawal, deletion inside the 14 days, a full refund in Stripe) never reaches the referrer as anything but counts | `revoked` referrals and revocation events are not shown to either user; `joined` counts every invited account, `qualified` and `rewarded` exclude revoked ones, so no number names a refund. The audit event `referral.revoked` is written only in the referrer's workspace, with no invitee data (outcome, reward kind and reason only) | `backend/tests/postgres/test_referral_revocation_pg.py` `test_applied_credit_is_taken_off_again_on_revocation_and_nothing_leaks_to_alice`, `test_the_runtime_role_can_update_the_new_columns_but_still_cannot_delete`, `test_the_widened_checks_accept_the_new_statuses_and_still_refuse_a_bogus_one`; unit counterpart `backend/tests/test_referral_revocation.py` |
| Session list: Alice never sees, signs out, or mass-signs-out Bob's sessions (`/api/auth/sessions*`); a missing CSRF token on the two writes is 403 | own sessions only; foreign id = 404 `session_not_found` (same as unknown) | `backend/tests/postgres/test_auth_sessions_isolation.py` (whole file), `backend/tests/test_auth_sessions_api.py` `test_delete_foreign_unknown_malformed_and_revoked_ids_look_identical`, `test_mutating_routes_reject_a_missing_or_wrong_csrf_token` |
| `portfolio_id=all` on a write route, or on a read route that has not adopted the scope | 400 `combined_view_unsupported` (never a silent fallback to the default portfolio) | `backend/tests/test_portfolio_scope.py` `test_require_portfolio_rejects_all`, `test_write_routes_reject_all[*]` |
| Portfolio name already used by another tenant | 200 | `test_a_name_bob_already_uses_is_free_for_alice` |
| Portfolio name already used in this workspace | 409 | `test_duplicate_portfolio_name_is_409_inside_one_workspace` |

### Database-role invariants

| Invariant | Test |
| --- | --- |
| `portfyl_runtime` is not superuser and has no `BYPASSRLS`, `CREATEDB`, `CREATEROLE`, or `INHERIT` | `test_runtime_role_is_not_superuser_and_has_no_rls_bypass` |
| `portfyl_runtime` owns no table in `public` (an owner is exempt from its own policies unless FORCE is set, and can drop FORCE) | `test_runtime_role_owns_no_tables` |
| `portfyl_runtime` cannot `ALTER TABLE … DISABLE ROW LEVEL SECURITY` | `test_runtime_role_cannot_turn_row_level_security_off[*]` |
| `portfyl_runtime` cannot grant itself `BYPASSRLS` | `test_runtime_role_cannot_grant_itself_more_privileges` |
| RLS is enabled **and forced** on every tenant table | `tests/postgres/test_rls.py::test_all_tenant_tables_enable_and_force_rls` |
| No RLS context ⇒ no tenant rows (fail closed) | `test_missing_rls_context_sees_no_tenant_rows` |
| RLS context is transaction-local | `tests/postgres/test_rls.py::test_rls_context_is_transaction_local` |
| Alice's context cannot insert into, re-parent into, or write to Bob's workspace | `test_alice_runtime_role_cannot_insert_into_bobs_workspace`, `test_alice_runtime_role_cannot_reparent_her_row_into_bobs_workspace`, `test_alice_runtime_role_cannot_update_bob`, `test_alice_runtime_role_cannot_delete_bob` |
| The policy is a filter, not a blanket denial (Alice can still write her own rows) | `test_alice_runtime_role_can_still_update_her_own_rows` |
| A random context sees nothing | `test_a_random_workspace_context_sees_nothing` |

The `postgres_engine` fixture deliberately grants `BYPASSRLS CREATEDB
CREATEROLE` to `portfyl_runtime` **before** running the migrations, so the
role-invariant assertions are not tautological: they prove
`0002_tenant_rls.py` actively strips those attributes off an existing,
over-privileged role rather than merely creating a safe one on a clean
database.

### Non-tenant infrastructure tables

Not every table is workspace-scoped, and not every non-tenant table needs
RLS. `job_runs` (recurring-job heartbeats), `rate_limit_buckets`
(fixed-window rate-limit counters,
`docs/superpowers/specs/2026-09-05-portfyl-rate-limiting-design.md`), and
`beta_invites` (global identity-admission records), `stripe_events`
(Stripe webhook receipts) and the free-trial guards `trial_identities`,
`trial_ip_marks` and `trial_broker_marks` (HMAC fingerprints only, never a
raw e-mail, IP or broker account number) are
process-wide infrastructure state, never keyed by workspace, and are
deliberately excluded from `RLS_TABLES` (`tests/postgres/test_rls.py`) and
`WORKSPACE_SCOPED_TABLES` (`tests/postgres/test_runtime_role.py`). Each
grants `portfyl_runtime` exactly the privileges its access pattern needs:
`job_runs` never deletes rows, so it has no DELETE grant; `rate_limit_buckets`
is upserted by every request and deleted by its hourly cleanup job, so it
has all four (`SELECT, INSERT, UPDATE, DELETE`).

| Table | Grants | Test |
| --- | --- | --- |
| `job_runs` | `SELECT, INSERT, UPDATE` | absent from `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` by design (no dedicated grants test) |
| `rate_limit_buckets` | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_has_exact_grants_on_rate_limit_buckets` (`tests/postgres/test_runtime_role.py`); absent from `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` by design |
| `beta_invites` | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_has_exact_grants_on_beta_invites` (`tests/postgres/test_runtime_role.py`); global beta admission, not tenant data |
| `trial_identities`, `trial_ip_marks`, `trial_broker_marks` | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_can_use_the_global_guard_tables` (`tests/postgres/test_trial_rls.py`); global abuse guards for the trial, purged by the daily `account_deletion_cleanup` job (`trials.purge_trial_records`); `trial_broker_marks.workspace_id` is `ON DELETE SET NULL` |
| `terms_acceptances` | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_has_exact_grants_on_terms_acceptances` and `test_the_table_is_not_tenant_scoped` (`tests/postgres/test_terms_acceptance.py`); user-level like `users` (no workspace key, no tenant policy), sign-up proof of the Terms acceptance; `user_id` is `ON DELETE CASCADE`; absent from `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` by design |
| `email_preferences`, `lifecycle_email_log` (migration 0036) | `email_preferences` `SELECT, INSERT, UPDATE, DELETE`; `lifecycle_email_log` `SELECT, INSERT, DELETE` (append-only, no UPDATE) | `test_runtime_role_has_exact_grants_on_the_three_tables`, `test_feedback_is_tenant_scoped_and_the_user_level_tables_are_not` (`tests/postgres/test_w10_notifications_feedback.py`); user-level like `terms_acceptances`, deliberately **without** row-level security: the lifecycle job reads every user's switches and writes the log without a user context, and the one-click unsubscribe runs without a session, so a `portfyl.user_id` policy would block both. The control is the `user_id` predicate in the code. Rows hold only two opt-in flags and message-kind names, never portfolio data, and cascade with the user (`test_every_foreign_key_of_the_new_tables_cascades`) |
| `erasure_records` | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_has_exact_grants_on_erasure_records` (`tests/postgres/test_runtime_role.py`); global, no RLS, one row per erased workspace with only random UUIDs and a Stripe customer id, needed to repeat an erasure after a backup restore; absent from `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` by design |
| `legal_evidence` (migration 0039) | `SELECT, INSERT, UPDATE, DELETE` | `test_runtime_role_has_exact_grants`, `test_table_has_no_row_level_security` and `test_erasing_the_workspace_and_user_leaves_the_evidence` (`tests/postgres/test_legal_evidence_pg.py`); global, **no RLS and no foreign keys by design**: it is proof of a terms acceptance, a withdrawal or a refund that must outlive the erased workspace and user, so a policy or a CASCADE would defeat its purpose. It holds no e-mail, name or portfolio data, only an HMAC of the user id (`subject_ref`), Stripe ids, versions and amounts; rows are purged by `expires_at` (3 years after a withdrawal or refund, or after the erasure of a paying user; 1 year after the erasure of a non-paying user); absent from `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` by design |
| `stripe_events` | `SELECT, INSERT, UPDATE` | `test_runtime_role_has_exact_grants_on_stripe_events` (`tests/postgres/test_runtime_role.py`); global Stripe webhook receipts (Stripe ids only, no payload), deduplicating deliveries |
| `referral_codes`, `referrals`, `referral_rewards` (**decided by W3-a1 2026-11-29, to be confirmed by the security review**) | global tables **without** row-level security, like the trial guards: one referral row belongs to two tenants and is written by contexts that belong to neither (registration of the invitee, the billing webhook as system actor, the job). Instead: the runtime role has only `SELECT, INSERT, UPDATE` (no `DELETE`; cascades run as owner), the code is stored only as an HMAC hash, no route takes their IDs, and the one reading route filters on the caller's user. Alternative for the review: a user-scoped `SELECT` policy plus a separate job context | `backend/tests/postgres/test_referrals_rls.py` `test_runtime_role_has_exactly_select_insert_update`, `test_the_referral_tables_are_global_not_row_level_secured`, `test_the_runtime_role_cannot_delete_referral_rows`; deliberately not in `RLS_TABLES`/`WORKSPACE_SCOPED_TABLES` |

## Adding a resource

1. Add the literal row to `RESOURCE_CASES` (or the appropriate list) in
   `backend/tests/postgres/matrix_cases.py`. The parametrized tests pick it up
   automatically — there is no second place to register it.
2. Seed one row for **both** tenants in `_seed_tenant` in
   `backend/tests/postgres/conftest.py`, and add its `public_id` to the `ids`
   map so foreign-URL templating can reach it.
3. If the new table carries `workspace_id`, add it to `WORKSPACE_SCOPED_TABLES`
   in `backend/tests/postgres/test_runtime_role.py` and to `RLS_TABLES` in
   `backend/tests/postgres/test_rls.py`.
4. Add the row to the table above.

A new tenant table with no RLS policy fails
`test_rls.py::test_all_tenant_tables_enable_and_force_rls`; a new table with a
policy but no application predicate fails nothing automatically — which is why
step 1 is not optional.

## Related

- Architecture: [[Tenancy and RLS]] · [[Auth and sessions]] · [[Testing]]
- Code: [[tenancy]] · [[0002_tenant_rls]] · [[models]] · [[backend.tests.postgres.conftest (py)]] · [[workspaces (table)]] · [[memberships (table)]]
- Docs: [[superpowers/specs/2026-09-01-portfyl-multiuser-foundation-design]]
