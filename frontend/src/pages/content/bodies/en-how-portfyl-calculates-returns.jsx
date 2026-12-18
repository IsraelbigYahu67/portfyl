// Body of /en/how-portfyl-calculates-returns/ (see seo/pages/en-how-portfyl-calculates-returns.js).
// English version of metodika-vypoctu.jsx: the same product claims, every one
// re-checked against the cloud edition code on 2026-11-30 (draft:
// docs/seo/content-drafts/metodika-vypoctu.md). The worked example is the Czech
// one in euros (all amounts divided by 25, percentages unchanged) and every number
// was recomputed by hand. UI names are the English interface strings. The layout
// owns the h1, the "updated" line, the advice note and the call to action. When a
// calculation changes in backend/routers/analytics.py or portfolio.py, change this
// page and metodika-vypoctu.jsx together.
export default function EnHowPortfylCalculatesReturns() {
  return (
    <>
      <p>
        This page describes how Portfyl calculates the numbers you see in the app: the return in percent (TWR), the
        annual return IRR (XIRR), gain, cost basis, position weights, currency conversion, dividends and the comparison
        with an index. The description matches what the application code does today, including its limits. When a
        calculation changes, this page changes with it.
      </p>

      <h2>What the calculations are based on</h2>
      <p>Portfyl works from two kinds of data:</p>
      <ul>
        <li>
          <strong>Your transactions.</strong> Buys, sells, dividends, deposits, withdrawals, fees, interest, currency
          conversions and splits that you upload from a file or load from your broker. How this works for Trading 212 is
          described in <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>.
        </li>
        <li>
          <strong>Market data.</strong> Daily closing prices, current prices and exchange rates from a publicly
          available source (Yahoo Finance).
        </li>
      </ul>
      <p>
        For most calculations it matters whether the history contains <strong>deposits and withdrawals</strong>. If it
        does, Portfyl also knows your cash and calculates with the whole account: the positions and the money lying
        unused. If the history contains only trades (for example your own CSV with just buys, sells and dividends), it
        calculates with the positions alone. In several places below we therefore describe both variants.
      </p>

      <h2>Currency conversion</h2>
      <p>Portfyl converts currencies in two ways, depending on where a number is shown.</p>

      <h3>Positions, gain and dividends: via the Czech koruna, at the rate of the transaction day</h3>
      <p>
        Internally, Portfyl uses the Czech koruna (CZK) as its reference currency. Every transaction carries{" "}
        <strong>the exchange rate of its currency to the koruna on the day of the transaction</strong>. Portfyl takes that
        rate:
      </p>
      <ul>
        <li>
          from the broker’s export, when the export states it (for example Trading 212 for an account kept in koruna, or
          Interactive Brokers when the account’s base currency is the koruna);
        </li>
        <li>
          otherwise from the daily closing rate of that day. If there is no rate on that day (a weekend or a holiday),
          the last earlier one is used.
        </li>
      </ul>
      <p>
        Amounts are converted into the display currency you choose (USD, EUR, GBP, CZK or PLN) through the koruna, at the
        rate of the same day:
      </p>
      <p>
        <strong>amount in the display currency = amount × (rate of the transaction currency to CZK) / (rate of the display currency to CZK)</strong>
      </p>
      <p>
        An amount that is already in the display currency is not converted. A US share shown in dollars therefore has a
        purely dollar result, with no influence from the koruna. In effect, this is the same as converting at the
        exchange rate between the two currencies on that day. Prices in pence (the London exchange) are divided by one
        hundred.
      </p>
      <p>
        The <strong>current value</strong> of positions is calculated with the current price and the current exchange
        rate. The cost basis stays at the rate of the purchase day, so in the display currency it is the value of what you
        paid at that day’s rate, and the difference also contains the exchange rate move. When a transaction has no rate,
        today’s rate is used.
      </p>

      <h3>The growth chart and the Analytics page: daily exchange rates</h3>
      <p>
        The value of the portfolio over time (the Portfolio Performance chart on the Dashboard and the returns on the
        Analytics page) is built from daily closing prices and from cash. Every day, the price and the cash are converted
        into US dollars at that day’s exchange rate, and the result is then converted into the chosen display currency,
        again at the daily rate. The chart on the Dashboard can therefore show all five offered display currencies (USD,
        EUR, GBP, CZK, PLN). The Analytics page always calculates in dollars (see below).
      </p>
      <p>
        When the exchange rate history is missing for the last conversion into the display currency, today’s rate is used.
        When it is missing for the currency of a security or of cash, that item is left out of the chart calculation.
      </p>

      <h2>Cost basis, gain and position weights</h2>
      <p>
        The <strong>cost basis</strong> of a position is the sum of its buys: number of shares × price per share × the
        rate on the day of the purchase. The <strong>average purchase price</strong> is the weighted average. When you
        sell, part of the cost is removed from the position at the average price (this is not the FIFO method).
      </p>
      <ul>
        <li>
          <strong>Realized gain</strong> = shares sold × (selling price × rate on the day of the sale − average cost per
          share).
        </li>
        <li>
          <strong>Unrealized gain</strong> = today’s market value − the cost basis of the shares held.
        </li>
        <li>
          <strong>Total P&amp;L</strong> on the Dashboard = unrealized gain + realized gain + dividends + interest − fees.
        </li>
        <li>
          <strong>Total P&amp;L in percent</strong> is the total gain divided by the sum of all buys over the whole
          history. It is not an annual return and not a time-weighted return.
        </li>
      </ul>
      <p>
        Fees are not part of the cost basis. Fees that appear in the history as a separate line are subtracted in the
        total gain.
      </p>
      <p>
        The <strong>weight of a position</strong> in the holdings table = the market value of the position / the sum of the
        market values of all positions held. Cash is not part of the base. In the allocation by sector, asset type and
        currency, cash is a group of its own (when Portfyl knows it), but not in the allocation by country. “Currency” in
        the allocation means the currency in which a security trades. More in{" "}
        <a href="/en/portfolio-allocation/">portfolio allocation by sector, country and currency</a>.
      </p>

      <h2>Dividends</h2>
      <p>
        Portfyl stores each dividend payment as <strong>one line with the amount that actually reached you</strong>:
      </p>
      <ul>
        <li>
          <strong>Interactive Brokers, Degiro and XTB:</strong> the gross dividend and the withholding tax (and, where it
          applies, a reversal and a re-issue of the same payment) are added up into one net line. If a file contains a
          withholding without the original payment, or the withholding is larger than the dividend, the import rejects
          that line with an error.
        </li>
        <li>
          <strong>Trading 212:</strong> the amount that the export or the synchronization states as credited.
        </li>
        <li>
          <strong>Your own CSV:</strong> number of shares × dividend per share, as you enter it.
        </li>
      </ul>
      <p>A dividend is converted into the display currency at the rate of the payment day.</p>
      <p>Where a dividend shows up:</p>
      <ul>
        <li>in the total gain, always;</li>
        <li>
          in the time-weighted return only when the history contains deposits and withdrawals (the dividend raises cash,
          and so the value of the account);
        </li>
        <li>in the annual return IRR always, only by a different route (see below).</li>
      </ul>
      <p>
        The prices used to calculate the historical value of positions are not adjusted for dividends. That way a
        dividend is not counted twice. How the dividend overview and forecast work is described in{" "}
        <a href="/en/dividend-tracker/">dividend tracker</a>.
      </p>

      <h2>Return in percent: time-weighted return (TWR)</h2>
      <p>
        The growth of the portfolio in percent is a time-weighted return. It measures how the investments themselves did
        and does not depend on when you deposited or withdrew money. Portfyl calculates it for each trading day with the
        Modified Dietz method and then chains the daily returns together:
      </p>
      <p>
        <strong>r(day) = (V today − V yesterday − C today) / (V yesterday + 0.5 × C today)</strong>
      </p>
      <p>
        <strong>
          TWR = (1 + r<sub>1</sub>) × (1 + r<sub>2</sub>) × … × (1 + r<sub>n</sub>) − 1
        </strong>
      </p>
      <p>
        V is the value of the portfolio at the end of the day and C is the flow of money from outside during the day.
        The half of the flow in the denominator means the money is assumed to have arrived at midday. A difference from an
        “exact” TWR can therefore arise only within a single day.
      </p>
      <p>What V and C are depends on the history:</p>
      <ul>
        <li>
          <strong>With deposits and withdrawals:</strong> V = positions + cash in all currencies. C = deposits −
          withdrawals (for Trading 212 card payments and cashback also count as flows). Buys and sells are only a move
          between cash and shares. Dividends and interest raise the value and fees lower it, but they are not flows.
        </li>
        <li>
          <strong>Trades only:</strong> V = the value of positions. C = buys − sells on the day of the trade, valued at the
          trade price. Dividends and fees do not show up in this return; it is the price return of the positions.
        </li>
      </ul>
      <p>
        The calculation starts on the first day on which the portfolio has a positive value. A day on which the
        denominator is zero or negative is skipped.
      </p>
      <p>
        The same calculation is used by the Portfolio Performance chart on the Dashboard (Growth % mode) and by the
        Analytics page (total return, CAGR, volatility, drawdowns). <strong>CAGR</strong> is the TWR converted to a yearly
        rate: (1 + TWR)^(1 / number of years) − 1, where the number of years = number of days / 365.25.
      </p>
      <p>
        The difference between TWR and XIRR on a single example is explained in{" "}
        <a href="/en/twr-vs-xirr/">TWR vs XIRR</a>.
      </p>

      <h2>Annual return IRR (XIRR)</h2>
      <p>
        IRR is a money-weighted annual return. It answers the question of what annual interest rate your deposits would
        have had to earn to end up at today’s value. Portfyl looks for the rate r for which this holds:
      </p>
      <p>
        <strong>
          Σ CF<sub>i</sub> / (1 + r)<sup>d<sub>i</sub> / 365</sup> = 0
        </strong>
      </p>
      <p>
        CF<sub>i</sub> is a cash flow and d<sub>i</sub> is the number of days since the first flow. The equation has no
        formula for its solution, so it is solved by approximation (Newton’s method and, when that is not enough,
        bisection of the interval between −99.9% and +1,000%).
      </p>
      <p>Which flows go in:</p>
      <ul>
        <li>
          <strong>With deposits and withdrawals:</strong> deposits (negative), withdrawals (positive) and, at the end,
          the value of the whole account including cash (positive). Dividends are contained in the cash and therefore in
          the ending value.
        </li>
        <li>
          <strong>Trades only:</strong> buys (negative), sells (positive), dividends (positive) and, at the end, the value
          of the positions (positive). A sale of shares for which the history has no purchase is left out, because its
          cost basis is not known.
        </li>
      </ul>
      <p>
        The ending value is based on the latest available daily closing prices and enters the equation with today’s date.
        XIRR is <strong>always calculated over the whole history of the portfolio</strong>, not over a selected period.
      </p>
      <p>
        <strong>Currency.</strong> XIRR is calculated in dollars, and historical flows are converted at today’s exchange
        rate. If you deposit in a single currency, say euros, all flows are multiplied by practically the same rate and
        the result corresponds to the return in euros. For a history of trades only, the return comes out in the
        currencies of the securities themselves: a US share has a dollar return, with no effect from your own
        currency.
      </p>
      <p>
        <strong>When XIRR is not available.</strong> If there are fewer than two flows, if all of them have the same
        sign, or if no solution is found, Portfyl shows a dash instead of a number. With a short history the annual
        figure can come out very high or very low even though the move is small, because it is scaled to a full year.
      </p>
      <p>
        <strong>MWRR in the chart on the Dashboard.</strong> When you hover over the performance chart, it shows the
        gain or loss in money, the MWRR and the TWR for the selected period. MWRR is the same money-weighted return as
        IRR, only not converted to a yearly rate: it is the return for the whole period from its start to the point under
        the pointer. The portfolio value at the start of the period is the first flow, every deposit and withdrawal in
        the period is another flow, and the value on that day is the final flow. That is why MWRR stays comparable with
        the TWR next to it even for a week or a month. With no deposits or withdrawals in the period, MWRR and TWR
        come out the same.
      </p>

      <h2>Comparison with an index</h2>
      <p>Portfyl compares with an index in two places, and each works slightly differently.</p>
      <p>
        <strong>The chart on the Dashboard.</strong> You can add a curve for the S&amp;P 500, NASDAQ 100, STOXX 50 or
        Bitcoin to the performance chart. The curve is the percentage change of the daily closing value since the start
        of the chosen period, <strong>in the currency of the index</strong>, without any conversion. Your portfolio is
        next to it in the display currency. So when you display euros, the difference contains the move of the euro
        against the dollar for the S&amp;P 500 (the STOXX 50 is quoted in euros).
      </p>
      <p>
        <strong>The Analytics page.</strong> Here the time-weighted return of the portfolio is compared with the daily
        returns of the chosen benchmark. <strong>Both sides are calculated in dollars.</strong> A benchmark quoted in
        another currency is converted at the daily rate, so the exchange rate move is the same in both. If the rate is
        missing for the benchmark, it stays in its quote currency. Only days for which data exist on both sides are
        compared.
      </p>
      <ul>
        <li>
          <strong>Active return</strong> = cumulative return of the portfolio − cumulative return of the benchmark, in
          percentage points.
        </li>
        <li>
          <strong>Beta, alpha, tracking error, information ratio and up/down capture</strong> are calculated from daily
          returns and need at least 10 common trading days. Alpha (Jensen’s) and the Sharpe ratio both use a fixed
          risk-free rate of <strong>5% a year</strong>, which may not match current rates.
        </li>
        <li>
          <strong>Presets:</strong> S&amp;P 500, NASDAQ 100, Dow Jones, STOXX 50, MSCI World and MSCI ACWI (both through
          ETFs that track those indexes: URTH and ACWI) and a 60/40 combination (60% URTH, 40% of the AGG bond ETF). The
          combination is calculated as a weighted average of daily returns, as if it were rebalanced every day. When data
          for one component is missing, the weights of the others are rescaled.
        </li>
        <li>
          <strong>The default benchmark</strong> is the one you set for the portfolio, otherwise the S&amp;P 500. You can
          create your own benchmark (a single ticker or a basket with weights) in the Pro plan.
        </li>
      </ul>
      <p>
        Portfyl takes the values of indexes and funds as the data source provides them and adds nothing to them. What to
        watch for in a comparison (deposits, currency, dividends in the index) is explained in{" "}
        <a href="/en/compare-portfolio-to-index/">how to compare your portfolio to an index</a> and{" "}
        <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>.
      </p>

      <h2>Worked example</h2>
      <p>
        All numbers are made up and serve only to explain the calculation. An investor has an account kept in euros,
        shown in EUR, and one US share, XYZ. Because both legs of a conversion use the same day’s rate to the koruna, the
        conversion works out as the same-day rate between the dollar and the euro, so the example gives that rate
        directly.
      </p>

      <h3>2 January 2025</h3>
      <p>
        The investor deposits 1,840 EUR and buys 10 shares of XYZ at 200 USD when the rate is 0.92 EUR per USD.
      </p>
      <ul>
        <li>
          Cost basis: 10 × 200 × 0.92 = <strong>1,840 EUR</strong>. Cash is 0 EUR, the value of the account is 1,840 EUR.
        </li>
      </ul>

      <h3>2 June 2025</h3>
      <p>The share costs 210 USD and the rate is 0.88 EUR per USD. There has been no deposit or withdrawal since January.</p>
      <ul>
        <li>
          Value: 10 × 210 × 0.88 = <strong>1,848 EUR</strong>.
        </li>
        <li>
          Return of the stretch: (1,848 − 1,840) / 1,840 = <strong>+0.4348%</strong>. In between, the daily returns are
          chained, and because no money came in or went out, the result is the same as 1,848 / 1,840 − 1.
        </li>
      </ul>

      <h3>3 June 2025</h3>
      <p>
        A dividend arrives and the investor deposits another 880 EUR, which stays in cash. The share costs 205 USD and the
        rate stays at 0.88 EUR per USD.
      </p>
      <ul>
        <li>
          Dividend: gross 10 × 1.00 USD = 10.00 USD, withholding 15% = 1.50 USD, net 8.50 USD. The account receives
          8.50 × 0.88 = <strong>7.48 EUR</strong>. The withholding rate is only an example.
        </li>
        <li>
          Value of the position: 10 × 205 × 0.88 = 1,804 EUR. Cash: 880 + 7.48 = 887.48 EUR. Value of the account:{" "}
          <strong>2,691.48 EUR</strong>.
        </li>
        <li>
          Return of the day: (2,691.48 − 1,848 − 880) / (1,848 + 0.5 × 880) = −36.52 / 2,288 ={" "}
          <strong>−1.5962%</strong>.
        </li>
      </ul>

      <h3>Results</h3>
      <p>
        <strong>Time-weighted return (TWR)</strong> for the whole period: 1.004348 × 0.984038 − 1 ={" "}
        <strong>−1.17%</strong>.
      </p>
      <p>
        <strong>Gain.</strong> Assume that today’s price and rate are the same as on 3 June.
      </p>
      <ul>
        <li>unrealized gain: 1,804 − 1,840 = −36 EUR;</li>
        <li>dividends: +7.48 EUR;</li>
        <li>
          total gain: −36 + 7.48 = <strong>−28.52 EUR</strong>, which is −28.52 / 1,840 ={" "}
          <strong>−1.55%</strong> of buys;
        </li>
        <li>the performance chart shows the same: value 2,691.48 EUR minus deposits of 2,720 EUR = −28.52 EUR.</li>
      </ul>
      <p>
        <strong>Effect of the exchange rate.</strong> In dollars the share earned 2.5% (from 2,000 to 2,050 USD). But the
        dollar lost 4.35% against the euro (0.88 / 0.92 − 1). In euros: 1.025 × (0.88 / 0.92) − 1 ={" "}
        <strong>−1.96%</strong>, which is exactly 1,804 / 1,840 − 1.
      </p>
      <p>
        <strong>Annual return IRR (XIRR).</strong> The flows are −1,840 EUR on 2 January, and −880 EUR and +2,691.48 EUR on
        3 June, which is 152 days later. We look for the r at which −1,840 + 1,811.48 / (1 + r)<sup>152/365</sup> = 0.
        The result is 1 + r = (1,811.48 / 1,840)<sup>365/152</sup>, so <strong>r ≈ −3.68% a year</strong>. Over five
        months that is a loss of about 1%, but the annual conversion magnifies it. That is why you should take annual
        figures from a short history with caution.
      </p>
      <p>
        <strong>Weights.</strong> In the holdings table XYZ has a weight of 100%, because it is the only position and cash
        is not part of the base. In the allocation by sector or currency, cash is a group of its own: XYZ 1,804 / 2,691.48
        = 67.03%, cash 32.97%.
      </p>

      <h2>Known limits</h2>
      <ul>
        <li>
          <strong>Prices and exchange rates come from a publicly available source.</strong> The history uses daily closing
          prices, the current value of positions uses the current price, which can be delayed. Data can be missing for
          thinly traded securities. A missing price means an incomplete curve or a position valued at zero.
        </li>
        <li>
          <strong>The Analytics page calculates in dollars</strong>, even when you display another currency.
        </li>
        <li>
          <strong>XIRR is calculated in dollars at today’s rate</strong> for historical flows (see above).
        </li>
        <li>
          <strong>TWR is a daily approximation.</strong> Flows are taken as if they arrived at midday.
        </li>
        <li>
          <strong>Without deposits and withdrawals in the history</strong>, the time-weighted return contains neither
          dividends nor fees.
        </li>
        <li>
          <strong>Fees are not in the cost basis</strong>; only separately recorded fees are subtracted.
        </li>
        <li>
          <strong>The risk-free rate of 5%</strong> for alpha and the Sharpe ratio is fixed.
        </li>
        <li>
          <strong>Sales with no purchase in the history</strong> are left out of IRR and of the simple return.
        </li>
        <li>
          <strong>Availability by plan.</strong> The Portfolio Performance chart and the index curves are in all plans.
          The Analytics page with TWR, CAGR and the comparison with an index, and the annual return IRR, are in the
          Investor and Pro plans.
        </li>
        <li>The calculations are meant for orientation in your portfolio. They are not a basis for a tax return.</li>
      </ul>

      <h2>Related</h2>
      <p>
        The difference between time-weighted and money-weighted return, on an example:{" "}
        <a href="/en/twr-vs-xirr/">TWR vs XIRR</a>. On dividends:{" "}
        <a href="/en/yield-on-cost/">yield on cost</a> and <a href="/en/dividend-tracker/">dividend tracker</a>. A demo and
        the pricing are on the <a href="/en/">home page</a>.
      </p>
    </>
  );
}
