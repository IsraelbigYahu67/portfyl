import assert from "node:assert/strict";
import { test } from "node:test";
import { createProxy, isPageLoad } from "./proxy.js";

const HTML = "<!doctype html><title>outage</title>";
const env = { PORTFYL_EDGE_TOKEN: "edge-secret" };

function quiet() {
  const original = console.error;
  console.error = () => {};
  return () => {
    console.error = original;
  };
}

function proxyWith(fetchImpl) {
  return createProxy({ outageHtml: HTML, fetchImpl });
}

function page(url = "https://portfyl.com/", init = {}) {
  return new Request(url, { headers: { Accept: "text/html,application/xhtml+xml" }, ...init });
}

async function throws() {
  throw new TypeError("network down");
}

function answers(status, body = "origin body") {
  return async () => new Response(body, { status });
}

test("a healthy origin response is passed through untouched", async () => {
  const origin = new Response("<p>app</p>", { status: 200, headers: { "X-Test": "1" } });
  const res = await proxyWith(async () => origin)(page(), env);
  assert.equal(res, origin);
});

test("origin 4xx on a page load is passed through", async () => {
  const res = await proxyWith(answers(404))(page("https://portfyl.com/nope"), env);
  assert.equal(res.status, 404);
  assert.equal(await res.text(), "origin body");
});

for (const status of [500, 502, 503, 504]) {
  test(`origin ${status} on a page load returns the outage page`, async () => {
    const restore = quiet();
    try {
      const res = await proxyWith(answers(status))(page(), env);
      assert.equal(res.status, 503);
      assert.equal(await res.text(), HTML);
      assert.equal(res.headers.get("Content-Type"), "text/html; charset=utf-8");
      assert.equal(res.headers.get("Retry-After"), "120");
      assert.equal(res.headers.get("Cache-Control"), "no-store");
      assert.equal(res.headers.get("X-Robots-Tag"), "noindex");
    } finally {
      restore();
    }
  });
}

test("a failed origin fetch on a page load returns the outage page", async () => {
  const restore = quiet();
  try {
    const res = await proxyWith(throws)(page("https://app.portfyl.com/portfolio"), env);
    assert.equal(res.status, 503);
    assert.equal(await res.text(), HTML);
  } finally {
    restore();
  }
});

test("HEAD page loads get the headers without a body", async () => {
  const restore = quiet();
  try {
    const res = await proxyWith(throws)(page("https://portfyl.com/", { method: "HEAD" }), env);
    assert.equal(res.status, 503);
    assert.equal(res.headers.get("Retry-After"), "120");
    assert.equal(await res.text(), "");
  } finally {
    restore();
  }
});

test("a failed fetch on an API call keeps the JSON 502", async () => {
  const restore = quiet();
  try {
    const request = new Request("https://app.portfyl.com/api/portfolios", { headers: { Accept: "text/html" } });
    const res = await proxyWith(throws)(request, env);
    assert.equal(res.status, 502);
    assert.deepEqual(await res.json(), { code: "origin_unavailable" });
  } finally {
    restore();
  }
});

test("a failed fetch on non-page requests keeps the JSON 502", async () => {
  const restore = quiet();
  try {
    const res = await proxyWith(throws)(new Request("https://portfyl.com/", { method: "POST" }), env);
    assert.equal(res.status, 502);
  } finally {
    restore();
  }
});

test("origin 5xx on /api, /health, /assets and non-HTML requests keeps its status", async () => {
  const html = { Accept: "text/html" };
  const cases = [
    new Request("https://portfyl.com/api/x", { headers: html }),
    new Request("https://portfyl.com/api", { headers: html }),
    new Request("https://portfyl.com/health", { headers: html }),
    new Request("https://portfyl.com/assets/index-abc.js", { headers: html }),
    new Request("https://portfyl.com/", { headers: { Accept: "application/json" } }),
    new Request("https://portfyl.com/", { method: "POST", headers: html }),
    new Request("https://portfyl.com/"),
  ];
  for (const request of cases) {
    const res = await proxyWith(answers(503, "origin 503"))(request, env);
    assert.equal(res.status, 503, request.url);
    assert.equal(await res.text(), "origin 503", `${request.method} ${request.url}`);
  }
});

test("paths that only start like the excluded prefixes still count as pages", () => {
  assert.equal(isPageLoad(page("https://portfyl.com/apiary"), "/apiary"), true);
  assert.equal(isPageLoad(page("https://portfyl.com/healthy"), "/healthy"), true);
  assert.equal(isPageLoad(page("https://portfyl.com/assets-guide"), "/assets-guide"), true);
});

test("the edge token is sent only for the tracker host, and a spoofed one is dropped", async () => {
  let seen;
  async function capture(upstream) {
    seen = upstream;
    return new Response("ok");
  }
  const spoofed = { Accept: "text/html", "X-Portfyl-Edge-Token": "spoofed" };

  await proxyWith(capture)(page("https://app.portfyl.com/x?y=1", { headers: spoofed }), env);
  assert.equal(seen.headers.get("X-Portfyl-Edge-Token"), "edge-secret");
  assert.equal(seen.headers.get("X-Forwarded-Host"), "app.portfyl.com");
  const url = new URL(seen.url);
  assert.equal(url.pathname + url.search, "/x?y=1");

  await proxyWith(capture)(page("https://portfyl.com/x", { headers: spoofed }), env);
  assert.equal(seen.headers.get("X-Portfyl-Edge-Token"), null);
});

// The Cloudflare edge knows the visitor's country (request.cf.country) but the
// CF-IPCountry header did not reach Cloud Run through this Worker, so the
// Worker forwards it itself in X-Portfyl-Country. `cf` exists only inside
// workerd, so the tests attach it by hand.
function withCf(request, cf) {
  Object.defineProperty(request, "cf", { value: cf });
  return request;
}

async function upstreamFor(request) {
  let seen;
  await proxyWith(async (upstream) => {
    seen = upstream;
    return new Response("ok");
  })(request, env);
  return seen;
}

test("the tracker host gets the country from request.cf", async () => {
  const seen = await upstreamFor(withCf(page("https://app.portfyl.com/api/auth/session"), { country: "CZ" }));
  assert.equal(seen.headers.get("X-Portfyl-Country"), "CZ");
});

test("a client-supplied country is overwritten on the tracker host", async () => {
  const request = page("https://app.portfyl.com/x", { headers: { Accept: "text/html", "X-Portfyl-Country": "RU" } });
  const seen = await upstreamFor(withCf(request, { country: "CZ" }));
  assert.equal(seen.headers.get("X-Portfyl-Country"), "CZ");
});

test("a client-supplied country is dropped when the edge has none", async () => {
  const request = page("https://app.portfyl.com/x", { headers: { Accept: "text/html", "X-Portfyl-Country": "RU" } });
  assert.equal((await upstreamFor(request)).headers.get("X-Portfyl-Country"), null);
  assert.equal((await upstreamFor(withCf(request, {}))).headers.get("X-Portfyl-Country"), null);
});

test("no country is sent for portfyl.com, even if the client sends one", async () => {
  const request = page("https://portfyl.com/x", { headers: { Accept: "text/html", "X-Portfyl-Country": "RU" } });
  const seen = await upstreamFor(withCf(request, { country: "CZ" }));
  assert.equal(seen.headers.get("X-Portfyl-Country"), null);
});

for (const country of ["T1", "XX", "xx", "cz", "CZE", "C", "", "1A", undefined, null, 42, "CZ "]) {
  test(`the country ${JSON.stringify(country)} is not forwarded`, async () => {
    const seen = await upstreamFor(withCf(page("https://app.portfyl.com/x"), { country }));
    assert.equal(seen.headers.get("X-Portfyl-Country"), null);
  });
}
