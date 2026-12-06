// Product screenshots on the landing page. English UI, one set for all three
// languages. A null entry is a picture that has not been shot yet: its figure
// is not rendered. Of the 2026-09-11 captures only the performance curve of a
// test portfolio is kept; it shows no quote, price or market cap. The
// allocation, stock and dashboard captures were removed on 2026-12-06 because
// they showed real tickers with live-quote values while the market-data rights
// are unresolved. A new set (plan Task 5) must come from the synthetic demo
// portfolio, never from live quotes.
export const LANDING_IMAGES = Object.freeze({
  hero: { src: "/landing/performance-live-20260911.png", width: 1004, height: 455 },
  allocation: null,
  sectors: null,
  dividends: null,
  stock: null,
  valuation: null,
  analytics: null,
  importPreview: null,
  onboardingBrokers: null,
  phoneDashboard: null,
  phoneAllocation: null,
});
