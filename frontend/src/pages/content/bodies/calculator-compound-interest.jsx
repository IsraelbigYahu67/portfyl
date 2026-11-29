import { useMemo, useState } from "react";
import { compoundInterest, LIMITS } from "../../../lib/calculators/compoundInterest";
import { parseDecimalEn, parseIntegerEn } from "../../../lib/calculators/parseEn";
import { czkEn, fieldTextEn, percentEn, yearsEn } from "../../../lib/calculators/formatEn";
import { CalcResult, Legend, NumberField, SelectField, useMounted } from "../calculators/ui";
import { CalcErrorEn } from "../calculators/uiEn";
import { SERIES_COLORS, StackedBarsChart } from "../calculators/charts";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// English version of kalkulacka-slozene-uroceni.jsx: the same pure calculation
// (lib/calculators/compoundInterest.js), the text localised, not translated word
// for word. Defaults make the prerendered worked example: CZK 100,000 at the
// start, CZK 5,000 a month, 20 years, 6% a year. They are an illustration, not a forecast.
const DEFAULTS = { initial: "100000", deposit: "5000", frequency: "monthly", years: "20", rate: fieldTextEn(6) };

const FREQUENCY_OPTIONS = [["monthly", "Monthly"], ["quarterly", "Quarterly"], ["yearly", "Yearly"]];
const FREQUENCY_WORDS = { monthly: "monthly", quarterly: "quarterly", yearly: "yearly" };

const ERRORS = {
  initial: "The starting amount must be a number from 0 to 1,000,000,000 CZK, for example 100000.",
  deposit: "The regular deposit must be a number from 0 to 1,000,000,000 CZK, for example 5000.",
  years: `The number of years must be a whole number from 1 to ${LIMITS.maxYears}.`,
  return: "The yearly return must be a number from −50 to 50%, for example 6 or 6.5.",
  frequency: "Choose how often you deposit.",
  nothing_invested: "Enter a starting amount or a regular deposit greater than zero.",
};

const INVALID_FIELDS = {
  initial: ["initial"], deposit: ["deposit"], years: ["years"], return: ["rate"], nothing_invested: ["initial", "deposit"],
};

export default function CalculatorCompoundInterest() {
  const mounted = useMounted();
  const track = useCalculatorUsed("compound-interest", "en");
  const [values, setValues] = useState(DEFAULTS);
  const change = (name) => (value) => {
    track();
    setValues((current) => ({ ...current, [name]: value }));
  };

  const input = useMemo(() => ({
    initial: parseDecimalEn(values.initial),
    deposit: parseDecimalEn(values.deposit),
    frequency: values.frequency,
    years: parseIntegerEn(values.years),
    annualReturnPct: parseDecimalEn(values.rate),
  }), [values]);
  const result = useMemo(() => compoundInterest(input), [input]);
  const invalid = result.ok ? [] : INVALID_FIELDS[result.error] ?? [];
  const hasLoss = result.ok && result.rows.some((row) => row.balance < row.deposited);

  return (
    <>
      <p>
        Compound interest means that the return you earn is added to your balance and then earns a return of its own, so your money grows faster
        and faster. Enter a starting amount, a regular deposit, the number of years and a yearly return of your choice, and the calculator shows how
        much you put in and how much of the final amount is return. All amounts are in Czech koruna (CZK). Nothing is sent to a server and you do
        not need to sign up.
      </p>

      <h2>Work out how your deposits grow</h2>
      <form className="calc-form" onSubmit={(event) => event.preventDefault()} noValidate aria-label="Compound interest calculator">
        <NumberField label="Starting amount (CZK)" value={values.initial} onChange={change("initial")} readOnly={!mounted} invalid={invalid.includes("initial")} />
        <NumberField label="Regular deposit (CZK)" value={values.deposit} onChange={change("deposit")} readOnly={!mounted} invalid={invalid.includes("deposit")} />
        <SelectField label="How often you deposit" value={values.frequency} onChange={change("frequency")} options={FREQUENCY_OPTIONS} disabled={!mounted} />
        <NumberField label="Number of years" value={values.years} onChange={change("years")} readOnly={!mounted} invalid={invalid.includes("years")} inputMode="numeric" maxLength={2} />
        <NumberField
          label="Expected yearly return (%)"
          hint="The average return you assume for the calculation. It is an assumption, not a forecast. Use a dot for decimals."
          value={values.rate}
          onChange={change("rate")}
          readOnly={!mounted}
          invalid={invalid.includes("rate")}
          maxLength={6}
        />
      </form>

      {result.ok ? (
        <>
          <CalcResult
            figure={czkEn(result.finalValue)}
            text={
              `With a starting amount of ${czkEn(input.initial)} and a ${FREQUENCY_WORDS[input.frequency]} deposit of ${czkEn(input.deposit)} at a yearly return of ${percentEn(input.annualReturnPct, 1)}, `
              + `you would have ${czkEn(result.finalValue)} after ${yearsEn(input.years)}. Your deposits add up to ${czkEn(result.totalDeposited)} `
              + `and the return is ${czkEn(result.totalInterest)}, which is ${percentEn(result.finalValue === 0 ? 0 : (result.totalInterest / result.finalValue) * 100, 0)} of the final amount.`
            }
          />

          <StackedBarsChart
            rows={result.rows}
            title={`Value of your deposits at the end of each of ${input.years} years, split into deposits and return`}
            caption={`Each bar is one year, from year 1 to year ${input.years}. The tallest bar is ${czkEn(result.finalValue)}. The exact figures are in the table.`}
          />
          <Legend items={[
            { label: "Your deposits", color: SERIES_COLORS[0] },
            { label: "Return", color: SERIES_COLORS[1] },
            ...(hasLoss ? [{ label: "Loss compared with deposits", dashed: true }] : []),
          ]} />

          <table className="calc-table">
            <caption>Year by year (values at the end of the year)</caption>
            <thead>
              <tr><th scope="col">Year</th><th scope="col">Total deposited</th><th scope="col">Total return</th><th scope="col">Value</th></tr>
            </thead>
            <tbody>
              {result.rows.map((row) => (
                <tr key={row.year}>
                  <th scope="row">{row.year}</th>
                  <td>{czkEn(row.deposited)}</td>
                  <td>{czkEn(row.interest)}</td>
                  <td>{czkEn(row.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <CalcErrorEn>{ERRORS[result.error]}</CalcErrorEn>
      )}

      <h2>How compound interest is calculated</h2>
      <p>
        The yearly return is first converted into a return for one period. With monthly deposits that is <code>(1 + r)^(1/12) − 1</code>, where <code>r</code> is
        the yearly return as a decimal (6% is 0.06). This way, money you leave untouched for a whole year grows by exactly the 6% you entered. With
        quarterly deposits a quarter replaces the twelfth, and with yearly deposits the whole year is used.
      </p>
      <p>
        In every period the balance then changes by the formula <code>new balance = old balance × (1 + return for the period) + deposit</code>. The
        deposit is added at the end of the period, so it does not earn a return in that period. With a return of zero, the result is simply the sum of
        all deposits.
      </p>

      <h2>What this calculator leaves out</h2>
      <ul>
        <li>
          <strong>Ups and downs in returns.</strong> The return here is a fixed average. Real returns on stocks and ETFs change from year to year, are sometimes
          negative, and the order of good and bad years affects the result. The return you enter promises nothing.
        </li>
        <li>
          <strong>Fees and taxes.</strong> The result is before fees and before taxes. The <a href="/en/calculators/fee-impact/">fee impact calculator</a> shows
          how fees add up over decades.
        </li>
        <li>
          <strong>Inflation.</strong> An amount twenty years from now will buy less than the same amount today.
        </li>
      </ul>

      <h2>What next</h2>
      <p>
        Once you have real deposits and an account value, work out your actual yearly return in the <a href="/en/calculators/xirr/">XIRR calculator</a>. Portfyl
        does calculations like these straight from your own trades, with allocation and dividends in one place: <a href="/en/#funkce">try the live examples</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "How we calculate" here instead of the landing. */}
    </>
  );
}
