// Body of /en/yield-on-cost/ (see seo/pages/en-yield-on-cost.js). English version
// of yield-on-cost.jsx. Product claims were checked against the cloud edition
// code on 2026-11-28. Every number in the worked examples was recomputed by
// hand; the currency example uses euros instead of koruna for an international
// reader. The layout owns the h1, the "updated" line, the advice note and the
// call to action.
export default function EnYieldOnCost() {
  return (
    <>
      <p>
        This article is about yield on cost for dividends from stocks and ETFs, not about property yields. In real
        estate the same name is used for the annual income from a building compared with what it cost to build or buy.
        Here it is about dividends.
      </p>
      <p>
        Dividend investors sometimes say “my stock yields 5%” although the ordinary dividend yield of the same stock is
        2.5%. They are not lying. They are talking about a different measure: yield on cost, or YOC for short. This
        article explains what it means, how to calculate it and what it cannot tell you.
      </p>

      <h2>What is yield on cost</h2>
      <p>YOC tells you what percentage of the money you put into a position comes back every year as dividends:</p>
      <p>
        <strong>YOC = annual dividends from the position / cost of the position × 100</strong>
      </p>
      <p>
        The cost is what you actually paid for the shares. If you bought in several steps, it is the average weighted by
        the number of shares. Today’s share price is not in the formula.
      </p>
      <p>
        The <strong>current dividend yield</strong>, by contrast, is based on today’s price: the annual dividend per
        share divided by the current share price. It tells you what the dividend would yield if you bought the stock
        today.
      </p>

      <h2>A worked example</h2>
      <p>
        The numbers are made up. They only explain the idea and say nothing about real stocks. You buy 100 shares at
        40 USD, 4,000 USD in total. The company pays 1.20 USD per share a year. Five years later it pays 2.00 USD per
        share and the stock costs 80 USD.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">At purchase</th>
            <th scope="col">After five years</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Share price</th>
            <td>40 USD</td>
            <td>80 USD</td>
          </tr>
          <tr>
            <th scope="row">Dividend per share per year</th>
            <td>1.20 USD</td>
            <td>2.00 USD</td>
          </tr>
          <tr>
            <th scope="row">Dividends from 100 shares per year</th>
            <td>120 USD</td>
            <td>200 USD</td>
          </tr>
          <tr>
            <th scope="row">Yield on cost (of 4,000 USD)</th>
            <td>3.0%</td>
            <td>5.0%</td>
          </tr>
          <tr>
            <th scope="row">Current dividend yield</th>
            <td>3.0%</td>
            <td>2.5%</td>
          </tr>
          <tr>
            <th scope="row">Value of the position</th>
            <td>4,000 USD</td>
            <td>8,000 USD</td>
          </tr>
        </tbody>
      </table>
      <p>
        Both numbers after five years are correct. YOC compares the dividend with what you once paid: 200 / 4,000 =
        5.0%. The current yield compares it with what the position is worth today: 2.00 / 80 = 2.5%. If you sold the
        position for 8,000 USD, you would give up an income of 200 USD, which is 2.5% of the money you would be holding.
      </p>

      <h3>When you keep buying</h3>
      <p>
        After five years you add another 100 shares at 80 USD, which costs 8,000 USD. The position now has 200 shares, a
        cost of 12,000 USD and an average of 60 USD per share. Annual dividends at 2.00 USD per share are 200 × 2.00 =
        400 USD. The YOC of the position is 400 / 12,000 = 3.33%, while the current yield stays at 2.5%. The new shares
        “earn” 2.5% on their own, and the older purchase pulls the YOC of the whole position up.
      </p>

      <h2>What yield on cost tells you and what it does not</h2>
      <p>
        It tells you how the dividend income from your money has developed. It helps you see how a company raises its
        dividend and how long you have held the stock. It does not tell you:
      </p>
      <ul>
        <li>
          <strong>Anything about price growth.</strong> The stock in the example doubled in price. The gain from the
          price is 8,000 − 4,000 = 4,000 USD, and it is not in the YOC.
        </li>
        <li>
          <strong>Whether holding pays off today.</strong> The money tied up in the 8,000 USD position yields 2.5%, not
          5%. When you compare with an alternative, such as another stock or a savings account, use the value of the
          position, not the original cost.
        </li>
        <li>
          <strong>That the dividend will stay.</strong> YOC uses today’s dividend. It can be cut or cancelled.
        </li>
        <li>
          <strong>The return of the whole portfolio.</strong> YOC is an income measure. The total return, price plus
          dividends, is calculated by other measures, for example TWR and XIRR.
        </li>
      </ul>
      <p>
        The later share price does not enter YOC at all. A stock can lose half its value and its YOC stays the same as
        long as the company pays the same dividend. YOC rises when the company raises the dividend, or when you buy more
        shares with a higher current yield than the position’s present YOC. The number alone therefore proves nothing
        about the quality of an investment.
      </p>

      <h2>Details where calculations differ</h2>
      <p>
        <strong>Gross or net dividends?</strong> Withholding tax is often deducted from dividends. To keep the numbers
        comparable, always use the same basis. With a hypothetical 15% withholding, 400 USD would leave 400 × 0.85 =
        340 USD, and the YOC of the position would be 340 / 12,000 = 2.83% instead of 3.33%. The rate is only an
        example. The real one depends on the country and your situation.
      </p>
      <p>
        <strong>Currency.</strong> For a foreign stock you have to convert. The cost is converted at the rate on the day
        you bought, and each dividend at the rate on the day it was paid. An example with made-up exchange rates, for a
        euro investor: 4,000 USD at 0.92 EUR per USD cost 3,680 EUR, and a dividend of 200 USD at 0.88 EUR per USD is
        176 EUR. The YOC in euros is 176 / 3,680 = 4.78%, in dollars it is 5.0%. The difference comes purely from the
        movement of the exchange rate. The same logic applies if you think in pounds, koruna or zloty.
      </p>
      <p>
        <strong>Over what period?</strong> You can use dividends actually received over the last 12 months, or an
        estimate for the next year (dividend per share times the number of shares). The estimate rests on a figure that
        can change.
      </p>

      <h2>What Portfyl shows</h2>
      <p>
        Portfyl does not show or calculate yield on cost as a separate number. It does show the figures from which you
        can work it out with the formula above. All of them are available in all plans.
      </p>
      <ul>
        <li>
          <strong>Positions, the Avg cost column.</strong> The average purchase price per share in the stock’s own
          currency. It is a running weighted average: when you buy more, the price is weighted by the number of shares,
          and when you sell, a share of the cost is removed from the position according to the average.
        </li>
        <li>
          <strong>Positions, the Dividends column.</strong> The sum of all dividends the position has paid over its whole
          life, not per year. It is in your chosen currency, and each payment is converted at the rate of its payment
          day.
        </li>
        <li>
          <strong>Dividends, known upcoming dates.</strong> For held stocks whose ex-dividend date is still ahead, the
          annual income as dividend per share times the number of shares, in the stock’s own currency.
        </li>
        <li>
          <strong>Dashboard, the Passive income card.</strong> An estimate of annual dividend income relative to the
          current value of the portfolio. That is the current yield, not YOC.
        </li>
      </ul>
      <p>
        For one position you work out YOC as the annual income from the calendar divided by the product of the average
        price and the number of shares. The position from the example (200 shares, an average price of 60 USD, an annual
        income of 400 USD) gives 400 / (60 × 200) = 400 / 12,000 = 3.33%. Both amounts must be in the same currency. For
        stocks the calendar does not show right now, because their next ex-dividend date is not known yet, take the
        dividend per share from the company or from your broker records.
      </p>
      <p>
        How dividends appear in Portfyl by month and how the forecast is calculated is covered in{" "}
        <a href="/en/dividend-tracker/">dividend tracker</a>. How to get your broker data into Portfyl is described in{" "}
        <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>. The overall result of a portfolio
        against an index is in <a href="/en/compare-portfolio-to-index/">how to compare your portfolio to an index</a>.
      </p>
    </>
  );
}
