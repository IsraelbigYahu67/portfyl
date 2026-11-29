// Reading what a visitor typed into a calculator field. Pure and
// deterministic: no Intl, no locale of the browser, so the prerendered page and
// the hydrated page always agree.

// "1 000,5", "1000.5", "-3" and "+7" are numbers; "", "abc", "1,2,3" and "1.000,5"
// (a dot as thousands separator next to a decimal comma) are not. A single dot
// is always a decimal point. Returns NaN when the text is not one number.
export function parseDecimal(text) {
  if (typeof text === "number") return Number.isFinite(text) ? text : NaN;
  if (typeof text !== "string") return NaN;
  const cleaned = text.replace(/[\s  ]/g, "").replace(",", ".");
  if (!/^[+-]?(\d+\.?\d*|\.\d+)$/.test(cleaned)) return NaN;
  return Number(cleaned);
}

// A whole number of years (or any integer count), NaN otherwise.
export function parseInteger(text) {
  const value = parseDecimal(text);
  return Number.isInteger(value) ? value : NaN;
}
