// A deploy replaces the hashed files under /assets. A tab opened before the
// deploy still points at the old file names, so its next lazy import() fails.
// index.html is served with no-cache, so one full reload fetches the new build.

const RELOAD_KEY = "portfyl_stale_build_reload_at";
// One automatic reload per window: a genuinely broken deploy must not loop.
export const RELOAD_WINDOW_MS = 30_000;

const STALE_BUILD_PATTERNS = [
  /failed to fetch dynamically imported module/i, // Chrome, Edge
  /error loading dynamically imported module/i, // Firefox
  /importing a module script failed/i, // Safari
  /unable to preload css/i, // Vite CSS preload
  /loading (css )?chunk [^\s]+ failed/i, // webpack-style, kept for old caches
  /dynamically imported module/i,
];

export function isStaleBuildError(error) {
  if (!error) return false;
  // Vite's vite:preloadError event carries the failure in event.payload.
  const err = error.payload ?? error;
  if (err?.name === "ChunkLoadError") return true;
  const message = typeof err === "string" ? err : err?.message;
  return typeof message === "string" && STALE_BUILD_PATTERNS.some((re) => re.test(message));
}

function readLastReload() {
  try {
    const value = Number(window.sessionStorage.getItem(RELOAD_KEY));
    return Number.isFinite(value) ? value : 0;
  } catch {
    return null; // sessionStorage unavailable (private mode, blocked)
  }
}

// True when a reload was started, false when one already happened within the
// window (the caller then shows the "Portfyl has been updated" screen).
export function reloadOnceForNewVersion() {
  const now = Date.now();
  const last = readLastReload();
  if (last !== null && last > 0 && now - last >= 0 && now - last < RELOAD_WINDOW_MS) return false;
  try {
    window.sessionStorage.setItem(RELOAD_KEY, String(now));
  } catch {
    // Without storage the loop guard cannot work: stay on the manual button.
    return false;
  }
  window.location.reload();
  return true;
}
