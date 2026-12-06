import React from "react";
import ReactDOM from "react-dom/client";
import Root from "./Root";
import { contentPageFor, isTrackerHost, landingLanguage } from "./lib/routes";
import { initErrorMonitoring } from "./errorMonitoring";
import { initReferralCapture } from "./lib/referral";
import { reloadOnceForNewVersion } from "./lib/staleBuild";
import { registerOfflineFallback } from "./lib/offlineFallback";
import "./index.css";

initErrorMonitoring();
// A deploy removes the old hashed chunks. When a preload of one fails, the open
// tab is out of date: reload once to get the new build (Vite's recommended
// handling). A second failure within 30 s is left to surface as an error.
window.addEventListener("vite:preloadError", (event) => {
  if (reloadOnceForNewVersion()) event.preventDefault();
});
// Remembers a ?ref=<code> (cloud only) until the account exists; see lib/referral.js.
initReferralCapture();
// Shows /offline.html instead of the browser's error page when a page cannot be
// opened without a connection (cloud production build only).
registerOfflineFallback();

const container = document.getElementById("root");
const app = (
  <React.StrictMode>
    <Root />
  </React.StrictMode>
);
// Public pages (the landing pages and the registered content pages) arrive
// prerendered (scripts/prerender.mjs): adopt that HTML instead of replacing it.
// Anything else ships the empty shell; should a prerendered page ever reach a route that renders something different (a
// stale cache, the tracker host), start clean rather than hydrate a mismatch.
const prerendered = container.hasChildNodes()
  && Boolean(landingLanguage(window.location.pathname) || contentPageFor(window.location.pathname))
  && !isTrackerHost(window.location.hostname);
if (prerendered) {
  ReactDOM.hydrateRoot(container, app);
} else {
  container.replaceChildren();
  ReactDOM.createRoot(container).render(app);
}
