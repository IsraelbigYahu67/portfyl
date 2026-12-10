import axios from "axios";
import { normalizeReferralCode } from "./lib/referral";
import { loginUrlFor } from "./lib/postLoginRedirect";

// Single source of truth for the active portfolio id, mirrored from React state
// by PortfolioProvider via setActivePortfolioId(). The axios interceptor below
// reads it on every request so we never have to thread portfolio_id through call
// sites — every page just calls the same fetch helpers.
//
// Portfolio ids are UUID strings end-to-end (backend Tasks 5-8 replaced the
// integer public identifiers). Never coerce this with Number()/parseInt() —
// that silently turns a UUID into NaN.
let _activePortfolioId = null;

// Active-portfolio sentinel for the combined "All portfolios" view. Stored in
// the same sb_portfolio_id key and sent as portfolio_id=all; only the read
// endpoints behind the combined pages accept it, every other route answers 400
// combined_view_unsupported. Never a real portfolio id.
export const COMBINED_PORTFOLIO_ID = "all";

export function setActivePortfolioId(id) {
  _activePortfolioId = id == null ? null : String(id);
}

export function getActivePortfolioId() {
  return _activePortfolioId;
}

// Workspace + CSRF context, set once AuthProvider has exchanged a Firebase ID
// token (or resolved an existing session) for a Portfyl session. Held in module
// state rather than localStorage — the design spec is explicit that the CSRF
// token is memory-only and never persisted.
let _requestContext = { workspaceId: null, csrfToken: null };

export function configureRequestContext({ workspaceId = null, csrfToken = null } = {}) {
  _requestContext = { workspaceId: workspaceId ?? null, csrfToken: csrfToken ?? null };
}

export function getRequestContext() {
  return _requestContext;
}

export const api = axios.create({ baseURL: "/api" });

// Endpoints that are NOT portfolio-scoped — these must not receive portfolio_id
// or they'd 404 / mis-route.
const PORTFOLIO_AGNOSTIC_PREFIXES = ["/portfolios", "/market", "/watchlists", "/settings", "/auth", "/capabilities", "/test-plans", "/billing", "/broker-requests", "/referrals", "/admin", "/feedback"];

function isPortfolioAgnostic(url) {
  if (!url) return false;
  return PORTFOLIO_AGNOSTIC_PREFIXES.some((p) => url === p || url.startsWith(p + "/") || url.startsWith(p + "?"));
}

// State-changing requests need X-CSRF-Token (backend's csrf_guard checks it on
// every mutating /api route); every request needs X-Workspace-ID once a
// workspace has been resolved, GETs included, so tenancy.get_request_context can
// select the right workspace.
const MUTATING_METHODS = new Set(["post", "put", "patch", "delete"]);

// Exported (and registered below) rather than kept as an inline arrow function
// so tests can drive the exact same interceptor logic without spinning up a
// real HTTP call — see api.auth.test.js.
export function applyRequestInterceptors(config) {
  const method = (config.method || "get").toLowerCase();

  // A caller-supplied portfolio_id wins: a write fired from the combined view
  // names its target portfolio, and the sentinel must never overwrite it.
  if (_activePortfolioId != null && !isPortfolioAgnostic(config.url) && config.params?.portfolio_id == null) {
    config.params = { ...(config.params || {}), portfolio_id: _activePortfolioId };
  }

  if (_requestContext.workspaceId) {
    config.headers = { ...(config.headers || {}), "X-Workspace-ID": _requestContext.workspaceId };
  }

  if (_requestContext.csrfToken && MUTATING_METHODS.has(method)) {
    config.headers = { ...(config.headers || {}), "X-CSRF-Token": _requestContext.csrfToken };
  }

  return config;
}

api.interceptors.request.use(applyRequestInterceptors);

// Pages reachable while signed out — a 401 here means "not logged in yet",
// not "session expired", so the response interceptor below must not bounce
// the user away from them.
const PUBLIC_AUTH_PATHS = ["/login", "/register", "/verify-email", "/forgot-password", "/auth/action"];

function isPublicAuthPath(pathname) {
  return PUBLIC_AUTH_PATHS.some((p) => pathname === p || pathname.startsWith(p + "/"));
}

// When the session is missing/expired the API returns 401; bounce the user to
// the login page (same-origin in prod; proxied in dev), unless they're already
// on one of the public auth pages. Guarded so a burst of 401s triggers a
// single navigation.
// Entitlement denials (403 plan_upgrade_required etc.) raise a window event the
// UpgradePrompt listens for.
//
// A 403 csrf_failed means the in-memory CSRF token no longer matches the session
// (e.g. a rolling deploy, or a token issued before the session-bound scheme).
// AuthProvider registers a handler that re-reads the token from /auth/me; the
// failed request is then replayed exactly once (config._csrfRetried guards the
// loop).
let _csrfRefreshHandler = null;
let _csrfRefreshInFlight = null;

export function setCsrfRefreshHandler(fn) {
  _csrfRefreshHandler = typeof fn === "function" ? fn : null;
}

function refreshCsrfOnce() {
  // Parallel failures share one /auth/me round trip.
  if (!_csrfRefreshInFlight) {
    _csrfRefreshInFlight = Promise.resolve()
      .then(() => _csrfRefreshHandler())
      .finally(() => {
        _csrfRefreshInFlight = null;
      });
  }
  return _csrfRefreshInFlight;
}

// Only a 401 about Portfyl's own session sends the user to the login page.
// Session loss carries {code: "authentication_required"} (tenancy.py,
// routers/auth.py), or no body at all. A route's own 401 is not a lost
// session: a broker refusing the user's API key answers {detail: "Invalid API
// key"} (routers/broker.py), and account deletion answers
// {code: "recent_reauthentication_required"}. The page shows those inline.
function isSessionLost(error) {
  if (error?.response?.status !== 401) return false;
  const data = error.response.data;
  if (typeof data?.detail === "string") return false;
  return data?.code === undefined || data.code === "authentication_required";
}

export async function handleResponseError(error) {
  const config = error?.config;
  if (
    error?.response?.status === 403
    && error.response.data?.code === "csrf_failed"
    && _csrfRefreshHandler
    && config
    && !config._csrfRetried
  ) {
    config._csrfRetried = true;
    let refreshed = false;
    try {
      await refreshCsrfOnce();
      refreshed = true;
    } catch {
      // Could not re-read the token (offline, or the session is gone and the
      // 401 path below already took over); surface the original 403.
    }
    if (refreshed) {
      // The request interceptor stamps the freshly configured token again.
      return api.request(config);
    }
  }
  if (isSessionLost(error) && typeof window !== "undefined") {
    if (!window.__sbRedirectingToLogin && !isPublicAuthPath(window.location.pathname)) {
      window.__sbRedirectingToLogin = true;
      // The page the person was on comes back after the login (?next=).
      const { pathname, search = "", hash = "" } = window.location;
      window.location.assign(loginUrlFor(`${pathname}${search}${hash}`));
    }
  }
  return rejectWithEntitlementEvent(error);
}

function rejectWithEntitlementEvent(error) {
  const denial = error?.response?.data;
  if (
    error?.response?.status === 403
    && ["plan_upgrade_required", "quota_exceeded", "resource_read_only"].includes(denial?.code)
    && !error?.config?.suppressEntitlementPrompt
    && typeof window !== "undefined"
  ) {
    window.dispatchEvent(new CustomEvent("portfyl:entitlement-denied", { detail: denial }));
  }
  return Promise.reject(error);
}

api.interceptors.response.use((response) => response, handleResponseError);

// ----- Auth/session/account (not portfolio-scoped) --------------------------

export const fetchMe = () => api.get("/auth/me").then((r) => r.data);
// `turnstileToken` is sent only on the retry after the server asked for a bot
// check (`bot_check_required`), so a normal exchange posts exactly `{ id_token }`.
// `termsAccepted` is the register page's "18+ / Terms / Privacy" box, sent only
// as `true` (first Google sign-in); the server sets versions and time itself.
// `referralCode` is the opaque code of the link the visitor arrived with
// (lib/referral.js); only a well-formed one is sent, as `referral_code`.
export const exchangeSession = (idToken, { turnstileToken, termsAccepted, referralCode } = {}) => {
  const referral = normalizeReferralCode(referralCode);
  return api
    .post("/auth/session", {
      id_token: idToken,
      ...(turnstileToken ? { turnstile_token: turnstileToken } : {}),
      ...(termsAccepted === true ? { terms_accepted: true } : {}),
      ...(referral ? { referral_code: referral } : {}),
    })
    .then((r) => r.data);
};
// E-mail sign-up: the address is verified later (maybe on another device), so
// the register page records the Terms acceptance right after creating the
// Firebase user. The ID token proves whose acceptance it is.
export const recordSignupAcceptance = (idToken) =>
  api.post("/auth/signup-acceptance", { id_token: idToken, terms_accepted: true }).then((r) => r.data);
// Portfyl's own verification / password-reset e-mails (backend/routers/auth_email.py).
// Unauthenticated: the verification one proves the account with the ID token.
export const requestVerificationEmail = (idToken, lang) =>
  api.post("/auth/email/verification", { id_token: idToken, lang }).then((r) => r.data);
export const requestPasswordResetEmail = (email, lang) =>
  api.post("/auth/email/password-reset", { email, lang }).then((r) => r.data);
export const reportPasswordResetDone = (email, lang) =>
  api.post("/auth/email/password-reset-done", { email, lang }).then((r) => r.data);
export const logoutSession = () => api.post("/auth/logout").then((r) => r.data);
export const logoutAllSessions = () => api.post("/auth/logout-all").then((r) => r.data);
export const fetchCapabilities = () => api.get("/capabilities").then((r) => r.data);
// "Recommend Portfyl" (cloud): { enabled: false } while the programme is off,
// otherwise the personal link and counts (never names).
export const fetchReferralInfo = () => api.get("/referrals/me").then((r) => r.data);
export const fetchTestPlan = () => api.get("/test-plans").then((r) => r.data);
export const updateTestPlan = (plan) => api.put("/test-plans", { plan }).then((r) => r.data);

// Stripe Managed Payments (cloud). Checkout and the portal answer with a
// Stripe-hosted URL the browser navigates to.
export const fetchBillingStatus = () => api.get("/billing/status").then((r) => r.data);
// `lang` (the app language) lets the backend write later billing e-mails in it.
// `acceptImmediateStart` is the value of the consent checkbox the person
// ticked on the pricing page; it is never assumed. The server refuses a
// checkout without it.
export const startCheckout = (plan, lang, acceptImmediateStart = false) =>
  api.post("/billing/checkout", {
    plan,
    accept_immediate_start: acceptImmediateStart === true,
    ...(lang ? { lang } : {}),
  }).then((r) => r.data);
export const confirmCheckout = (sessionId) =>
  api.post("/billing/checkout/confirm", { session_id: sessionId }).then((r) => r.data);
export const openBillingPortal = () => api.post("/billing/portal").then((r) => r.data);
// Books a switch between paid plans for the end of the paid period (no
// proration); choosing the current plan again withdraws a booked switch.
export const changePlan = (plan) => api.post("/billing/change-plan", { plan }).then((r) => r.data);
// What a withdrawal sent now would refund (the full amount paid), computed by
// the server with the same function the refund uses: { withdrawal_open,
// refund_cents, paid_cents, currency, computed_at }. The amounts are null when
// nothing was paid. 409 when there is no subscription or the 14 days ended.
export const fetchWithdrawalPreview = () =>
  api.get("/billing/withdrawal-preview").then((r) => r.data);
// Withdrawal within 14 days of the first paid order: cancels at once and
// refunds the full price paid.
// Answers with the billing status plus `withdrawal`
// (including `received_at`, `amount_cents`). `fullName` and `contactEmail` come from the
// withdrawal form (section 1830a of the Civil Code); empty values are left out.
export const withdrawFromContract = (lang, { fullName, contactEmail } = {}) => {
  const name = typeof fullName === "string" ? fullName.trim() : "";
  const email = typeof contactEmail === "string" ? contactEmail.trim() : "";
  return api.post("/billing/withdraw", {
    ...(lang ? { lang } : {}),
    ...(name ? { full_name: name } : {}),
    ...(email ? { contact_email: email } : {}),
  }).then((r) => r.data);
};
// Cancels at the end of the paid period (no refund). `reason` is one of the
// fixed codes or omitted when the person skips the question.
export const cancelSubscription = ({ reason, comment, lang } = {}) =>
  api.post("/billing/cancel", {
    ...(reason ? { reason } : {}),
    ...(reason && comment ? { comment } : {}),
    ...(lang ? { lang } : {}),
  }).then((r) => r.data);
// What a move to `plan` ("free" or "investor") would make unavailable or read-only.
export const fetchDowngradePreview = (plan) =>
  api.get("/billing/downgrade-preview", { params: { plan } }).then((r) => r.data);

// "Notify me when my broker is supported": the name is free text the user typed;
// 201 = stored, 200 = already requested (case-insensitive), 422/429 = rejected.
export const requestBrokerSupport = (brokerName) =>
  api.post("/broker-requests", { broker_name: brokerName }).then((r) => r.data);

// In-app feedback (write-only): { category, message, page_path? } -> { ok, public_id }.
export const sendFeedback = (payload) => api.post("/feedback", payload).then((r) => r.data);

export const fetchDeletionStatus = () =>
  api.get("/settings/account/deletion").then((r) => r.data);

// Erases the workspace immediately (and the account with its last workspace).
export const deleteWorkspaceNow = (payload) =>
  api.post("/settings/account/deletion", payload).then((r) => r.data);

export const cancelWorkspaceDeletion = () =>
  api.delete("/settings/account/deletion").then((r) => r.data);

export function exportFilename(contentDisposition, fallback = "portfyl-workspace-export.json") {
  const match = String(contentDisposition || "").match(/filename="([^"]+)"/i);
  return match?.[1] || fallback;
}

// `format` is "json" (the complete, versioned record) or "csv" (a ZIP of CSV
// files for spreadsheets).
export async function downloadWorkspaceExport(format = "json") {
  const csv = format === "csv";
  const response = await api.get("/settings/account/export", {
    responseType: "blob",
    ...(csv ? { params: { format: "csv" } } : {}),
  });
  return {
    blob: response.data,
    filename: exportFilename(
      response.headers?.["content-disposition"],
      csv ? "portfyl-workspace-export.zip" : "portfyl-workspace-export.json",
    ),
  };
}

// ----- Long lists -------------------------------------------------------------

// Plain-array list endpoints stop at a server-side maximum and report the size
// of the whole list in the X-Total-Count header. This reads on (offset = rows
// already received) until everything is loaded, so a long list never stops at
// the cap without anyone noticing. A normal list is still one request, and a
// response without the header (an older server) is returned as it came.
const MAX_LIST_PAGES = 20;

export async function getAllPages(url, config = {}) {
  const first = await api.get(url, config);
  if (!Array.isArray(first.data)) return first.data;
  const items = [...first.data];
  const total = Number(first.headers?.["x-total-count"]);
  let pages = 1;
  while (Number.isFinite(total) && items.length < total && pages < MAX_LIST_PAGES) {
    const next = await api.get(url, {
      ...config,
      params: { ...config.params, offset: items.length },
    });
    if (!Array.isArray(next.data) || next.data.length === 0) break;
    items.push(...next.data);
    pages += 1;
  }
  return items;
}

// ----- Portfolios CRUD (not portfolio-scoped) ---------------------------------

export const fetchPortfolios = () => getAllPages("/portfolios");
export const createPortfolio = (data) => api.post("/portfolios", data).then((r) => r.data);
export const createDemoPortfolio = () => api.post("/portfolios/demo").then((r) => r.data);
// `name` is the UI's own translation of "My portfolio"; without it the server
// falls back to its English default.
export const createPendingImportPortfolio = (name) =>
  api.post("/portfolios/pending-import", name ? { name } : undefined).then((r) => r.data);
export const activatePortfolio = (id) => api.post(`/portfolios/${id}/activate`).then((r) => r.data);
export const updatePortfolio = (id, data) => api.patch(`/portfolios/${id}`, data).then((r) => r.data);
export const deletePortfolio = (id) => api.delete(`/portfolios/${id}`).then((r) => r.data);

// ----- Everything below is portfolio-scoped via the interceptor ---------------

export const fetchSummary = (currency = "USD") =>
  api.get(`/portfolio/summary`, { params: { currency } }).then((r) => r.data);
export const fetchHoldings = (currency = "USD") =>
  api.get(`/portfolio/holdings`, { params: { currency } }).then((r) => r.data);
export const fetchAllHoldings = (currency = "USD") =>
  api.get(`/portfolio/holdings`, { params: { currency, include_closed: true } }).then((r) => r.data);
export const fetchAllocationTargetDrift = (currency = "USD") =>
  api.get("/allocation-targets/drift", { params: { currency } }).then((r) => r.data);
export const saveAllocationTargets = (targets) =>
  api.put("/allocation-targets", { targets }).then((r) => r.data);
export const fetchTransactions = () => getAllPages("/portfolio/transactions");
export const fetchTransactionsPage = ({ offset = 0, limit = 50, q = "", type = "", ticker = "", sort = "-date" } = {}) =>
  api
    .get("/portfolio/transactions/page", {
      params: {
        offset,
        limit,
        q: q || undefined,
        type: type || undefined,
        ticker: ticker || undefined,
        sort,
      },
    })
    .then((r) => r.data);
export const fetchPerformance = (currency = "USD", period = "all") =>
  api.get(`/portfolio/performance`, { params: { currency, period } }).then((r) => r.data);
export const fetchBenchmarks = (benchmarks = [], period = "all") =>
  benchmarks.length
    ? api.get(`/portfolio/benchmarks`, { params: { benchmarks: benchmarks.join(","), period } }).then((r) => r.data)
    : Promise.resolve({});
export const fetchFxRate = (pair = "USDCZK") =>
  api.get(`/market/fx/${pair}`).then((r) => r.data);
// A write fired from the combined view names its target portfolio explicitly
// (the interceptor leaves a caller-supplied portfolio_id alone). With no id the
// active portfolio is injected as before.
const forPortfolio = (portfolioId, config = {}) =>
  portfolioId ? { ...config, params: { ...(config.params || {}), portfolio_id: portfolioId } } : config;
export const createTransaction = (data, portfolioId) =>
  api.post("/portfolio/transactions", data, forPortfolio(portfolioId)).then((r) => r.data);
export const deleteTransaction = (id, portfolioId) =>
  api.delete(`/portfolio/transactions/${id}`, forPortfolio(portfolioId)).then((r) => r.data);
const importForm = (file) => {
  const form = new FormData();
  form.append("file", file);
  return form;
};
export const previewImportCSV = (file, replace = false) =>
  api.post("/portfolio/import-csv/preview", importForm(file), { params: { replace } }).then((r) => r.data);
export const commitImportCSV = (file, previewId, replace = false) =>
  api.post("/portfolio/import-csv/commit", importForm(file), {
    params: { preview_id: previewId, replace },
  }).then((r) => r.data);
export const fetchImportUndo = () => api.get("/portfolio/import-csv/undo").then((r) => r.data);
export const undoLastImport = () => api.post("/portfolio/import-csv/undo").then((r) => r.data);
export const clearAllTransactions = () =>
  api.delete("/portfolio/transactions").then((r) => r.data);
export const fetchQuote = (ticker) => api.get(`/market/quote/${ticker}`).then((r) => r.data);
export const fetchHistory = (ticker, period = "1y", requestConfig = {}) =>
  api.get(`/market/history/${ticker}`, { ...requestConfig, params: { ...(requestConfig.params || {}), period } }).then((r) => r.data);
export const fetchFundamentals = (ticker, requestConfig = {}) =>
  api.get(`/market/fundamentals/${ticker}`, requestConfig).then((r) => r.data);
export const fetchStockView = (ticker, view, requestConfig = {}) =>
  api
    .get(`/market/fundamentals/${ticker}`, {
      ...requestConfig,
      params: { ...(requestConfig.params || {}), view },
    })
    .then((r) => r.data);
export const searchTickers = (q, limit = 10) =>
  api.get(`/market/search`, { params: { q, limit } }).then((r) => r.data);

// ----- Shibui-backed stock data (insiders, earnings, etc.) -----------------
export const fetchShibuiInsiders = (ticker, months = 12) =>
  api.get(`/market/shibui/insiders/${ticker}`, { params: { months } }).then((r) => r.data);

export const fetchShibuiEarningsRecap = (ticker) =>
  api.get(`/market/shibui/earnings-recap/${ticker}`).then((r) => r.data);
export const fetchShibuiValuationHistory = (ticker, years = 10) =>
  api.get(`/market/shibui/valuation-history/${ticker}`, { params: { years } }).then((r) => r.data);
export const fetchPoliticianTrades = (ticker) =>
  api.get(`/market/politician-trades/${ticker}`).then((r) => r.data);

// ----- Watchlists (global, not portfolio-scoped) ----------------------------
export const fetchWatchlists = () => getAllPages("/watchlists");
export const createWatchlist = (data) =>
  api.post("/watchlists", data).then((r) => r.data);
export const updateWatchlist = (id, data) =>
  api.patch(`/watchlists/${id}`, data).then((r) => r.data);
export const deleteWatchlist = (id) =>
  api.delete(`/watchlists/${id}`).then((r) => r.data);
export const addWatchlistItem = (watchlistId, ticker, note = null) =>
  api.post(`/watchlists/${watchlistId}/items`, { ticker, note }).then((r) => r.data);
export const removeWatchlistItem = (watchlistId, itemId) =>
  api.delete(`/watchlists/${watchlistId}/items/${itemId}`).then((r) => r.data);
export const fetchDividends = () => api.get("/portfolio/dividends").then((r) => r.data);
export const fetchDividendForecast = (requestConfig = {}) =>
  api.get("/portfolio/dividends/forecast", requestConfig).then((r) => r.data);
export const fetchDividendGrowth = () =>
  api.get("/portfolio/dividends/growth").then((r) => r.data);
export const fetchStockDividendGrowth = (ticker) =>
  api.get(`/market/dividend-growth/${ticker}`).then((r) => r.data);
export const fetchRiskMetrics = (period = "1y", benchmarkId = null, requestConfig = {}) =>
  api
    .get(`/analytics/risk-metrics`, {
      ...requestConfig,
      params: { period, ...(benchmarkId != null ? { benchmark_id: benchmarkId } : {}) },
    })
    .then((r) => r.data);
export const fetchBenchmarkCatalog = () =>
  api.get(`/analytics/benchmarks`).then((r) => r.data);
export const createBenchmark = (data) =>
  api.post(`/analytics/benchmarks`, data).then((r) => r.data);
export const updateBenchmark = (id, data) =>
  api.patch(`/analytics/benchmarks/${id}`, data).then((r) => r.data);
export const deleteBenchmark = (id) =>
  api.delete(`/analytics/benchmarks/${id}`).then((r) => r.data);
export const fetchBenchmarkComparison = (period = "1y", benchmarkId = null, requestConfig = {}) =>
  api
    .get(`/analytics/benchmarks/comparison`, {
      ...requestConfig,
      params: { period, ...(benchmarkId != null ? { benchmark_id: benchmarkId } : {}) },
    })
    .then((r) => r.data);
export const fetchSectorBreakdown = (currency = "USD", requestConfig = {}) =>
  api.get(`/analytics/sector-breakdown`, { ...requestConfig, params: { currency } }).then((r) => r.data);
export const fetchMovers = (period = "1d", currency = "USD", requestConfig = {}) =>
  api.get(`/portfolio/movers`, { ...requestConfig, params: { period, currency } }).then((r) => r.data);
export const fetchEarnings = (requestConfig = {}) =>
  api.get("/portfolio/earnings", requestConfig).then((r) => r.data);
export const fetchHeatmap = (period = "1d", requestConfig = {}) =>
  api.get(`/portfolio/heatmap`, { ...requestConfig, params: { period } }).then((r) => r.data);
export const fetchInsiderBuys = () =>
  api.get("/portfolio/insider-buys").then((r) => r.data);

// `portfolioId` (optional) names one portfolio explicitly: the combined Cash
// page talks to each Trading 212 portfolio's broker link on its own.
export const fetchT212Status = (portfolioId) =>
  api.get("/broker/trading212/status", forPortfolio(portfolioId)).then((r) => r.data);
// The connect/sync functions below take an options object read by name only, so
// an event or mutation variable passed by mistake is ignored. Onboarding sets
// `suppressEntitlementPrompt` to handle a plan 403 itself (no global toast).
export const connectT212 = (apiKey, apiSecret, { suppressEntitlementPrompt = false } = {}) =>
  api
    .post("/broker/trading212/connect", { api_key: apiKey, api_secret: apiSecret }, { suppressEntitlementPrompt })
    .then((r) => r.data);
export const disconnectT212 = () => api.delete("/broker/trading212/connect").then((r) => r.data);
export const syncT212 = ({ suppressEntitlementPrompt = false, portfolioId } = {}) =>
  api.post("/broker/trading212/sync", undefined, forPortfolio(portfolioId, { suppressEntitlementPrompt })).then((r) => r.data);
export const setT212AutoSync = (enabled) =>
  api.post("/broker/trading212/auto-sync", { enabled }).then((r) => r.data);
export const fetchT212Positions = (currency = "USD", portfolioId) =>
  api.get("/broker/trading212/positions", forPortfolio(portfolioId, { params: { currency } })).then((r) => r.data);
export const fetchT212HistoryStatus = (portfolioId) =>
  api.get("/broker/trading212/history-status", forPortfolio(portfolioId)).then((r) => r.data);
export const retryT212History = (portfolioId) =>
  api.post("/broker/trading212/history/retry", undefined, forPortfolio(portfolioId)).then((r) => r.data);

// ----- IBKR (Flex Web Service) ---------------------------------------------
export const fetchIBKRStatus = () => api.get("/broker/ibkr/status").then((r) => r.data);
export const connectIBKR = (flexToken, queryId, { suppressEntitlementPrompt = false } = {}) =>
  api
    .post("/broker/ibkr/connect", { flex_token: flexToken, query_id: queryId }, { suppressEntitlementPrompt })
    .then((r) => r.data);
export const disconnectIBKR = () => api.delete("/broker/ibkr/connect").then((r) => r.data);
// The response's `ledger` reports the stock/ETF/dividend/cash import:
// { status: "imported" | "needs_review" | "deferred" | "sections_missing",
//   imported, already_present, errors }.
export const syncIBKR = ({ suppressEntitlementPrompt = false } = {}) =>
  api.post("/broker/ibkr/sync", undefined, { suppressEntitlementPrompt }).then((r) => r.data);
export const setIBKRAutoSync = (enabled) =>
  api.post("/broker/ibkr/auto-sync", { enabled }).then((r) => r.data);

// ----- eToro (Public API, personal Read key) -----------------------------------
// Status carries `configured: false` when the server has no eToro app key.
export const fetchEtoroStatus = () => api.get("/broker/etoro/status").then((r) => r.data);
export const connectEtoro = (userKey, { suppressEntitlementPrompt = false } = {}) =>
  api.post("/broker/etoro/connect", { user_key: userKey }, { suppressEntitlementPrompt }).then((r) => r.data);
// { status: "imported" | "needs_review", imported, already_present, errors, skipped_reasons }
export const syncEtoro = ({ suppressEntitlementPrompt = false } = {}) =>
  api.post("/broker/etoro/sync", undefined, { suppressEntitlementPrompt }).then((r) => r.data);
export const setEtoroAutoSync = (enabled) =>
  api.post("/broker/etoro/auto-sync", { enabled }).then((r) => r.data);
export const disconnectEtoro = () => api.delete("/broker/etoro/connect").then((r) => r.data);

// ----- Global settings (not portfolio-scoped) ---------------------------------

export const fetchSyncSchedule = () => api.get("/settings/sync-schedule").then((r) => r.data);
export const updateSyncSchedule = (data) => api.put("/settings/sync-schedule", data).then((r) => r.data);

// The caller's own optional e-mail switches ({ lifecycle_emails, product_updates }).
export const fetchEmailPreferences = () => api.get("/settings/email-preferences").then((r) => r.data);
export const updateEmailPreferences = (data) => api.put("/settings/email-preferences", data).then((r) => r.data);



// ----- Discord Webhook -------------------------------------------------------
export const fetchDiscordWebhook = () => api.get("/discord/webhook").then((r) => r.data);
export const createDiscordWebhook = (data) => api.post("/discord/webhook", data).then((r) => r.data);
export const updateDiscordWebhook = (data) => api.patch("/discord/webhook", data).then((r) => r.data);
export const deleteDiscordWebhook = () => api.delete("/discord/webhook").then((r) => r.data);
export const testDiscordWebhook = (message = null) =>
  api.post("/discord/webhook/test", { message }).then((r) => r.data);

// ----- Trade Notes -----------------------------------------------------------
export const fetchTradeNote = (transactionId, portfolioId) =>
  api.get(`/notes/transaction/${transactionId}`, forPortfolio(portfolioId)).then((r) => r.data);
export const upsertTradeNote = (transactionId, data, portfolioId) =>
  api.put(`/notes/transaction/${transactionId}`, data, forPortfolio(portfolioId)).then((r) => r.data);
export const deleteTradeNote = (transactionId, portfolioId) =>
  api.delete(`/notes/transaction/${transactionId}`, forPortfolio(portfolioId)).then((r) => r.data);
export const fetchAllTradeNotes = () => getAllPages("/notes/all");

// ----- Cash (portfolio-scoped) ------------------------------------------------
export const fetchCash = () => getAllPages("/cash");
export const createCash = (data, portfolioId) =>
  api.post("/cash", data, forPortfolio(portfolioId)).then((r) => r.data);
export const updateCash = (id, data, portfolioId) =>
  api.put(`/cash/${id}`, data, forPortfolio(portfolioId)).then((r) => r.data);
export const deleteCash = (id, portfolioId) =>
  api.delete(`/cash/${id}`, forPortfolio(portfolioId)).then((r) => r.data);
export const fetchCashBalance = (currency = "USD") =>
  api.get("/cash/balance", { params: { currency } }).then((r) => r.data);
export const fetchCashHistory = (currency = "USD") =>
  api.get("/cash/history", { params: { currency } }).then((r) => r.data);
export const fetchCashReconciliation = (currency = "USD") =>
  api.get("/cash/reconciliation", { params: { currency } }).then((r) => r.data);
export const fetchInterestRates = () => api.get("/cash/interest-rates").then((r) => r.data);
export const saveInterestRates = (rates) =>
  api.put("/cash/interest-rates", { rates }).then((r) => r.data);

// ----- Price alerts (portfolio-scoped) ---------------------------------------
export const fetchAlerts = () => getAllPages("/alerts");
export const createAlert = (data) => api.post("/alerts", data).then((r) => r.data);
export const updateAlert = (id, data) => api.patch(`/alerts/${id}`, data).then((r) => r.data);
export const deleteAlert = (id) => api.delete(`/alerts/${id}`).then((r) => r.data);
export const checkAlerts = () => api.post("/alerts/check").then((r) => r.data);
