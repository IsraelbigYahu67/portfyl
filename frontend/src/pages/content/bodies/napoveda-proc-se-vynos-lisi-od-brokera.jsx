// Help article 3 (growth plan G2): why Portfyl's return differs from the broker's
// figure. Written from backend/routers/portfolio.py (get_summary: total profit,
// _build_holdings cost basis, _DisplayFx, the T212 CSV normalisation), backend/routers/analytics.py
// (risk_metrics: modified-Dietz TWR, _lifetime_money_weighted: simple ROI and XIRR),
// frontend pages/Analytics.jsx and pages/Dashboard.jsx and the Czech strings in
// i18n/messages/cs.js. It says nothing about how any broker calculates its own
// figure: that is not in this repository. When one of those changes, change this
// text and the lastmod in seo/pages/napoveda-proc-se-vynos-lisi-od-brokera.js.
export default function Body() {
  return (
    <>
      <p>
        Číslo v Portfylu a číslo u brokera se skoro nikdy neshodnou na desetinu procenta. Není to chyba jednoho z nich.
        Většinou jde o dvě různé míry, spočítané z trochu jiných dat. Tento článek vysvětluje, co přesně Portfyl počítá, a
        ukazuje, kde hledat příčinu rozdílu.
      </p>

      <h2>Které číslo kde najdete</h2>
      <table>
        <thead>
          <tr><th>Kde</th><th>Název</th><th>Co to je</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>Dashboard</td>
            <td>Celkový zisk</td>
            <td>
              Nerealizovaný a realizovaný zisk plus dividendy a úroky, minus poplatky. Procento je zisk vydělený součtem
              všech nákupů.
            </td>
          </tr>
          <tr>
            <td>Analýza, blok Celkově</td>
            <td>Prostý ROI</td>
            <td>Podobný zisk (nerealizovaný, realizovaný a dividendy) bez úroků a poplatků, vydělený součtem všech nákupů.</td>
          </tr>
          <tr>
            <td>Analýza, blok Celkově</td>
            <td>Roční IRR (XIRR)</td>
            <td>Roční výnos, který bere v úvahu, kdy jste peníze vložili nebo vybrali (peněžně vážený).</td>
          </tr>
          <tr>
            <td>Analýza, blok se zvoleným obdobím (3M, 6M, 1Y, 2Y)</td>
            <td>Celkový výnos (TWR)</td>
            <td>Výkonnost investic bez vlivu vkladů a výběrů (časově vážený výnos).</td>
          </tr>
        </tbody>
      </table>
      <p>
        Stránka Analýza a řádek IRR na Dashboardu patří do plánů s analýzou portfolia (Investor a vyšší). Celkový zisk na
        Dashboardu je v každém plánu.
      </p>

      <h2>Časově vážený výnos (TWR) a roční IRR (XIRR) jednoduše</h2>
      <p>
        TWR odpoví na otázku, jak se dařilo samotným investicím. Vklady a výběry z něj Portfyl vyřadí, takže na výsledek
        nemá vliv, kdy jste peníze přidali. Podobně se počítá výkonnost fondů.
      </p>
      <p>
        XIRR odpoví na otázku, jak se dařilo vašim penězům. Záleží na tom, kdy jste co vložili. Víc peněz v době, kdy se
        dařilo špatně, znamená horší XIRR, i když samotné investice dopadly stejně.
      </p>
      <p>Příklad s vymyšlenými čísly:</p>
      <ol>
        <li>Vložíte 10 000 Kč a portfolio za rok vyroste o 10 %. Máte 11 000 Kč.</li>
        <li>Pak přidáte dalších 90 000 Kč, celkem máte 101 000 Kč. Portfolio ale v dalším roce klesne o 10 %. Máte 90 900 Kč.</li>
      </ol>
      <p>
        Investice samotné vydělaly +10 % a pak −10 %, což dohromady dává −1 % (1,10 × 0,90 = 0,99). To je TWR. Vy jste ale
        vložili 100 000 Kč a máte 90 900 Kč, takže vaše peníze ztratily 9,1 %. Obě čísla jsou správně, jen odpovídají na
        jinou otázku. Portfyl ukazuje obě míry, každou na svém místě.
      </p>

      <h2>Šest důvodů, proč se čísla liší</h2>
      <h3>1. Jiná míra</h3>
      <p>
        Nejdřív zjistěte, jaké číslo u brokera vlastně vidíte: celkový zisk, procento, roční výnos? Jak broker své číslo
        počítá, najdete v jeho nápovědě. Portfyl to z vašich dat zjistit neumí. Porovnávejte stejné s tím stejným: zisk v penězích se ziskem v
        penězích, procento s procentem. Pozor i na období: Celkový výnos (TWR) v Analýze počítá jen zvolené období, třeba 1Y,
        zatímco Prostý ROI a XIRR počítají od první transakce. Roční číslo se od čísla za celou dobu obvykle liší.
      </p>

      <h3>2. Neúplná historie</h3>
      <p>
        Portfyl počítá od první transakce v portfoliu. Pokud jste naimportovali jen část historie, chybí vám nákupy a
        výsledek se liší. Prodej, ke kterému v portfoliu není žádný dřívější nákup, se do ROI a IRR nezapočítává, protože
        Portfyl nezná jeho nákupní cenu. Zkontrolujte tedy, jestli import pokrývá celou historii. Postup je v článcích o{" "}
        <a href="/napoveda/pripojeni-trading-212-pres-api/">připojení Trading 212</a> a o{" "}
        <a href="/napoveda/import-csv-nahled-a-vraceni/">importu CSV</a>.
      </p>

      <h3>3. Měna a kurzy</h3>
      <p>
        Když si portfolio zobrazíte v Kč, zahrnuje zisk z akcie v dolarech i pohyb kurzu dolaru od nákupu. Když ho
        zobrazíte v USD, kurz koruny nehraje roli. Broker počítá obvykle v měně účtu. Podrobně to popisuje článek{" "}
        <a href="/napoveda/jak-portfyl-prepocitava-meny/">Jak Portfyl přepočítává měny</a>.
      </p>

      <h3>4. Poplatky</h3>
      <p>
        Nákupní cena pozice je počet kusů krát cena za kus, přepočtená kurzem dne nákupu. Poplatky, které broker přičte k
        celkové částce obchodu (například poplatek za směnu měny), Portfyl zapíše do hotovosti, ne do nákupní ceny pozice.
        Samostatně se z exportu CSV z Trading 212 načítají poplatek za směnu měny a ADR poplatek. Ty Celkový zisk na
        Dashboardu odečítá. Prostý ROI a Čistý zisk v Analýze poplatky ani úroky nezahrnují, a proto se od Celkového zisku
        na Dashboardu mohou lišit.
      </p>

      <h3>5. Dividendy</h3>
      <p>
        Portfyl počítá dividendu v čisté částce, kterou vám broker skutečně vyplatil. Zda ji broker do svého čísla
        započítává, a v jaké výši, zjistíte v jeho nápovědě. Popis je v článku{" "}
        <a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a>.
      </p>

      <h3>6. Ceny</h3>
      <p>
        Aktuální hodnotu pozic Portfyl počítá z cen od poskytovatele tržních dat, ne z cen vašeho brokera. Mohou být o
        několik minut zpožděné a u některých titulů se mohou lišit od ceny, kterou vidíte u brokera. Na Dashboardu je řádek
        „Ceny od … · zpoždění až … min · poslední kotace …“, který ukazuje stáří cen. Pozice, pro kterou Portfyl žádnou
        aktuální cenu nemá, se oceňuje nulou a v seznamu pozic je u ní upozornění.
      </p>

      <h2>Jak najít příčinu, krok za krokem</h2>
      <ol>
        <li>Porovnejte stejnou míru a stejné období. Peníze s penězi, procento s procentem, od stejného data.</li>
        <li>Přepněte Portfyl do měny, v jaké je váš účet u brokera (Nastavení → Preference → Zobrazovaná měna).</li>
        <li>Zkontrolujte, že import pokrývá celou historii. Porovnejte počet transakcí s tím, co ukazuje broker.</li>
        <li>Podívejte se, jestli u některé pozice nechybí cena.</li>
        <li>Teprve potom porovnávejte poplatky a dividendy.</li>
      </ol>
      <p>
        Pokud po těchto krocích zůstává rozdíl, který nechápete, napište na{" "}
        <a href="mailto:support@portfyl.com">support@portfyl.com</a>. Pomůže, když uvedete, které dvě čísla porovnáváte.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/jak-portfyl-prepocitava-meny/">Jak Portfyl přepočítává měny</a></li>
        <li><a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a></li>
        <li><a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a></li>
      </ul>
    </>
  );
}
