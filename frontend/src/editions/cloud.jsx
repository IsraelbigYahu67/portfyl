import { Layers3 } from "lucide-react";
import { lazy } from "react";
import { fetchBillingStatus } from "../api";
import CloudShell from "../components/billing/CloudShell";
import { msg } from "../i18n/I18nProvider";

// Plan comparison, Stripe billing and the private-test plan switch. The local
// edition shows the same page read-only (see editions/local.jsx).
const loadPricing = () => import("../pages/Pricing");
// Read-only operator panel (backend/routers/admin.py). Cloud manifest only; the
// route is reachable by URL for every signed-in user, but the page shows "not
// found" unless the server says `user.is_admin`, and the server answers 404 to
// everyone off the allowlist. No navigation entry: the account menu links to it
// for admins only (components/AccountMenu.jsx).
const loadAdmin = () => import("../pages/Admin");
export const EDITION_ROUTES = Object.freeze([
  { path: "/pricing", capability: "settings", Component: lazy(loadPricing), preload: loadPricing },
  { path: "/admin", capability: "settings", Component: lazy(loadAdmin), preload: loadAdmin },
]);
export const EDITION_ADMIN = true;
export const EDITION_NAVIGATION = Object.freeze([
  { to: "/pricing", label: msg("Plans"), icon: Layers3, capability: "settings", preload: loadPricing },
]);
export const EditionShell = CloudShell;

// Help-centre links point at the public portfyl.com site, which only the cloud
// edition has (components/HelpLink.jsx).
export const EDITION_HELP_LINKS = true;

// The "Recommend Portfyl" card in Settings (the backend decides whether the
// programme is on; see components/settings/ReferralCard.jsx).
export const EDITION_REFERRALS = true;

// The desktop-side mobile preview exists only in the local edition.
export const EditionAppFrame = ({ children }) => children;
export const EditionViewModeSetting = () => null;

// Cloud has no Tax Report, so there is no local tax-completeness signal to
// surface. Resolving null keeps the Dashboard's edition hook symmetric without
// importing any local-only API module into the cloud bundle.
export const fetchEditionDashboardSignals = async () => ({ taxReport: null });

// /api/capabilities lists what the cloud edition offers at all; the
// workspace's plan decides which of those it may use right now.
// Read from /api/billing/status, which exists in every cloud mode: /api/test-plans
// is unmounted once billing is on and would 404 here (every workspace, paid or
// trial, then fell back to the Free widgets).
export const fetchEditionPlanCapabilities = async () => (await fetchBillingStatus()).capabilities;

// What the onboarding connect step needs to know before it asks for broker
// credentials. Reads /api/billing/status rather than /api/test-plans, which is
// unmounted once billing is on.
export const fetchEditionOnboardingPlan = async () => {
  const status = await fetchBillingStatus();
  return {
    brokerSync: (status.capabilities ?? []).includes("broker_sync"),
    billingEnabled: !!status.billing_enabled,
    canManageBilling: !!status.can_manage_billing,
    investorMonthlyCents: status.prices?.monthly_cents?.investor ?? null,
  };
};
