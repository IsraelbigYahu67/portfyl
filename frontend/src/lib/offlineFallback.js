// Registers public/sw.js, the worker that shows /offline.html when a page
// cannot be opened offline. Cloud edition and the production build only: the
// local edition runs on the owner's own machine, and a worker would only get
// in the way of the dev server.
export function registerOfflineFallback({
  enabled = import.meta.env.PROD && import.meta.env.VITE_PORTFYL_EDITION === "cloud",
  nav = globalThis.navigator,
  win = globalThis.window,
} = {}) {
  if (!enabled || !nav || !("serviceWorker" in nav) || !win) return false;
  // After load, so registering never competes with the first paint.
  const register = () => nav.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  if (win.document?.readyState === "complete") register();
  else win.addEventListener("load", register, { once: true });
  return true;
}
