// Opt-in via VITE_SENTRY_DSN, a no-op without it. The SDK itself is loaded
// with a dynamic import() -- like auth/firebase.js's loadFirebaseSdk() --
// so it lands in its own chunk, excluded from the initial-bundle gzip gate
// (docs/superpowers/plans/ux-08-browser-closeout-2026-09-17.md's "Final
// bundle gate"), rather than statically inflating every build regardless of
// whether a DSN is even configured. Mirrors backend/error_monitoring.py's
// PII posture (send_default_pii off; the browser SDK does not capture form
// field values on its own).

let _sdkPromise = null;

// The active portfolio id is sent as a `portfolio_id` query parameter on nearly
// every API call (src/api.js). It identifies a user's portfolio, so an error
// report keeps the parameter but not its value. Mirrors the backend's
// error_monitoring.py.
const PORTFOLIO_ID_PARAM = /((?:^|[?&])portfolio_id=)[^&#\s"']*/gi;

export function filterPortfolioId(value) {
  if (typeof value !== 'string') return value;
  return value.replace(PORTFOLIO_ID_PARAM, '$1[Filtered]');
}

export function scrubEvent(event) {
  const request = event && event.request;
  if (request) {
    if (request.url) request.url = filterPortfolioId(request.url);
    if (request.query_string) {
      const qs = request.query_string;
      if (typeof qs === 'string') {
        request.query_string = filterPortfolioId(qs);
      } else if (Array.isArray(qs)) {
        request.query_string = qs.map((pair) => (
          Array.isArray(pair) && String(pair[0]).toLowerCase() === 'portfolio_id'
            ? [pair[0], '[Filtered]']
            : pair
        ));
      } else if (typeof qs === 'object') {
        request.query_string = Object.fromEntries(
          Object.entries(qs).map(([k, v]) => [k, k.toLowerCase() === 'portfolio_id' ? '[Filtered]' : v]),
        );
      }
    }
  }
  const crumbs = event && event.breadcrumbs;
  const list = Array.isArray(crumbs) ? crumbs : crumbs && crumbs.values;
  if (Array.isArray(list)) list.forEach((crumb) => scrubBreadcrumb(crumb));
  return event;
}

export function scrubBreadcrumb(crumb) {
  const data = crumb && crumb.data;
  if (data && typeof data === 'object') {
    for (const key of ['url', 'from', 'to']) {
      if (typeof data[key] === 'string') data[key] = filterPortfolioId(data[key]);
    }
  }
  if (crumb && typeof crumb.message === 'string') crumb.message = filterPortfolioId(crumb.message);
  return crumb;
}

function isEnabled() {
  return Boolean(import.meta.env.VITE_SENTRY_DSN);
}

function loadSentry() {
  if (!isEnabled()) return null;
  if (!_sdkPromise) {
    _sdkPromise = import('@sentry/react')
      .then((Sentry) => {
        Sentry.init({
          dsn: import.meta.env.VITE_SENTRY_DSN,
          environment: import.meta.env.VITE_SENTRY_ENVIRONMENT || import.meta.env.VITE_PORTFYL_EDITION,
          release: import.meta.env.VITE_SENTRY_RELEASE,
          tracesSampleRate: Number(import.meta.env.VITE_SENTRY_TRACES_SAMPLE_RATE || 0),
          sendDefaultPii: false,
          beforeSend: scrubEvent,
          beforeBreadcrumb: scrubBreadcrumb,
        });
        return Sentry;
      })
      .catch((error) => {
        _sdkPromise = null;
        throw error;
      });
  }
  return _sdkPromise;
}

export function initErrorMonitoring() {
  return loadSentry();
}

export function reportError(error, info) {
  const promise = loadSentry();
  if (!promise) return null;
  return promise.then((Sentry) => Sentry.captureException(error, info));
}
