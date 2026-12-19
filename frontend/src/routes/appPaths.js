// Every path the SPA really serves, as plain data (no React, no lazy imports)
// so three readers share one list: the signed-in and signed-out routers
// (routes/knownPaths.js), the build, which writes it to dist/app-routes.json
// (vite.config.js), and the server, which answers any other path with a real
// HTTP 404 (backend/spa_serving.py). appPaths.test.jsx fails when a route in
// the app is missing here, so a new page cannot silently become a 404.
//
// Patterns are React Router style: ":param" is exactly one path segment, a
// trailing slash is tolerated, and matching ignores case.

// The same in both editions. TRACKER_HOME is "/" locally and "/dashboard" in
// cloud; both are listed per edition below.
const COMMON_PATHS = [
  // Signed-in app (routes/authenticatedRoutes.jsx).
  "/allocation", "/transactions", "/cash", "/import", "/dividends", "/analytics",
  "/search", "/stock/:ticker", "/watchlists", "/settings", "/whats-new", "/help",
  // The retired overview route redirects home (App.jsx).
  "/overview",
  // Full-screen onboarding and its read-only replay.
  "/onboarding", "/onboarding/preview",
  // Public sign-in pages, and the e-mail action link (pages/AuthAction.jsx).
  "/login", "/register", "/verify-email", "/forgot-password", "/auth/action",
  // Legal pages render on every host (lib/routes.js legalPage).
  "/terms", "/privacy", "/security",
  // Plan comparison (editions/*.jsx; read-only in local).
  "/pricing",
];

export const APP_PATHS = Object.freeze({
  local: Object.freeze(["/", ...COMMON_PATHS, "/tax-report"]),
  // "/" and "/en", "/de" are the public landing pages in cloud.
  // "/admin" is the operator panel (editions/cloud.jsx), cloud only.
  cloud: Object.freeze(["/", "/dashboard", "/en", "/de", "/admin", ...COMMON_PATHS]),
});

export function appPathsFor(edition) {
  const paths = APP_PATHS[edition];
  if (!paths) throw new Error(`Unknown edition ${JSON.stringify(edition)}`);
  return paths;
}
