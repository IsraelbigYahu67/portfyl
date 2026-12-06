// Portfyl offline fallback (audit 146). The only thing this service worker
// does: when opening a page fails because the device has no connection, show
// /offline.html instead of the browser's own error screen. It caches that one
// file and nothing else, so it can never serve a stale build of the app, and
// it never touches API calls, scripts, images or any request that is not a
// page navigation. Registered by src/lib/offlineFallback.js (cloud edition,
// production build only). Bump CACHE when /offline.html changes, since the
// browser only reinstalls a worker whose own file changed.
const CACHE = "portfyl-offline-v1";
const OFFLINE_URL = "/offline.html";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.add(new Request(OFFLINE_URL, { cache: "reload" })))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((names) => Promise.all(names.filter((name) => name !== CACHE).map((name) => caches.delete(name))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  // Only a page the visitor is opening: the network answers everything else.
  if (request.mode !== "navigate" || !(request.headers.get("accept") || "").includes("text/html")) return;
  // fetch() rejects only when there is no connection; a 404 or 500 from the
  // server is a real answer and is shown as it is.
  event.respondWith(fetch(request).catch(() => caches.match(OFFLINE_URL).then((cached) => cached || Response.error())));
});
