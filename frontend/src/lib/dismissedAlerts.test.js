import { act, renderHook } from "@testing-library/react";

import { useDismissedAlerts } from "./dismissedAlerts";

const price = { id: "price-missing-MC", severity: "critical", title: "No current price: MC" };
const dividend = { id: "dividend-event-MSFT", severity: "info", title: "Dividend soon: MSFT" };

beforeEach(() => localStorage.clear());

describe("useDismissedAlerts", () => {
  it("hides a dismissed signal, also after the page is loaded again", () => {
    const first = renderHook(() => useDismissedAlerts("p1"));
    expect(first.result.current.isDismissed(price)).toBe(false);

    act(() => first.result.current.dismiss(price));
    expect(first.result.current.isDismissed(price)).toBe(true);
    first.unmount();

    const reloaded = renderHook(() => useDismissedAlerts("p1"));
    expect(reloaded.result.current.isDismissed(price)).toBe(true);
  });

  it("remembers the dismissal per portfolio", () => {
    const first = renderHook(() => useDismissedAlerts("p1"));
    act(() => first.result.current.dismiss(price));

    const other = renderHook(() => useDismissedAlerts("p2"));
    expect(other.result.current.isDismissed(price)).toBe(false);
  });

  it("switches to the other portfolio's dismissals when the portfolio changes", () => {
    localStorage.setItem("sb_dismissed_alerts:p2", JSON.stringify([price.id]));
    const { result, rerender } = renderHook(({ scope }) => useDismissedAlerts(scope), { initialProps: { scope: "p1" } });
    expect(result.current.isDismissed(price)).toBe(false);

    rerender({ scope: "p2" });
    expect(result.current.isDismissed(price)).toBe(true);
  });

  it("treats the next occurrence of a dated event as a new signal", () => {
    const first = renderHook(() => useDismissedAlerts("p1"));
    act(() => first.result.current.dismiss({ ...dividend, date: "2026-12-05" }));

    expect(first.result.current.isDismissed({ ...dividend, date: "2026-12-05" })).toBe(true);
    expect(first.result.current.isDismissed({ ...dividend, date: "2027-03-05" })).toBe(false);
  });

  it("ignores a corrupt stored value", () => {
    localStorage.setItem("sb_dismissed_alerts:p1", "{not json");
    const { result } = renderHook(() => useDismissedAlerts("p1"));
    expect(result.current.isDismissed(price)).toBe(false);
  });
});
