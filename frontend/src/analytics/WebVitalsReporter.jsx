import { useEffect, useRef } from "react";
import { useAnalytics } from "./AnalyticsProvider";
import { CONSENT_STATES } from "./consent";
import { startWebVitals } from "./webVitals";

// Renders nothing. Starts the Core Web Vitals measurement once the visitor has
// accepted analytics, and only once per page view (a later consent change or a
// re-render does not register the observers again).
export default function WebVitalsReporter({ page, load }) {
  const { consent, capture } = useAnalytics();
  const started = useRef(false);

  useEffect(() => {
    if (consent !== CONSENT_STATES.ACCEPTED || started.current) return;
    started.current = true;
    startWebVitals({ capture, page, load }).catch(() => {
      // A blocked or failed chunk must never affect the page.
    });
  }, [consent, capture, page, load]);

  return null;
}
