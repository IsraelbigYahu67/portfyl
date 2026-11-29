// Body of /sledovani-dividend/ (see seo/pages/sledovani-dividend.js). Every claim
// here was checked against the cloud edition code on 2026-11-28 (draft:
// docs/seo/content-drafts/sledovani-dividend.md). The layout owns the h1, the
// "updated" line, the advice note and the call to action.
export default function SledovaniDividend() {
  return (
    <>
      <p>
        Dividendy z akcií a ETF chodí od různých firem a v různých měsících. Portfyl je z dat vašeho brokera sečte za
        celé portfolio: kolik jich přišlo, od koho a kolik by mohlo přijít v příštích dvanácti měsících. Tato stránka
        popisuje, co přesně uvidíte, odkud se čísla berou, jak se počítá odhad a které části jsou jen v placených
        plánech. Jak data z Trading 212 dostat dovnitř, popisuje
        článek <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>

      <h2>Co z dividend v Portfylu uvidíte</h2>
      <ul>
        <li>
          <strong>Přijaté dividendy.</strong> Na stránce Dividendy je karta „Přijaté dividendy“. Ukazuje sloupce po
          měsících za aktuální kalendářní rok, od ledna do aktuálního měsíce, součet za letošek, měsíční průměr a
          částku „Celkem“, tedy součet všech dividend v portfoliu. Když na sloupec najedete myší nebo na něj přejdete
          klávesnicí, uvidíte, od kterých firem dividendy v daném měsíci přišly.
        </li>
        <li>
          <strong>Nadcházející platby.</strong> Druhá karta ukazuje příštích 12 měsíců počínaje aktuálním měsícem.
          Platba, u které už zdroj dat uvádí datum, je označená jako „Potvrzeno“, ostatní jako „Odhad“. V grafu jsou
          odlišené.
        </li>
        <li>
          <strong>Známá nadcházející data.</strong> Tabulka držených akcií, které vyplácejí dividendu a jejichž
          ex-datum teprve přijde: počet kusů, roční příjem (dividenda na akcii krát počet kusů, které držíte), výnos
          podle zdroje dat, ex-datum a datum výplaty. Akcie, u kterých datum chybí nebo si data navzájem neodpovídají,
          jsou zvlášť v části „Datum chybí nebo vyžaduje kontrolu“. Když údaje vypadají nepravděpodobně, třeba kvůli
          neobvykle vysokému výnosu, ukáže se u ročního příjmu místo čísla „Zkontrolovat odhad“.
        </li>
        <li>
          <strong>Růst dividend.</strong> U každé držené akcie, která dividendu v poslední době vyplácela: kolik let
          po sobě se roční dividenda na akcii zvýšila (série), průměrný roční růst (CAGR) za posledních až pět
          uzavřených let, meziroční změna posledního uzavřeného roku a výplatní poměr, pokud ho zdroj dat zná.
        </li>
        <li>
          <strong>Dividendy u každé pozice.</strong> Na stránce Pozice je u každé pozice sloupec Dividendy se součtem
          všech dividend, které z ní přišly.
        </li>
      </ul>

      <h2>Co je v kterém plánu</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Část přehledu</th>
            <th scope="col">Dostupnost</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Známá nadcházející data (ex-datum, datum výplaty, roční příjem)</th>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Sloupec Dividendy u pozic a karta Pasivní příjem na dashboardu</th>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Přijaté dividendy po měsících a nadcházející platby na 12 měsíců</th>
            <td>Jen v placených plánech</td>
          </tr>
          <tr>
            <th scope="row">Růst dividend</th>
            <td>Jen v placených plánech</td>
          </tr>
        </tbody>
      </table>
      <p>
        Co je v kterém plánu, najdete v ceníku na <a href="/">úvodní stránce</a>.
      </p>

      <h2>Odkud se částky berou</h2>
      <ul>
        <li>
          <strong>Trading 212.</strong> U importu z Trading 212 (API i soubor CSV) jde o částku, kterou broker uvádí
          jako skutečně vyplacenou.
        </li>
        <li>
          <strong>Další brokeři.</strong> U exportů z Interactive Brokers, DEGIRO (výpis z účtu) a XTB Portfyl hrubou
          dividendu a srážkovou daň sloučí do jedné čisté částky.
        </li>
        <li>
          <strong>Vlastní soubor CSV.</strong> Platí to, co do něj zadáte: počet kusů krát dividenda na kus.
        </li>
        <li>
          <strong>Budoucí dividendy.</strong> Data výplaty, dividenda na akcii, historie výplat pro odhad, růst i
          výplatní poměr pocházejí z veřejně dostupných zdrojů tržních dat. U méně obchodovaných titulů mohou chybět
          nebo být nepřesné.
        </li>
      </ul>
      <p>
        Portfyl dividendy eviduje a sčítá. Daně z nich nepočítá a podklady pro daňové přiznání nepřipravuje.
      </p>

      <h2>Jak se počítá odhad na 12 měsíců</h2>
      <ol>
        <li>Portfyl vezme dividendy, které firma vyplatila za posledních zhruba 13 měsíců.</li>
        <li>
          Každou platbu posune z ex-data na typický den výplaty a promítne o rok dopředu, do stejného měsíce.
        </li>
        <li>Výsledek vynásobí počtem kusů, které držíte dnes.</li>
        <li>Platby, které vám už přišly, z odhadu odečte.</li>
        <li>
          Pokud zdroj dat uvádí datum nadcházející platby, označí ji jako „Potvrzeno“. Její výše se ale odvozuje z
          poslední výplaty, takže i potvrzená platba je částečně odhad.
        </li>
      </ol>
      <p>
        Příklad s vymyšlenými čísly: držíte 50 akcií firmy, která za posledních 13 měsíců vyplatila čtyřikrát po 0,25 USD
        na akcii. Jedna očekávaná platba je 50 × 0,25 = 12,50 USD a čtyři platby za příštích 12 měsíců dávají 50 USD.
        Dokoupíte-li dalších 50 akcií, odhad stoupne na 100 USD, protože počítá s počtem kusů, který držíte dnes. Na
        to, jestli firma dividendu zvýší, sníží nebo vynechá, odhad nereaguje.
      </p>
      <p>
        Odhad je tedy prodloužená minulost, ne slib. Firma může dividendu kdykoli změnit nebo zrušit a Portfyl s tím
        předem počítat nemůže.
      </p>

      <h2>Na co si dát pozor</h2>
      <ul>
        <li>
          <strong>Přijaté a očekávané částky nejsou stejného druhu.</strong> Přijaté dividendy vycházejí z toho, co
          vám broker vyplatil. Odhad počítá dividendu na akcii krát počet kusů a žádnou srážkovou daň neodečítá. Obě
          řady proto nesčítejte bez rozmyslu.
        </li>
        <li>
          <strong>Přepočet měn.</strong> Měsíční přehled se počítá v dolarech a do vaší měny se přepočítá aktuálním
          kurzem, přijaté i očekávané částky. Jeho součet v korunách proto kolísá s kurzem a nemusí přesně sedět se
          součtem u pozice na stránce Pozice, kde se použije kurz ze dne výplaty. Roční příjem v tabulce nadcházejících
          dat je naopak v měně dané akcie, bez přepočtu.
        </li>
        <li>
          <strong>Jen držené pozice.</strong> Tabulka dat a odhad se týkají pozic, které držíte teď. Dividendy z už
          prodaných pozic jsou zahrnuté v přijatých částkách, ale do tabulky ani odhadu nevstupují.
        </li>
        <li>
          <strong>Výnos v tabulce je údaj ze zdroje dat.</strong> Není to výpočet z vaší nákupní ceny. Ten popisuje
          článek <a href="/yield-on-cost/">yield on cost</a>.
        </li>
        <li>
          <strong>Akumulační ETF.</strong> ETF, které dividendy nevyplácí, ale reinvestuje je uvnitř fondu, v přehledu
          dividend neuvidíte. Není tam, co ukázat.
        </li>
      </ul>

      <h2>Časté otázky</h2>
      <h3>Musím dividendy zapisovat ručně?</h3>
      <p>
        Ne. Dividendy se načtou spolu s obchody, když nahrajete export z brokera (Trading 212, Interactive Brokers,
        DEGIRO, XTB) nebo když připojíte Trading 212 přes API. Napojení přes API je v placených plánech, nahrání
        souboru je ve všech.
      </p>
      <h3>Proč se odhad liší od toho, co mi nakonec přišlo?</h3>
      <p>
        Nejčastěji proto, že firma dividendu změnila nebo vynechala, že jste mezitím změnili počet kusů, že se hnul
        kurz, nebo že skutečná platba byla po srážkové dani nižší než odhad, který ji neodečítá.
      </p>
      <h3>Kde uvidím, jak si stojí celé portfolio?</h3>
      <p>
        Dividendy jsou jen jedna část výsledku. Vývoj hodnoty a srovnání s indexem popisuje
        článek <a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání s indexem</a>, rozložení
        mezi pozice, sektory a měny článek <a href="/rozlozeni-portfolia/">rozložení portfolia</a>.
      </p>
    </>
  );
}
