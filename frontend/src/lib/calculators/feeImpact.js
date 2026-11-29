// What fees cost over time. Two paths are compared on the same deposits:
//   - without fees: the gross return, every crown invested;
//   - with fees: the gross return minus the yearly costs (fund TER plus the
//     platform's yearly fee, both in % of the money invested), and the currency
//     conversion fee taken from each deposit when it is converted.
// Monthly deposits are made at the END of each month. The yearly return is an
// effective rate (see compoundInterest.js). The conversion fee on selling and
// withdrawing, trading commissions and taxes are not part of it.

export const FEE_LIMITS = Object.freeze({
  maxYears: 60,
  minReturnPct: -50,
  maxReturnPct: 50,
  maxFeePct: 10,
  maxAmount: 1_000_000_000,
});

const fail = (error) => ({ ok: false, error });
const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

function grow({ initial, deposit, years, annualRate }) {
  const monthlyRate = (1 + annualRate) ** (1 / 12) - 1;
  let balance = initial;
  const yearEnd = [initial];
  for (let year = 1; year <= years; year += 1) {
    for (let month = 0; month < 12; month += 1) balance = balance * (1 + monthlyRate) + deposit;
    yearEnd.push(balance);
  }
  return yearEnd;
}

/**
 * @param {{ initial: number, monthlyDeposit: number, years: number, grossReturnPct: number,
 *           terPct: number, platformFeePct: number, fxFeePct: number }} input
 * @returns {{ ok: true, points: Array<{ year: number, invested: number, withoutFees: number, withFees: number, lost: number }>,
 *             invested: number, finalWithoutFees: number, finalWithFees: number, lost: number, lostPct: number,
 *             netReturnPct: number }
 *          | { ok: false, error: "initial"|"deposit"|"years"|"return"|"ter"|"platform"|"fx"|"nothing_invested" }}
 * `points` starts with year 0; `lostPct` is the loss as a share of the value without fees.
 */
export function feeImpact({ initial, monthlyDeposit, years, grossReturnPct, terPct, platformFeePct, fxFeePct }) {
  if (!inRange(initial, 0, FEE_LIMITS.maxAmount)) return fail("initial");
  if (!inRange(monthlyDeposit, 0, FEE_LIMITS.maxAmount)) return fail("deposit");
  if (!Number.isInteger(years) || years < 1 || years > FEE_LIMITS.maxYears) return fail("years");
  if (!inRange(grossReturnPct, FEE_LIMITS.minReturnPct, FEE_LIMITS.maxReturnPct)) return fail("return");
  if (!inRange(terPct, 0, FEE_LIMITS.maxFeePct)) return fail("ter");
  if (!inRange(platformFeePct, 0, FEE_LIMITS.maxFeePct)) return fail("platform");
  if (!inRange(fxFeePct, 0, FEE_LIMITS.maxFeePct)) return fail("fx");
  if (initial === 0 && monthlyDeposit === 0) return fail("nothing_invested");

  const netReturnPct = grossReturnPct - terPct - platformFeePct;
  const kept = 1 - fxFeePct / 100;
  const without = grow({ initial, deposit: monthlyDeposit, years, annualRate: grossReturnPct / 100 });
  const withFees = grow({ initial: initial * kept, deposit: monthlyDeposit * kept, years, annualRate: netReturnPct / 100 });

  const points = without.map((value, year) => ({
    year,
    invested: initial + monthlyDeposit * 12 * year,
    withoutFees: value,
    withFees: withFees[year],
    lost: value - withFees[year],
  }));
  const last = points[points.length - 1];
  return {
    ok: true,
    points,
    invested: last.invested,
    finalWithoutFees: last.withoutFees,
    finalWithFees: last.withFees,
    lost: last.lost,
    lostPct: last.withoutFees === 0 ? 0 : (last.lost / last.withoutFees) * 100,
    netReturnPct,
  };
}
