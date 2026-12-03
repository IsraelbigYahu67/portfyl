import { act, renderHook } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { afterEach, describe, expect, it } from "vitest";
import { useOnlineStatus } from "./useOnlineStatus";

function setOnLine(value) {
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value });
  act(() => {
    window.dispatchEvent(new Event(value ? "online" : "offline"));
  });
}

afterEach(() => setOnLine(true));

describe("useOnlineStatus", () => {
  it("reads navigator.onLine on first render", () => {
    Object.defineProperty(window.navigator, "onLine", { configurable: true, value: false });
    const { result } = renderHook(() => useOnlineStatus());
    expect(result.current).toBe(false);
  });

  it("follows the offline and online window events", () => {
    const { result } = renderHook(() => useOnlineStatus());
    expect(result.current).toBe(true);
    setOnLine(false);
    expect(result.current).toBe(false);
    setOnLine(true);
    expect(result.current).toBe(true);
  });

  it("removes its listeners on unmount", () => {
    const { result, unmount } = renderHook(() => useOnlineStatus());
    unmount();
    setOnLine(false);
    expect(result.current).toBe(true);
  });

  it("assumes online when rendered on the server", () => {
    function Probe() {
      return <span>{useOnlineStatus() ? "online" : "offline"}</span>;
    }
    expect(renderToString(<Probe />)).toContain("online");
  });
});
