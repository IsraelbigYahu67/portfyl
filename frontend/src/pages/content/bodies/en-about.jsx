// Body of /en/about/ (see seo/pages/en-about.js), the English version of
// bodies/o-nas.jsx. Keep the two in step: same facts, same order.
export default function EnAbout() {
  return (
    <>
      <p>
        Portfyl is a web app for tracking and analysing your own investment portfolio. You load your trade history from
        your broker and see its value, return, allocation, dividends and a comparison with an index in one place.
      </p>

      <h2>Why Portfyl exists</h2>
      <p>
        My name is Jakub Zoubek and I started building Portfyl in 2026 for myself. It was a tool that ran only on my own
        computer and showed a single portfolio: mine. Once it served me well, I decided to open it to others. Portfyl is
        currently in a closed test.
      </p>

      <h2>Who runs Portfyl</h2>
      <p>
        I run Portfyl as a sole trader based in the Czech Republic. The full operator details are in the
        {" "}<a href="/terms?lang=en">Terms of Service</a>. I am also responsible for the content of this website. If you
        find a mistake, write to <a href="mailto:support@portfyl.com">support@portfyl.com</a> and I will fix it.
      </p>

      <h2>What Portfyl does</h2>
      <ul>
        <li>
          <strong>Import from your broker.</strong> Files from Trading 212, Interactive Brokers, Degiro and XTB, or your
          own CSV. Trading 212, Interactive Brokers and eToro can also be connected through their API.
        </li>
        <li>
          <strong>Value and return.</strong> How the portfolio develops over time and its return, calculated in two ways.
          The method is described in <a href="/en/how-portfyl-calculates-returns/">how we calculate returns</a>.
        </li>
        <li>
          <strong>Comparison with an index.</strong> See
          {" "}<a href="/en/portfolio-vs-benchmark/">portfolio performance vs a benchmark</a>.
        </li>
        <li>
          <strong>Allocation and dividends.</strong> <a href="/en/portfolio-allocation/">Portfolio allocation</a> by
          position, sector, country and currency, and <a href="/en/dividend-tracker/">dividends by month</a>.
        </li>
      </ul>

      <h2>What Portfyl deliberately does not do</h2>
      <ul>
        <li>
          <strong>It does not tell you what to buy or sell.</strong> It is not an investment adviser or a securities
          dealer, and it gives no investment recommendations or tax advice.
        </li>
        <li><strong>It places no trades or withdrawals.</strong> It only reads data from your broker.</li>
        <li><strong>It does not hold your money or securities.</strong> They stay with your broker.</li>
        <li><strong>It promises no returns.</strong> Past performance does not guarantee future results.</li>
        <li>
          <strong>It does not sell your data.</strong> What it stores and why is summarised in
          {" "}<a href="/en/data-sources-and-privacy/">data sources and privacy</a>.
        </li>
      </ul>

      <h2>How Portfyl is funded</h2>
      <p>
        For now I pay for development and running costs myself. Portfyl has a free plan and is preparing paid plans with a
        monthly subscription, which you cannot buy yet. There are no ads on Portfyl.
      </p>

      <h2>Contact</h2>
      <p>
        Send questions, bugs and ideas to <a href="mailto:support@portfyl.com">support@portfyl.com</a>.
      </p>
    </>
  );
}
