// Body of /en/data-sources-and-privacy/ (see seo/pages/en-data-sources-and-privacy.js).
// English sibling of zdroje-dat-a-soukromi.jsx: a careful rewrite, not a literal
// translation, with the same product claims, all re-checked against the cloud
// edition code and the legal texts on 2026-12-14. UI names are the English
// interface strings. The layout owns the h1, the "updated" line and the call to
// action. This page is a summary: the binding text is the privacy policy and the
// terms, and the page says so. On purpose it names no market-data vendor and no
// hosting region, and it does not state whether product analytics is on, only
// that it needs consent. Change this page and the Czech one together.
export default function EnDataSourcesAndPrivacy() {
  return (
    <>
      <p>
        This page briefly explains where Portfyl gets its market data, what it stores about your portfolio, how it
        protects that data and how you can delete it. The binding texts are the
        {" "}<a href="/privacy?lang=en">Privacy Policy</a> and the <a href="/terms?lang=en">Terms of Service</a>. If
        this summary ever differs from them, they apply.
      </p>

      <h2>Market data: prices, exchange rates, dividends</h2>
      <p>
        Current prices of stocks and ETFs, daily price history, exchange rates, dividend data and index values come
        from third-party market-data providers. Portfyl does not create or verify them itself. The returns, currency
        conversion and dividends you see are then calculated from this data, as described in
        {" "}<a href="/en/how-portfyl-calculates-returns/">how Portfyl calculates returns</a>.
      </p>
      <ul>
        <li>
          <strong>Prices can be delayed.</strong> Next to a price, the app shows where it comes from and how recent it
          is. The history uses daily closing prices.
        </li>
        <li>
          <strong>Third-party data can be missing or wrong</strong>, especially for thinly traded securities. A missing
          price means an incomplete curve or a position valued at zero.
        </li>
        <li>
          <strong>If a data source goes down, we show the last known price.</strong> When a provider stops answering,
          Portfyl shows the last price it received and the time it was fetched, instead of zero. It keeps that last
          known price for a limited time only (at most 24 hours); after that the price is missing.
        </li>
        <li>
          <strong>We do not send market-data sources your personal data or your portfolio.</strong> They only receive
          tickers or security identifiers (for example an ISIN) and time periods, never your name, e-mail, number of
          shares or prices.
        </li>
      </ul>

      <h2>Data from your broker</h2>
      <p>There are two ways to get your data into Portfyl:</p>
      <ul>
        <li>
          <strong>By file:</strong> Trading 212 (CSV), Interactive Brokers (Flex XML), Degiro (CSV), XTB (XLSX) or your
          own CSV.
        </li>
        <li>
          <strong>By API connection:</strong> Trading 212, Interactive Brokers and eToro. You enter the API key
          yourself.
        </li>
      </ul>
      <p>What we store about your portfolio:</p>
      <ul>
        <li>
          transactions: buys, sells, dividends, deposits, withdrawals, fees, interest, currency conversions and splits,
          with dates, prices, currencies and exchange rates;
        </li>
        <li>the cash and the current positions reported by your broker;</li>
        <li>the state of the connection and of the synchronization;</li>
        <li>your broker API key, encrypted;</li>
        <li>instead of your broker account number, only an irreversible fingerprint that lets us recognize the same account;</li>
        <li>your notes on trades and your target weights, if you enter them.</li>
      </ul>
      <p>
        For a Trading 212 connection we also keep, for a short time, the raw history data needed to finish and check an
        import. We delete it 14 days after the synchronization ends, and older material kept for review after 90 days at
        the latest. The latest review record of each connection stays for as long as the account exists.
      </p>
      <p>
        <strong>Portfyl only reads your data.</strong> It never places orders and never sends withdrawal instructions.
        Where your broker allows it, create a read-only key for Portfyl. When you disconnect a broker in Portfyl, the
        stored key is deleted. You can also revoke the key at your broker at any time. How an import from Trading 212
        works is described in <a href="/en/trading-212-portfolio-tracker/">Trading 212 portfolio tracker</a>.
      </p>

      <h2>How we protect your data</h2>
      <ul>
        <li>
          <strong>Broker keys</strong> and webhook addresses for alerts are stored encrypted, using Google Cloud KMS. We
          do not write them to operational logs or to data exports.
        </li>
        <li>
          <strong>Encrypted connection.</strong> Portfyl is used over HTTPS only. The sign-in cookie cannot be read by
          scripts on the page.
        </li>
        <li>
          <strong>Separation of users.</strong> Each user’s data is separated from everyone else’s twice: in the
          application and directly in the database (row-level security).
        </li>
        <li>
          <strong>Sign-in.</strong> You enter your password with Google’s Firebase Authentication service, and Portfyl
          does not store it. For a signed-in session Portfyl stores only a fingerprint of the token, not the token
          itself. A session expires after 30 days, or after 14 days without use. You can sign out of all your other
          devices at once, and changing your password signs out the other sessions. When someone signs in to your
          account from a new device or country, we send you an e-mail.
        </li>
        <li>
          <strong>Operational logs</strong> contain neither portfolio content nor secrets, and we keep them for 30 days.
        </li>
        <li>
          <strong>Sign-up protection.</strong> When a new account is created, a check against bots (Cloudflare
          Turnstile) may run.
        </li>
        <li>
          <strong>Who processes the data, and where.</strong> The list of suppliers, the places where data is processed
          and the safeguards for transfers outside the EU are in the <a href="/privacy?lang=en">Privacy Policy</a>. The
          technical measures are summarized on the <a href="/security?lang=en">Security</a> page.
        </li>
      </ul>

      <h2>What we do not do with your data</h2>
      <ul>
        <li>
          <strong>We do not sell it.</strong>
        </li>
        <li>
          <strong>We do not use third-party advertising or tracking cookies.</strong>
        </li>
        <li>
          <strong>We do not send it to an AI assistant.</strong> Portfyl contains no AI assistant. The earlier one was
          removed in October 2026, together with the stored keys and settings it used.
        </li>
        <li>
          <strong>You do not get e-mails you did not ask for.</strong> We always send account e-mails: e-mail
          verification, password reset, a notice that your password changed, a notice of a sign-in from a new device or
          country, and a confirmation that an account was deleted. If you have a subscription, you also get e-mails
          about the subscription and payments. Optional e-mails, such as getting-started tips and reminders, are sent
          only if you switch them on in Settings. They are off by default and each one has an unsubscribe link.
        </li>
        <li>
          <strong>We run usage analytics only with your consent.</strong> We use PostHog, in its EU version. Screen
          recording is off, and we never collect your e-mail, name, portfolio content, transactions, amounts or notes.
          After you sign in, events are tied only to an internal account identifier. If you decline analytics or have
          not decided yet, nothing is sent to it. You can change your choice at any time in the cookie settings.
        </li>
      </ul>

      <h2>Export and deletion</h2>
      <p>
        <strong>Export.</strong> You can download the data of your workspace in Settings, under Data and privacy, either
        as JSON or as a ZIP of CSV files for a spreadsheet.
      </p>
      <p>
        <strong>Deleting your account.</strong> You delete your account in Settings, under Data and privacy. You read a
        warning (you can continue only after 10 seconds), type the name of your workspace and confirm your identity
        again with your password, or through Google. The deletion then happens <strong>immediately and cannot be
        undone</strong>. Your portfolios, transactions, notes, broker connections and your sign-in identity disappear
        from the database. They disappear from database backups within 7 days at the latest. If you have an active
        subscription, deleting the account ends it; what happens to the payment is set out in the
        {" "}<a href="/terms?lang=en">Terms of Service</a>.
      </p>
      <p>What remains after deletion, and for how long:</p>
      <ul>
        <li>
          one-way fingerprints of your e-mail and of broker data that prevent a repeated trial period: 90 days, and a
          fingerprint of the IP address for 30 days (these are not the data itself, only fingerprints);
        </li>
        <li>receipts and payment data held by the payment partner, who manages them on its own;</li>
        <li>technical records of notifications from the payment partner (without name, e-mail or payment data);</li>
        <li>a record that the deletion took place, with random identifiers and the time only: 30 days;</li>
        <li>delivery records of e-mails at the sending service;</li>
        <li>an analytics profile, if you agreed to analytics: at most 1 year;</li>
        <li>correspondence with support: 1 year after it was resolved;</li>
        <li>operational logs: 30 days.</li>
      </ul>
      <p>
        The complete list is in the <a href="/privacy?lang=en">Privacy Policy</a>.
      </p>

      <h2>Contact</h2>
      <p>
        Send questions about data, GDPR requests and security reports to
        {" "}<a href="mailto:support@portfyl.com">support@portfyl.com</a>. Back to the <a href="/en/">home page</a>.
      </p>
    </>
  );
}
