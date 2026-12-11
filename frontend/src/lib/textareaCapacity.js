import { useLayoutEffect } from "react";

// A textarea that may be dragged taller, but only as tall as `maxChars`
// characters of ordinary text need, plus 10 % of room. The height is measured,
// not guessed: a hidden copy of the textarea (same width, font, padding and
// border) is filled with a sample of that many characters and its height read
// back. It is re-measured when the width changes (phone rotated, window
// resized). Longer or wider-lettered text still fits: the box scrolls inside.

const HEADROOM = 1.1;

// Mixed-case Czech/English prose with spaces, digits and punctuation, so the
// average letter width and word wrapping look like a real message.
const SAMPLE =
  "Po importu se mi nezobrazila jedna transakce z Trading 212, i když v souboru byla. " +
  "After I opened the Dividends page the totals were different from the Dashboard (about 120 EUR). ";

export function sampleText(length) {
  return SAMPLE.repeat(Math.ceil(length / SAMPLE.length)).slice(0, length);
}

// Max height in px for `el` so that `maxChars` characters fit with headroom, or
// null when it cannot be measured (no layout, e.g. jsdom or a hidden element).
export function capacityHeight(el, maxChars) {
  const width = el.getBoundingClientRect().width;
  if (!width) return null;
  const cs = getComputedStyle(el);
  const mirror = document.createElement("div");
  const copy = [
    "boxSizing", "fontFamily", "fontSize", "fontStyle", "fontWeight", "letterSpacing", "lineHeight",
    "paddingTop", "paddingBottom", "paddingLeft", "paddingRight",
    "borderTopWidth", "borderBottomWidth", "borderLeftWidth", "borderRightWidth",
    "wordSpacing", "textIndent", "tabSize",
  ];
  for (const prop of copy) mirror.style[prop] = cs[prop];
  Object.assign(mirror.style, {
    position: "absolute",
    visibility: "hidden",
    pointerEvents: "none",
    left: "-9999px",
    top: "0",
    width: `${width}px`,
    height: "auto",
    whiteSpace: "pre-wrap",
    overflowWrap: "break-word",
  });
  mirror.textContent = sampleText(maxChars);
  document.body.appendChild(mirror);
  const measured = mirror.offsetHeight;
  mirror.remove();
  if (!measured) return null;

  let height = Math.ceil(measured * HEADROOM);
  if (cs.boxSizing !== "border-box") {
    // max-height then limits the content box, so leave out padding and border.
    const extra = ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth"]
      .reduce((sum, prop) => sum + (parseFloat(cs[prop]) || 0), 0);
    height -= extra;
  }
  return height;
}

// Keeps `ref`'s textarea max-height at the capacity of `maxChars` characters.
export function useCapacityMaxHeight(ref, maxChars) {
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    let lastWidth = 0;
    const apply = () => {
      const width = el.getBoundingClientRect().width;
      if (width === lastWidth) return;
      const height = capacityHeight(el, maxChars);
      if (height == null) return;
      lastWidth = width;
      el.style.maxHeight = `${height}px`;
    };
    apply();
    const observer = typeof ResizeObserver === "function" ? new ResizeObserver(apply) : null;
    observer?.observe(el);
    // The web font may arrive after the first measurement.
    let cancelled = false;
    document.fonts?.ready?.then(() => {
      if (cancelled) return;
      lastWidth = 0;
      apply();
    });
    return () => {
      cancelled = true;
      observer?.disconnect();
    };
  }, [ref, maxChars]);
}
