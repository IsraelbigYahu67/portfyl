// Returning to the page someone was on when their session ended (audit 154).
//
// The sign-in redirect carries the page in `?next=`. Anything read back from
// the address bar is untrusted, so `safeNextPath` only accepts a path of this
// app: relative, a page the build really serves (routes/knownPaths.js), and not
// one of the public or sign-in pages (going back to /login would loop).
import { isKnownAppPath } from "../routes/knownPaths";
import { LANDING_PATHS } from "./routes";

export const NEXT_PARAM = "next";

const PUBLIC_PATHS = new Set([
  "/", "/login", "/register", "/verify-email", "/forgot-password", "/auth/action",
  "/terms", "/privacy", "/security",
  ...Object.values(LANDING_PATHS),
]);

const bare = (pathname) => (pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname).toLowerCase();

// Returns the path (with its query string and fragment) or null.
export function safeNextPath(raw, isKnown = isKnownAppPath) {
  if (typeof raw !== "string" || raw === "") return null;
  // One leading slash only: "//host" and "/\host" are protocol-relative URLs.
  if (!raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\")) return null;
  // eslint-disable-next-line no-control-regex
  if (/[\u0000-\u001f\u007f]/.test(raw)) return null;
  let url;
  try {
    url = new URL(raw, "http://portfyl.invalid");
  } catch {
    return null;
  }
  if (url.origin !== "http://portfyl.invalid") return null;
  if (PUBLIC_PATHS.has(bare(url.pathname))) return null;
  if (!isKnown(url.pathname)) return null;
  return url.pathname + url.search + url.hash;
}

// The sign-in address for someone who was on `path` (pathname + search + hash).
export function loginUrlFor(path) {
  const next = safeNextPath(path);
  return next ? `/login?${NEXT_PARAM}=${encodeURIComponent(next)}` : "/login";
}

// Where to go once signed in: the remembered page, else `fallback`.
export function postLoginTarget(searchParams, fallback) {
  return safeNextPath(searchParams.get(NEXT_PARAM)) ?? fallback;
}
