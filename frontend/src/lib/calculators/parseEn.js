// Reading what an English-speaking visitor typed into a calculator field. The
// shared parseDecimal (parse.js) is written for Czech: a comma is a decimal
// comma, so "100,000" would be read as 100. Here a comma between groups of
// three digits is a thousands separator, as English readers expect. A lone
// comma that is not such a group ("6,5") is still read as a decimal comma,
// because many readers of these pages live in Czechia and type that way.
// Pure and deterministic: no Intl, no browser locale.
import { parseDecimal } from "./parse";

const THOUSANDS_GROUPS = /^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$/;
const DECIMAL_COMMA = /^[+-]?\d+,\d+$/;

// Rewrites English number text into what parseDecimal reads: "1,000.5" and
// "1 000.5" become "1000.5", "6,5" becomes "6.5". Anything else is returned
// unchanged (spaces trimmed), so parseDecimal rejects it as it would any text.
export function normalizeEnglishNumber(text) {
  if (typeof text !== "string") return text;
  const compact = text.replace(/[\s  ]/g, "");
  if (THOUSANDS_GROUPS.test(compact)) return compact.replace(/,/g, "");
  if (DECIMAL_COMMA.test(compact)) return compact.replace(",", ".");
  return compact;
}

// A number, or NaN when the text is not one number.
export function parseDecimalEn(text) {
  return parseDecimal(normalizeEnglishNumber(text));
}

// A whole number (years, counts), NaN otherwise.
export function parseIntegerEn(text) {
  const value = parseDecimalEn(text);
  return Number.isInteger(value) ? value : NaN;
}
