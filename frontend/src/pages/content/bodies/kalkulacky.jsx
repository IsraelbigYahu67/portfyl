import { CONTENT_PAGES } from "../../../seo/pages";
import { pagesUnderPrefix } from "../../../lib/calculators/registryList";
import "../calculators/Calculator.css";

// The list is built from the content-page registry by path prefix
// (/kalkulacky/), so a new calculator shows up here by being registered and
// nowhere else. Never write the entries by hand.
export default function Kalkulacky() {
  const calculators = pagesUnderPrefix(CONTENT_PAGES);
  return (
    <>
      <p>
        Jednoduché kalkulačky pro lidi, kteří investují do akcií a ETF. Zadáte vlastní čísla, výsledek dostanete hned a nic se neposílá na server.
        Nemusíte se registrovat. Výpočty jsou modely s předpoklady, které jsou u každé kalkulačky popsané, a nezaručují budoucí výsledek.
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
        Portfyl počítá výkonnost, rozložení a dividendy přímo z vašich skutečných obchodů. <a href="/#funkce">Vyzkoušejte živé ukázky</a>.
      </p>
    </>
  );
}
