// How much capital a monthly spending needs, and how a portfolio holds up while
// that spending is withdrawn. A MODEL with the assumptions below, not a
// forecast and not a recommended withdrawal rate: the visitor chooses every
// number, the page says so.
//
// Model (the page explains it in words):
//   - required capital = yearly spending in today's crowns / withdrawal rate
//     (12 * monthly spending / (rate / 100)), so 40 000 Kč a month at 4 % is
//     12 000 000 Kč;
//   - the portfolio starts with exactly that capital;
//   - at the START of year t the yearly spending is taken out, and it grows
//     with inflation: W_t = 12 * monthly * (1 + inflation)^(t - 1), so year 1
//     is in today's crowns;
//   - what is left then grows by the yearly return r (an effective rate):
//     B_t = (B_(t-1) - W_t) * (1 + r);
//   - if the balance at the start of a year is smaller than that year's
//     withdrawal, the portfolio runs out in that year (it can no longer pay
//     the whole spending) and the balance is 0 from then on.
// Fees and any other costs are not part of it.

export const INCOME_LIMITS = Object.freeze({
  maxYears: 60,
  minReturnPct: -50,
  maxReturnPct: 50,
  minInflationPct: -10,
  maxInflationPct: 50,
  minRatePct: 0.1,
  maxRatePct: 20,
  maxMonthly: 100_000_000,
});

// Withdrawal rates shown next to each other in the "capital by withdrawal rate" table.
export const COMPARISON_RATES = Object.freeze([3, 3.5, 4, 5, 6]);

const fail = (error) => ({ ok: false, error });
const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

/** Capital needed for a monthly spending at a withdrawal rate (both in the same money). */
export function requiredCapital(monthlySpending, withdrawalRatePct) {
  return (monthlySpending * 12) / (withdrawalRatePct / 100);
}

/**
 * @param {{ monthlySpending: number, withdrawalRatePct: number, inflationPct: number,
 *           returnPct: number, years: number }} input
 * @returns {{ ok: true, requiredCapital: number, yearlySpending: number,
 *             rows: Array<{ year: number, withdrawal: number, balance: number }>,
 *             points: Array<{ year: number, balance: number }>,
 *             depletedInYear: number | null, endBalance: number, endBalanceToday: number,
 *             totalWithdrawn: number, capitalByRate: Array<{ ratePct: number, capital: number }> }
 *          | { ok: false, error: "spending"|"rate"|"inflation"|"return"|"years" }}
 * `rows` runs from year 1 up to the horizon, or up to the year the portfolio runs out
 * (that row holds the part of the withdrawal that could still be paid and balance 0).
 * `points` starts with year 0 (the starting capital) and always has `years + 1` entries.
 * `endBalanceToday` is the end balance deflated by inflation to today's crowns.
 */
export function portfolioIncome({ monthlySpending, withdrawalRatePct, inflationPct, returnPct, years }) {
  if (!inRange(monthlySpending, 0.01, INCOME_LIMITS.maxMonthly)) return fail("spending");
  if (!inRange(withdrawalRatePct, INCOME_LIMITS.minRatePct, INCOME_LIMITS.maxRatePct)) return fail("rate");
  if (!inRange(inflationPct, INCOME_LIMITS.minInflationPct, INCOME_LIMITS.maxInflationPct)) return fail("inflation");
  if (!inRange(returnPct, INCOME_LIMITS.minReturnPct, INCOME_LIMITS.maxReturnPct)) return fail("return");
  if (!Number.isInteger(years) || years < 1 || years > INCOME_LIMITS.maxYears) return fail("years");

  const capital = requiredCapital(monthlySpending, withdrawalRatePct);
  const growth = 1 + returnPct / 100;
  const inflation = 1 + inflationPct / 100;
  const yearlySpending = monthlySpending * 12;

  let balance = capital;
  let totalWithdrawn = 0;
  let depletedInYear = null;
  const rows = [];
  const points = [{ year: 0, balance: capital }];
  for (let year = 1; year <= years; year += 1) {
    const wanted = yearlySpending * inflation ** (year - 1);
    if (balance < wanted) {
      totalWithdrawn += balance;
      rows.push({ year, withdrawal: balance, balance: 0 });
      depletedInYear = year;
      balance = 0;
      break;
    }
    totalWithdrawn += wanted;
    balance = (balance - wanted) * growth;
    rows.push({ year, withdrawal: wanted, balance });
    points.push({ year, balance });
  }
  while (points.length <= years) points.push({ year: points.length, balance: 0 });

  const rates = [...new Set([...COMPARISON_RATES, withdrawalRatePct])].sort((a, b) => a - b);
  return {
    ok: true,
    requiredCapital: capital,
    yearlySpending,
    rows,
    points,
    depletedInYear,
    endBalance: balance,
    endBalanceToday: balance / inflation ** years,
    totalWithdrawn,
    capitalByRate: rates.map((ratePct) => ({ ratePct, capital: requiredCapital(monthlySpending, ratePct) })),
  };
}
