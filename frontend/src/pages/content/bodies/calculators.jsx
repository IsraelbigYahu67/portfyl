import { CONTENT_PAGES } from "../../../seo/pages";
import { pagesUnderPrefix } from "../../../lib/calculators/registryList";
import "../calculators/Calculator.css";

// English index of the free calculators. The list is built from the
// content-page registry by path prefix (/en/calculators/), so a new English
// calculator shows up here by being registered and nowhere else. Never write
// the entries by hand.
export default function Calculators() {
  const calculators = pagesUnderPrefix(CONTENT_PAGES, { prefix: "/en/calculators/", language: "en" });
  return (
    <>
      <p>
        Simple calculators for people who invest in stocks and ETFs. You enter your own numbers, you get the result straight away, and nothing is sent to
        a server. You do not need to sign up. All amounts are in Czech koruna (CZK). The calculations are models with assumptions that are explained on
        each page, and they do not guarantee future results.
      </p>
      <ul className="calc-index">
        {calculators.map((page) => (
          <li key={page.path}>
            <a href={page.path}>{page.heading ?? page.title}</a>
            <p>{page.description}</p>
          </li>
        ))}
      </ul>
      <p>
        Portfyl calculates performance, allocation and dividends straight from your own trades. <a href="/en/#funkce">Try the live examples</a>.
      </p>
    </>
  );
}
