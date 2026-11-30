import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { canShareFile, downloadBlob, shareFile, svgDataUrl, svgToPngBlob } from "./cardImage";

describe("svgToPngBlob", () => {
  let drawn;
  beforeEach(() => {
    drawn = [];
    // jsdom loads no images: a stand-in that "loads" as soon as src is set.
    vi.stubGlobal("Image", class {
      set src(value) {
        this.requested = value;
        queueMicrotask(() => (this.failing ? this.onerror?.() : this.onload?.()));
      }
    });
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  function stubCanvas({ context = true, blob = new Blob(["png"], { type: "image/png" }) } = {}) {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation(() => (
      context ? { drawImage: (...args) => drawn.push(args) } : null
    ));
    vi.spyOn(HTMLCanvasElement.prototype, "toBlob").mockImplementation((callback) => callback(blob));
  }

  it("draws the SVG at the requested size and returns the PNG", async () => {
    stubCanvas();
    const result = await svgToPngBlob("<svg xmlns='http://www.w3.org/2000/svg'/>", { width: 1080, height: 1350 });
    expect(result.type).toBe("image/png");
    expect(drawn).toHaveLength(1);
    expect(drawn[0].slice(1)).toEqual([0, 0, 1080, 1350]);
  });

  it("rejects when the browser has no 2D canvas", async () => {
    stubCanvas({ context: false });
    await expect(svgToPngBlob("<svg/>", { width: 10, height: 10 })).rejects.toThrow();
  });

  it("rejects when the PNG cannot be encoded", async () => {
    stubCanvas({ blob: null });
    await expect(svgToPngBlob("<svg/>", { width: 10, height: 10 })).rejects.toThrow();
  });

  it("rejects when the SVG cannot be loaded", async () => {
    stubCanvas();
    vi.stubGlobal("Image", class {
      set src(_value) {
        queueMicrotask(() => this.onerror?.());
      }
    });
    await expect(svgToPngBlob("<svg/>", { width: 10, height: 10 })).rejects.toThrow();
  });
});

describe("svgDataUrl", () => {
  it("encodes the SVG into a data URL (no network, no blob needed)", () => {
    const url = svgDataUrl('<svg a="1"/>');
    expect(url.startsWith("data:image/svg+xml;charset=utf-8,")).toBe(true);
    expect(decodeURIComponent(url.split(",")[1])).toBe('<svg a="1"/>');
  });
});

describe("downloadBlob", () => {
  afterEach(() => vi.restoreAllMocks());

  it("clicks a temporary download link and releases the object URL", () => {
    vi.useFakeTimers();
    URL.createObjectURL = vi.fn(() => "blob:card");
    URL.revokeObjectURL = vi.fn();
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function click() {
      expect(this.download).toBe("card.png");
      expect(this.href).toContain("blob:card");
    });
    downloadBlob(new Blob(["x"]), "card.png");
    expect(click).toHaveBeenCalledTimes(1);
    expect(document.querySelector("a[download]")).toBeNull();
    vi.advanceTimersByTime(1500);
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:card");
    vi.useRealTimers();
  });
});

describe("Web Share feature detection", () => {
  const file = new File(["x"], "card.png", { type: "image/png" });
  const original = { share: navigator.share, canShare: navigator.canShare };
  afterEach(() => {
    Object.defineProperty(navigator, "share", { value: original.share, configurable: true, writable: true });
    Object.defineProperty(navigator, "canShare", { value: original.canShare, configurable: true, writable: true });
  });
  const setShare = (share, canShare) => {
    Object.defineProperty(navigator, "share", { value: share, configurable: true, writable: true });
    Object.defineProperty(navigator, "canShare", { value: canShare, configurable: true, writable: true });
  };

  it("is false without the API", () => {
    setShare(undefined, undefined);
    expect(canShareFile(file)).toBe(false);
  });

  it("is false when the browser refuses files, true when it accepts them", () => {
    setShare(vi.fn(), vi.fn(() => false));
    expect(canShareFile(file)).toBe(false);
    setShare(vi.fn(), vi.fn(() => true));
    expect(canShareFile(file)).toBe(true);
    setShare(vi.fn(), vi.fn(() => { throw new Error("nope"); }));
    expect(canShareFile(file)).toBe(false);
  });

  it("shares the file and reports a closed sheet as cancelled, other failures as errors", async () => {
    const share = vi.fn().mockResolvedValue(undefined);
    setShare(share, vi.fn(() => true));
    await expect(shareFile(file, { title: "t", text: "x", url: "https://portfyl.com/" })).resolves.toBe("shared");
    expect(share).toHaveBeenCalledWith({ files: [file], title: "t", text: "x", url: "https://portfyl.com/" });

    setShare(vi.fn().mockRejectedValue(Object.assign(new Error("closed"), { name: "AbortError" })), vi.fn(() => true));
    await expect(shareFile(file, {})).resolves.toBe("cancelled");

    setShare(vi.fn().mockRejectedValue(new Error("broken")), vi.fn(() => true));
    await expect(shareFile(file, {})).rejects.toThrow("broken");
  });
});
