// XIRR: the yearly rate r that makes the dated cash flows add up to zero,
//
//     sum( amount_i / (1 + r) ^ ((date_i - date_first) / 365) ) = 0
//
// the same definition a spreadsheet uses (actual days / 365). It is solved
// numerically: a coarse scan for the first sign change, then bisection.
//
// An answer is only ever a number when one exists. Flows that never change
// sign (only money in, or only money out), a single day, or an unparsable row
// give an error code, never a rate.

import { parseDecimal } from "./parse";

const DAY_MS = 86_400_000;
const MIN_YEAR = 1990;
const MAX_YEAR = 2100;

const fail = (error) => ({ ok: false, error });

// Whole days since 1970-01-01 for a real calendar date "YYYY-MM-DD", else null.
// Built from the components in UTC, so no time zone or daylight saving can move it.
export function dayNumber(iso) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(typeof iso === "string" ? iso : "");
  if (!match) return null;
  const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
  if (year < MIN_YEAR || year > MAX_YEAR) return null;
  const time = Date.UTC(year, month - 1, day);
  const check = new Date(time);
  if (check.getUTCFullYear() !== year || check.getUTCMonth() !== month - 1 || check.getUTCDate() !== day) return null;
  return time / DAY_MS;
}

// Rates to look at, from nearly -100 % up to a million times the money per year.
const SCAN = [-0.9999, -0.999, -0.99, -0.95, -0.9, -0.75, -0.5, -0.3, -0.2, -0.1, -0.05, 0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1, 2, 5, 10, 100, 1000, 100000, 1000000];

/**
 * @param {Array<{ date: string, amount: number }>} cashflows money out of your pocket is negative,
 *        money back (and the final value) positive
 * @returns {{ ok: true, rate: number, ratePct: number, spanDays: number, shortPeriod: boolean }
 *          | { ok: false, error: "too_few"|"invalid_date"|"invalid_amount"|"no_sign_change"|"no_time_span"|"no_convergence" }}
 */
export function xirr(cashflows) {
  if (!Array.isArray(cashflows) || cashflows.length < 2) return fail("too_few");
  const flows = [];
  for (const flow of cashflows) {
    const day = dayNumber(flow?.date);
    if (day === null) return fail("invalid_date");
    if (typeof flow.amount !== "number" || !Number.isFinite(flow.amount)) return fail("invalid_amount");
    flows.push({ day, amount: flow.amount });
  }
  if (!flows.some((flow) => flow.amount > 0) || !flows.some((flow) => flow.amount < 0)) return fail("no_sign_change");

  const first = Math.min(...flows.map((flow) => flow.day));
  const last = Math.max(...flows.map((flow) => flow.day));
  if (first === last) return fail("no_time_span");
  const dated = flows.map((flow) => ({ years: (flow.day - first) / 365, amount: flow.amount }));

  const value = (rate) => dated.reduce((sum, flow) => sum + flow.amount / (1 + rate) ** flow.years, 0);

  let low = null;
  let high = null;
  let previous = null;
  for (const rate of SCAN) {
    const current = value(rate);
    if (!Number.isFinite(current)) { previous = null; continue; }
    if (current === 0) { low = rate; high = rate; break; }
    if (previous && Math.sign(previous.value) !== Math.sign(current)) { low = previous.rate; high = rate; break; }
    previous = { rate, value: current };
  }
  if (low === null) return fail("no_convergence");

  let rate = low;
  if (low !== high) {
    let lowValue = value(low);
    for (let step = 0; step < 300 && high - low > 1e-13; step += 1) {
      const middle = (low + high) / 2;
      const middleValue = value(middle);
      if (middleValue === 0) { low = middle; high = middle; break; }
      if (Math.sign(middleValue) === Math.sign(lowValue)) { low = middle; lowValue = middleValue; } else { high = middle; }
    }
    rate = (low + high) / 2;
  }
  const spanDays = last - first;
  return { ok: true, rate, ratePct: rate * 100, spanDays, shortPeriod: spanDays < 365 };
}

/**
 * Turns the rows of the form into deposits. A row with neither date nor amount is an empty row and
 * is skipped; a row with one of them, a date that is not real, or an amount that is not a non-zero
 * number is reported by its 1-based position and left out.
 * @param {Array<{ date?: string, amount?: string }>} rows
 * @returns {{ deposits: Array<{ date: string, amount: number }>, invalidRows: number[] }}
 */
export function readDepositRows(rows) {
  const deposits = [];
  const invalidRows = [];
  rows.forEach((row, index) => {
    const date = String(row?.date ?? "").trim();
    const text = String(row?.amount ?? "").trim();
    if (!date && !text) return;
    const amount = parseDecimal(text);
    if (dayNumber(date) === null || !Number.isFinite(amount) || amount === 0) {
      invalidRows.push(index + 1);
      return;
    }
    deposits.push({ date, amount });
  });
  return { deposits, invalidRows };
}

/**
 * XIRR from what a person actually knows: their deposits and what the account is
 * worth on one day.
 * @param {{ deposits: Array<{ date: string, amount: number }>, endDate: string, endValue: number }} input
 *        a positive deposit amount is money you put in, a negative one money you took out
 * @returns {ReturnType<typeof xirr> & { totalIn?: number, totalOut?: number, profit?: number }
 *          | { ok: false, error: "no_deposits"|"end_value"|"end_before_deposit" }}
 */
export function xirrFromDeposits({ deposits, endDate, endValue }) {
  if (!Array.isArray(deposits) || deposits.length === 0) return fail("no_deposits");
  const endDay = dayNumber(endDate);
  if (endDay === null) return fail("invalid_date");
  if (typeof endValue !== "number" || !Number.isFinite(endValue) || endValue <= 0) return fail("end_value");
  for (const deposit of deposits) {
    const day = dayNumber(deposit?.date);
    if (day === null) return fail("invalid_date");
    if (day > endDay) return fail("end_before_deposit");
  }
  const result = xirr([
    ...deposits.map((deposit) => ({ date: deposit.date, amount: -deposit.amount })),
    { date: endDate, amount: endValue },
  ]);
  if (!result.ok) return result;
  const totalIn = deposits.reduce((sum, deposit) => sum + Math.max(deposit.amount, 0), 0);
  const totalOut = deposits.reduce((sum, deposit) => sum + Math.max(-deposit.amount, 0), 0);
  return { ...result, totalIn, totalOut, profit: endValue + totalOut - totalIn };
}
