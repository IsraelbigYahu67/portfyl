import { useCallback, useRef } from "react";
import { useOptionalAnalytics } from "../../../analytics/AnalyticsProvider";
import { CONSENT_STATES } from "../../../analytics/consent";
import { ANALYTICS_EVENTS } from "../../../analytics/eventContract";

// Returns a function to call from a field's change handler. The first call
// after consent sends `calculator_used` (which calculator, which page
// language) and later calls do nothing, so it is one event per page view. It
// never carries what was typed. Without consent nothing is sent and nothing
// is remembered, so a visitor who accepts the banner later still counts on
// their next change. Outside an AnalyticsProvider (prerender, tests) it is a
// no-op.
export default function useCalculatorUsed(calculator, language) {
  const analytics = useOptionalAnalytics();
  const analyticsRef = useRef(analytics);
  analyticsRef.current = analytics;
  const sentRef = useRef(false);
  return useCallback(() => {
    const current = analyticsRef.current;
    if (sentRef.current || !current || current.consent !== CONSENT_STATES.ACCEPTED) return;
    sentRef.current = true;
    current.capture(ANALYTICS_EVENTS.CALCULATOR_USED, { calculator, language });
  }, [calculator, language]);
}
