# Combined portfolio view ("Všechna portfolia") — design

Status: draft for owner approval (2026-12-01)

## Intent

A user with several portfolios (e.g. one Trading 212, one IBKR) wants to see
them as **one big portfolio**: total value, one row per stock, summed P&L,
combined dividends and combined performance. Today every page shows exactly
one portfolio, chosen in `PortfolioSwitcher`.

## Goals

- A new choice **"Všechna portfolia"** (All portfolios) in the portfolio
  switcher. It appears only when the workspace has at least 2 *active*
  portfolios. No plan check: Free allows 1 portfolio, so a new Free user
  never sees it. A user who downgraded to Free and kept 2+ read-only
  overflow portfolios (`entitlements.py:410-445`) does see it; the view only
  reads data they already have (Claude's call, 2026-12-01).
- It works on six pages: **Dashboard, Allocation, Transactions, Cash,
  Dividends, Analytics**.
- Numbers follow the owner's rules (below). For a single portfolio every
  number stays exactly as it is today.

## Calculation rules (decided by the owner)

The rule in one line: **each portfolio is computed on its own, as today; the
results are then added up.** Worked examples the owner confirmed (the app
uses the average-cost method, not FIFO):

1. **Same stock in two portfolios, no sells.** T212 10× AAPL @100, IBKR 30×
   AAPL @140, price 150 → combined row 40 shares, average cost
   (10·100+30·140)/40 = 130 (quantity-weighted), P&L +500 +300 = +800.
2. **Sells stay inside their own portfolio.** T212 buys 10 @100 and 10 @200
   (avg 150), IBKR 10 @120. T212 sells 10 @180 → realized +300 (from T212's
   avg 150, never from a blended 140). Combined: 20 shares, avg 135,
   realized +300.
3. **Sell in a portfolio that doesn't hold the stock** (data error): it is
   not offset by another portfolio's shares. Today `_build_holdings`
   (`portfolio.py:654`) and `get_summary` silently skip such a sell; that
   behaviour is kept per portfolio (no new warning in this version). The
   other portfolio's position is unchanged in the combined view.
4. **Dividends** are summed; each converts to the display currency at its pay
   date's rate, as today.
5. **Performance %** is weighted by money, not an average of percentages
   (T212 100k +10 %, IBKR 10k −20 % → +8k on 110k = +7.3 %). Mechanism
   (Claude's call): build each portfolio's daily value series V and external
   cash-flow series C **on its own, in its own mode** (trades-only vs
   cash-aware is decided per portfolio by `has_external_cashflows`, so a
   trades-only portfolio never flips mode because another has deposits),
   sum V and C across portfolios by date, then run each existing metric
   unchanged on the summed series: `/portfolio/performance` (chained Modified
   Dietz), `/summary` return, and risk metrics incl.
   `_lifetime_money_weighted`.
6. **Transactions**: one merged list with a new "Portfolio" column. Every
   write on a row (delete a trade, note PUT/DELETE, cash-row PUT) targets the
   row's own portfolio; there is no trade-edit endpoint today and none is
   added. Adding a new transaction in the combined view asks which portfolio
   it belongs to.
7. **Cash**: the Cash page shows **every portfolio's cash separately, each
   labelled with its source**: "from broker" for the Trading 212 API
   snapshot, "calculated from movements" for ledger-derived balances (IBKR
   Flex, other imports), plus a total underneath. Claude's calls on the
   details: a T212 card's main figure is the broker snapshot, with the
   existing broker-vs-ledger reconciliation kept inside that card; other
   cards show the ledger balance; the total sums the main figures. The
   balance chart shows the summed ledger history. "Add cash flow" asks for a
   portfolio; the ledger list gets a Portfolio column; the T212 sync button
   sits on each T212 card.
   **Dashboard and Allocation**: each portfolio's cash is computed by
   today's own rule, then summed. Today's rule (`get_summary`,
   `portfolio.py:1678-1700`; `_allocation_totals`, `analytics.py:1501-1524`)
   is: T212 snapshot if present, else ledger cash plus accrued interest when
   the portfolio has deposit/withdrawal rows, else 0. (An earlier summary
   said "only T212 cash counts"; that was wrong. Summing each portfolio's
   real rule keeps combined = sum of parts.) The IBKR `BrokerBalance`
   snapshot (`ibkr.py:378`), ignored today, stays ignored.

## Non-goals

- Tax Report (local only, stays per portfolio), Watchlists, Alerts, Import,
  broker connections, Settings: unchanged, always one portfolio.
- No new "combined portfolio" stored in the database, no copied transactions.
- No user-chosen subset of portfolios ("only these two") in this version:
  it is all active portfolios or one.
- No new currency logic; everything already normalises through `fx_to_czk`
  and the display currency.

## Anti-goals (would be a failure even if it "works")

- Any single-portfolio number changes. Existing per-portfolio results must be
  exactly the same.
- A sell in one portfolio reducing cost basis or shares in another.
- "All" ever including another workspace's portfolios (tenant isolation is a
  hard rule: app-level workspace predicate **and** forced RLS).
- A write (import, add transaction, broker sync, interest-rate setting)
  silently landing in some default portfolio because the request said "all".

## Approaches considered

- **A. Compute each portfolio separately and merge finished responses** per
  endpoint. Keeps calc code untouched but needs a bespoke merge for ~15
  endpoints (holdings, value series, dividends, forecast, risk…) and runs
  every calc N times. Rejected: lots of merge code, many places to get
  wrong, slow.
- **B. Load all transactions at once, but key positions by
  (portfolio, ticker) inside the calculations, collapse to ticker only at the
  output.** **Chosen by the owner.** One load; the core calc functions
  change once and every page inherits it; sells stay in their portfolio by
  construction. Risk: touches the calc core, guarded by equivalence tests.
- **C. Just concatenate all transactions** and run today's code. Simplest,
  but violates rule 2 (example 2 would give +400 instead of +300). Rejected.

## Design (approach B)

### Backend

- **Scope dependency.** New `require_portfolio_scope` in `backend/tenancy.py`
  returning a `PortfolioScope` (list of `Portfolio`, `is_combined: bool`).
  It accepts `portfolio_id=<uuid>` (one portfolio, same lookup and fallback
  as `require_portfolio`) or the literal `portfolio_id=all` (every *active*
  portfolio of `context.workspace`; portfolios in `pending_import` are
  excluded, reusing the activation logic in `routers/portfolios.py`).
  Always filtered by `workspace_id`; RLS stays forced.
- **Only the read endpoints behind the six pages move to the scope
  dependency.** From the frontend calls today:
  - Dashboard: `/portfolio/summary`, `/portfolio/holdings`,
    `/portfolio/performance`, `/portfolio/benchmarks`, `/portfolio/dividends`,
    `/portfolio/dividends/forecast`, `/portfolio/earnings`,
    `/portfolio/movers`, `/portfolio/insider-buys`,
    `/analytics/risk-metrics`, `/analytics/sector-breakdown` (the local
    edition's tax signal card is hidden in combined mode, see below).
  - Allocation: holdings (incl. closed), `/analytics/sector-breakdown`,
    breakdown.
  - Transactions: `/portfolio/transactions/page`, `/notes/all`.
  - Cash: `/cash`, `/cash/balance`, `/cash/history`, `/cash/reconciliation`.
  - Dividends: `/portfolio/dividends`, `/dividends/forecast`,
    `/dividends/growth`.
  - Analytics: risk metrics, benchmark catalog/comparison.
  The builder confirms the exact list from the page files; anything a page
  calls must either support the scope or be hidden in the combined view.
- **Everything else keeps `require_portfolio`**, which must reject
  `portfolio_id=all` with a clear error code (e.g. 400
  `combined_view_unsupported`) instead of today's generic UUID 422. This is
  what prevents the anti-goal "write lands in the default portfolio".
- **Transaction loading.** `_portfolio_txns` and analytics `_get_transactions`
  get a scope variant that loads `Transaction.portfolio_id IN (...)` for the
  scope, still filtered by `workspace_id`.
- **Calc core keyed by (portfolio, ticker).** The functions that hold
  per-ticker running state (`_build_holdings` for shares, cost and realized
  P&L; the lot/position helpers in `routers/analytics.py` such as
  `_build_lot_queue`, `_compute_unrealized_gains`, `_position_events` and
  split handling; `_build_value_cashflow_series`) key their state by
  `(transaction.portfolio_id, ticker)`. At the output, positions collapse to
  one row per ticker: shares summed, cost summed (so avg = Σcost/Σshares,
  quantity-weighted), realized/unrealized P&L and dividends summed. With one
  portfolio the key has a single portfolio component, so output is identical
  to today.
- **Cash.** Ledger balances (`cash_balance_by_currency`, history, accrued
  interest) are computed per portfolio, then returned as a per-portfolio list
  plus a total. `broker_cash.current_t212_cash` gets a scope variant that sums
  T212 snapshots across T212 portfolios (Dashboard/Allocation) and returns
  them per portfolio for the Cash page. Interest-rate settings and manual cash
  entries stay per portfolio (writes need an explicit portfolio).
- **Transactions page response** gains the row's portfolio (`public_id`,
  name, colour) so the frontend can show the column and target edits.

### Frontend

- `PortfolioSwitcher`: an "All portfolios" entry (translated in all app
  languages), shown only with at least 2 active portfolios. Selecting it sets
  the active id to the sentinel `"all"`, persisted in the existing
  `sb_portfolio_id` key; `App.jsx`'s fallback logic must treat `"all"` as
  valid while at least 2 active portfolios exist and fall back to the default
  portfolio otherwise.
- The `api.js` interceptor sends `portfolio_id=all` unchanged. Write calls
  made from the combined view (edit/delete a transaction row, add a
  transaction, add a cash entry) pass the target portfolio explicitly and
  must override the interceptor's `all`.
- `usePortfolio()` exposes `isCombined` so pages can adapt:
  - Transactions: "Portfolio" column; "Add" opens a portfolio picker first.
  - Cash: per-portfolio cards with source labels ("from broker" /
    "calculated from movements") and a total; interest-rate settings show per
    portfolio or are hidden in combined mode (builder's call, must never
    write to "all").
  - Pages **outside** the six (Import, the Stock detail position section,
    broker settings…) while "all" is active: show a short notice "this page
    works with one portfolio" with a picker; never silently use the default.
- Follow `DESIGN.md` for the new column, cards and switcher entry.
- Remove the dead `fetchCombinedSummary` from `api.js` (it calls a
  `/portfolio/combined-summary` route that does not exist and has no
  callers).

### Tests

- **Equivalence:** for every changed calc function, a single portfolio gives
  exactly today's output (in the style of
  `tests/test_value_series_equivalence.py`).
- **The owner's examples 1–5 as unit tests** with two synthetic portfolios.
- **Tenant isolation:** add "Alice's `all` never returns Bob's data" to the
  PostgreSQL matrix (`tests/postgres/`,
  `docs/security/tenant-isolation-matrix.md`).
- `require_portfolio` rejects `all` on every write endpoint (one
  parametrised test over the router table).
- Frontend: switcher shows/hides the entry; Transactions column and picker;
  Cash labels; the notice on non-supporting pages. `npm test`,
  `npm run test:cloud` and both builds (edition-sensitive: the switcher lives
  in the shared layout).

### Docs

- Update the `Tenancy and RLS` and `Portfolio analytics` hubs in `docs/architecture/hubs/` with the scope
  dependency; regenerate the generated notes.
- Update the help article `napoveda-vice-portfolii` to mention the combined
  view.

## Constraints

- Backend DB work stays in sync `def` endpoints (event-loop rule).
- No migration expected: the needed data already exists
  (`Transaction.portfolio_id`, `BrokerBalance.portfolio_id`). If one turns
  out to be needed, it follows the Alembic / `EXPECTED_ALEMBIC_HEAD` rules.
- Parallel-session safety: scope dependency, calc core, cash and frontend
  are separable tasks; `routers/portfolio.py` and `routers/analytics.py` are
  hotspots owned by one task at a time.

## Calls made after the builder check (Claude's, owner may override)

- **"Calc core keyed by (portfolio, ticker)" vs. per-portfolio series.**
  Holdings/lots key by `(portfolio_id, ticker)` in one pass; the value and
  cash-flow series (rule 5) are built per portfolio and summed. Both satisfy
  "each portfolio on its own, then add".
- **Benchmarks** in combined view: read-only. The catalog and default come
  from the workspace's default portfolio; creating, editing or setting a
  default benchmark is hidden while "all" is active.
- **Local-edition tax signal card** (`fetchEditionDashboardSignals`,
  `editions/local.jsx:25`) is hidden in combined mode (Tax Report is a
  non-goal). Remove it from the scope endpoint list.
- **Correlation** (`analytics.py:1666`) has no frontend caller; drop it from
  the scope list.
- **Where the "one portfolio" notice is enforced:** in the frontend, by page.
  Endpoints opt in to "all" on the backend; pages outside the six show the
  notice and do not fetch. Shared background callers that hit opted-in
  endpoints (Stock detail, Search, `ShareYearCard`, `StartupPrefetch`) must
  be checked one by one: read-only ones may follow the active scope, any
  that writes or shows "your position" for one portfolio uses the notice.
- **`/portfolios/overview`** (`portfolios.py:469`, Free `portfolio_overview`
  capability, no frontend caller) is out of scope: left as is, not reused.
- **Code facts the builder must handle:**
  - `api.js:60` always overwrites a caller-supplied `portfolio_id`. The
    interceptor must respect an explicit one for writes from the combined
    view.
  - `App.jsx:172` drops any stored id that is not a UUID; `"all"` must be
    allowed through.
  - `current` is null for `"all"` (`App.jsx:247`); `Cash.jsx:216` and
    `useT212Sync` rely on it.
- **Sequencing:** the working tree has uncommitted Dashboard changes from
  another session (`Dashboard.jsx`, `InsightCards.jsx`, deleted
  `WelcomePanel`). Dashboard frontend work starts after those land.

## Left to the builder

- The exact endpoint list per page (confirm from the page code).
- Whether Movers / Earnings / Insider buys need anything beyond the union of
  tickers (they are ticker-based and likely just work).
- Interest-rate UI in combined mode (hide vs. per-portfolio read-only).
- Response shape details for per-portfolio cash.
- Order of work and task split.

## Related

- [[Portfyl]] (root hub), [[Tenancy and RLS]], [[Portfolio analytics]]
- `docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md` (plan tiers)
