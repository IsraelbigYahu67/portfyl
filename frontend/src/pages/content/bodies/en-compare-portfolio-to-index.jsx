// Body of /en/compare-portfolio-to-index/ (see seo/pages/en-compare-portfolio-to-index.js).
// English version of porovnani-portfolia-s-indexem.jsx: the explainer, how to
// compare a portfolio with an index fairly. The worked examples are the Czech
// ones with euros instead of koruna; every number was recomputed by hand on
// 2026-11-30. The product is only a pointer to /en/portfolio-vs-benchmark/,
// which owns the product claims. The layout owns the h1, the "updated" line,
// the advice note and the call to action.
export default function EnComparePortfolioToIndex() {
  return (
    <>
      <p>
        “Did I beat the market?” is the most common question an investor asks. The answer depends on how you make the
        comparison. A badly chosen return, a different currency or an index that ignores dividends can turn the
        conclusion upside down. Here is how to make the comparison fairly, with examples and numbers.
      </p>

      <h2>Why compare with an index</h2>
      <p>
        An index (benchmark) is a yardstick: it shows how much passively buying the whole market, or part of it, would
        have earned. The point is not to “win” but to find out whether your decisions (stock picking, timing) added
        anything over a simple alternative. If you hold mostly US stocks, it is reasonable to compare with a US index.
        Comparing European dividend stocks with an index of technology companies makes no sense.
      </p>

      <h2>Rule 1: compare the same period</h2>
      <p>
        The index and the portfolio must be measured from the same day to the same day. If you put most of your money
        in three months ago, a comparison with the index over the last year will mislead you, because for the first nine
        months you did not have the money in the portfolio.
      </p>
      <p>
        <strong>Example (made-up numbers).</strong> Over the last year the index rises by 12%, of which 3% in the last
        three months. Your portfolio was set up three months ago and has grown by 3.5% since. Comparing it with the
        annual 12% would look like lagging by 8.5 percentage points. The correct comparison is over the same three
        months: 3.5 − 3 = 0.5 percentage points in your favour.
      </p>

      <h2>Rule 2: remove the effect of deposits</h2>
      <p>
        An index has no deposits and withdrawals, your portfolio does. So you cannot simply divide the final value by
        the starting value. Use a return that neutralises deposits: the time-weighted return (TWR). It works by
        splitting the period into stretches at each deposit or withdrawal, calculating the return of each stretch and
        multiplying the returns together.
      </p>
      <p>
        <strong>Example (made-up numbers).</strong> You start with 10,000 EUR. After half a year the portfolio is worth
        10,800 EUR (+8%), you deposit 5,000 EUR, and at the end of the year you have 16,800 EUR. Over the same two
        stretches the index rises by 8% and by 6%.
      </p>
      <ul>
        <li>
          The naive calculation “end divided by start”: 16,800 / 10,000 − 1 = +68%. That is nonsense, most of it is your
          deposit.
        </li>
        <li>The real gain is 16,800 − 10,000 − 5,000 = 1,800 EUR.</li>
        <li>
          TWR: the second stretch starts with 15,800 EUR (10,800 + 5,000) and ends at 16,800 EUR, which is 16,800 /
          15,800 = 1.0633. Overall 1.08 × 1.0633 − 1 = <strong>+14.84%</strong>.
        </li>
        <li>The index: 1.08 × 1.06 − 1 = <strong>+14.48%</strong>.</li>
        <li>The difference: 14.84 − 14.48 = <strong>0.36 percentage points</strong> in your favour.</li>
      </ul>
      <p>
        There is also a money-weighted return (IRR, XIRR), which builds the timing of deposits into the result. It
        answers a different question: how your money did, including when you put it in. For a comparison with an index,
        TWR is the right fit, because an index has no deposits.
      </p>

      <h2>Rule 3: state the difference in percentage points</h2>
      <p>
        A portfolio at +12% and an index at +9% means a lead of 3 percentage points (12 − 9). The ratio of the returns,
        however, is 1.12 / 1.09 − 1 = 2.75%. Both numbers are correct, and each answers a different question. For
        readability the difference is usually given in percentage points. It matters to say so clearly, so it is visible
        which number is meant. The sentence “3% better” reads as a ratio even when the author meant points.
      </p>

      <h2>Rule 4: the same currency</h2>
      <p>
        An index in dollars compared with a portfolio in euros compares two different things. Example: the index rises
        10% in USD, but over the year the euro strengthens so that the dollar falls from 0.92 to 0.874 EUR, which is a
        5% loss against the euro (0.874 / 0.92 = 0.95). In euros you get 1.10 × 0.95 − 1 = <strong>+4.5%</strong>, not
        10%. If your portfolio came out at +8% in euros, it looks weak against the index in dollars (+10%): 2 percentage
        points behind. Against the index converted to euros (+4.5%) it is instead 3.5 percentage points ahead. The same
        portfolio, the opposite conclusion.
      </p>
      <p>
        So measure the portfolio and the index in the same currency, and treat the exchange rate move the same way on
        both sides. Which currency is right depends on what you spend and save in. What matters is only to use the same
        one for both sides.
      </p>

      <h2>Rule 5: price index or total return?</h2>
      <p>
        A price index tracks only the change in the prices of the shares. A total return index also includes reinvested
        dividends. A portfolio that receives dividends should be compared with the total return version, otherwise it
        gets credited with an advantage that is not there.
      </p>
      <p>
        <strong>Example (hypothetical and simplified).</strong> A price index rises by 30% over three years. The
        companies in the index pay 1.5% a year, and the dividends are reinvested. Total return: 1.30 × 1.015³ − 1 =
        <strong> +35.94%</strong>. The difference of almost 6 percentage points (5.94) comes from dividends alone. The
        real figure will differ a little, because both the dividends and the price change over the years.
      </p>
      <p>
        Always check whether the measure you compare with is a price index or total return, and choose accordingly. If
        you do not know which it is for your chosen index, assume the comparison is only indicative. A dividend measure on
        its own (for example <a href="/en/yield-on-cost/">yield on cost</a>) does not replace the total return of a
        portfolio.
      </p>

      <h2>What else is worth a look</h2>
      <p>
        Return alone does not tell you everything. Two portfolios with the same return can differ in risk. That is why
        measures such as beta (how much the portfolio moves with the index), tracking error (how much it deviates from
        the index) or maximum drawdown are added to the comparison. A beta of 1.2 means the portfolio amplified the
        index’s moves in the past. It is a historical figure, not a forecast. Also remember that a year or two is a
        short period: a good or bad year says little about skill.
      </p>

      <h2>A quick check before you conclude</h2>
      <ol>
        <li>Is the period of the portfolio and the index the same?</li>
        <li>Is the portfolio return adjusted for deposits and withdrawals (TWR)?</li>
        <li>Is the difference stated in percentage points?</li>
        <li>Are the portfolio and the index in the same currency?</li>
        <li>
          Is the index a price index or total return, and does that match whether the portfolio receives dividends?
        </li>
      </ol>

      <h2>How it looks in Portfyl</h2>
      <p>
        Portfyl can calculate the portfolio return as a time-weighted return and compare it with the S&amp;P 500, NASDAQ
        100 and STOXX 50. What exactly it shows, in which plans and with which limits, is covered in{" "}
        <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>. You get Trading 212 data into Portfyl by
        following <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>. The product overview is
        on the <a href="/en/">home page</a>.
      </p>
    </>
  );
}
