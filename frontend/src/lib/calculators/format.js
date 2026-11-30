// Czech number text for the calculators, built on the app's own spaced number
// helpers (lib/format.js). Written without Intl so the build-time prerender and
// the browser produce the same characters.
import { formatNumberSpaced } from "../format";

const NBSP = " ";

// Whole crowns: "2 456 789 Kč". Rounds half away from zero like a person would.
export function czk(value) {
  if (!Number.isFinite(value)) return "—";
  const rounded = Math.round(Math.abs(value)) * Math.sign(value);
  return `${formatNumberSpaced(rounded === 0 ? 0 : rounded, 0)}${NBSP}Kč`;
}

// "7,25 %" with a decimal comma and a non-breaking space before the sign.
export function percent(value, digits = 2) {
  if (!Number.isFinite(value)) return "—";
  const factor = 10 ** digits;
  const rounded = Math.round(Math.abs(value) * factor) / factor * Math.sign(value);
  return `${formatNumberSpaced(rounded === 0 ? 0 : rounded, digits)}${NBSP}%`;
}

// "15. 1. 2022" from "2022-01-15"; the input is validated by the caller.
export function czechDate(iso) {
  const [year, month, day] = String(iso).split("-").map(Number);
  return `${day}.${NBSP}${month}.${NBSP}${year}`;
}

// "1 rok", "3 roky", "20 let": the Czech plural of a whole number of years.
export function czechYears(years) {
  const word = years === 1 ? "rok" : years >= 2 && years <= 4 ? "roky" : "let";
  return `${years}${NBSP}${word}`;
}

// A plain number for an input field's default text: 100000 -> "100000" and
// 0.2 -> "0,2" (decimal comma, no grouping, so it is easy to edit).
export function fieldText(value) {
  return String(value).replace(".", ",");
}
