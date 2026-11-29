// Body of /vykonnost-portfolia-vs-benchmark/ (see seo/pages/vykonnost-portfolia-vs-benchmark.js).
// Every product claim was checked against the cloud edition code on 2026-11-28
// (draft: docs/seo/content-drafts/vykonnost-portfolia-vs-benchmark.md); the
// worked example was recomputed by hand. The layout owns the h1, the "updated"
// line, the advice note and the call to action. This is the product page; the
// how-to article is porovnani-portfolia-s-indexem.jsx and must not compete.
export default function VykonnostPortfoliaVsBenchmark() {
  return (
    <>
      <p>
        Zisk v korunách říká, kolik jste vydělali. Neříká, jestli jste si vedli dobře. K tomu potřebujete výnos
        v procentech, který nezávisí na tom, kdy jste peníze vložili, a měřítko, se kterým ho srovnáte. Portfyl počítá
        výkonnost z vašich obchodů a umožňuje ji srovnat s indexy S&amp;P 500, NASDAQ 100 a STOXX 50. Tato stránka
        popisuje, kde to v aplikaci najdete, jak se výnos počítá a jaké má srovnání limity. Jak srovnání udělat férově
        obecně, vysvětluje článek <a href="/porovnani-portfolia-s-indexem/">jak porovnat portfolio s indexem</a>.
      </p>

      <h2>Co Portfyl ukazuje</h2>

      <h3>Graf Výkonnost portfolia na Dashboardu</h3>
      <p>
        Graf ukazuje buď hodnotu portfolia (<strong>Hodnota</strong>), nebo jeho růst v procentech
        (<strong>Růst %</strong>). Období volíte mezi 7D, MTD (od začátku měsíce), 1M, 3M, YTD (od začátku roku), 1Y
        a Vše. Nad grafem jsou tlačítka s indexy: kliknutím do něj přidáte křivku S&amp;P 500, NASDAQ 100 nebo
        STOXX 50 (vedle indexů je tam i křivka Bitcoinu). V režimu Růst % jde u portfolia i u indexu o změnu v
        procentech od začátku zvoleného období, takže obě křivky snadno porovnáte. Tato část je dostupná ve všech
        plánech.
      </p>

      <h3>Stránka Analýza</h3>
      <p>
        Podrobnější srovnání je na stránce Analýza. Zvolíte období (3M, 6M, 1Y nebo 2Y) a index. K výběru je několik
        předvoleb: S&amp;P 500, NASDAQ 100, Dow Jones, STOXX 50, MSCI World, MSCI ACWI a kombinace 60/40 (světové akcie
        a dluhopisy). Výchozí je S&amp;P 500. MSCI World a MSCI ACWI zastupují v Portfylu fondy ETF (URTH a ACWI), ne
        samotné indexy. Stránka ukazuje:
      </p>
      <ul>
        <li>
          <strong>Kumulovaný výnos.</strong> Graf s křivkou portfolia, křivkou zvoleného indexu a čárkovanou křivkou
          rozdílu mezi nimi.
        </li>
        <li>
          <strong>Aktivní výnos.</strong> Výnos portfolia minus výnos indexu za zvolené období v procentních bodech.
          Vedle něj jsou oba výsledky, ze kterých vychází.
        </li>
        <li>
          <strong>Beta a alfa.</strong> Beta říká, jak moc se portfolio v minulosti hýbalo s indexem. Alfa je výnos
          navíc oproti tomu, co by podle bety odpovídalo. Obojí jsou historické údaje, ne předpověď.
        </li>
      </ul>
      <p>Stránka Analýza je součástí placených plánů.</p>

      <h3>Roční výnos IRR (XIRR)</h3>
      <p>
        U zisku portfolia se v placených plánech ukazuje i roční výnos IRR (XIRR), který bere v úvahu, kdy jste peníze
        vložili nebo vybrali. Najdete ho také na stránce Analýza v části Celkově — peněžně vážené, vedle prostého ROI.
      </p>

      <h2>Co je v kterém plánu</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Funkce</th>
            <th scope="col">Dostupnost</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Graf Výkonnost portfolia, růst v procentech, křivky indexů</th>
            <td>Všechny plány</td>
          </tr>
          <tr>
            <th scope="row">Stránka Analýza: srovnání s indexem, aktivní výnos, beta, alfa</th>
            <td>Investor a Pro</td>
          </tr>
          <tr>
            <th scope="row">Roční výnos IRR (XIRR)</th>
            <td>Investor a Pro</td>
          </tr>
        </tbody>
      </table>
      <p>
        Co je v kterém plánu, najdete v ceníku na <a href="/">úvodní stránce</a>.
      </p>

      <h2>Jak počítáme výnos</h2>

      <h3>Růst v procentech: časově vážený výnos (TWR)</h3>
      <p>
        Růst v procentech je časově vážený výnos. Portfyl ho počítá po jednotlivých dnech a dny pak řetězí za sebou.
        Díky tomu výsledek nezkresluje to, kdy jste peníze vložili nebo vybrali. Měří, jak se dařilo samotným
        investicím.
      </p>
      <p>
        Vymyšlený příklad. Začínáte se 100&nbsp;000 Kč a v prvním období portfolio vyroste o 10 %, takže má
        110&nbsp;000 Kč. Pak vložíte dalších 100&nbsp;000 Kč, celkem tedy 210&nbsp;000 Kč, a v druhém období portfolio
        klesne o 5 %. Na konci máte 199&nbsp;500 Kč a vložili jste 200&nbsp;000 Kč, takže jste o 500 Kč níž.
        Časově vážený výnos je přitom +4,5 % (1,10 × 0,95 = 1,045). Rozdíl vzniká tím, že větší část peněz byla
        v portfoliu právě v horším období.
      </p>
      <p>
        Pokud historie obsahuje vklady a výběry (export z Trading 212 je obsahuje), hodnota portfolia zahrnuje i
        hotovost. Přijaté dividendy a úroky ji zvyšují, poplatky snižují, ale za vklad se nepočítají. Pokud historie
        vklady a výběry neobsahuje, například vlastní soubor CSV jen s nákupy a prodeji, počítá se výnos jen z hodnoty
        držených pozic, nákupy a prodeje se berou jako vklady a výběry a dividendy se do výnosu nepromítnou.
      </p>

      <h3>Výnos IRR (XIRR)</h3>
      <p>
        IRR je naproti tomu peněžně vážený roční výnos. Zohledňuje načasování vkladů a výběrů, a proto vyjde jinak než
        TWR. Oba údaje odpovídají na jinou otázku, TWR na to, jak si vedly investice, IRR na to, jak si vedly vaše
        peníze, takže se nenahrazují. IRR se v Portfylu počítá z částek přepočtených na americké dolary podle dnešního
        kurzu, ne podle kurzu v den transakce.
      </p>

      <h3>Měna</h3>
      <ul>
        <li>
          <strong>Dashboard.</strong> Růst portfolia se počítá v měně, kterou máte v nastavení pro zobrazení: u korun
          v korunách, u dolarů v dolarech. Křivky indexů v grafu jsou ale změnou ceny indexu v měně, ve které je index
          kótovaný (S&amp;P 500 a NASDAQ 100 v dolarech, STOXX 50 v eurech), bez přepočtu. Pohyb kurzu se tak
          promítne do křivky portfolia v korunách, do křivky indexu ne.
        </li>
        <li>
          <strong>Analýza.</strong> Stránka počítá portfolio i index v amerických dolarech, bez ohledu na měnu
          zobrazení, a obě strany přepočítává denními kurzy. Kurzový vývoj je tedy v obou číslech stejný. Výnos v
          dolarech se ale může lišit od výnosu v korunách. Pokud chybí historie kurzů, počítá se index v měně, ve které
          je kótovaný, a stránka na to neupozorní.
        </li>
      </ul>

      <h2>Co srovnání s indexem neříká</h2>
      <ul>
        <li>
          <strong>Portfolio a index nejsou měřené úplně stejně.</strong> Do portfolia se podle historie počítají i
          přijaté dividendy a úrok z hotovosti (viz výše). Index vychází z denních zavíracích hodnot ze zdroje dat.
          Jestli hodnota konkrétního indexu nebo fondu dividendy zahrnuje, závisí na zdroji a Portfyl to u jednotlivých
          předvoleb neověřuje ani neuvádí. Výsledek proto berte jako orientační, ne jako přesné měření.
        </li>
        <li>
          <strong>Alfa počítá s pevnou bezrizikovou sazbou 5 % ročně.</strong> Ta neodpovídá aktuálnímu trhu.
        </li>
        <li>
          <strong>Beta a alfa potřebují dost dat.</strong> Aby se spočítaly, musí se portfolio a index překrývat nejméně
          10 obchodních dnů.
        </li>
        <li>
          <strong>Ceny pocházejí z veřejně dostupného zdroje.</strong> Pokud ceny chybí, křivka může být neúplná nebo se
          nezobrazí.
        </li>
        <li>
          <strong>Za zvolené období je to jen jedno číslo.</strong> Krátké období nebo jeden dobrý rok o dovednosti ani
          o budoucím výsledku nic neříká. Minulá výkonnost nezaručuje budoucí.
        </li>
      </ul>

      <h2>Související</h2>
      <p>
        Jak data z Trading 212 dostat do Portfylu, popisuje
        stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>. Jak se portfolio
        skládá, ukazuje článek <a href="/rozlozeni-portfolia/">rozložení portfolia podle sektorů a měn</a>. Kolik
        přichází na dividendách, popisuje článek <a href="/sledovani-dividend/">sledování dividend po měsících</a>.
      </p>
    </>
  );
}
