// Body of /twr-vs-xirr/ (see seo/pages/twr-vs-xirr.js). Product claims were
// re-checked against the cloud edition code on 2026-11-30 (draft:
// docs/seo/content-drafts/twr-vs-xirr.md); the worked example was recomputed
// with the Portfyl XIRR function. The layout owns the h1, the "updated" line,
// the advice note and the call to action. The full method lives on
// /metodika-vypoctu/; keep the two in step.
export default function TwrVsXirr() {
  return (
    <>
      <p>
        Dva investoři si koupí stejné akcie a každý dnes vidí jiný „výnos“. Pokaždé je to správně, jen odpovídají na
        jinou otázku. Ukážeme si, na jakou otázku odpovídá TWR a na jakou XIRR, spočítáme to na příkladu s čísly a
        řekneme, jak oba ukazatele počítá Portfyl.
      </p>

      <h2>Dvě otázky, dva ukazatele</h2>
      <p>
        <strong>TWR (time-weighted return, časově vážený výnos)</strong> odpovídá na otázku: <em>jak si vedly samotné
        investice?</em> Neřeší, kdy jste doplnili peníze nebo je vybrali. Hodí se k porovnání s indexem nebo s jiným
        fondem, protože hodnotí výkon portfolia bez vlivu vašich vkladů.
      </p>
      <p>
        <strong>XIRR (rozšířená vnitřní míra výnosnosti, money-weighted return)</strong> odpovídá na otázku: <em>jak
        si vedly moje peníze?</em> Bere v úvahu, kolik jste kdy vložili a kdy to bylo. Roční sazba, která vyjde, říká,
        jakým úrokem by se musely zhodnocovat vaše vklady, aby skončily na dnešní hodnotě. Hodí se k osobnímu
        hodnocení: vydělal jsem při svém načasování vkladů dobře?
      </p>

      <h2>Jak se TWR počítá</h2>
      <p>
        Období se rozdělí na úseky vždy při pohybu peněz (vklad, výběr). V každém úseku se spočítá výnos a ty se pak
        násobí:
      </p>
      <p>
        <strong>
          TWR = (1 + r<sub>1</sub>) × (1 + r<sub>2</sub>) × … × (1 + r<sub>n</sub>) − 1
        </strong>
      </p>
      <p>
        Každé r je výnos jednoho úseku: konečná hodnota děleno počáteční hodnotou mínus 1. Nový vklad se do počáteční
        hodnoty příštího úseku započítá. Vklad tedy výnos neovlivní, protože každý úsek se hodnotí zvlášť.
      </p>

      <h2>Jak se XIRR počítá</h2>
      <p>
        Hledá se taková roční sazba r, při které součet všech peněžních toků diskontovaných na dnešek dává nulu:
      </p>
      <p>
        <strong>
          Σ CF<sub>i</sub> / (1 + r)<sup>d<sub>i</sub> / 365</sup> = 0
        </strong>
      </p>
      <p>
        CF<sub>i</sub> je tok v den d<sub>i</sub> (měřeno ve dnech od prvního toku). Vklady jsou záporné, dnešní
        hodnota portfolia (a případné výběry) kladná. Rovnici nelze vyřešit vzorcem, proto se hledá přibližně
        (Newtonova metoda, půlení intervalu). Stejný princip používá funkce XIRR v Excelu.
      </p>

      <h2>Příklad: stejné TWR, jiné XIRR</h2>
      <p>
        Všechna čísla jsou smyšlená a slouží jen k vysvětlení. Dva investoři začnou 1. 1. 2025 se
        100&nbsp;000 Kč. Za půl roku (2. 7. 2025) každý vloží dalších 100&nbsp;000 Kč. Trh se pohybuje takto:
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Investor A</th>
            <th scope="col">Investor B</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">První půlrok</th>
            <td>+10 %</td>
            <td>−10 %</td>
          </tr>
          <tr>
            <th scope="row">Hodnota před druhým vkladem</th>
            <td>110&nbsp;000 Kč</td>
            <td>90&nbsp;000 Kč</td>
          </tr>
          <tr>
            <th scope="row">Po druhém vkladu</th>
            <td>210&nbsp;000 Kč</td>
            <td>190&nbsp;000 Kč</td>
          </tr>
          <tr>
            <th scope="row">Druhý půlrok</th>
            <td>−10 %</td>
            <td>+10 %</td>
          </tr>
          <tr>
            <th scope="row">Konec (1. 1. 2026)</th>
            <td>189&nbsp;000 Kč</td>
            <td>209&nbsp;000 Kč</td>
          </tr>
          <tr>
            <th scope="row">Vloženo celkem</th>
            <td>200&nbsp;000 Kč</td>
            <td>200&nbsp;000 Kč</td>
          </tr>
          <tr>
            <th scope="row">Výsledek v korunách</th>
            <td>−11&nbsp;000 Kč</td>
            <td>+9&nbsp;000 Kč</td>
          </tr>
          <tr>
            <th scope="row">TWR</th>
            <td>−1,0 %</td>
            <td>−1,0 %</td>
          </tr>
          <tr>
            <th scope="row">XIRR</th>
            <td>přibližně −7,28 % ročně</td>
            <td>přibližně +6,02 % ročně</td>
          </tr>
        </tbody>
      </table>
      <p>
        <strong>TWR</strong> je u obou stejné: 1,10 × 0,90 − 1 = −1,0 % u investora A a 0,90 × 1,10 − 1 = −1,0 % u
        investora B. Jejich investice se vyvíjely stejně, jen v opačném pořadí.
      </p>
      <p>
        <strong>XIRR</strong> už ale vychází různě. U investora A jsou toky −100&nbsp;000 Kč na začátku, −100&nbsp;000
        Kč po 182 dnech a +189&nbsp;000 Kč na konci (po 365 dnech), a roční sazba vychází přibližně −7,28 %. U
        investora B je konec +209&nbsp;000 Kč a sazba vychází přibližně +6,02 %. Investor A vystavil poklesu
        druhého půlroku 210&nbsp;000 Kč, zatímco investor B svému poklesu v prvním půlroce jen 100&nbsp;000 Kč. Při
        růstu to bylo naopak: B měl v trhu 190&nbsp;000 Kč, A jen 100&nbsp;000 Kč. V korunách je A v mínusu
        11&nbsp;000 Kč, B v plusu 9&nbsp;000 Kč, přestože se samotné investice vyvíjely stejně.
      </p>
      <p>
        Proto platí: TWR neřeší načasování vkladů, XIRR je zahrnuje. Dva investoři se stejným TWR proto mohou mít
        různé XIRR.
      </p>

      <h2>Který ukazatel kdy použít</h2>
      <ul>
        <li>
          <strong>Porovnání s indexem nebo jiným portfoliem:</strong> TWR. Index žádné vklady nemá, takže srovnání je
          férové jen tehdy, když ze svého výnosu vliv vkladů odstraníte.
        </li>
        <li>
          <strong>Kolik mi to vlastně vydělalo za celou dobu:</strong> XIRR (nebo prostý zisk v korunách).
        </li>
        <li>
          Obě čísla spolu nemusejí souhlasit a není to chyba. Čím víc vkladů a výběrů, tím víc se mohou rozejít.
        </li>
      </ul>
      <p>
        Pozor na krátká období: XIRR i CAGR jsou přepočet na rok. Z pár týdnů vyjde roční číslo, které nic neslibuje.
      </p>

      <h2>Jak to počítá Portfyl</h2>

      <h3>TWR</h3>
      <p>
        Portfyl denně sleduje hodnotu portfolia a pohyby peněz zvenku (vklady, výběry) a denní výnos počítá metodou
        Modified Dietz:
      </p>
      <p>
        <strong>výnos dne = (hodnota dnes − hodnota včera − tok dne) / (hodnota včera + 0,5 × tok dne)</strong>
      </p>
      <p>
        Denní výnosy se násobí. Je to tedy denní aproximace „čistého“ TWR: rozdíl může vzniknout jen uvnitř jednoho
        dne, kdy se předpokládá, že peníze přišly v půlce dne. Co je hodnota a co tok, záleží na historii:
      </p>
      <ul>
        <li>
          <strong>S vklady a výběry</strong> (například export z Trading 212): hodnota je pozice plus hotovost ve všech
          měnách a tokem jsou vklady a výběry (u Trading 212 i platby kartou a cashback). Nákupy a prodeje jsou jen
          přesun mezi hotovostí a akciemi. Dividendy a úroky hodnotu zvyšují, poplatky snižují, ale tokem nejsou.
        </li>
        <li>
          <strong>Jen obchody</strong> (například vlastní CSV jen s nákupy, prodeji a dividendami): hodnota jsou jen
          pozice a tokem jsou nákupy minus prodeje v den obchodu. Dividendy ani poplatky se v tomto výnosu neprojeví,
          jde o cenový výnos pozic.
        </li>
      </ul>

      <h3>XIRR</h3>
      <p>
        Portfyl řeší stejnou rovnici s dny děleno 365, jak ji zná Excel. Je to výnos za celou historii portfolia, ne za
        zvolené období. Které toky vstupují, záleží na historii:
      </p>
      <ul>
        <li>
          <strong>S vklady a výběry:</strong> vklady (záporně), výběry (kladně) a na konci hodnota celého účtu včetně
          hotovosti (kladně). Dividendy jsou obsažené v hotovosti, a tím v konečné hodnotě.
        </li>
        <li>
          <strong>Jen obchody:</strong> nákupy (záporně), prodeje a dividendy (kladně) a na konci hodnota pozic. Prodej
          kusů, ke kterým v historii chybí nákup, se vynechá.
        </li>
      </ul>
      <p>
        Konečná hodnota je hodnota podle posledních dostupných denních zavíracích cen. Pokud jsou toky méně než dva,
        mají všechny stejné znaménko, nebo se řešení nenajde, Portfyl místo čísla ukáže pomlčku, ne 0 %.
      </p>

      <h3>Měna</h3>
      <p>
        Stránka Analýza počítá TWR i XIRR v amerických dolarech. XIRR převádí historické toky dnešním kurzem, ne
        kurzem dne toku. Pokud vkládáte jen v jedné měně, třeba v korunách, vynásobí se všechny toky prakticky stejným
        kurzem a výsledek odpovídá výnosu v korunách. U historie jen s obchody vychází výnos v měnách samotných
        cenných papírů: dolarová akcie má dolarový výnos, bez vlivu kurzu koruny. Graf výkonnosti na Dashboardu počítá
        růst v měně zobrazení (Kč, USD, EUR, GBP nebo PLN) s denními kurzy. Když kurzová historie chybí, použije se
        dnešní kurz.
      </p>
      <p>
        Roční výnos IRR a stránka Analýza s TWR jsou v plánech Investor a Pro. Graf výkonnosti s růstem v procentech
        je ve všech plánech. Úplný popis výpočtů je na stránce
        {" "}<a href="/metodika-vypoctu/">metodika výpočtu</a>.
      </p>

      <h2>Co si z toho odnést</h2>
      <p>
        TWR není lepší než XIRR ani naopak. Každé odpovídá na jinou otázku, a když znáte obě odpovědi, rozumíte svému
        výsledku lépe. Zkuste si to na vlastních číslech: do Portfylu nahrajete export z Trading 212 (CSV) a TWR i
        XIRR uvidíte vedle sebe na stránce Analýza. Jak import funguje, popisuje
        stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>

      <h2>Související</h2>
      <p>
        Jak výnos porovnat s indexem, vysvětluje
        článek <a href="/porovnani-portfolia-s-indexem/">jak porovnat portfolio s indexem</a>, co z toho Portfyl
        ukazuje, popisuje stránka <a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání
        s indexem</a>. Výnos z dividend zvlášť řeší článek <a href="/yield-on-cost/">yield on cost</a>.
        Úvodní stránka je <a href="/">portfyl.com</a>.
      </p>
    </>
  );
}
