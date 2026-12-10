import { describe, expect, it, vi } from "vitest";

import { editionManifestPath, resolveFrontendEdition } from "../edition.config.js";
import {
  EDITION_ADMIN as CLOUD_ADMIN,
  EDITION_HELP_LINKS as CLOUD_HELP_LINKS,
  EDITION_NAVIGATION as CLOUD_NAVIGATION,
  EDITION_ROUTES as CLOUD_ROUTES,
  fetchEditionDashboardSignals as cloudDashboardSignals,
  fetchEditionOnboardingPlan as cloudOnboardingPlan,
  fetchEditionPlanCapabilities as cloudPlanCapabilities,
} from "./editions/cloud";
import cloudManifestSource from "./editions/cloud.jsx?raw";
import localManifestSource from "./editions/local.jsx?raw";
import {
  EDITION_ADMIN as LOCAL_ADMIN,
  EDITION_HELP_LINKS as LOCAL_HELP_LINKS,
  EDITION_NAVIGATION as LOCAL_NAVIGATION,
  EDITION_ROUTES as LOCAL_ROUTES,
  fetchEditionDashboardSignals as localDashboardSignals,
  fetchEditionOnboardingPlan as localOnboardingPlan,
  fetchEditionPlanCapabilities as localPlanCapabilities,
} from "./editions/local";
import { enabledEditionEntries } from "./editions/filter";

vi.mock("./api", async (importOriginal) => ({
  ...(await importOriginal()),
  fetchTestPlan: vi.fn(async () => ({ plan: "investor", capabilities: ["portfolio_analytics"] })),
  fetchBillingStatus: vi.fn(async () => ({
    capabilities: ["portfolio_analytics"],
    billing_enabled: true,
    can_manage_billing: true,
    prices: { currency: "eur", monthly_cents: { investor: 599, pro: 999 } },
  })),
}));

vi.mock("./editions/localApi", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    fetchLocalTaxReport: vi.fn(async () => ({ summary: { fx_complete: false } })),
  };
});


describe("edition build configuration", () => {
  it("requires an explicit supported edition", () => {
    expect(() => resolveFrontendEdition({}, "production")).toThrow(
      "VITE_PORTFYL_EDITION is required"
    );
    expect(() => resolveFrontendEdition({ VITE_PORTFYL_EDITION: "preview" })).toThrow(
      "Unsupported VITE_PORTFYL_EDITION"
    );
  });

  it("maps explicit local and cloud modes to different manifests", () => {
    expect(resolveFrontendEdition({}, "edition-local")).toBe("local");
    expect(resolveFrontendEdition({}, "edition-cloud")).toBe("cloud");
    expect(editionManifestPath("local")).toMatch(/editions[\\/]local\.jsx$/);
    expect(editionManifestPath("cloud")).toMatch(/editions[\\/]cloud\.jsx$/);
  });
});

describe("edition manifests", () => {
  it('keeps every edition page lazy with a shared route/navigation loader', () => {
    for (const [routes, navigation] of [[LOCAL_ROUTES, LOCAL_NAVIGATION], [CLOUD_ROUTES, CLOUD_NAVIGATION]]) {
      for (const route of routes) {
        expect(route.Component.$$typeof).toBe(Symbol.for('react.lazy'));
        // The operator panel is reached from the account menu only, so it has no navigation entry.
        if (route.path === "/admin") continue;
        expect(navigation.find(item => item.to === route.path).preload).toBe(route.preload);
      }
    }
    expect(cloudManifestSource).not.toMatch(/TaxReport|Screener/);
  });
  it("links to the public help centre only in the cloud edition", () => {
    expect(CLOUD_HELP_LINKS).toBe(true);
    expect(LOCAL_HELP_LINKS).toBe(false);
  });
  it("keeps the mobile-preview frame out of the cloud manifest", () => {
    expect(cloudManifestSource).not.toContain("viewMode");
    expect(cloudManifestSource).not.toContain("iframe");
  });
  it("keeps owner-only tools local and plan switching cloud-only", () => {
    // The Screener page is out of the frontend for now (its backend stays).
    expect(LOCAL_ROUTES.map((entry) => entry.path)).toEqual(["/tax-report", "/pricing"]);
    expect(LOCAL_NAVIGATION.map((entry) => entry.to)).toEqual(["/tax-report", "/pricing"]);
    expect(LOCAL_NAVIGATION.find((entry) => entry.to === "/pricing").label).toBe("Plans");
    expect(CLOUD_ROUTES.map((entry) => entry.path)).toEqual(["/pricing", "/admin"]);
    expect(CLOUD_NAVIGATION.map((entry) => entry.to)).toEqual(["/pricing"]);
    expect(CLOUD_NAVIGATION.map((entry) => entry.label)).toEqual(["Plans"]);
    expect(CLOUD_ROUTES.some((entry) => ["/tax-report", "/screener"].includes(entry.path))).toBe(false);
  });

  it("keeps the operator admin panel in the cloud manifest only, with no navigation entry", () => {
    expect(CLOUD_ADMIN).toBe(true);
    expect(LOCAL_ADMIN).toBe(false);
    expect(LOCAL_ROUTES.some((entry) => entry.path === "/admin")).toBe(false);
    expect(CLOUD_NAVIGATION.some((entry) => entry.to === "/admin")).toBe(false);
    expect(localManifestSource).not.toContain("pages/Admin");
  });

  it("fails closed until the backend explicitly returns a capability", () => {
    expect(enabledEditionEntries(LOCAL_ROUTES, [])).toEqual([]);
    expect(enabledEditionEntries(LOCAL_ROUTES, ["tax_report"]).map((entry) => entry.path))
      .toEqual(["/tax-report"]);
  });

  it("exposes edition-safe dashboard signals without importing local API into cloud", async () => {
    await expect(localDashboardSignals()).resolves.toEqual({ taxReport: { summary: { fx_complete: false } } });
    await expect(cloudDashboardSignals()).resolves.toEqual({ taxReport: null });
    expect(cloudManifestSource).not.toContain("localApi");
  });

  it("narrows capabilities to the workspace plan only in cloud", async () => {
    await expect(localPlanCapabilities()).resolves.toBeNull();
    await expect(cloudPlanCapabilities()).resolves.toEqual(["portfolio_analytics"]);
  });

  it("reads the cloud plan from billing status and keeps the trial UI out of local", async () => {
    const api = await import("./api");
    await cloudPlanCapabilities();
    expect(api.fetchBillingStatus).toHaveBeenCalled();
    expect(cloudManifestSource).not.toContain("fetchTestPlan");
    expect(cloudManifestSource).toContain("CloudShell");
    expect(localManifestSource).not.toMatch(/TrialBanner|CloudShell|billingStatusQuery/);
  });

  it("resolves the onboarding plan from billing status in cloud and allows everything locally", async () => {
    await expect(cloudOnboardingPlan()).resolves.toEqual({
      brokerSync: false,
      billingEnabled: true,
      canManageBilling: true,
      investorMonthlyCents: 599,
    });
    await expect(localOnboardingPlan()).resolves.toEqual({
      brokerSync: true,
      billingEnabled: false,
      canManageBilling: false,
      investorMonthlyCents: null,
    });
  });
});
