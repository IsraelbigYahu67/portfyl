import { appPathsFor, APP_PATHS } from "./appPaths";
import { isKnownAppPath } from "./knownPaths";
import { SHARED_AUTHENTICATED_ROUTES } from "./authenticatedRoutes";
import { EDITION_ROUTES, EDITION_NAVIGATION } from "@edition-manifest";
import { AUTH_ACTION_PATH } from "../pages/AuthAction";
import { ONBOARDING_PREVIEW_PATH, LANDING_PATHS, TRACKER_HOME } from "../lib/routes";

const EDITION = import.meta.env.VITE_PORTFYL_EDITION;
const listed = new Set(appPathsFor(EDITION));
const bare = (path) => (path.length > 1 ? path.replace(/\/$/, "") : path);

describe("app path list", () => {
  it("contains every route the app registers", () => {
    const registered = [
      ...SHARED_AUTHENTICATED_ROUTES.map((route) => route.path),
      ...EDITION_ROUTES.map((route) => route.path),
      ...EDITION_NAVIGATION.map((item) => item.to),
      TRACKER_HOME, ONBOARDING_PREVIEW_PATH, AUTH_ACTION_PATH,
      "/login", "/register", "/verify-email", "/forgot-password",
      "/terms", "/privacy", "/security", "/overview", "/onboarding",
    ];
    for (const path of registered) expect(listed, path).toContain(path);
  });

  it("contains the public landing pages of cloud only", () => {
    for (const path of Object.values(LANDING_PATHS).map(bare)) {
      expect(appPathsFor("cloud"), path).toContain(path);
    }
    expect(appPathsFor("local")).not.toContain("/en");
  });

  it("lists What's new and Help & contact in both editions", () => {
    for (const edition of ["local", "cloud"]) {
      expect(appPathsFor(edition)).toContain("/whats-new");
      expect(appPathsFor(edition)).toContain("/help");
    }
  });

  it("keeps the editions' own routes apart", () => {
    expect(APP_PATHS.local).toContain("/tax-report");
    expect(APP_PATHS.cloud).not.toContain("/tax-report");
    expect(APP_PATHS.cloud).toContain("/dashboard");
    expect(APP_PATHS.local).not.toContain("/dashboard");
  });
});

describe("isKnownAppPath", () => {
  it.each(["/", "/settings", "/settings/", "/Settings", "/stock/AAPL", "/stock/BRK.B", "/onboarding/preview/", "/auth/action"])("knows %s", (path) => {
    expect(isKnownAppPath(path)).toBe(true);
  });

  it.each(["/nope", "/settings/extra", "/stock", "/stock/A/B", "/login/x", "/api"])("does not know %s", (path) => {
    expect(isKnownAppPath(path)).toBe(false);
  });
});
