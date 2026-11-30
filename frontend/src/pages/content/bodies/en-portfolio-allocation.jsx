// Body of /en/portfolio-allocation/ (see seo/pages/en-portfolio-allocation.js).
// English version of rozlozeni-portfolia.jsx: the same product claims (checked
// against the cloud edition code on 2026-11-28), with the currency example
// written for a euro investor. UI names are the English interface strings. The
// layout owns the h1, the "updated" line, the advice note and the call to action.
export default function EnPortfolioAllocation() {
  return (
    <>
      <p>
        Five stocks from one industry, or from five? Most of the portfolio in one currency, or in three? Portfyl works
        out the allocation from the trades you upload from your broker or in your own CSV file, and shows it in the
        currency you choose (USD, EUR, GBP, CZK or PLN). For an investor who counts in euros, pounds or koruna the
        interesting part is currency exposure: how much of the portfolio moves with the dollar, the euro or the pound,
        even when the names of the stocks do not tell you. This page explains what you see of the allocation, how the
        groups are determined and where the limits are.
      </p>

      <h2>What you see of the allocation and where</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">View</th>
            <th scope="col">Where in the app</th>
            <th scope="col">Availability</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Positions: weight and value of every position held</th>
            <td>Allocation page</td>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Sectors</th>
            <td>Allocation page, Sector Allocation card</td>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Asset type (stocks, ETFs, funds and others)</th>
            <td>Allocation page, Asset Type card</td>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Currencies</th>
            <td>Allocation page, Currency Exposure card</td>
            <td>All plans</td>
          </tr>
          <tr>
            <th scope="row">Countries, and also sectors and categories with a switch and total gain</th>
            <td>Portfolio composition card on the dashboard</td>
            <td>Paid plans only</td>
          </tr>
          <tr>
            <th scope="row">Target weights and the deviation from them</th>
            <td>Allocation page, at the bottom</td>
            <td>All plans</td>
          </tr>
        </tbody>
      </table>
      <p>
        So the split by country is only on the dashboard and only in the paid plans. What is in which plan is listed in
        the pricing on the <a href="/en/">home page</a>.
      </p>
      <p>
        The value of a position is the current price times the number of shares, converted to your chosen currency at
        the current exchange rate. You change the display currency in the settings. Weights therefore change even when
        you do not change the number of shares: it is enough for prices or exchange rates to move.
      </p>
      <p>
        On the Allocation page, groups with a weight of up to 2% are merged into one “Other” item in the chart, and you
        see its members when you hover over it. The Portfolio composition card on the dashboard shows at most eight
        groups. If the portfolio knows about cash (from the Trading 212 connection or from deposits and withdrawals in
        the history), it appears as its own group among sectors, asset types and currencies. It does not appear among
        countries, because cash has no country.
      </p>

      <h2>Currency exposure for a euro, sterling or other non-dollar investor</h2>
      <p>
        The value of a portfolio in your own currency changes not only with the prices of the stocks but also with the
        exchange rate. The Currency Exposure card therefore shows how much of the portfolio each currency makes up. By
        currency we mean <strong>the currency a security is traded in</strong>. It is not the currency in which the
        company earns its money, and it is not the display currency. A stock of a US company quoted in dollars counts
        as dollars, wherever it sells. A stock quoted in London in pence is converted by Portfyl to pounds. Cash counts
        in its own currency.
      </p>
      <p>An example with made-up numbers, a portfolio worth 10,000 EUR:</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Currency</th>
            <th scope="col">What is in it</th>
            <th scope="col">Value</th>
            <th scope="col">Weight</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">USD</th>
            <td>stocks quoted in dollars</td>
            <td>5,000 EUR</td>
            <td>50%</td>
          </tr>
          <tr>
            <th scope="row">EUR</th>
            <td>an ETF quoted in euros, 2,000 EUR, and cash, 1,000 EUR</td>
            <td>3,000 EUR</td>
            <td>30%</td>
          </tr>
          <tr>
            <th scope="row">GBP</th>
            <td>a UK stock quoted in London</td>
            <td>2,000 EUR</td>
            <td>20%</td>
          </tr>
        </tbody>
      </table>
      <p>
        When the euro strengthens against the dollar, the value of the US stocks in euros falls even if their price in
        dollars stays the same. Currency exposure shows how much of the portfolio reacts to such a move. It does not
        tell you what the right value should be. An investor who counts in koruna, zloty or pounds sees the same view
        in their own currency.
      </p>
      <p>
        One thing to be careful about. Currency means the currency of the quotation, not the currency of the assets
        inside a fund. An ETF on US stocks quoted in euros counts as euros in the table, and Portfyl does not look at
        whether the fund is currency-hedged either. Your real exposure to the dollar can be higher than the card shows.
      </p>

      <h2>How groups are determined and what Portfyl does not do</h2>
      <ul>
        <li>
          <strong>Sector and country come from publicly available company data.</strong> For individual stocks it is
          the company’s sector and country. Portfyl takes the names from the source, so they are in English (for
          example Technology).
        </li>
        <li>
          <strong>An ETF is not broken down into its holdings.</strong> Portfyl does not do a so-called look-through of
          funds, and a whole ETF belongs to one group. For ETFs and funds that have no sector, the fund category is
          used as the sector, and if the source has none, the group “Diversified ETF”. For the country, the fund’s
          region or market is used, and if that is missing, “Other”. A portfolio that is largely ETFs can therefore look
          less spread out by sector and country than it really is.
        </li>
        <li>
          <strong>Asset type comes from the kind of security.</strong> It distinguishes, for example, stocks (Stocks),
          ETFs (ETFs), funds (Funds), cryptocurrencies (Crypto) or bonds (Bonds). It is not a split into equities,
          bonds and other asset classes as wealth managers know it.
        </li>
        <li>
          <strong>Weights are not calculated from the same base everywhere.</strong> The weight of a position is based
          on the value of the positions held, without cash. For sectors, asset types and currencies cash is part of the
          base, so the same stock can have a slightly different weight in two places. Country weights are calculated
          from positions only.
        </li>
        <li>
          <strong>Data from the source can be incomplete or delayed.</strong> For thinly traded securities the sector
          or country is missing and the position ends up in the group “Other”. If there is no price for a position, its
          value counts as 0 and it is marked “no price” in the positions table. A stale price is marked too.
        </li>
        <li>
          <strong>Portfyl only shows the allocation.</strong> It does not say which allocation is right, and it does not
          trade.
        </li>
      </ul>

      <h2>Target weights and deviation</h2>
      <p>
        For your positions you can set target weights in percent, or group them into your own groups. The target is set
        on a specific position (ticker), not on a sector or a currency. The total must not exceed 100%, but you do not
        have to set everything at once, and you can also save an incomplete plan. There is also a button that pre-fills
        the targets with the current weights. Portfyl then shows by how many percentage points the actual weight differs
        from the target and by what value the position would have to change to reach it. Positions without a target
        also appear in the overview, just without a deviation. Target weights are calculated from positions without
        cash.
      </p>
      <p>It is a tool for keeping to your own plan. It does not tell you which target weights to choose.</p>

      <h2>Frequently asked questions</h2>
      <h3>Does Portfyl break an ETF down into individual companies, countries and sectors?</h3>
      <p>
        No. A whole ETF counts as one position in one group, according to its category and region as given by the data
        source.
      </p>
      <h3>Why did the weights change although I did not trade?</h3>
      <p>
        Weights are calculated from current prices and exchange rates. A stock that rises gets a bigger weight than
        before, and an exchange rate move changes the weight of positions in foreign currencies.
      </p>
      <h3>Why do I see a slightly different weight for the same stock in two places?</h3>
      <p>
        The weight of a position is calculated without cash, while the weight in sectors, asset types and currencies is
        calculated with cash, if Portfyl knows about it.
      </p>
      <h3>Where do I find the allocation by country?</h3>
      <p>
        In the Portfolio composition card on the dashboard, where you switch between sectors, countries and categories.
        It is part of the paid plans.
      </p>

      <h2>Related</h2>
      <p>
        How the portfolio develops and how it compares with an index is covered in{" "}
        <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>, or in{" "}
        <a href="/en/compare-portfolio-to-index/">how to compare your portfolio to an index</a>. How much of the
        portfolio flows in as dividends is shown in <a href="/en/dividend-tracker/">dividend tracker</a>. How to get
        Trading 212 data into Portfyl is explained in{" "}
        <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>.
      </p>
    </>
  );
}
