import { useMemo, useRef, useState } from "react";
import { readDepositRows, xirrFromDeposits } from "../../../lib/calculators/xirr";
import { normalizeEnglishNumber, parseDecimalEn } from "../../../lib/calculators/parseEn";
import { czkEn, englishDate, percentEn } from "../../../lib/calculators/formatEn";
import { CalcResult, DateField, NumberField, useMounted } from "../calculators/ui";
import { CalcErrorEn } from "../calculators/uiEn";
import useCalculatorUsed from "../calculators/useCalculatorUsed";

// English version of kalkulacka-xirr.jsx: the same pure calculation
// (lib/calculators/xirr.js), the text localised. The worked example in the
// prerendered HTML: four made-up deposits and a made-up value of the account on
// one day. Fixed dates, so the server and the browser always render the same page.
const DEFAULT_ROWS = [
  { id: 1, date: "2022-01-17", amount: "100000" },
  { id: 2, date: "2022-07-15", amount: "20000" },
  { id: 3, date: "2023-03-14", amount: "30000" },
  { id: 4, date: "2024-02-12", amount: "25000" },
];
const DEFAULT_END = { date: "2026-11-02", value: "230000" };
const MAX_ROWS = 40;

const ERRORS = {
  no_deposits: "Enter at least one deposit with a date and an amount.",
  invalid_date: "Check the dates: they must be real dates between the years 1990 and 2100.",
  invalid_amount: "Check the amounts: they must be numbers.",
  too_few: "Enter at least one deposit and the value of the account.",
  end_value: "The account value must be greater than zero. If you lost all the money you put in, the return is −100%.",
  end_before_deposit: "The date of the account value cannot be earlier than the latest deposit.",
  no_sign_change: "The yearly return cannot be determined when the money only flows in one direction. We need deposits (money in) and a positive account value (money out). Check whether all the deposits were entered as negative.",
  no_time_span: "All the entries have the same date, so the yearly return cannot be determined. Add a deposit from an earlier date.",
  no_convergence: "The yearly return could not be found reliably for these numbers. Check the amounts and the dates.",
};

export default function CalculatorXirr() {
  const mounted = useMounted();
  const track = useCalculatorUsed("xirr", "en");
  const nextId = useRef(DEFAULT_ROWS.length + 1);
  const [rows, setRows] = useState(DEFAULT_ROWS);
  const [end, setEnd] = useState(DEFAULT_END);

  const changeRow = (id, name) => (value) => {
    track();
    setRows((current) => current.map((row) => (row.id === id ? { ...row, [name]: value } : row)));
  };
  const changeEnd = (name) => (value) => {
    track();
    setEnd((current) => ({ ...current, [name]: value }));
  };
  const addRow = () => {
    track();
    setRows((current) => (current.length >= MAX_ROWS ? current : [...current, { id: nextId.current++, date: "", amount: "" }]));
  };
  const removeRow = (id) => {
    track();
    setRows((current) => (current.length > 1 ? current.filter((row) => row.id !== id) : current));
  };

  // The shared reader understands Czech number text, so the English amounts
  // ("20,000") are rewritten to the plain form it reads before it sees them.
  const { deposits, invalidRows } = useMemo(
    () => readDepositRows(rows.map((row) => ({ ...row, amount: normalizeEnglishNumber(row.amount) }))),
    [rows],
  );
  const endValue = parseDecimalEn(end.value);
  const result = useMemo(
    () => (invalidRows.length > 0 ? null : xirrFromDeposits({ deposits, endDate: end.date, endValue })),
    [invalidRows, deposits, end.date, endValue],
  );
  // Deposits are checked row by row above, so these three can only concern the end date and value.
  const endInvalid = Boolean(result && !result.ok && ["end_value", "end_before_deposit", "invalid_date"].includes(result.error));

  return (
    <>
      <p>
        XIRR is a yearly return that takes into account exactly when you put your money in. It is useful when you invested gradually and a plain ratio
        of profit to deposits is not enough. Enter the dates and amounts of your deposits and the value of your account on one day, and the calculator works
        out what yearly return the same deposits would have had to earn to grow to that value. All amounts are in Czech koruna (CZK). Nothing is sent to a
        server and you do not need to sign up.
      </p>

      <h2>Enter your deposits and the account value</h2>
      <form className="calc-form calc-form-single" onSubmit={(event) => event.preventDefault()} noValidate aria-label="XIRR calculator">
        <ul className="calc-rows">
          {rows.map((row, index) => (
            <li key={row.id} className="calc-row">
              <DateField label={`Date (deposit ${index + 1})`} value={row.date} onChange={changeRow(row.id, "date")} readOnly={!mounted} invalid={invalidRows.includes(index + 1)} />
              <NumberField label={`Amount (deposit ${index + 1}, CZK)`} value={row.amount} onChange={changeRow(row.id, "amount")} readOnly={!mounted} invalid={invalidRows.includes(index + 1)} />
              <button type="button" className="calc-button" onClick={() => removeRow(row.id)} disabled={!mounted || rows.length <= 1} aria-label={`Remove deposit ${index + 1}`}>
                Remove
              </button>
            </li>
          ))}
        </ul>
        <div className="calc-actions">
          <button type="button" className="calc-button" onClick={addRow} disabled={!mounted || rows.length >= MAX_ROWS}>Add a deposit</button>
        </div>
        <p className="calc-hint">A positive amount is a deposit, a negative one a withdrawal (for example a dividend that you paid out and did not reinvest).</p>
        <div className="calc-row calc-row-end">
          <DateField label="Date of the account value" value={end.date} onChange={changeEnd("date")} readOnly={!mounted} invalid={endInvalid} />
          <NumberField label="Account value on that day (CZK)" value={end.value} onChange={changeEnd("value")} readOnly={!mounted} invalid={endInvalid} />
        </div>
      </form>

      {invalidRows.length > 0 && (
        <CalcErrorEn>
          {invalidRows.length === 1 ? `Deposit ${invalidRows[0]}` : `Deposits ${invalidRows.join(", ")}`}: enter a real date and an amount that is not zero. An empty deposit
          is skipped, so just leave it completely empty.
        </CalcErrorEn>
      )}
      {result && !result.ok && <CalcErrorEn>{ERRORS[result.error]}</CalcErrorEn>}

      {result?.ok && (
        <>
          <CalcResult
            figure={`${percentEn(result.ratePct, 1)} a year`}
            text={
              `The yearly return (XIRR) of these deposits is ${percentEn(result.ratePct, 1)}. In total you put in ${czkEn(result.totalIn)}`
              + `${result.totalOut > 0 ? `, withdrew ${czkEn(result.totalOut)}` : ""} and the account is worth ${czkEn(endValue)} on ${englishDate(end.date)}, which means `
              + `a ${result.profit >= 0 ? "profit" : "loss"} of ${czkEn(Math.abs(result.profit))}.`
              + `${result.shortPeriod ? " The whole period is shorter than a year, so the yearly figure is only a rough guide, and small differences in the numbers change it a lot." : ""}`
            }
          />

          <table className="calc-table">
            <caption>Entries used</caption>
            <thead>
              <tr><th scope="col">Date</th><th scope="col">What it is</th><th scope="col">Amount</th></tr>
            </thead>
            <tbody>
              {deposits.map((deposit, index) => (
                <tr key={`${deposit.date}-${index}`}>
                  <th scope="row">{englishDate(deposit.date)}</th>
                  <td>{deposit.amount > 0 ? "Deposit" : "Withdrawal"}</td>
                  <td>{czkEn(Math.abs(deposit.amount))}</td>
                </tr>
              ))}
              <tr>
                <th scope="row">{englishDate(end.date)}</th>
                <td>Account value</td>
                <td>{czkEn(endValue)}</td>
              </tr>
            </tbody>
          </table>
        </>
      )}

      <h2>How XIRR is calculated</h2>
      <p>
        XIRR is the yearly return <code>r</code> at which all the money that went out of your pocket and into it cancels out. Each entry is moved to a common
        date according to how many days have passed since the first deposit: <code>sum of amounts ÷ (1 + r)^(days ÷ 365) = 0</code>. Deposits count
        as negative (money leaving you), while withdrawals and the final account value count as positive. Spreadsheets, such as the XIRR function in Excel,
        use the same definition.
      </p>
      <p>
        This equation has no simple closed-form solution, so the calculator searches for the answer by narrowing down an interval (bisection) until the value
        is as close to zero as makes no difference. If the money only flows in one direction, no solution exists, and the calculator shows an error
        instead of a number.
      </p>

      <h2>Things to keep in mind</h2>
      <ul>
        <li>
          <strong>XIRR depends on the timing of your deposits.</strong> Two people holding the same fund can have a different XIRR because they invested on
          different days. It measures your own result, not the performance of the fund itself.
        </li>
        <li>
          <strong>Short periods.</strong> Under a year, the result is scaled up to a yearly figure, and small differences in the numbers change it a lot,
          so treat it only as a rough guide.
        </li>
        <li>
          <strong>Account value.</strong> Enter the value after all fees, as you see it at your broker, and in one currency. The calculator does not work with
          currencies.
        </li>
      </ul>
      {/* TODO(S10): when the TWR vs XIRR explainer is registered, link it here ("How XIRR differs from TWR"). */}

      <h2>What next</h2>
      <p>
        To see how your deposits would grow at a fixed return, use the <a href="/en/calculators/compound-interest/">compound interest calculator</a>. To see how much of the
        return fees take away, use the <a href="/en/calculators/fee-impact/">fee impact calculator</a>. Portfyl calculates performance from your real trades,
        loaded from an import or a sync: <a href="/en/#funkce">try the live examples</a>.
      </p>
      {/* TODO(S6): when the About / methodology page is live, link "How Portfyl calculates performance" here instead of the landing. */}
    </>
  );
}
