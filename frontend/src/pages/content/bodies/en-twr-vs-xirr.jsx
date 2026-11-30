// Body of /en/twr-vs-xirr/ (see seo/pages/en-twr-vs-xirr.js). English version of
// twr-vs-xirr.jsx: the same product claims (checked against the cloud edition
// code on 2026-11-30); the worked example is the Czech one in euros (amounts
// divided by ten, percentages unchanged) and was recomputed by hand and with the
// Portfyl XIRR function. UI names are the English interface strings. The layout
// owns the h1, the "updated" line, the advice note and the call to action. The
// full method lives on /en/how-portfyl-calculates-returns/; keep the two in step.
export default function EnTwrVsXirr() {
  return (
    <>
      <p>
        Two investors buy the same shares, and each sees a different “return” today. Both numbers are correct. They
        simply answer different questions. This page shows which question TWR answers and which one XIRR answers, works
        through an example with real numbers, and explains how Portfyl calculates each of them.
      </p>

      <h2>Two questions, two measures</h2>
      <p>
        <strong>TWR (time-weighted return)</strong> answers the question: <em>how did the investments themselves
        do?</em> It ignores when you added money or took it out. That makes it the right tool for comparing a portfolio
        with an index or with another fund, because it judges the performance without the effect of your deposits.
      </p>
      <p>
        <strong>XIRR (extended internal rate of return, a money-weighted return)</strong> answers the question:
        <em> how did my money do?</em> It takes into account how much you put in and when. The annual rate it produces is
        the interest rate your deposits would have had to earn to end up at today’s value. It suits a personal
        assessment: given the timing of my deposits, did I do well?
      </p>

      <h2>How TWR is calculated</h2>
      <p>
        The period is split into sub-periods whenever money moves (a deposit or a withdrawal). The return of each
        sub-period is calculated and the results are multiplied together:
      </p>
      <p>
        <strong>
          TWR = (1 + r<sub>1</sub>) × (1 + r<sub>2</sub>) × … × (1 + r<sub>n</sub>) − 1
        </strong>
      </p>
      <p>
        Each r is the return of one sub-period: the ending value divided by the starting value, minus 1. A new deposit
        becomes part of the starting value of the next sub-period. So a deposit does not affect the return, because each
        sub-period is judged on its own.
      </p>

      <h2>How XIRR is calculated</h2>
      <p>
        XIRR looks for the annual rate r at which all cash flows, discounted to today, add up to zero:
      </p>
      <p>
        <strong>
          Σ CF<sub>i</sub> / (1 + r)<sup>d<sub>i</sub> / 365</sup> = 0
        </strong>
      </p>
      <p>
        CF<sub>i</sub> is the flow on day d<sub>i</sub> (counted in days from the first flow). Deposits are negative; the
        current value of the portfolio (and any withdrawals) is positive. The equation has no formula for its solution,
        so the rate is found by approximation (Newton’s method, interval bisection). The XIRR function in Excel works
        on the same principle.
      </p>

      <h2>Example: the same TWR, a different XIRR</h2>
      <p>
        All numbers are made up and serve only as an illustration. Two investors each start on 1 January 2025 with
        10,000 EUR. Half a year later (2 July 2025) each of them deposits another 10,000 EUR. The market moves like
        this:
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Investor A</th>
            <th scope="col">Investor B</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">First half of the year</th>
            <td>+10%</td>
            <td>−10%</td>
          </tr>
          <tr>
            <th scope="row">Value before the second deposit</th>
            <td>11,000 EUR</td>
            <td>9,000 EUR</td>
          </tr>
          <tr>
            <th scope="row">After the second deposit</th>
            <td>21,000 EUR</td>
            <td>19,000 EUR</td>
          </tr>
          <tr>
            <th scope="row">Second half of the year</th>
            <td>−10%</td>
            <td>+10%</td>
          </tr>
          <tr>
            <th scope="row">End (1 January 2026)</th>
            <td>18,900 EUR</td>
            <td>20,900 EUR</td>
          </tr>
          <tr>
            <th scope="row">Total deposited</th>
            <td>20,000 EUR</td>
            <td>20,000 EUR</td>
          </tr>
          <tr>
            <th scope="row">Result in euros</th>
            <td>−1,100 EUR</td>
            <td>+900 EUR</td>
          </tr>
          <tr>
            <th scope="row">TWR</th>
            <td>−1.0%</td>
            <td>−1.0%</td>
          </tr>
          <tr>
            <th scope="row">XIRR</th>
            <td>about −7.28% a year</td>
            <td>about +6.02% a year</td>
          </tr>
        </tbody>
      </table>
      <p>
        The <strong>TWR</strong> is the same for both: 1.10 × 0.90 − 1 = −1.0% for investor A and 0.90 × 1.10 − 1 =
        −1.0% for investor B. Their investments behaved identically, only in the opposite order.
      </p>
      <p>
        The <strong>XIRR</strong>, however, comes out differently. For investor A the flows are −10,000 EUR at the start,
        −10,000 EUR after 182 days and +18,900 EUR at the end (after 365 days), and the annual rate comes out at about
        −7.28%. For investor B the ending value is +20,900 EUR and the rate is about +6.02%. Investor A exposed 21,000 EUR
        to the fall in the second half of the year, whereas investor B exposed only 10,000 EUR to the fall in the
        first half. When the market rose it was the other way round: B had 19,000 EUR invested, A only 10,000 EUR. In
        euros A is 1,100 EUR down and B is 900 EUR up, even though the investments themselves did exactly the same.
      </p>
      <p>
        That is the rule: TWR ignores the timing of deposits, XIRR includes it. So two investors with the same TWR can
        have different XIRRs.
      </p>

      <h2>Which measure to use when</h2>
      <ul>
        <li>
          <strong>Comparing with an index or another portfolio:</strong> TWR. An index has no deposits, so a comparison is
          fair only when you remove the effect of your deposits from your own return.
        </li>
        <li>
          <strong>How much did it actually earn me over the whole time:</strong> XIRR (or the plain gain in money).
        </li>
        <li>
          The two figures do not have to agree, and that is not an error. The more deposits and withdrawals there are,
          the further apart they can drift.
        </li>
      </ul>
      <p>
        Be careful with short periods: XIRR and CAGR are both converted to a yearly rate. A few weeks of data produce an
        annual figure that promises nothing.
      </p>

      <h2>How Portfyl calculates them</h2>

      <h3>TWR</h3>
      <p>
        Portfyl tracks the value of the portfolio every day, together with money moving in or out from outside (deposits
        and withdrawals), and calculates the daily return with the Modified Dietz method:
      </p>
      <p>
        <strong>return of the day = (value today − value yesterday − flow of the day) / (value yesterday + 0.5 × flow of the day)</strong>
      </p>
      <p>
        The daily returns are multiplied together. This is a daily approximation of the “pure” TWR: a difference can arise
        only within a single day, where the money is assumed to have arrived at midday. What counts as value and what
        counts as a flow depends on the history:
      </p>
      <ul>
        <li>
          <strong>With deposits and withdrawals</strong> (for example a Trading 212 export): the value is positions plus
          cash in all currencies, and the flows are deposits and withdrawals (for Trading 212 also card payments and
          cashback). Buys and sells are just a move between cash and shares. Dividends and interest raise the value, fees
          lower it, but none of them is a flow.
        </li>
        <li>
          <strong>Trades only</strong> (for example your own CSV with just buys, sells and dividends): the value is the
          positions alone and the flow is buys minus sells on the day of the trade. Dividends and fees do not show up
          in this return; it is the price return of the positions.
        </li>
      </ul>

      <h3>XIRR</h3>
      <p>
        Portfyl solves the same equation with days divided by 365, as Excel does. It is the return over the whole history
        of the portfolio, not over a selected period. Which flows go in depends on the history:
      </p>
      <ul>
        <li>
          <strong>With deposits and withdrawals:</strong> deposits (negative), withdrawals (positive) and, at the end, the
          value of the whole account including cash (positive). Dividends are contained in the cash and therefore in the
          ending value.
        </li>
        <li>
          <strong>Trades only:</strong> buys (negative), sells and dividends (positive) and, at the end, the value of the
          positions. A sale of shares for which the history has no purchase is left out.
        </li>
      </ul>
      <p>
        The ending value is based on the latest available daily closing prices. If there are fewer than two flows, if all
        of them have the same sign, or if no solution is found, Portfyl shows a dash instead of a number, not 0%.
      </p>

      <h3>Currency</h3>
      <p>
        The Analytics page calculates both TWR and XIRR in US dollars. XIRR converts historical flows at today’s exchange
        rate, not at the rate on the day of the flow. If you deposit in a single currency, say euros, every flow is
        multiplied by practically the same rate and the result corresponds to the return in euros. For a history of
        trades only, the return comes out in the currencies of the securities themselves: a US share has a dollar
        return, with no effect from the exchange rate of your own currency. The Portfolio Performance chart on the
        Dashboard calculates growth in the display currency (USD, EUR, GBP, CZK or PLN) using daily exchange rates. If
        the exchange rate history is missing, today’s rate is used.
      </p>
      <p>
        The annual return IRR and the Analytics page with TWR are part of the Investor and Pro plans. The Portfolio
        Performance chart with Growth % is in all plans. The full description of the calculations is on{" "}
        <a href="/en/how-portfyl-calculates-returns/">how Portfyl calculates returns</a>.
      </p>

      <h2>What to take away</h2>
      <p>
        TWR is not better than XIRR, or the other way round. Each answers a different question, and once you know both
        answers you understand your result better. Try it on your own numbers: upload a Trading 212 export (CSV) to
        Portfyl and you see TWR and XIRR side by side on the Analytics page. How the import works is described in{" "}
        <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>.
      </p>

      <h2>Related</h2>
      <p>
        How to compare a return with an index is explained in{" "}
        <a href="/en/compare-portfolio-to-index/">how to compare your portfolio to an index</a>; what Portfyl shows of that
        is described in <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>. Income from dividends on its
        own is covered in <a href="/en/yield-on-cost/">yield on cost</a>. The home page is{" "}
        <a href="/en/">portfyl.com</a>.
      </p>
    </>
  );
}
