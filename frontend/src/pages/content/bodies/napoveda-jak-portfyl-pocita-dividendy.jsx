// Help article 4 (growth plan G2): how dividends are counted. Written from
// backend/t212_sync.py (_finalize_dividend_event: the paid amount, one row per
// provider event), backend/routers/portfolio.py (T212 CSV normalisation, get_summary,
// _received_dividend_in_currency, the dividend forecast), backend/cash_ledger.py
// (signed_cash), the frontend pages/Dividends.jsx and the Czech strings in
// i18n/messages/cs.js. The gross-plus-withholding netting that the IBKR, Degiro and
// XTB importers share (backend/importers/dividends.py) is deliberately NOT described
// here: those importers run on synthetic fixtures and are not advertised yet (growth
// plan section 2). When one of the files above changes, change this text and the
// lastmod in seo/pages/napoveda-jak-portfyl-pocita-dividendy.js.
export default function Body() {
  return (
    <>
      <p>
        Portfyl počítá dividendu jako částku, kterou vám broker skutečně vyplatil, tedy po srážkové dani. Jedna výplata je
        jeden řádek. Tento článek ukazuje, odkud se ta částka bere podle toho, jak data do Portfylu dostanete, a kde
        dividendy uvidíte.
      </p>

      <h2>Odkud se částka bere</h2>
      <table>
        <thead>
          <tr><th>Zdroj dat</th><th>Jaká částka se počítá</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>Trading 212 přes API</td>
            <td>
              Částka, kterou Trading 212 u výplaty uvádí jako vyplacenou. Řádek si pamatuje i počet kusů a dividendu na kus
              před zdaněním, ale počítá se vyplacená částka. Datum je den výplaty.
            </td>
          </tr>
          <tr>
            <td>Export CSV z Trading 212</td>
            <td>Částka ve sloupci Total u řádku dividendy, tedy to, co se na účet skutečně připsalo.</td>
          </tr>
          <tr>
            <td>Vlastní CSV ve formátu Portfylu</td>
            <td>
              Počet kusů krát cena v řádku typu dividend. Do sloupce price proto patří čistá dividenda na jeden kus, tedy to,
              co vám přišlo, děleno počtem kusů.
            </td>
          </tr>
        </tbody>
      </table>
      <p>
        Portfyl srážkovou daň neodhaduje žádným pevným procentem. Pokud Trading 212 u výplaty skutečnou částku neuvede,
        Portfyl ji nevymýšlí a import historie se zastaví, místo aby zapsal vymyšlené číslo.
      </p>

      <h2>Jedna výplata, jeden řádek</h2>
      <ul>
        <li>
          Při synchronizaci s Trading 212 má každá výplata od brokera vlastní identifikátor. Opakovaná synchronizace proto
          tutéž dividendu nezapíše podruhé.
        </li>
        <li>
          Stejný soubor CSV můžete nahrát znovu. Řádky, které už v portfoliu jsou, se přeskočí jako duplikáty (viz{" "}
          <a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a>).
        </li>
        <li>
          Když používáte export CSV i API, Portfyl se výplaty z obou zdrojů snaží spárovat, aby se nepočítaly dvakrát. Po
          nahrání exportu z Trading 212 se také ignorují starší události z API, které export už pokrývá.
        </li>
      </ul>

      <h2>Kde dividendy uvidíte</h2>
      <ul>
        <li>
          Dashboard, karta Celkový zisk: dividendy jsou jednou ze složek zisku. V Analýze je jejich součet vidět u Čistého
          zisku jako „Div.“.
        </li>
        <li>
          Stránka Dividendy, karta Přijaté dividendy: sloupce po měsících od začátku letošního roku, měsíční průměr a údaj
          Celkem za celou dobu. Přijaté dividendy a výhled na příští měsíce vycházejí z analýzy dividend, která patří do
          plánů Investor a vyšší.
        </li>
      </ul>

      <h2>Dividendy v jiné měně</h2>
      <p>
        Dividenda se vyplácí v měně, kterou vám broker připsal na účet. Když zobrazujete portfolio v jiné měně, Portfyl
        částku přepočítá. Většina přehledů to dělá kurzem ze dne výplaty, některé karty dnešním kurzem. Podrobně to popisuje
        článek <a href="/napoveda/jak-portfyl-prepocitava-meny/">Jak Portfyl přepočítává měny</a>.
      </p>

      <h2>Když dividenda chybí nebo nesedí</h2>
      <ol>
        <li>
          Zkontrolujte, že import pokrývá datum výplaty. U Trading 212 přes API se podívejte na stav historie: dokud není
          Historie importována, mohou nejnovější nebo nejstarší výplaty chybět.
        </li>
        <li>
          Pokud je stav Ke kontrole, historie se zatím nenaimportovala vůbec. Postup je v článku{" "}
          <a href="/napoveda/pripojeni-trading-212-pres-api/">Jak připojit Trading 212 přes API klíč</a>.
        </li>
        <li>
          Porovnejte částku s tím, co vám broker skutečně připsal na účet, ne s hrubou dividendou z oznámení firmy. Portfyl
          počítá to první.
        </li>
        <li>
          Pokud rozdíl zůstává, pošlete na <a href="mailto:support@portfyl.com">support@portfyl.com</a> název akcie, datum
          výplaty a částku, kterou čekáte.
        </li>
      </ol>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/proc-se-vynos-lisi-od-brokera/">Proč se výnos v Portfylu liší od čísla u brokera</a></li>
        <li><a href="/napoveda/jak-portfyl-prepocitava-meny/">Jak Portfyl přepočítává měny</a></li>
      </ul>
    </>
  );
}
