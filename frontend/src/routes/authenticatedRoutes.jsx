import { lazy } from 'react';
import { TRACKER_HOME } from '../lib/routes';

const loadDashboard = () => import('../pages/Dashboard');
const loadAllocation = () => import('../pages/Allocation');
const loadTransactions = () => import('../pages/Transactions');
const loadCash = () => import('../pages/Cash');
const loadImport = () => import('../pages/Import');
const loadDividends = () => import('../pages/Dividends');
const loadAnalytics = () => import('../pages/Analytics');
const loadSearch = () => import('../pages/Search');
export const loadStock = () => import('../pages/Stock');
const loadWatchlists = () => import('../pages/Watchlists');
const loadSettings = () => import('../pages/Settings');
const loadWhatsNew = () => import('../pages/WhatsNew');
const loadHelp = () => import('../pages/Help');
const loadOnboarding = () => import('../pages/Onboarding');
export const LazyOnboarding = lazy(loadOnboarding);
// Read-only replay of onboarding (path: lib/routes' ONBOARDING_PREVIEW_PATH).
// Rendered full-screen by App.jsx's AppLayout (outside the shell), never via
// SHARED_AUTHENTICATED_ROUTES. It is pure frontend: no API, no analytics.
export const LazyOnboardingPreview = lazy(() => import('../pages/OnboardingPreview'));
export const LazyImport = lazy(loadImport);

export const SHARED_AUTHENTICATED_ROUTES = Object.freeze([
  [TRACKER_HOME, loadDashboard], ['/allocation', loadAllocation], ['/transactions', loadTransactions],
  ['/cash', loadCash], ['/import', loadImport], ['/dividends', loadDividends], ['/analytics', loadAnalytics],
  ['/search', loadSearch], ['/stock/:ticker', loadStock], ['/watchlists', loadWatchlists],
  ['/settings', loadSettings], ['/whats-new', loadWhatsNew], ['/help', loadHelp],
].map(([path, preload]) => ({ path, preload, Component: path === '/import' ? LazyImport : lazy(preload) })));
