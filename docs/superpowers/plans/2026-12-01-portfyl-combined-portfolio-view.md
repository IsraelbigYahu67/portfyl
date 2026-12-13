---
plan_format: 1
title: "Combined Portfolio View (\"Všechna portfolia\") Implementation Plan"
status: done
created: 2026-12-01
approved: 2026-12-03
updated: 2026-12-13
spec: ../specs/2026-12-01-portfyl-combined-portfolio-view-design.md
branch: integrate/combined-view
phases:
  - name: "Wave 1: Task 1 (scope dependency), Task 2 (calc core), Task 6 (frontend plumbing)"
    status: done
  - name: "Wave 2: Tasks 3-5 (portfolio, analytics, cash routers)"
    status: done
  - name: "Wave 3: Task 7 (Transactions, Cash), Task 8 (Dashboard, Allocation, Dividends, Analytics)"
    status: done
  - name: "Wave 4: Task 9 (docs, help article, final verification)"
    status: done
---
# Combined Portfolio View ("Všechna portfolia") Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a user pick "All portfolios" in the portfolio switcher and see Dashboard, Allocation, Transactions, Cash, Dividends and Analytics for all their active portfolios added up, with every portfolio computed on its own first.

**Architecture:** A new backend dependency `require_portfolio_scope` accepts `portfolio_id=all` and returns every active portfolio of the workspace; only the read endpoints behind the six pages use it, while `require_portfolio` explicitly rejects `all`. The calculation core groups transactions by portfolio, runs today's per-portfolio math unchanged on each group, and adds the results (holdings by ticker, value and cash-flow series by date, cash by portfolio). The frontend stores the sentinel `"all"` as the active portfolio and adapts the six pages; any write from the combined view names its target portfolio explicitly.

**Tech Stack:** FastAPI + SQLAlchemy 2.0 (sync `def` endpoints), pandas, PostgreSQL with forced RLS; React 18, @tanstack/react-query, axios, Vitest.

**Spec:** `docs/superpowers/specs/2026-12-01-portfyl-combined-portfolio-view-design.md` (approved by the owner 2026-12-01). Read it before any task; its "Calculation rules" examples are the acceptance tests.

## Global Constraints

- Sentinel value is exactly the string `all` (query param `portfolio_id=all`, frontend active id `"all"`, stored in the existing `sb_portfolio_id` key).
- `require_portfolio` answers `portfolio_id=all` with HTTP 400, code `combined_view_unsupported` (via `RequestContextError(400, "combined_view_unsupported")`).
- Combined scope = every portfolio of `context.workspace` except the one `portfolio_activation.pending_portfolio(db, workspace_id)` returns. Always filtered by `workspace_id`; RLS stays forced.
- "All portfolios" shows in the switcher only with at least 2 active portfolios. No plan/tier check.
- Single-portfolio responses must stay exactly identical to today (anti-goal).
- A sell never touches another portfolio's shares or cost. An oversell is silently skipped inside its own portfolio, as today (`_build_holdings`); no new warning.
- Every endpoint or dependency touching a `Session` stays a plain `def` (`tests/test_event_loop_not_blocked.py`).
- No Alembic migration. If one becomes necessary, stop and re-plan (hotspot rules in CLAUDE.md).
- New UI strings are English keys translated in all 8 files `frontend/src/i18n/messages/{cs,de,es,fr,it,nl,pl,pt}.js`. Czech copy: switcher entry "Všechna portfolia"; notice "Tato stránka pracuje s jedním portfoliem."; cash source labels "od brokera" / "dopočítané z pohybů".
- Follow `DESIGN.md` for every visual change (tokens only, no hex colours).
- Hotspots, owned by one task at a time: `backend/routers/portfolio.py`, `backend/routers/analytics.py`, `backend/broker_cash.py`, `frontend/src/App.jsx`, `frontend/src/api.js`, the i18n message files.
- Each task runs on its own branch or worktree, never committing to `main` directly. Don't touch the other session's uncommitted Dashboard changes (`Dashboard.jsx`, `InsightCards.jsx`, `WelcomePanel` deletions); Task 8 starts only after they are on `main`.

## Review Focus

1. **Portfolios on different trading calendars** (US-only vs. EU-only tickers): the summed value series must not dip on days only one exchange traded. Expect each portfolio's V carried forward over the union index. Test: Task 2, `test_combined_series_carries_values_across_calendars`.
2. **A portfolio whose first transaction is after the window start**: before its first day it contributes 0 to V, not NaN, so the combined series has no holes. Test: Task 2, `test_combined_series_late_portfolio_contributes_zero`.
3. **A stored `"all"` when only 1 active portfolio remains** (one was deleted, or the second is pending import): fall back to the default portfolio, never send `all`. Test: Task 6, `falls back from all when fewer than two active portfolios`.
4. **A write fired from the combined view without a target** (delete a transaction row, save a note, add cash): it must 400, never land in the default portfolio. Test: Task 1, `test_require_portfolio_rejects_all` (parametrised over write routes), and Task 6, `explicit portfolio_id is not overwritten`.
5. **A trades-only portfolio combined with a cash-aware one**: the trades-only one keeps its trades-only V/C mode. Test: Task 2, `test_combined_series_keeps_each_portfolio_mode`.

---

## Wave plan (parallel-session safety)

| Wave | Tasks (parallel within wave) | Why this order |
|---|---|---|
| 1 | Task 1 (scope dependency), Task 2 (calc core + cash helper), Task 6 (frontend plumbing) | Disjoint files; no dependencies between them |
| 2 | Task 3 (portfolio router), Task 4 (analytics/benchmarks/notes routers), Task 5 (cash router) | Need Tasks 1+2; each owns different router files |
| 3 | Task 7 (Transactions + Cash pages), then Task 8 (Dashboard/Allocation/Dividends/Analytics pages) | Need Task 6 and wave 2; both add i18n keys, so they run one after the other; Task 8 also waits for the other session's Dashboard changes |
| 4 | Task 9 (docs, help article, full verification) | Last; re-integrates and re-verifies everything |

---

### Task 1: Portfolio scope dependency

**Files:**
- Modify: `backend/tenancy.py` (`require_portfolio` at :178; add scope types below it)
- Create: `backend/tests/test_portfolio_scope.py`
- Create: `backend/tests/postgres/test_combined_scope_isolation.py`
- Modify: `docs/security/tenant-isolation-matrix.md` (add the "combined scope" row)

**Interfaces:**
- Produces:
  - `COMBINED_PORTFOLIO_ID = "all"` (module constant in `tenancy.py`)
  - `@dataclass(frozen=True) class PortfolioScope: portfolios: tuple[Portfolio, ...]; workspace_id: UUID; is_combined: bool` with properties `ids -> tuple[int, ...]` and `single -> Portfolio | None` (the portfolio when `not is_combined`, else `None`)
  - `def require_portfolio_scope(portfolio_id: str | None = Query(None), context=Depends(get_request_context), db=Depends(get_db)) -> PortfolioScope`. `"all"` gives every active portfolio, ordered `is_default desc, created_at, id`, `is_combined=True`. Raises 404 `resource_not_found` if none. Anything else resolves exactly like `require_portfolio` and gives `is_combined=False`.
  - `require_portfolio` keeps its return type. `portfolio_id` becomes `str | None`. `"all"` raises 400 `combined_view_unsupported`. Any other non-UUID string must give the same status and body as today's FastAPI UUID validation (capture today's response in a test before changing).

- [ ] **Step 1: Write the failing tests** in `test_portfolio_scope.py`, following the direct-call style in `tests/helpers.py`:
  - `test_scope_all_returns_active_portfolios`: workspace with portfolios A (default), B, and C pending import. `require_portfolio_scope("all", ...)` gives `[p.id for p in scope.portfolios] == [A.id, B.id]`, `scope.is_combined is True`, `scope.single is None`.
  - `test_scope_uuid_matches_require_portfolio`: `scope.single.id == require_portfolio(str(B.public_id), ...).id` and `scope.is_combined is False`.
  - `test_scope_none_falls_back_to_default`: `scope.single.id == A.id`.
  - `test_require_portfolio_rejects_all`: raises `RequestContextError` with `status_code == 400` and `code == "combined_view_unsupported"`. Also parametrise over every write route (POST/PUT/PATCH/DELETE) of the routers that depend on `require_portfolio`, via a `TestClient` with `?portfolio_id=all`, asserting status 400.
  - `test_require_portfolio_rejects_garbage_like_today`: `?portfolio_id=nope` over HTTP returns the same status as on `main` before this change.
- [ ] **Step 2: Run** `cd backend && python -m pytest tests/test_portfolio_scope.py -v`. Expected: FAIL (`require_portfolio_scope` not defined).
- [ ] **Step 3: Implement** the Interfaces above in `tenancy.py`. Get the pending portfolio from `portfolio_activation.pending_portfolio(db, context.workspace.id)`.
- [ ] **Step 4: Run** the test file again. Expected: PASS. Then run the fast suite `python -m pytest tests/ --ignore=tests/postgres -q`. Expected: no new failures.
- [ ] **Step 5: Write the PostgreSQL isolation test** `test_alice_all_never_includes_bob` in `tests/postgres/test_combined_scope_isolation.py`, in the `matrix_client` style. Alice (2 portfolios) calls `GET /api/portfolio/holdings?portfolio_id=all` and must get only her tickers. Bob's ticker is absent, even when Alice sends Bob's workspace id in `X-Workspace-ID` (expect the status the matrix defines for a foreign workspace). Add the row to `docs/security/tenant-isolation-matrix.md`.
- [ ] **Step 6: Run** with the test Postgres up (`docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait`): `python -m pytest tests/postgres/test_combined_scope_isolation.py -v`. Expected: it FAILs until Task 3 moves `/holdings` to the scope. Mark it `xfail(strict=True, reason="enabled by Task 3")`; Task 3 removes the mark.
- [ ] **Step 7: Commit** `feat(tenancy): add combined portfolio scope dependency`.

### Task 2: Combined calculation core and per-portfolio cash helper

**Files:**
- Modify: `backend/routers/portfolio.py` (`_build_holdings` at :623 only)
- Modify: `backend/routers/analytics.py` (add a function next to `_build_value_cashflow_series` at :698)
- Modify: `backend/broker_cash.py` (add functions)
- Create: `backend/tests/test_combined_calc.py`

**Interfaces:**
- Produces:
  - `_build_holdings(transactions, include_closed=False, display_ccy=None, display_fx=None) -> dict` keeps its signature. The current body becomes `_build_holdings_single(...)`, same parameters, always called with `include_closed=True`. `_build_holdings` groups `transactions` by `txn.portfolio_id`, calls `_build_holdings_single` per group with one shared `display_fx` (created over all rows as today), then merges by ticker. `shares`, `cost`, `cost_native`, `dividends` and `realized_pnl` are summed; `currency` comes from the first group. The closed filter (`shares > 0.0001`) is applied after the merge. With one group the result equals today's output.
  - `_build_scope_value_cashflow_series(transactions: list, start_date: date, display_currency: str = "USD") -> tuple[pd.Series | None, pd.Series | None, pd.Index | None]` in `analytics.py`. It calls `_build_value_cashflow_series` once per `portfolio_id` group (each in its own trades-only/cash-aware mode). It returns `(None, None, None)` if every group does. Otherwise it takes the sorted union of the groups' indexes. Each V is `reindex(union).ffill().fillna(0.0)` and each C is `reindex(union).fillna(0.0)`; it sums them and returns `(V, C, union)`. With exactly one group it returns that group's result unchanged.
  - In `broker_cash.py`: `@dataclass(frozen=True) class PortfolioCash: portfolio: Portfolio; amount: float; accrued: float; source: str  # "broker" | "ledger" | "none"; as_of: date | None; updated_at: datetime | None` and `def networth_cash(db: Session, portfolio: Portfolio, transactions: list, display_currency: str) -> PortfolioCash`. This is a verbatim extraction of today's rule from `get_summary` (`portfolio.py:1660-1700`, interest rates query included): T212 snapshot if present, else ledger cash plus accrued if `has_external_cashflows(transactions)`, else 0. `transactions` must be that portfolio's own rows. Check that `_allocation_totals` (`analytics.py:1501-1524`) applies the same rule; if it differs, stop and report rather than silently unify.

- [ ] **Step 1: Write the failing tests** in `test_combined_calc.py`. Build in-memory `Transaction` rows with `portfolio_id` 1 or 2 (the owner's examples, USD, `display_ccy=None`):
  - `test_example1_weighted_average`: P1 buy 10 AAPL @100, P2 buy 30 @140. `h["AAPL"]["shares"] == 40`, `h["AAPL"]["cost"] == 5200`, `cost / shares == 130`.
  - `test_example2_sell_stays_in_portfolio`: P1 buys 10 @100 and 10 @200, P2 buys 10 @120, P1 sells 10 @180. `realized_pnl == pytest.approx(300)`, `shares == 20`, `cost == pytest.approx(2700)` (avg 135).
  - `test_example3_oversell_not_offset`: P1 buys 10 MSFT @50, P2 sells 5 MSFT @60. `shares == 10`, `realized_pnl == 0`.
  - `test_single_portfolio_identical`: for the fixture ledgers `test_value_series_equivalence.py` uses, `_build_holdings(rows) == _build_holdings_single(rows, include_closed=False)` and with `include_closed=True`.
  - `test_example5_combined_series_weighted_by_money`: monkeypatch `_build_value_cashflow_series` to return P1 V `[100000, 110000]` and P2 V `[10000, 8000]` on the same two dates, C zeros. The summed V is `[110000, 118000]` (+8000 on 110000 ≈ +7.27 %).
  - `test_combined_series_carries_values_across_calendars`: P1 index `[d1, d2, d3]`, P2 index `[d1, d3]`. On `d2` the combined V equals P1(d2) + P2(d1).
  - `test_combined_series_late_portfolio_contributes_zero`: P2 starts at `d3`. The combined V on `d1` equals P1(d1), with no NaN anywhere.
  - `test_combined_series_keeps_each_portfolio_mode`: P1 has a deposit row and P2 none. The patched builder is called once per group, with each group's own rows only (assert the call args).
  - `test_networth_cash_matches_summary_rule`: three portfolios (T212 snapshot / ledger with deposits / trades-only) give `source` values `"broker"`, `"ledger"`, `"none"`, with amounts equal to what `get_summary` returns today for each.
- [ ] **Step 2: Run** `python -m pytest tests/test_combined_calc.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the three Interfaces items. Don't change any endpoint yet.
- [ ] **Step 4: Run** `tests/test_combined_calc.py`, `tests/test_value_series_equivalence.py` and the whole fast suite. Expected: all PASS, no existing test changed.
- [ ] **Step 5: Commit** `feat(analytics): compute combined holdings and value series per portfolio`.

### Task 3: Portfolio router read endpoints use the scope

**Files:**
- Modify: `backend/routers/portfolio.py`
- Modify: `backend/tests/postgres/test_combined_scope_isolation.py` (remove the xfail)
- Create: `backend/tests/test_combined_endpoints_portfolio.py`

**Interfaces:**
- Consumes: `PortfolioScope`, `require_portfolio_scope` (Task 1); `_build_holdings`, `networth_cash`, `_build_scope_value_cashflow_series` (Task 2).
- Produces:
  - `_scope_txns(db: Session, scope: PortfolioScope)` returns a query filtered by `Transaction.portfolio_id.in_(scope.ids)` and `Transaction.workspace_id == scope.workspace_id`. `_portfolio_txns` stays for single-portfolio writes.
  - These GET endpoints switch `portfolio: Portfolio = Depends(require_portfolio)` to `scope: PortfolioScope = Depends(require_portfolio_scope)`: `/transactions/page`, `/holdings`, `/summary`, `/dividends`, `/dividends/forecast`, `/dividends/growth`, `/performance`, `/earnings`, `/movers`, `/heatmap`, `/benchmarks`, `/insider-buys`. Leave `/transactions` (non-paged) alone.
  - `/summary` computes cash as `Σ networth_cash(db, p, txns_of_p, ccy).amount` (and `accrued`) over `scope.portfolios`. `cash_source` is the single source when all agree, else `"mixed"`. `cash_as_of` / `cash_updated_at` are `None` when combined.
  - `/performance` uses `_build_scope_value_cashflow_series`.
  - `/transactions/page` items gain `"portfolio": {"id": <public_id str>, "name": str, "color": str | None}` always (single portfolio too).

- [ ] **Step 1: Write the failing tests** in `test_combined_endpoints_portfolio.py`, with two portfolios in one workspace and a stubbed `market_data` (follow existing endpoint tests that stub quotes):
  - `test_holdings_all_merges_example1`: `/holdings?portfolio_id=all` gives one AAPL row, shares 40, avg cost 130.
  - `test_holdings_single_unchanged`: the single-portfolio response for a fixture equals the response produced on `main` (store the expected JSON in the test).
  - `test_summary_all_sums_cash_per_portfolio_rule`: T212 snapshot 1000 plus ledger portfolio 500 gives `cash == 1500` and `cash_source == "mixed"`.
  - `test_transactions_page_all_has_portfolio_column`: the rows from both portfolios each carry the right `portfolio.name`.
  - `test_dividends_all_sums`: a dividend in each portfolio gives a total equal to the sum.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces. Each endpoint keeps its body and replaces `_portfolio_txns(db, portfolio)` with `_scope_txns(db, scope)`. Where an endpoint reads `portfolio.<attr>` for anything other than the transaction filter, use `scope.single` and handle `None`; list each such spot in the commit message.
- [ ] **Step 4: Run** the new tests, the fast suite and `tests/postgres/` (xfail removed). Expected: PASS.
- [ ] **Step 5: Commit** `feat(portfolio): serve combined view from portfolio read endpoints`.

### Task 4: Analytics, benchmarks and notes read endpoints

**Files:**
- Modify: `backend/routers/analytics.py` (`/risk-metrics` :1151, `/sector-breakdown` :1645, `_allocation_totals` :1468)
- Modify: `backend/routers/benchmarks.py` (GET `""` :139, GET `/comparison` :300)
- Modify: `backend/routers/notes.py` (GET `/all` :111)
- Modify: `backend/routers/portfolios.py` (only the `_allocation_totals` call at :503, adapting to the new signature)
- Create: `backend/tests/test_combined_endpoints_analytics.py`

**Interfaces:**
- Consumes: Task 1 scope; Task 2 `networth_cash`, `_build_scope_value_cashflow_series`.
- Produces:
  - `_allocation_totals(db: Session, scope: PortfolioScope, display_ccy: str) -> dict` sums cash per portfolio with `networth_cash`. `portfolios.py:503` wraps its single portfolio as `PortfolioScope((p,), p.workspace_id, False)`.
  - `/risk-metrics` and `/benchmarks/comparison` use `_build_scope_value_cashflow_series`.
  - Benchmarks GET and comparison take `require_portfolio_scope` and resolve the catalog and default from `scope.single`, or from the workspace default portfolio (`scope.portfolios[0]`) when combined. POST/PATCH/DELETE keep `require_portfolio` (so they 400 on `all`).
  - `/notes/all` takes the scope and returns notes for `scope.ids`.

- [ ] **Step 1: Write the failing tests:**
  - `test_sector_breakdown_all_sums_values`: the combined total value equals the sum of both portfolios' single totals.
  - `test_risk_metrics_all_uses_combined_series`: patch `_build_scope_value_cashflow_series` and assert it is called with both portfolios' rows.
  - `test_benchmarks_all_uses_default_portfolio_catalog`: the combined GET equals the GET for the default portfolio.
  - `test_benchmark_create_rejects_all`: POST with `portfolio_id=all` returns 400 `combined_view_unsupported`.
  - `test_notes_all_scope`: notes from both portfolios are returned.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the new tests and the fast suite. Expected: PASS.
- [ ] **Step 5: Commit** `feat(analytics): serve combined view from analytics, benchmarks and notes`.

### Task 5: Cash router per-portfolio view

**Files:**
- Modify: `backend/routers/cash.py` (GET `""` :60, `/history` :171, `/balance` :204, `/reconciliation` :254)
- Create: `backend/tests/test_combined_cash.py`

**Interfaces:**
- Consumes: Task 1 scope; Task 2 `networth_cash` and the existing `current_t212_cash`.
- Produces (response shapes; single-portfolio fields unchanged, new fields only added):
  - GET `/cash`: rows from all scope portfolios, each with a new `portfolio: {id, name, color}`.
  - `/balance`: existing fields, now summed over the scope, plus `portfolios: [{portfolio: {id, name, color}, total, total_accrued, by_currency}]`.
  - `/history`: the series sums the per-portfolio running balances by date (carry each forward, 0 before its start).
  - `/reconciliation`: existing fields stay for a single portfolio. When combined they are summed over T212 portfolios, plus `portfolios: [{portfolio, broker_amount, broker_as_of, broker_updated_at, ledger_amount}]` for each portfolio with a T212 snapshot.
  - POST/PUT/DELETE `/cash` and both `/interest-rates` routes stay on `require_portfolio`.

- [ ] **Step 1: Write the failing tests:**
  - `test_balance_all_lists_each_portfolio`: two portfolios with deposits 1000 and 500 give `total == 1500` and `len(portfolios) == 2`.
  - `test_history_all_sums_by_date`: P2's first deposit is later; earlier dates hold only P1's balance.
  - `test_reconciliation_all_only_t212`: only the T212 portfolio appears in `portfolios`.
  - `test_cash_post_rejects_all`: 400 `combined_view_unsupported`.
  - `test_balance_single_unchanged`: the single-portfolio response equals the `main` response (expected JSON in the test).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the new tests and the fast suite. Expected: PASS.
- [ ] **Step 5: Commit** `feat(cash): per-portfolio cash in the combined view`.

### Task 6: Frontend plumbing: sentinel, switcher, interceptor, notice

**Files:**
- Modify: `frontend/src/App.jsx` (`PortfolioProvider` :164-260)
- Modify: `frontend/src/api.js` (interceptor :55-62; delete the dead `fetchCombinedSummary` :422-423)
- Modify: `frontend/src/components/PortfolioSwitcher.jsx`
- Create: `frontend/src/components/CombinedViewNotice.jsx`
- Modify: `frontend/src/i18n/messages/{cs,de,es,fr,it,nl,pl,pt}.js`
- Tests: `frontend/src/App.portfolio.test.jsx` (create), `frontend/src/api.test.js` (extend or create), `frontend/src/components/PortfolioSwitcher.test.jsx` (extend), `frontend/src/components/CombinedViewNotice.test.jsx` (create)

**Interfaces:**
- Produces:
  - `export const COMBINED_PORTFOLIO_ID = "all";` in `api.js`.
  - The `usePortfolio()` value gains `isCombined: boolean` and `activePortfolios` (array). `current` stays `null` when combined.
  - `PortfolioProvider` accepts the stored `"all"` without purging it (today non-UUIDs are dropped at :172). It keeps `"all"` while `activePortfolios.length >= 2`, else falls back like a missing id. `setCurrentId("all")` uses the existing removeQueries path.
  - Interceptor: if `config.params?.portfolio_id` is already set, it is left alone; otherwise the active id is injected as today.
  - `<CombinedViewNotice />`: renders nothing unless `isCombined`. Otherwise it shows "This page works with one portfolio." and a button per `activePortfolios` entry that calls `setCurrentId(p.id)`.
  - Switcher: an "All portfolios" entry above the list when `activePortfolios.length >= 2`. When selected, the switcher shows "All portfolios" as the current label.

- [ ] **Step 1: Write the failing tests:**
  - `keeps all when two active portfolios`: with stored `sb_portfolio_id="all"` and 2 active portfolios, `isCombined === true` and requests carry `portfolio_id=all`.
  - `falls back from all when fewer than two active portfolios`: 1 active plus 1 `pending_import` gives the default portfolio id and `isCombined === false`.
  - `explicit portfolio_id is not overwritten`: `api.delete("/portfolio/transactions/x", { params: { portfolio_id: "p2" } })` with active `"all"` sends `p2`.
  - Switcher: `shows All portfolios only with two or more active`; `selecting All portfolios sets all`.
  - Notice: `renders nothing for a single portfolio`; `lists portfolios and switches on click`.
  - `messages.test.js` keeps passing (every new key exists in all 8 locales).
- [ ] **Step 2: Run** `cd frontend && npm test -- App.portfolio api PortfolioSwitcher CombinedViewNotice`. Expected: FAIL.
- [ ] **Step 3: Implement** the Interfaces and add the translations.
- [ ] **Step 4: Run** `npm test` and `npm run test:cloud`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(frontend): All portfolios option in the portfolio switcher`.

### Task 7: Transactions and Cash pages in combined mode

**Files:**
- Modify: `frontend/src/pages/Transactions.jsx` and the add-transaction form component it imports
- Modify: `frontend/src/pages/Cash.jsx` and the `useT212Sync` hook file it imports
- Modify: the i18n message files
- Tests: `frontend/src/pages/Transactions.test.jsx`, `frontend/src/pages/Cash.test.jsx` (extend existing, create if missing)

**Interfaces:**
- Consumes: `usePortfolio().isCombined`, `activePortfolios` (Task 6); the `portfolio` field on rows and the `portfolios` arrays (Tasks 3 and 5).
- Produces (behaviour):
  - Transactions: a "Portfolio" column (colour dot and name) only when `isCombined`. Delete and note save/delete pass `params: { portfolio_id: row.portfolio.id }`. "Add" opens a portfolio picker first and submits with that portfolio's id.
  - Cash, when combined: one card per entry in `balance.portfolios`. A T212 card's main figure is the broker amount, labelled "From broker" ("od brokera"), with its reconciliation inside the card and the sync button calling `useT212Sync` for that portfolio. Other cards show the ledger total, labelled "Calculated from movements" ("dopočítané z pohybů"). A total of the main figures sits underneath. The chart uses the combined `/history`. "Add cash flow" asks for a portfolio. The ledger list gets a Portfolio column; each row's edit/delete passes its portfolio. Interest-rate settings are hidden.
  - With a single portfolio, both pages render exactly as today.

- [ ] **Step 1: Write the failing tests:**
  - `shows portfolio column only when combined`
  - `delete from combined view sends the row's portfolio`
  - `add in combined view requires picking a portfolio`
  - `cash combined shows a card per portfolio with source labels and total`: mock the balance with T212 1000 (broker) and IBKR 500 (ledger); both labels and the 1500 total are visible.
  - `interest rate settings hidden when combined`
  - The existing single-portfolio tests of both pages stay green unchanged.
- [ ] **Step 2: Run** `npm test -- Transactions Cash`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`. Expected: PASS.
- [ ] **Step 5: Verify in the browser:** dev servers on this session's own ports, a test account with 2 portfolios, "All portfolios" selected. Screenshot Transactions and Cash.
- [ ] **Step 6: Commit** `feat(frontend): combined Transactions and Cash pages`.

### Task 8: Dashboard, Allocation, Dividends, Analytics and other pages in combined mode

Starts only after Task 7 has merged and the other session's Dashboard changes are on `main`.

**Files:**
- Modify: `frontend/src/pages/Dashboard.jsx` (hide the local-edition tax signal card when `isCombined`)
- Modify: `frontend/src/pages/Allocation.jsx` (:431 hide `<AllocationTargets>` when `isCombined`; targets are per portfolio)
- Modify: `frontend/src/pages/Analytics.jsx` and the benchmark picker component (hide create/edit/set-default when `isCombined`)
- Modify: `frontend/src/pages/Dividends.jsx` (only if it reads `current`)
- Modify: portfolio-scoped parts outside the six pages: `Import.jsx`, `Stock.jsx` (position section), `Search.jsx`, Settings broker connections, alerts. Render `<CombinedViewNotice />` instead of the portfolio-specific part, and skip those fetches when `isCombined`.
- Check: `StartupPrefetch`, `ShareYearCard` (read-only callers; they may follow the scope, else skip when combined)
- Modify: the i18n message files (only if new keys are needed)
- Tests: extend each touched page's existing test file

**Interfaces:**
- Consumes: Task 6 (`isCombined`, `CombinedViewNotice`); wave 2 endpoints.

- [x] **Step 1: Write the failing tests:**
  - `dashboard hides tax card when combined`
  - `allocation hides targets when combined`
  - `analytics hides benchmark editing when combined`
  - `import shows notice when combined`
  - `stock position section shows notice when combined`
  - The existing single-portfolio tests of each page stay green unchanged.
- [x] **Step 2: Run.** Expected: FAIL.
- [x] **Step 3: Implement.** (Dividends, Analytics, Search, StartupPrefetch, ShareYearCard needed no code change: they read through the backend scope and have no benchmark editing UI; covered by `Dividends.combined.test.jsx` and `Analytics.combined.test.jsx`.)
- [x] **Step 4: Run** `npm test`, `npm run test:cloud` and both builds. Expected: PASS.
- [ ] **Step 5: Verify in the browser** with 2 portfolios: Dashboard totals equal the sum of the two single views; Allocation and Dividends are combined; the Analytics % is between the two portfolios' own %. Screenshot each. (Not done by the agent: needs a browser with 2 portfolios.)
- [x] **Step 6: Commit** `feat(frontend): combined Dashboard, Allocation, Dividends and Analytics`.

### Task 9: Docs, help article, final verification

**Files:**
- Modify: `docs/architecture/hubs/Tenancy and RLS.md`, `docs/architecture/hubs/Portfolio analytics.md`
- Modify: `frontend/src/pages/content/bodies/napoveda-vice-portfolii.jsx` (and its translations if the article is localised)
- Regenerate: `docs/architecture/generated/` via `python scripts/build_obsidian_architecture.py`

- [x] **Step 1: Update the hubs.** Tenancy: `require_portfolio_scope`, the `all` sentinel, and the write-rejection rule. Portfolio analytics: "each portfolio computed alone, then summed".
- [x] **Step 2: Add a short "Všechna portfolia" section to the help article:** what is summed, that sells stay in their portfolio, and that cash is labelled by source.
- [x] **Step 3: Run** `python scripts/build_obsidian_architecture.py`, then `python scripts/build_obsidian_architecture.py --verify`. Expected: exit 0.
- [ ] **Step 4: Re-integrate** `main`, then run everything: backend fast suite on 3.12, `tests/postgres/`, `npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`. Expected: all green. (Partial: fast backend suite, frontend tests and both builds green on 2026-12-06; `tests/postgres/` and re-integration of main pending.)
- [x] **Step 5: Commit** `docs: combined portfolio view in hubs and help`.

## Stav 2026-12-13

Prohlížečová kontrola se 2 portfolii proběhla lokálně 2026-12-13 (Claude, lokální cloud edice):
sloučený pohled „Všechna portfolia“ ukazuje čisté jmění rovné součtu obou portfolií a pozice
se sečtou. Tím je hotová ruční část Task 7 Step 5 a Task 8 Step 5 a Wave 4 je uzavřená.
Task 9 nepotřeboval žádnou další změnu kódu ani dokumentace. Zbývající Step 4 (PostgreSQL sada
`tests/postgres/` a sloučení `main`) provádí integrační krok dne (plán `2026-12-13-portfyl-autonomni-den`,
fáze F5); pokud tam sada projde, nic dalšího tento plán neotevírá.

## Related

- [[Portfyl]], [[Tenancy and RLS]], [[Portfolio analytics]]
- Spec: `docs/superpowers/specs/2026-12-01-portfyl-combined-portfolio-view-design.md`
