// Compound interest with regular deposits, in one currency (the calculator
// shows crowns). Pure: numbers in, a result or an error code out; the page
// turns the code into Czech text.
//
// Model (the page explains it in words):
//   - the yearly return r is an effective rate: money left alone for twelve
//     months grows by exactly r, however often deposits are made;
//   - the return of one period is i = (1 + r)^(1/n) - 1, n = deposits per year;
//   - each period the balance first earns i, then the deposit is added (the
//     deposit is made at the END of the period): S_k = S_(k-1) * (1 + i) + D.
// Taxes, fees and inflation are not part of it.

export const FREQUENCIES = Object.freeze({ monthly: 12, quarterly: 4, yearly: 1 });

export const LIMITS = Object.freeze({
  maxYears: 60,
  minReturnPct: -50,
  maxReturnPct: 50,
  maxAmount: 1_000_000_000,
});

const fail = (error) => ({ ok: false, error });
const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

/**
 * @param {{ initial: number, deposit: number, frequency: keyof typeof FREQUENCIES,
 *           years: number, annualReturnPct: number }} input
 * @returns {{ ok: true, rows: Array<{ year: number, deposited: number, interest: number, balance: number }>,
 *             totalDeposited: number, finalValue: number, totalInterest: number }
 *          | { ok: false, error: "frequency"|"initial"|"deposit"|"years"|"return"|"nothing_invested" }}
 */
export function compoundInterest({ initial, deposit, frequency, years, annualReturnPct }) {
  const perYear = FREQUENCIES[frequency];
  if (!perYear) return fail("frequency");
  if (!inRange(initial, 0, LIMITS.maxAmount)) return fail("initial");
  if (!inRange(deposit, 0, LIMITS.maxAmount)) return fail("deposit");
  if (!Number.isInteger(years) || years < 1 || years > LIMITS.maxYears) return fail("years");
  if (!inRange(annualReturnPct, LIMITS.minReturnPct, LIMITS.maxReturnPct)) return fail("return");
  if (initial === 0 && deposit === 0) return fail("nothing_invested");

  const periodRate = (1 + annualReturnPct / 100) ** (1 / perYear) - 1;
  let balance = initial;
  let deposited = initial;
  const rows = [];
  for (let year = 1; year <= years; year += 1) {
    for (let period = 0; period < perYear; period += 1) {
      balance = balance * (1 + periodRate) + deposit;
      deposited += deposit;
    }
    rows.push({ year, deposited, interest: balance - deposited, balance });
  }
  return { ok: true, rows, totalDeposited: deposited, finalValue: balance, totalInterest: balance - deposited };
}
