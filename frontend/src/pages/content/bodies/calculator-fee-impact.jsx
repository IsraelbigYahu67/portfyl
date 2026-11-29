import { useMemo, useState } from "react";
import { feeImpact, FEE_LIMITS } from "../../../lib/calculators/feeImpact";
import { parseDecimalEn, parseIntegerEn } from "../../../lib/calculators/parseEn";
import { czkEn, fieldTextEn, percentEn, yearsEn } from "../../../lib/calculators/formatEn";
import { CalcResult, Legend, NumberField, useMounted } from "../calculators/ui";
import { CalcErrorEn } from "../calculators/uiEn";
import { SERIES_COLORS, TwoLinesChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// English version of kalkulacka-dopad-poplatku.jsx: the same pure calculation
// (lib/calculators/feeImpact.js), the text localised. The worked example in the
// prerendered HTML: CZK 100,000 at the start, CZK 5,000 a month, 20 years, 6%
// a year before costs. The fee values are an illustration of typical sizes,
// not any provider's price list.
const DEFAULTS = {
  initial: "100000", deposit: "5000", years: "20", gross: fieldTextEn(6), ter: fieldTextEn(0.4), platform: fieldTextEn(0.2), fx: fieldTextEn(0.15),
};

const ERRORS = {
  initial: "The starting amount must be a number from 0 to 1,000,000,000 CZK, for example 100000.",
  deposit: "The monthly deposit must be a number from 0 to 1,000,000,000 CZK, for example 5000.",
  years: `The number of years must be a whole number from 1 to ${FEE_LIMITS.maxYears}.`,
  return: "The return before fees must be a number from −50 to 50%, for example 6 or 6.5.",
  ter: "The fund fee (TER) must be a number from 0 to 10%, for example 0.2.",
  platform: "The yearly platform fee must be a number from 0 to 10%, for example 0.25.",
  fx: "The currency conversion fee must be a number from 0 to 10%, for example 0.15.",
  nothing_invested: "Enter a starting amount or a monthly deposit greater than zero.",
};

const INVALID_FIELDS = {
  initial: ["initial"], deposit: ["deposit"], years: ["years"], return: ["gross"], ter: ["ter"], platform: ["platform"], fx: ["fx"],
  nothing_invested: ["initial", "deposit"],
};

export default function CalculatorFeeImpact() {
  const mounted = useMounted();
  const track = useCalculatorUsed("fee-impact", "en");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    initial: parseDecimalEn(values.initial),
    monthlyDeposit: parseDecimalEn(values.deposit),
    years: parseIntegerEn(values.years),
    grossReturnPct: parseDecimalEn(values.gross),
    terPct: parseDecimalEn(values.ter),
    platformFeePct: parseDecimalEn(values.platform),
    fxFeePct: parseDecimalEn(values.fx),
  }), [values]);
  const result = useMemo(() => feeImpact(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const field = (name, label, extra = {}) => (
    <NumberField label={label} value={values[name]} onChange={change(name)} readOnly={!mounted} invalid={invalid.includes(name)} {...extra} />
  );

  return (
    <>
      <p>
        Investment fees look tiny in any single year, but they are charged on your whole balance year after year, and they also take away the return that
        money would otherwise have earned. Enter how much you invest and the fees you pay or are considering. The calculator compares two paths with the
        same deposits: one without fees and one with them. All amounts are in Czech koruna (CZK). Nothing is sent to a server and you do not need to sign up.
      </p>

      <h2>Work out the impact of fees</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Investment fee impact calculator">
        {field("initial", "Starting amount (CZK)")}
        {field("deposit", "Deposit every month (CZK)")}
        {field("years", "Number of years", { inputMode: "numeric", maxLength: 2 })}
        {field("gross", "Yearly return before fees (%)", { hint: "An assumption for the calculation, not a forecast. Use a dot for decimals.", maxLength: 6 })}
        {field("ter", "Fund fee (TER) per year (%)", { hint: "The total expense ratio of an ETF or fund. You can find it in its key information document.", maxLength: 6 })}
        {field("platform", "Platform fee per year (%)", { hint: "Account or custody fee as a percentage of your assets. Enter 0 if there is no such fee.", maxLength: 6 })}
        {field("fx", "Currency conversion fee (%)", { hint: "Taken from every deposit that is converted into another currency. Enter 0 if you convert nothing.", maxLength: 6 })}
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={czkEn(result.lost)}
            text={
              `With a return of ${percentEn(input.grossReturnPct, 1)} a year before fees and deposits of ${czkEn(input.monthlyDeposit)} a month after a starting amount of ${czkEn(input.initial)}, `
              + `you would have ${czkEn(result.finalWithoutFees)} after ${yearsEn(input.years)} without fees. With the fees you entered it is ${czkEn(result.finalWithFees)}. `
              + `So fees, together with the return they would otherwise have earned, cost you ${czkEn(result.lost)}, or ${percentEn(result.lostPct, 1)} of the value without fees. `
              + `The amount you put in is ${czkEn(result.invested)} in both cases.`
            }
          />

          <TwoLinesChart
            points={result.points}
            keys={["withoutFees", "withFees"]}
            title={`Value of the investment over the years: without fees and with fees, from year 0 to year ${input.years}`}
            caption={`Two lines from the start to year ${input.years}. At the end the gap between them is ${czkEn(result.lost)}. The exact figures are in the table.`}
          />
          <Legend items={[
            { label: "Without fees", color: SERIES_COLORS[0] },
            { label: "With fees", color: SERIES_COLORS[1] },
          ]} />

          <table className="calc-table">
            <caption>Year by year (values at the end of the year)</caption>
            <thead>
              <tr><th scope="col">Year</th><th scope="col">Without fees</th><th scope="col">With fees</th><th scope="col">Difference</th></tr>
            </thead>
            <tbody>
              {result.points.slice(1).map((point) => (
                <tr key={point.year}>
                  <th scope="row">{point.year}</th>
                  <td>{czkEn(point.withoutFees)}</td>
                  <td>{czkEn(point.withFees)}</td>
                  <td>{czkEn(point.lost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcErrorEn>{ERRORS[result.error]}</CalcErrorEn>
      )}

      <h2>How the impact of fees is calculated</h2>
      <p>
        Both paths have the same deposits and the same return before fees. The path with fees has two extra effects. First, the yearly return is reduced by
        the fund fee and the platform fee: <code>return after fees = return before fees − TER − platform fee</code>. Second, the currency conversion fee is taken
        from the starting amount and from every monthly deposit, so only <code>deposit × (1 − conversion fee)</code> is invested.
      </p>
      <p>
        Both paths grow the same way as in the <a href="/en/calculators/compound-interest/">compound interest calculator</a>: the yearly return is converted into
        a monthly one and each deposit is added at the end of the month. The gap between the paths at the end is what the fees cost you. Because a fee is
        taken from a growing balance, over a long time the gap is far larger than the individual fees added up.
      </p>

      <h2>What this calculator leaves out</h2>
      <ul>
        <li>
          <strong>What is already in a fund's price.</strong> A fund takes its TER continuously out of its assets, so the return you see quoted for an ETF is
          already after it. Enter the return before TER in this calculator, otherwise the fee would be counted twice.
        </li>
        <li>
          <strong>Other costs.</strong> Trading fees, the currency conversion fee when you sell or withdraw, the spread between buying and selling prices, and
          taxes are not included. Always check the current fee schedule of your own broker for the real prices.
        </li>
        <li>
          <strong>Ups and downs in returns.</strong> The return here is a fixed average. Real returns change from year to year and the value you enter is
          not a forecast.
        </li>
      </ul>

      <h2>What next</h2>
      <p>
        You can see how deposits grow without fees in the <a href="/en/calculators/compound-interest/">compound interest calculator</a>, and the actual yearly
        return on your deposits in the <a href="/en/calculators/xirr/">XIRR calculator</a>. Portfyl calculates performance and dividends from your real
        trades: <a href="/en/#funkce">try the live examples</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "How we calculate" here instead of the landing. */}
    </>
  );
}
