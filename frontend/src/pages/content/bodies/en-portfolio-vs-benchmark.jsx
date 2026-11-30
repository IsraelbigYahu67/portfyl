// Body of /en/portfolio-vs-benchmark/ (see seo/pages/en-portfolio-vs-benchmark.js).
// English version of vykonnost-portfolia-vs-benchmark.jsx: the same product
// claims (checked against the cloud edition code on 2026-11-28); the worked
// example is the Czech one in euros and was recomputed by hand. UI names are
// the English interface strings. This is the product page; the how-to article
// is en-compare-portfolio-to-index.jsx and must not compete. The layout owns the
// h1, the "updated" line, the advice note and the call to action.
export default function EnPortfolioVsBenchmark() {
  return (
    <>
      <p>
        A gain in money tells you how much you earned. It does not tell you whether you did well. For that you need a
        return in percent that does not depend on when you put the money in, and a yardstick to compare it with.
        Portfyl calculates performance from your trades and lets you compare it with the S&amp;P 500, NASDAQ 100 and
        STOXX 50. This page explains where to find that in the app, how the return is calculated and what limits the
        comparison has. How to make such a comparison fairly in general is covered in{" "}
        <a href="/en/compare-portfolio-to-index/">how to compare your portfolio to an index</a>.
      </p>

      <h2>What Portfyl shows</h2>

      <h3>The Portfolio Performance chart on the Dashboard</h3>
      <p>
        The chart shows either the value of the portfolio (<strong>Value</strong>) or its growth in percent
        (<strong>Growth %</strong>). You choose the period from 7D, MTD (month to date), 1M, 3M, YTD (year to date), 1Y
        and All. Above the chart are buttons for indexes: click one to add a curve for the S&amp;P 500, NASDAQ 100 or
        STOXX 50 (next to the indexes there is also a Bitcoin curve). In Growth % mode, both the portfolio and the
        index show the change in percent since the start of the chosen period, so you can compare the two curves
        easily. This part is available in all plans.
      </p>

      <h3>The Analytics page</h3>
      <p>
        A more detailed comparison is on the Analytics page. You choose the period (3M, 6M, 1Y or 2Y) and an index.
        There are several presets: S&amp;P 500, NASDAQ 100, Dow Jones, STOXX 50, MSCI World, MSCI ACWI and a 60/40
        combination (world equities and bonds). The default is the S&amp;P 500. In Portfyl, MSCI World and MSCI ACWI are
        represented by ETFs (URTH and ACWI), not by the indexes themselves. The page shows:
      </p>
      <ul>
        <li>
          <strong>Cumulative return.</strong> A chart with the portfolio curve, the curve of the chosen index and a dashed
          curve for the difference between them.
        </li>
        <li>
          <strong>Active return.</strong> The return of the portfolio minus the return of the index over the chosen
          period, in percentage points. Next to it are the two results it is based on.
        </li>
        <li>
          <strong>Beta and alpha.</strong> Beta says how much the portfolio has moved with the index in the past. Alpha
          is the return in excess of what beta would imply. Both are historical figures, not a forecast.
        </li>
      </ul>
      <p>The Analytics page is part of the paid plans.</p>

      <h3>Annual return IRR (XIRR)</h3>
      <p>
        For the portfolio gain, the paid plans also show an annual return, IRR (XIRR), which takes into account when you
        deposited or withdrew money. You also find it on the Analytics page in the Lifetime, money-weighted section,
        next to the simple ROI.
      </p>

      <h2>What is in which plan</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Feature</th>
            <th scope="col">Availability</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Portfolio Performance chart, growth in percent, index curves</th>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Analytics page: comparison with an index, active return, beta, alpha</th>
            <td>Investor and Pro</td>
          </tr>
          <tr>
            <th scope="row">Annual return IRR (XIRR)</th>
            <td>Investor and Pro</td>
          </tr>
        </tbody>
      </table>
      <p>
        What is in which plan is listed in the pricing on the <a href="/en/">home page</a>.
      </p>

      <h2>How we calculate return</h2>

      <h3>Growth in percent: time-weighted return (TWR)</h3>
      <p>
        The growth in percent is a time-weighted return. Portfyl calculates it day by day and then chains the days
        together. As a result, the figure is not distorted by when you deposited or withdrew money. It measures how the
        investments themselves did.
      </p>
      <p>
        A made-up example. You start with 10,000 EUR, and in the first period the portfolio grows by 10%, so it is worth
        11,000 EUR. Then you deposit another 10,000 EUR, so you have 21,000 EUR, and in the second period the portfolio
        falls by 5%. At the end you have 19,950 EUR and you have paid in 20,000 EUR, so you are 50 EUR down. The
        time-weighted return is nevertheless +4.5% (1.10 × 0.95 = 1.045). The difference arises because a larger part of
        the money was invested exactly in the worse period.
      </p>
      <p>
        If the history contains deposits and withdrawals (a Trading 212 export does), the value of the portfolio includes
        cash. Received dividends and interest raise it, fees lower it, but a deposit does not count as a gain. If the
        history does not contain deposits and withdrawals, for example your own CSV with only buys and sells, the return
        is calculated from the value of the positions held alone, buys and sells are treated as deposits and
        withdrawals, and dividends are not reflected in the return.
      </p>

      <h3>Return IRR (XIRR)</h3>
      <p>
        IRR, by contrast, is a money-weighted annual return. It accounts for the timing of deposits and withdrawals,
        which is why it comes out differently from TWR. The two figures answer different questions: TWR asks how the
        investments did, IRR how your money did, so they do not replace each other. In Portfyl, IRR is calculated from
        amounts converted to US dollars at today’s rate, not at the rate on the day of the transaction.
      </p>

      <h3>Currency</h3>
      <ul>
        <li>
          <strong>Dashboard.</strong> The growth of the portfolio is calculated in the display currency you have set:
          in euros if you display euros, in dollars if you display dollars. The index curves in the chart, however, are
          the change in the index price in the currency the index is quoted in (the S&amp;P 500 and NASDAQ 100 in
          dollars, the STOXX 50 in euros), without conversion. So an exchange rate move shows up in the portfolio curve
          in your currency, but not in the index curve.
        </li>
        <li>
          <strong>Analytics.</strong> The page calculates both the portfolio and the index in US dollars, regardless of
          the display currency, and converts both sides with daily exchange rates. The exchange rate development is
          therefore the same in both figures. A return in dollars can still differ from a return in euros or pounds. If
          exchange rate history is missing, the index is calculated in the currency it is quoted in, and the page does
          not warn you about it.
        </li>
      </ul>

      <h2>What a comparison with an index does not tell you</h2>
      <ul>
        <li>
          <strong>The portfolio and the index are not measured in exactly the same way.</strong> Per the history, the
          portfolio also counts received dividends and interest on cash (see above). The index is based on daily closing
          values from the data source. Whether the value of a particular index or fund includes dividends depends on
          the source, and Portfyl neither verifies nor states it for each preset. Treat the result as indicative, not as
          an exact measurement.
        </li>
        <li>
          <strong>Alpha uses a fixed risk-free rate of 5% a year.</strong> That does not match the current market.
        </li>
        <li>
          <strong>Beta and alpha need enough data.</strong> To be calculated, the portfolio and the index must overlap
          for at least 10 trading days.
        </li>
        <li>
          <strong>Prices come from a publicly available source.</strong> If prices are missing, a curve can be
          incomplete or not displayed.
        </li>
        <li>
          <strong>For the chosen period it is just one number.</strong> A short period or one good year says nothing about
          skill or about future results. Past performance does not guarantee future results.
        </li>
      </ul>

      <h2>Related</h2>
      <p>
        How to get Trading 212 data into Portfyl is described in{" "}
        <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>. How the portfolio is made up is
        shown in <a href="/en/portfolio-allocation/">portfolio allocation by sector, country and currency</a>. How much
        comes in as dividends is covered in <a href="/en/dividend-tracker/">dividend tracker</a>.
      </p>
    </>
  );
}
