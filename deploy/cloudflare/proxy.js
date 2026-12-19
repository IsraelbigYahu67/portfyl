export const CLOUD_RUN_ORIGIN = "https://portfyl-812512242326.europe-west1.run.app";

// Only the private tracker host may reach the API. The public marketing apex
// (portfyl.com) is served from the same origin but without the edge token, so
// its /api requests keep failing closed with 403 untrusted_edge, exactly as
// they did behind the old Cloud Run domain mapping.
export const TRACKER_HOST = "app.portfyl.com";

// Cloudflare's own country code for the visitor, from the original request
// (`request.cf` is not reliably carried over to `new Request(url, request)`).
// Two letters only: "T1" (Tor) and "XX" (unknown) are not countries, and
// anything odd is dropped so the backend never has to trust a free-form value.
function edgeCountry(request) {
  const country = request.cf?.country;
  return typeof country === "string" && /^[A-Z]{2}$/.test(country) && country !== "XX" ? country : null;
}

// Paths that are never an HTML page load: they keep their real status code so
// the SPA, health checks and Stripe still see the truth.
const NON_PAGE_PREFIXES = ["/api", "/health", "/assets"];

function isNonPagePath(pathname) {
  return NON_PAGE_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}

// A browser navigation: GET/HEAD that accepts HTML, outside the paths above.
export function isPageLoad(request, pathname) {
  return (
    (request.method === "GET" || request.method === "HEAD") &&
    !isNonPagePath(pathname) &&
    (request.headers.get("Accept") || "").includes("text/html")
  );
}

export function outagePage(request, outageHtml) {
  return new Response(request.method === "HEAD" ? null : outageHtml, {
    status: 503,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "Retry-After": "120",
      "X-Robots-Tag": "noindex",
    },
  });
}

// `outageHtml` is the bundled frontend/public/errors/outage.html (see
// portfyl-beta-proxy.js); `fetchImpl` is injectable so the tests run offline.
export function createProxy({ outageHtml, fetchImpl = (...args) => fetch(...args) }) {
  return async function proxy(request, env) {
    const incoming = new URL(request.url);
    const target = new URL(CLOUD_RUN_ORIGIN);
    target.pathname = incoming.pathname;
    target.search = incoming.search;

    const upstream = new Request(target.toString(), request);
    upstream.headers.delete("X-Portfyl-Edge-Token");
    upstream.headers.delete("X-Portfyl-Country");
    if (incoming.hostname === TRACKER_HOST) {
      upstream.headers.set("X-Portfyl-Edge-Token", env.PORTFYL_EDGE_TOKEN);
      const country = edgeCountry(request);
      if (country) upstream.headers.set("X-Portfyl-Country", country);
    }
    upstream.headers.set("X-Forwarded-Host", incoming.host);

    const pageLoad = isPageLoad(request, incoming.pathname);

    try {
      const response = await fetchImpl(upstream, { redirect: "manual" });
      if (response.status >= 500 && pageLoad) {
        console.error(
          JSON.stringify({
            event: "origin_5xx_outage_page",
            method: request.method,
            path: incoming.pathname,
            status: response.status,
          }),
        );
        await response.body?.cancel();
        return outagePage(request, outageHtml);
      }
      return response;
    } catch (error) {
      console.error(
        JSON.stringify({
          event: "origin_fetch_failed",
          method: request.method,
          path: incoming.pathname,
          error: error instanceof Error ? error.name : "UnknownError",
        }),
      );
      if (pageLoad) return outagePage(request, outageHtml);
      return Response.json({ code: "origin_unavailable" }, { status: 502 });
    }
  };
}
