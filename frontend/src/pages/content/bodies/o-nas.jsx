// Body of /o-nas/ (see seo/pages/o-nas.js). The layout owns the h1, the "updated"
// line and the call to action. The story is the owner's own (2026-12-19); every
// product claim was checked against the code and the Terms (claim table in
// docs/seo/content-drafts/o-nas.md). It promises nothing about future plans.
export default function ONas() {
  return (
    <>
      <p>
        Portfyl je webová aplikace pro přehled a analýzu vlastního investičního portfolia. Nahrajete do ní historii
        obchodů od svého brokera a na jednom místě uvidíte hodnotu portfolia, výnos, rozložení, dividendy a srovnání
        s indexem.
      </p>

      <h2>Proč Portfyl vznikl</h2>
      <p>
        Jmenuji se Jakub Zoubek a Portfyl jsem začal stavět v roce 2026 pro sebe. Byl to nástroj, který běžel jen na mém
        počítači a ukazoval mi jedno jediné portfolio: moje. Když mi začal dobře sloužit, rozhodl jsem se ho zpřístupnit
        i ostatním. Dnes je Portfyl zatím v uzavřeném testování.
      </p>

      <h2>Kdo Portfyl provozuje</h2>
      <p>
        Portfyl provozuji já jako fyzická osoba podnikající v České republice. Úplné údaje o provozovateli najdete
        v <a href="/terms?lang=cs">obchodních podmínkách</a>. Za obsah tohoto webu odpovídám také já. Když v něm najdete
        chybu, napište na <a href="mailto:support@portfyl.com">support@portfyl.com</a> a opravím ji.
      </p>

      <h2>Co Portfyl umí</h2>
      <ul>
        <li>
          <strong>Import od brokera.</strong> Soubory z Trading 212, Interactive Brokers, Degiro a XTB nebo vlastní CSV.
          Trading 212, Interactive Brokers a eToro jde připojit i přes API.
        </li>
        <li>
          <strong>Hodnota a výnos.</strong> Vývoj portfolia v čase a výnos počítaný dvěma způsoby. Postup popisuje
          {" "}<a href="/metodika-vypoctu/">metodika výpočtů</a>.
        </li>
        <li>
          <strong>Srovnání s indexem.</strong> Více ve článku
          {" "}<a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání s indexem</a>.
        </li>
        <li>
          <strong>Rozložení a dividendy.</strong> <a href="/rozlozeni-portfolia/">Rozložení portfolia</a> podle pozic,
          sektorů, zemí a měn a <a href="/sledovani-dividend/">dividendy po měsících</a>.
        </li>
      </ul>

      <h2>Co Portfyl záměrně nedělá</h2>
      <ul>
        <li>
          <strong>Neradí, co koupit nebo prodat.</strong> Není investiční poradce ani obchodník s cennými papíry
          a neposkytuje investiční doporučení ani daňové poradenství.
        </li>
        <li><strong>Nezadává obchody ani výběry.</strong> Data od brokera jen čte.</li>
        <li><strong>Nedrží vaše peníze ani cenné papíry.</strong> Ty zůstávají u vašeho brokera.</li>
        <li><strong>Neslibuje výnosy.</strong> Minulé výsledky nezaručují budoucí.</li>
        <li>
          <strong>Neprodává vaše data.</strong> Co o vás ukládá a proč, shrnuje stránka
          {" "}<a href="/zdroje-dat-a-soukromi/">zdroje dat a soukromí</a>.
        </li>
      </ul>

      <h2>Z čeho se Portfyl financuje</h2>
      <p>
        Vývoj a provoz zatím platím sám. Portfyl má bezplatný tarif a připravuje placené tarify s měsíčním předplatným,
        které si zatím koupit nejde. Reklamy na Portfylu nejsou.
      </p>

      <h2>Kontakt</h2>
      <p>
        S dotazy, chybami i nápady pište na <a href="mailto:support@portfyl.com">support@portfyl.com</a>.
      </p>
    </>
  );
}
