// Body of /en/trading-212-portfolio-tracker/ (see seo/pages/en-trading-212-portfolio-tracker.js).
// English version of sledovani-portfolia-trading-212.jsx: the same product
// claims (checked against the cloud edition code on 2026-11-28), written for
// an international reader. The layout owns the h1, the "updated" line, the
// advice note and the call to action.
export default function EnTrading212PortfolioTracker() {
  return (
    <>
      <p>
        Portfyl reads the trades, dividends and cash from your Trading 212 account and calculates performance,
        allocation and dividends for the whole portfolio. There are two ways to get the data in: connect through the
        Trading 212 API, or upload a CSV export. This page explains what you see from your account, how both methods
        work and where they have limits.
      </p>

      <h2>What you see from Trading 212 in Portfyl</h2>
      <ul>
        <li>
          <strong>Positions.</strong> The weight and value of every holding, so you can tell at a glance whether one
          stock or one sector makes up too large a part of the portfolio.
        </li>
        <li>
          <strong>Performance.</strong> The value of the portfolio over time and its growth in percent for the period
          you choose. You can compare your result with the S&amp;P 500, NASDAQ 100 or STOXX 50. How that works is
          covered in <a href="/en/portfolio-vs-benchmark/">portfolio vs benchmark</a>.
        </li>
        <li>
          <strong>Allocation.</strong> The portfolio by position, sector and currency. More in{" "}
          <a href="/en/portfolio-allocation/">portfolio allocation by sector, country and currency</a>.
        </li>
        <li>
          <strong>Dividends.</strong> Dividends received in the current year by month and by company, the total since
          tracking began, and an estimate of payments over the next twelve months. The estimate is based on past
          payments. It is not a promise that a company will actually pay. This dividend breakdown is part of the paid
          plans. Details are in <a href="/en/dividend-tracker/">dividend tracker</a>.
        </li>
        <li>
          <strong>Cash.</strong> When Portfyl knows about your cash from your data, it appears as its own item (Cash)
          in the allocation.
        </li>
      </ul>
      <p>
        Values are converted into the display currency you choose: US dollars, euros, pounds, Czech koruna or Polish
        zloty. Accounts at different brokers can sit side by side as separate portfolios. Portfyl calculates
        performance, allocation and dividends. It does not calculate income tax or prepare data for a tax return.
      </p>

      <h2>Two ways to load your data</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">API connection</th>
            <th scope="col">CSV file import</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">What you need</th>
            <td>An API key with read-only permissions</td>
            <td>The history export from Trading 212, no key</td>
          </tr>
          <tr>
            <th scope="row">Updates</th>
            <td>Manual or automatic synchronisation</td>
            <td>You upload a fresh export yourself</td>
          </tr>
          <tr>
            <th scope="row">Availability</th>
            <td>Paid plans only</td>
            <td>All plans</td>
          </tr>
        </tbody>
      </table>
      <p>
        What is in which plan is listed in the pricing on the <a href="/en/">home page</a>.
      </p>

      <h3>1. Connect through the API (read-only)</h3>
      <p>Portfyl connects to Trading 212 with an API key that you create at the broker:</p>
      <ol>
        <li>In the Trading 212 app open the menu (three horizontal lines) and choose <strong>Settings</strong>.</li>
        <li>Choose <strong>API (Beta)</strong>.</li>
        <li>
          Generate a key and tick all the permissions except <strong>Orders - Execute</strong>
          and <strong>Pies - Write</strong>.
        </li>
        <li>Copy the <strong>API key ID</strong> and the <strong>Secret key</strong> and paste them into Portfyl.</li>
      </ol>
      <p>
        With the key, Portfyl only reads data. It cannot trade or move money, which is why you leave the write
        permissions unticked. The key is stored encrypted.
      </p>
      <p>
        When you connect, Portfyl checks the key with Trading 212. The first synchronisation loads your current
        positions and the value of the account first, so you see an overview quickly. It then pulls the full history
        (trades, dividends, deposits and withdrawals) in the background, in parts, which takes a little longer. One
        key belongs to one portfolio, and the same key cannot be connected to two portfolios. As soon as you connect a
        real account, the sample data from the first-run setup disappears.
      </p>
      <p>
        You start a synchronisation by hand. In the settings you can also switch on an automatic one that runs daily
        at a time you set, or every few hours. The shortest possible interval depends on your plan.
      </p>

      <h3>2. Import a Trading 212 CSV export</h3>
      <ol>
        <li>In Trading 212 open <strong>History</strong> and choose <strong>Export history</strong>.</li>
        <li>Select the whole period and all data types.</li>
        <li>Upload the downloaded CSV file in Portfyl.</li>
      </ol>
      <p>
        Before anything is saved, Portfyl shows a preview: how many rows will be added, how many removed and how many
        are already in the portfolio. Only then do you confirm the import. You can undo it within 24 hours, as long as
        the portfolio has not changed in the meantime. A file can be at most 5 MB.
      </p>
      <p>
        Portfyl treats a Trading 212 export as the complete history of the account, so it <strong>replaces the content
        of the portfolio</strong> rather than adding to it. The preview shows what would be removed. Notes you wrote on
        trades are removed in the replacement. If the file contains an action that Portfyl cannot read, the import is
        rejected with a list of the problem rows and your existing data stays as it was. Portfyl also remembers how far
        the export reaches, so that an API synchronisation can continue from there.
      </p>
      <p>
        Transactions from other places can be uploaded in your own CSV file with the
        columns <code>date</code>, <code>ticker</code>, <code>type</code>, <code>shares</code>
        and <code>price</code>, and optionally <code>currency</code>. The row types are <code>buy</code>,
        {" "}<code>sell</code> and <code>dividend</code>.
      </p>

      <h2>Limits worth knowing about</h2>
      <ul>
        <li>
          <strong>Read-only.</strong> Portfyl only displays the data from your broker. You keep placing buys and sells
          at Trading 212.
        </li>
        <li>
          <strong>The API history can stop.</strong> If it contains types of corporate actions that Portfyl cannot
          process automatically, the history is not imported and the synchronisation ends in a “needs review” state.
          Your current positions and cash stay. Today Portfyl handles stock splits and spin-offs, and no other
          corporate actions.
        </li>
        <li>
          <strong>A CSV replaces the portfolio.</strong> Upload a file with the complete history and check the preview
          before you confirm.
        </li>
        <li>
          <strong>Trading 212 names can change.</strong> The steps above match the guide inside Portfyl as of 28
          November 2026. Trading 212 may rename menus or permissions or change the shape of the export.
        </li>
        <li>
          <strong>Market data comes from publicly available sources.</strong> Prices and company data can be delayed,
          or missing altogether for thinly traded securities.
        </li>
        <li>
          <strong>Other brokers.</strong> Besides Trading 212, Portfyl supports Interactive Brokers, eToro, DEGIRO and
          XTB. For other brokers you use your own CSV.
        </li>
      </ul>

      <h2>Frequently asked questions</h2>
      <h3>Can Portfyl trade for me?</h3>
      <p>No. Portfyl only reads and displays the data from your broker.</p>
      <h3>What happens when I disconnect Trading 212?</h3>
      <p>
        Portfyl deletes the stored key and the last snapshot of positions and cash. The transactions already in the
        portfolio stay. You can delete your account and your data at any time.
      </p>
      <h3>Can an import be undone?</h3>
      <p>A file import can, within 24 hours, as long as the portfolio has not changed in the meantime.</p>
      <h3>Do I need an API key to use Portfyl?</h3>
      <p>
        No. Uploading a CSV export is enough, and the API key is just the second option. The difference is that with a
        CSV you upload a new file yourself whenever you want the data to be current.
      </p>
    </>
  );
}
