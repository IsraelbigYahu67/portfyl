import { ANALYTICS_EVENTS } from "./eventContract";

// Core Web Vitals (audit 168): how fast the pages feel to real visitors, which
// no lab test shows. Each metric is reported once per page view as a web_vital
// event through the consent-gated analytics provider, so nothing is measured
// or sent before the visitor accepts analytics. The library is loaded on
// demand: it stays out of the first bundle.
const REGISTRARS = ["onLCP", "onINP", "onCLS", "onFCP", "onTTFB"];

// `capture` is useAnalytics().capture; `page` is "landing", "content" or "app".
export async function startWebVitals({ capture, page, load = () => import("web-vitals") }) {
  const vitals = await load();
  for (const name of REGISTRARS) {
    vitals[name]((metric) => {
      capture(ANALYTICS_EVENTS.WEB_VITAL, { metric: metric.name, value: metric.value, rating: metric.rating, page });
    });
  }
}
