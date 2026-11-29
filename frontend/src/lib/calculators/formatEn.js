// English number text for the calculators (the /en/calculators/ pages), the
// counterpart of format.js. Amounts stay in Czech koruna: the calculators are
// built on crowns, and the page text says so. Written without Intl so the
// build-time prerender and the browser produce the same characters.

const NBSP = " ";
const MINUS = "−";

// "2456789" -> "2,456,789".
const group = (digits) => digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");

function plainNumber(value, digits) {
  const [intPart, fracPart] = Math.abs(value).toFixed(digits).split(".");
  return fracPart != null ? `${group(intPart)}.${fracPart}` : group(intPart);
}

// Whole crowns: "CZK 2,456,789" (a negative one: "−CZK 1,234"). Rounds half
// away from zero like a person would.
export function czkEn(value) {
  if (!Number.isFinite(value)) return "—";
  const rounded = Math.round(Math.abs(value)) * Math.sign(value);
  const negative = rounded < 0;
  return `${negative ? MINUS : ""}CZK${NBSP}${plainNumber(rounded, 0)}`;
}

// "7.25%" with a decimal point and no space before the sign.
export function percentEn(value, digits = 2) {
  if (!Number.isFinite(value)) return "—";
  const factor = 10 ** digits;
  const rounded = (Math.round(Math.abs(value) * factor) / factor) * Math.sign(value);
  const negative = rounded < 0;
  return `${negative ? MINUS : ""}${plainNumber(rounded, digits)}%`;
}

// "1 year", "20 years".
export function yearsEn(years) {
  return `${years}${NBSP}${years === 1 ? "year" : "years"}`;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// "15 Jan 2022" from "2022-01-15"; the input is validated by the caller.
export function englishDate(iso) {
  const [year, month, day] = String(iso).split("-").map(Number);
  return `${day}${NBSP}${MONTHS[month - 1]}${NBSP}${year}`;
}

// A plain number for an input field's default text: 0.2 -> "0.2" (decimal
// point, no grouping, so it is easy to edit).
export function fieldTextEn(value) {
  return String(value);
}
