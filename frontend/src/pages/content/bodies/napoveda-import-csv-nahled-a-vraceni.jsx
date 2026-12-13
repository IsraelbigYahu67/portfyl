// Help article 2 (growth plan G2): importing a CSV, the duplicate-aware preview
// and the 24-hour undo. Written from backend/routers/portfolio.py
// (import-csv/preview, commit, undo), backend/import_workflow.py (duplicates),
// backend/import_undo.py (the 24-hour recovery point), backend/routers/portfolio.py
// _parse_import_content (formats, mandatory replace for Trading 212), the frontend
// pages/Import.jsx and the Czech strings in i18n/messages/cs.js. When one of those
// changes, change this text and the lastmod in seo/pages/napoveda-import-csv-nahled-a-vraceni.js.

// TODO(SEO plan S8): the guide "how to download the Trading 212 export" is not published
// yet (draft: docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212.md, planned path
// "/jak-stahnout-vypis-z-trading-212/"). Until it is registered the path stays null and
// the link is not rendered: a placeholder path answered 404 in production (2026-12-13).
// Set the real path here once that page is registered; this is the only place in this
// article that names it, and napoveda-pages.test.jsx checks it against the registered pages.
const T212_EXPORT_GUIDE_PATH = null;

export default function Body() {
  return (
    <>
      <p>
        Import souboru v Portfylu má dvě pojistky. Nejdřív uvidíte náhled a nic se neuloží, dokud změny nepotvrdíte. A když
        už je soubor naimportovaný, můžete ho do 24 hodin vrátit. Import souboru je zdarma v každém plánu.
      </p>

      <h2>Než začnete: soubor z Trading 212</h2>
      <p>
        Nejčastější je export historie z Trading 212. V Trading 212 otevřete History a zvolte Export history. Vyberte celé
        období a všechny typy dat, stáhněte CSV a nahrajte ho do Portfylu.
        {T212_EXPORT_GUIDE_PATH ? (
          <>
            {" "}Podrobný návod s obrázky je v článku <a href={T212_EXPORT_GUIDE_PATH}>Jak stáhnout export z Trading 212</a>.
          </>
        ) : null}
      </p>

      <h2>Import krok za krokem</h2>
      <ol>
        <li>V menu Portfylu otevřete Import. Nahoře uvidíte čtyři kroky: Výběr zdroje, Náhled změn, Potvrzení importu a Výsledek / vrácení.</li>
        <li>
          Přetáhněte soubor do rámečku, nebo na něj klikněte a soubor vyberte. Přijímá se CSV, XML a XLSX do 5 MiB. Formát
          se pozná automaticky, nic nevybíráte.
        </li>
        <li>Klikněte na Náhled importu. Zatím se nic neukládá.</li>
        <li>Projděte náhled (co v něm je, popisuje další část) a klikněte na Pokračovat k potvrzení.</li>
        <li>
          Zkontrolujte souhrn a potvrďte tlačítkem Importovat transakce, nebo u nahrazení Nahradit portfolio. Tlačítko
          Zpět na náhled vás vrátí o krok zpět.
        </li>
        <li>Uvidíte výsledek: kolik transakcí se naimportovalo, kolik duplikátů se přeskočilo a do kdy lze import vrátit.</li>
      </ol>

      <h2>Co ukazuje náhled</h2>
      <p>V náhledu jsou čtyři čísla:</p>
      <ul>
        <li>Aktuálně: kolik transakcí je teď v portfoliu.</li>
        <li>Přidáno: kolik jich import přidá.</li>
        <li>Odstraněno: kolik jich import smaže. U přidávání je to nula.</li>
        <li>Po importu: kolik jich v portfoliu bude celkem.</li>
      </ul>
      <p>
        Pod čísly je věta o počtu přidaných transakcí, o přeskočených duplikátech a o řádcích souboru, které Portfyl poznal,
        ale nenaimportoval (třeba čistě informační řádky), s důvodem u každé skupiny. Vedle toho je tabulka s prvními
        řádky, které se přidají. Soubor můžete kdykoli zahodit tlačítkem Zrušit náhled.
      </p>

      <h2>Jak Portfyl pozná duplikát</h2>
      <p>
        Duplikát je přesně ten samý řádek, který už v portfoliu je, nebo který je v souboru dvakrát. Pokud broker dal řádku
        v exportu vlastní ID (Trading 212 ho v exportu má), pozná se řádek podle něj. Bez ID se porovnává datum, typ,
        ticker, počet kusů, cena, částka, měna a poznámka. Duplikáty se přeskočí a v náhledu je uvidíte jako „Přeskočí se
        přesné duplikáty“.
      </p>
      <p>
        Prakticky to znamená, že stejný soubor můžete nahrát znovu a nic se nezdvojí. Import, který by nic nepřidal,
        skončí zprávou, že se naimportovalo nula transakcí.
      </p>

      <h2>Přidání, nebo nahrazení</h2>
      <ul>
        <li>
          Export z Trading 212 obsahuje celou historii účtu, proto vždy nahradí celé portfolio. Náhled to řekne červeně:
          „Rozpoznané exporty z Trading 212 nahradí celé portfolio.“ Do prázdného portfolia se nic nenahrazuje, protože
          není co odstranit.
        </li>
        <li>
          Vlastní CSV ve formátu Portfylu se standardně přidává k tomu, co už v portfoliu je. Chcete-li portfolio nahradit,
          zaškrtněte před náhledem Nahradit stávající portfolio. Náhled pak přesně ukáže, co by se odstranilo. Při prvním
          importu do prázdného portfolia tato volba není.
        </li>
      </ul>
      <p>
        Nahrazení smaže všechny transakce v tomto portfoliu, i ty, které jste přidali ručně, a spolu s nimi poznámky k
        obchodům. Potvrzovací tlačítko je proto červené. Vrácení importu (níže) vám ale všechno obnoví.
      </p>

      <h2>Soubor jiného brokera než ten v portfoliu</h2>
      <p>
        Portfyl drží data každého brokera v samostatném portfoliu. Když nahrajete soubor brokera a vybrané portfolio už
        obsahuje data jiného brokera (nebo ukázková či vlastní data), Portfyl založí nové portfolio pojmenované podle
        brokera a import do něj pošle. V náhledu to uvidíte a můžete zvolit tlačítko Raději importovat do (název původního portfolia).
        Souvislosti vysvětluje článek <a href="/napoveda/vice-portfolii/">Více portfolií v Portfylu</a>.
      </p>
      <p>
        Pozor na jednu věc: když nové portfolio vytvořit nejde (například proto, že váš plán povoluje jen jedno), jde import
        do vybraného portfolia. U exportu z Trading 212 to znamená nahrazení, takže v náhledu zkontrolujte číslo
        Odstraněno.
      </p>

      <h2>Vrácení importu do 24 hodin</h2>
      <p>
        Po každém potvrzeném importu si Portfyl uloží stav portfolia, jaký byl před ním. Na stránce Import pak uvidíte
        rámeček „Poslední import lze vrátit“ s textem „K dispozici do …, pokud se portfolio nezmění“. Vrácení provedete
        takto:
      </p>
      <ol>
        <li>Klikněte na Vrátit poslední import.</li>
        <li>V potvrzovacím okně „Vrátit poslední import?“ klikněte na Vrátit import.</li>
        <li>Portfyl obnoví portfolio přesně do stavu před importem, včetně poznámek k obchodům. Potvrdí to zpráva „Poslední import vrácen“.</li>
      </ol>
      <p>Pravidla vrácení:</p>
      <ul>
        <li>Platí 24 hodin od importu. Pak možnost zmizí.</li>
        <li>
          Vrátit jde jen poslední import v daném portfoliu. Každý další import přepíše uložený stav, takže starší už vrátit
          nejde.
        </li>
        <li>
          Funguje jen tehdy, když se portfolio od importu nezměnilo. Jakmile přidáte nebo smažete transakci, nebo se do
          portfolia zapíše něco jiného, vrácení se nepovede a Portfyl to napíše („Vrácení se neprovedlo“).
        </li>
        <li>Vrácení není záloha. Po uplynutí 24 hodin se k původnímu stavu dostanete jen tak, že data nahrajete znovu.</li>
      </ul>

      <h2>Když import neprojde</h2>
      <p>
        Pokud soubor nejde přečíst, uvidíte červený rámeček „Import se neprovedl“ s důvodem a v portfoliu se nic nezmění.
        Text důvodu vrací server a ukazuje se anglicky. Nejčastější důvody:
      </p>
      <ul>
        <li>Soubor je větší než 5 MiB.</li>
        <li>Soubor není export, který Portfyl zná, a není ve formátu Portfylu (viz níže).</li>
        <li>V souboru je řádek s chybou, třeba prázdný ticker nebo počet kusů. Zpráva uvede číslo řádku.</li>
        <li>
          Mezi náhledem a potvrzením se portfolio nebo soubor změnilo, například mezitím doběhla synchronizace s brokerem. Pak Portfyl napíše „Portfolio
          se změnilo. Zobrazte náhled souboru znovu.“ Stačí soubor nahrát a udělat náhled znovu.
        </li>
      </ul>

      <h2>Vlastní CSV ve formátu Portfylu</h2>
      <p>
        Když pro svého brokera nemáte export, který by Portfyl uměl přečíst, připravte si vlastní CSV. Ukázku si stáhnete
        tlačítkem Stáhnout ukázku na stránce Import. Soubor má tyto sloupce:
      </p>
      <ul>
        <li>date: datum, například 2026-03-15.</li>
        <li>ticker: symbol, například AAPL.</li>
        <li>type: jedna ze tří hodnot buy, sell nebo dividend.</li>
        <li>shares: počet kusů, větší než nula.</li>
        <li>price: cena za kus, větší než nula. U dividendy je to dividenda na jeden kus.</li>
        <li>currency: tříznaková měna. Když sloupec vynecháte, použije se USD.</li>
        <li>notes: poznámka, nepovinná.</li>
      </ul>
      <p>
        Vlastní CSV umí jen řádky buy, sell a dividend, takže v něm nejsou vklady, výběry ani poplatky. Víc o dividendách v
        takovém souboru je v článku <a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a>.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/pripojeni-trading-212-pres-api/">Jak připojit Trading 212 přes API klíč</a></li>
        <li><a href="/napoveda/vice-portfolii/">Více portfolií v Portfylu</a></li>
        <li><a href="/napoveda/nepodporovany-broker/">Broker, který Portfyl zatím nepodporuje</a></li>
      </ul>
    </>
  );
}
