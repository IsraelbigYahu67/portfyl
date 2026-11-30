// Body of /en/dividend-tracker/ (see seo/pages/en-dividend-tracker.js). English
// version of sledovani-dividend.jsx: the same product claims (checked against
// the cloud edition code on 2026-11-28). UI names are the English interface
// strings. The layout owns the h1, the "updated" line, the advice note and the
// call to action.
export default function EnDividendTracker() {
  return (
    <>
      <p>
        Dividends from stocks and ETFs arrive from different companies in different months. Portfyl adds them up from
        your broker data across the whole portfolio: how much has come in, from whom, and how much could arrive in the
        next twelve months. This page explains what exactly you see, where the numbers come from, how the forecast is
        calculated and which parts are only in the paid plans. How to get Trading 212 data in is covered in{" "}
        <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>.
      </p>

      <h2>What you see for dividends in Portfyl</h2>
      <ul>
        <li>
          <strong>Dividends received.</strong> The Dividends page has a “Dividends received” card. It shows bars by
          month for the current calendar year, from January to the current month, the total for the year so far, the
          monthly average and a “Total” figure: the sum of all dividends in the portfolio. Hover over a bar, or move to
          it with the keyboard, to see which companies paid that month.
        </li>
        <li>
          <strong>Upcoming payments.</strong> A second card shows the next 12 months starting with the current one. A
          payment for which the data source already gives a date is marked “Confirmed”, the others “Forecasted”. They
          look different in the chart.
        </li>
        <li>
          <strong>Known upcoming dates.</strong> A table of the stocks you hold that pay a dividend and whose ex-dividend
          date is still ahead: number of shares, annual income (dividend per share times the shares you hold), the
          yield according to the data source, the ex-dividend date and the payment date. Stocks where a date is missing
          or the data do not agree with each other are listed separately under “Date unavailable or needs review”. When
          the figures look implausible, for example because of an unusually high yield, annual income shows “Review
          estimate” instead of a number.
        </li>
        <li>
          <strong>Dividend growth.</strong> For every stock you hold that has recently paid a dividend: for how many
          years in a row the annual dividend per share has increased (the streak), the average annual growth (CAGR)
          over up to the last five closed years, the year-on-year change of the last closed year, and the payout ratio
          if the data source knows it.
        </li>
        <li>
          <strong>Dividends per position.</strong> On the Positions page every position has a Dividends column with the
          sum of all dividends it has paid.
        </li>
      </ul>

      <h2>What is in which plan</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Part of the overview</th>
            <th scope="col">Availability</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Known upcoming dates (ex-dividend date, payment date, annual income)</th>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Dividends column on positions and the Passive income card on the dashboard</th>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Dividends received by month and upcoming payments for 12 months</th>
            <td>Paid plans only</td>
          </tr>
          <tr>
            <th scope="row">Dividend growth</th>
            <td>Paid plans only</td>
          </tr>
        </tbody>
      </table>
      <p>
        What is in which plan is listed in the pricing on the <a href="/en/">home page</a>.
      </p>

      <h2>Where the amounts come from</h2>
      <ul>
        <li>
          <strong>Trading 212.</strong> For an import from Trading 212 (API or CSV file) the amount is what the broker
          reports as actually paid out.
        </li>
        <li>
          <strong>Other brokers.</strong> For exports from Interactive Brokers, DEGIRO (account statement) and XTB,
          Portfyl merges the gross dividend and the withholding tax into one net amount.
        </li>
        <li>
          <strong>Your own CSV file.</strong> What you enter is what counts: number of shares times dividend per share.
        </li>
        <li>
          <strong>Future dividends.</strong> Payment dates, dividend per share, the payment history behind the forecast,
          growth and payout ratio come from publicly available market data sources. For thinly traded securities they
          can be missing or inaccurate.
        </li>
      </ul>
      <p>
        Portfyl records and adds up dividends. It does not calculate tax on them and does not prepare data for a tax
        return.
      </p>

      <h2>How the 12-month forecast is calculated</h2>
      <ol>
        <li>Portfyl takes the dividends a company paid over roughly the last 13 months.</li>
        <li>
          It moves each payment from its ex-dividend date to the typical payment day and projects it one year ahead,
          into the same month.
        </li>
        <li>It multiplies the result by the number of shares you hold today.</li>
        <li>Payments that have already reached you are subtracted from the forecast.</li>
        <li>
          If the data source gives a date for an upcoming payment, Portfyl marks it “Confirmed”. Its amount is still
          derived from the last payment, so even a confirmed payment is partly an estimate.
        </li>
      </ol>
      <p>
        An example with made-up numbers: you hold 50 shares of a company that paid 0.25 USD per share four times in the
        last 13 months. One expected payment is 50 × 0.25 = 12.50 USD, and four payments over the next 12 months give
        50 USD. If you buy another 50 shares, the forecast rises to 100 USD, because it uses the number of shares you
        hold today. It does not react to whether the company raises, cuts or skips its dividend.
      </p>
      <p>
        The forecast is therefore the past extended forward, not a promise. A company can change or cancel a dividend at
        any time, and Portfyl cannot know that in advance.
      </p>

      <h2>What to watch out for</h2>
      <ul>
        <li>
          <strong>Received and expected amounts are not the same kind of number.</strong> Received dividends come from
          what your broker paid out. The forecast calculates dividend per share times shares and deducts no withholding
          tax. Do not add the two series together without thinking.
        </li>
        <li>
          <strong>Currency conversion.</strong> The monthly overview is calculated in US dollars and converted into your
          display currency at the current exchange rate, both received and expected amounts. Its total in euros, pounds
          or koruna therefore moves with the exchange rate and may not match exactly the sum on the Positions page,
          where the rate of the payment day is used. The annual income in the upcoming-dates table, by contrast, is in
          the stock’s own currency, with no conversion.
        </li>
        <li>
          <strong>Held positions only.</strong> The dates table and the forecast cover the positions you hold now.
          Dividends from positions you have already sold are included in the received amounts, but they do not enter the
          table or the forecast.
        </li>
        <li>
          <strong>The yield in the table is a figure from the data source.</strong> It is not calculated from your
          purchase price. That is described in <a href="/en/yield-on-cost/">yield on cost</a>.
        </li>
        <li>
          <strong>Accumulating ETFs.</strong> An ETF that does not pay dividends out but reinvests them inside the fund
          will not show up in the dividend overview. There is nothing to show.
        </li>
      </ul>

      <h2>Frequently asked questions</h2>
      <h3>Do I have to enter dividends by hand?</h3>
      <p>
        No. Dividends are loaded together with your trades when you upload an export from your broker (Trading 212,
        Interactive Brokers, DEGIRO, XTB) or when you connect Trading 212 through the API. The API connection is in the
        paid plans, a file upload is in all of them.
      </p>
      <h3>Why does the forecast differ from what I finally received?</h3>
      <p>
        Most often because the company changed or skipped the dividend, because you changed the number of shares in the
        meantime, because the exchange rate moved, or because the actual payment was lower after withholding tax than the
        forecast, which does not deduct it.
      </p>
      <h3>Where do I see how the whole portfolio is doing?</h3>
      <p>
        Dividends are only one part of the result. The development of value and the comparison with an index are
        covered in <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>, and the split between positions,
        sectors and currencies in <a href="/en/portfolio-allocation/">portfolio allocation</a>.
      </p>
    </>
  );
}
