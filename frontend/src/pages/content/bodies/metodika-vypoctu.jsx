// Body of /metodika-vypoctu/ (see seo/pages/metodika-vypoctu.js). Every product
// claim was re-checked against the cloud edition code on 2026-11-30 (draft:
// docs/seo/content-drafts/metodika-vypoctu.md); the worked example was
// recomputed by hand and with the Portfyl functions. The layout owns the h1, the
// "updated" line, the advice note and the call to action. When a calculation
// changes in backend/routers/analytics.py or portfolio.py, change this page too.
export default function MetodikaVypoctu() {
  return (
    <>
      <p>
        Tato stránka popisuje, jak Portfyl počítá čísla, která v aplikaci vidíte: výnos v procentech (TWR), roční
        výnos IRR (XIRR), zisk, pořizovací cenu, váhy pozic, přepočet měn, dividendy a srovnání s indexem. Popis
        odpovídá tomu, co dnes dělá kód aplikace, včetně omezení. Když výpočet změníme, upravíme i tuto stránku.
      </p>

      <h2>Z čeho se počítá</h2>
      <p>Portfyl vychází ze dvou druhů dat:</p>
      <ul>
        <li>
          <strong>Vaše transakce.</strong> Nákupy, prodeje, dividendy, vklady, výběry, poplatky, úroky, převody měn a
          splity, které do Portfylu nahrajete ze souboru nebo načtete z brokera. Jak to funguje u Trading 212, popisuje
          stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
        </li>
        <li>
          <strong>Tržní data.</strong> Denní zavírací ceny, aktuální ceny a měnové kurzy z veřejně dostupného zdroje
          (Yahoo Finance).
        </li>
      </ul>
      <p>
        Pro většinu výpočtů je důležité, jestli historie obsahuje <strong>vklady a výběry</strong>. Pokud ano, Portfyl
        zná i vaši hotovost a počítá s celým účtem: s pozicemi i s penězi, které leží nevyužité. Pokud historie
        obsahuje jen obchody (například vlastní CSV jen s nákupy, prodeji a dividendami), počítá jen s pozicemi. Na
        několika místech níže proto popisujeme obě varianty.
      </p>

      <h2>Přepočet měn</h2>
      <p>
        Portfyl přepočítává měny dvěma způsoby podle toho, kde se číslo zobrazuje.
      </p>

      <h3>Pozice, zisk a dividendy: přes koruny, kurzem ze dne transakce</h3>
      <p>
        Každá transakce si nese <strong>kurz své měny ke koruně v den transakce</strong>. Portfyl ho bere:
      </p>
      <ul>
        <li>
          z exportu brokera, pokud ho export uvádí (například Trading 212 u účtu vedeného v korunách, nebo Interactive
          Brokers, když je základní měnou účtu koruna);
        </li>
        <li>
          jinak z denního zavíracího kurzu daného dne. Pokud v ten den kurz není (víkend, svátek), použije se poslední
          předchozí.
        </li>
      </ul>
      <p>
        Do jiné měny zobrazení (USD, EUR, GBP, PLN) se částky převádějí přes koruny, kurzem ze stejného dne:
      </p>
      <p>
        <strong>částka v měně zobrazení = částka × (kurz měny transakce ke CZK) / (kurz měny zobrazení ke CZK)</strong>
      </p>
      <p>
        Částka, která už je v měně zobrazení, se nepřepočítává. Americká akcie v zobrazení v dolarech má tedy svůj čistě
        dolarový výsledek, bez vlivu koruny. Ceny v pencích (londýnská burza) se dělí stem.
      </p>
      <p>
        <strong>Dnešní hodnota</strong> pozic se počítá aktuální cenou a aktuálním kurzem. Pořizovací cena zůstává
        v kurzu dne nákupu, takže v korunách odpovídá tomu, co jste skutečně zaplatili, a rozdíl obsahuje i pohyb
        kurzu. Když u transakce kurz chybí, použije se dnešní kurz.
      </p>

      <h3>Graf vývoje a stránka Analýza: denní kurzy</h3>
      <p>
        Hodnota portfolia v čase (graf na Dashboardu a výnosy na stránce Analýza) se skládá z denních zavíracích cen a
        z hotovosti. Cena i hotovost se každý den převedou na americké dolary denním kurzem a výsledek se případně
        převede do zvolené měny zobrazení, opět denním kurzem. Graf na Dashboardu tak umí všech pět nabízených měn
        zobrazení (Kč, USD, EUR, GBP, PLN). Stránka Analýza počítá vždy v dolarech (viz níže).
      </p>
      <p>
        Když pro poslední převod do měny zobrazení chybí kurzová historie, použije se dnešní kurz. Když kurzová
        historie chybí pro měnu cenného papíru nebo hotovosti, hodnota této položky se ve výpočtu grafu vynechá.
      </p>

      <h2>Pořizovací cena, zisk a váhy pozic</h2>
      <p>
        <strong>Pořizovací cena</strong> pozice je součet nákupů: počet kusů × cena za kus × kurz v den nákupu.
        <strong> Průměrná nákupní cena</strong> je vážený průměr. Při prodeji se z pozice odebere část nákladů podle
        průměrné ceny (nejde o metodu FIFO).
      </p>
      <ul>
        <li>
          <strong>Realizovaný zisk</strong> = prodané kusy × (prodejní cena × kurz v den prodeje − průměrná pořizovací
          cena na kus).
        </li>
        <li>
          <strong>Nerealizovaný zisk</strong> = dnešní tržní hodnota − pořizovací cena držených kusů.
        </li>
        <li>
          <strong>Celkový zisk</strong> na Dashboardu = nerealizovaný zisk + realizovaný zisk + dividendy + úroky −
          poplatky.
        </li>
        <li>
          <strong>Celkový zisk v procentech</strong> je celkový zisk vydělený součtem všech nákupů za celou historii.
          Není to roční výnos ani časově vážený výnos.
        </li>
      </ul>
      <p>
        Poplatky do pořizovací ceny nevstupují. Poplatky, které jsou v historii jako samostatný řádek, se
        v celkovém zisku odečtou.
      </p>
      <p>
        <strong>Váha pozice</strong> v tabulce pozic = tržní hodnota pozice / součet tržních hodnot všech držených
        pozic. Hotovost se do základu nepočítá. V rozložení podle sektorů, typů aktiv a měn je hotovost samostatná
        skupina (pokud ji Portfyl zná), u zemí ne. Měnou se v rozložení rozumí měna, ve které se cenný papír obchoduje.
        Víc v článku <a href="/rozlozeni-portfolia/">rozložení portfolia podle sektorů a měn</a>.
      </p>

      <h2>Dividendy</h2>
      <p>
        Portfyl ukládá každou výplatu dividendy jako <strong>jeden řádek s částkou, která vám přišla</strong>:
      </p>
      <ul>
        <li>
          <strong>Interactive Brokers, Degiro a XTB:</strong> hrubá dividenda a srážková daň (případně i storno a nové
          vystavení téže výplaty) se sečtou do jednoho čistého řádku. Pokud soubor obsahuje srážku bez původní výplaty,
          nebo je srážka vyšší než dividenda, import takový řádek odmítne s chybou.
        </li>
        <li>
          <strong>Trading 212:</strong> částka, kterou export nebo synchronizace uvádí jako připsanou.
        </li>
        <li>
          <strong>Vlastní CSV:</strong> počet kusů × dividenda na kus, jak je zadáte.
        </li>
      </ul>
      <p>Do měny zobrazení se dividenda převádí kurzem dne výplaty.</p>
      <p>Kde se dividenda projeví:</p>
      <ul>
        <li>v celkovém zisku vždy;</li>
        <li>
          v časově váženém výnosu jen tehdy, když historie obsahuje vklady a výběry (dividenda zvýší hotovost, a tím
          hodnotu účtu);
        </li>
        <li>v ročním výnosu IRR pokaždé, jen jinou cestou (viz níže).</li>
      </ul>
      <p>
        Ceny, ze kterých se počítá historická hodnota pozic, nejsou upravené o dividendy. Dividenda se tak nezapočítá
        dvakrát. Jak funguje přehled a odhad dividend, popisuje
        článek <a href="/sledovani-dividend/">sledování dividend po měsících</a>.
      </p>

      <h2>Výnos v procentech: časově vážený výnos (TWR)</h2>
      <p>
        Růst portfolia v procentech je časově vážený výnos. Měří, jak se dařilo samotným investicím, a nezávisí na tom,
        kdy jste peníze vložili nebo vybrali. Portfyl ho počítá po obchodních dnech metodou Modified Dietz a denní
        výnosy pak řetězí:
      </p>
      <p>
        <strong>r(den) = (V dnes − V včera − C dnes) / (V včera + 0,5 × C dnes)</strong>
      </p>
      <p>
        <strong>
          TWR = (1 + r<sub>1</sub>) × (1 + r<sub>2</sub>) × … × (1 + r<sub>n</sub>) − 1
        </strong>
      </p>
      <p>
        V je hodnota portfolia na konci dne, C vnější tok peněz během dne. Polovina toku ve jmenovateli znamená
        předpoklad, že peníze přišly v půlce dne. Rozdíl proti „přesnému“ TWR tak může vzniknout jen uvnitř jednoho
        dne.
      </p>
      <p>Co je V a co C, záleží na historii:</p>
      <ul>
        <li>
          <strong>S vklady a výběry:</strong> V = pozice + hotovost ve všech měnách. C = vklady − výběry (u Trading 212
          se jako tok berou i platby kartou a cashback). Nákupy a prodeje jsou jen přesun mezi hotovostí a akciemi.
          Dividendy a úroky hodnotu zvyšují, poplatky ji snižují, ale tokem nejsou.
        </li>
        <li>
          <strong>Jen obchody:</strong> V = hodnota pozic. C = nákupy − prodeje v den obchodu, oceněné cenou obchodu.
          Dividendy ani poplatky se v tomto výnosu neprojeví, jde o cenový výnos pozic.
        </li>
      </ul>
      <p>
        Výpočet začíná prvním dnem, kdy má portfolio kladnou hodnotu. Den, kdy je jmenovatel nulový nebo záporný, se
        přeskočí.
      </p>
      <p>
        Stejný výpočet používá graf vývoje na Dashboardu (režim Růst %) i stránka Analýza (celkový výnos, CAGR,
        volatilita, propady). <strong>CAGR</strong> je TWR převedený na roční tempo: (1 + TWR)^(1 / počet let) − 1,
        kde počet let = počet dní / 365,25.
      </p>
      <p>
        Rozdíl mezi TWR a XIRR na jednom příkladu vysvětluje článek <a href="/twr-vs-xirr/">TWR vs XIRR</a>.
      </p>

      <h2>Roční výnos IRR (XIRR)</h2>
      <p>
        IRR je peněžně vážený roční výnos. Odpovídá na otázku, jakým ročním úrokem by se musely zhodnocovat vaše
        vklady, aby skončily na dnešní hodnotě. Portfyl hledá sazbu r, při které platí:
      </p>
      <p>
        <strong>
          Σ CF<sub>i</sub> / (1 + r)<sup>d<sub>i</sub> / 365</sup> = 0
        </strong>
      </p>
      <p>
        CF<sub>i</sub> je peněžní tok a d<sub>i</sub> počet dní od prvního toku. Rovnice nemá vzorec pro výsledek,
        proto se řeší přibližně (Newtonova metoda, a když nestačí, půlení intervalu mezi −99,9 % a +1&nbsp;000 %).
      </p>
      <p>Které toky vstupují:</p>
      <ul>
        <li>
          <strong>S vklady a výběry:</strong> vklady (záporně), výběry (kladně) a na konci hodnota celého účtu včetně
          hotovosti (kladně). Dividendy jsou obsažené v hotovosti, a tím v konečné hodnotě.
        </li>
        <li>
          <strong>Jen obchody:</strong> nákupy (záporně), prodeje (kladně), dividendy (kladně) a na konci hodnota pozic
          (kladně). Prodej kusů, ke kterým v historii chybí nákup, se vynechá, protože není známá jeho pořizovací
          cena.
        </li>
      </ul>
      <p>
        Konečná hodnota je hodnota podle posledních dostupných denních zavíracích cen a vstupuje do rovnice s dnešním
        datem. XIRR se počítá <strong>vždy za celou historii portfolia</strong>, ne za zvolené období.
      </p>
      <p>
        <strong>Měna.</strong> XIRR se počítá v dolarech a historické toky se převádějí dnešním kurzem. Pokud
        vkládáte jen v jedné měně, třeba v korunách, vynásobí se všechny toky prakticky stejným kurzem a výsledek
        odpovídá výnosu v korunách. U historie jen s obchody vychází výnos v měnách samotných cenných papírů: dolarová
        akcie má dolarový výnos, bez vlivu kurzu koruny.
      </p>
      <p>
        <strong>Kdy XIRR není k dispozici.</strong> Pokud jsou toky méně než dva, mají všechny stejné znaménko, nebo
        se řešení nenajde, Portfyl místo čísla ukáže pomlčku. U krátké historie může roční číslo vyjít velmi vysoké
        nebo velmi nízké, i když jde jen o malý pohyb, protože se přepočítává na celý rok.
      </p>
      <p>
        <strong>MWRR v grafu na Dashboardu.</strong> Když najedete myší na graf vývoje, ukáže se pro zvolené období
        zisk nebo ztráta v měně, MWRR a TWR. MWRR je stejný peněžně vážený výnos jako IRR, jen se nepřevádí na rok:
        je to výnos za celé období od jeho začátku do bodu pod myší. Hodnota portfolia na začátku období je první
        tok, každý vklad a výběr v období další tok a hodnota v daném dni konečný tok. Proto MWRR i u týdne nebo
        měsíce vychází srovnatelně s TWR vedle něj. Když v období nebyly vklady ani výběry, MWRR a TWR vyjdou stejně.
      </p>

      <h2>Srovnání s indexem</h2>
      <p>Portfyl porovnává s indexem na dvou místech a každé počítá trochu jinak.</p>
      <p>
        <strong>Graf na Dashboardu.</strong> Ke grafu vývoje můžete přidat křivku S&amp;P 500, NASDAQ 100, STOXX 50
        nebo Bitcoinu. Křivka je procentní změna denní zavírací hodnoty od začátku zvoleného období, <strong>v měně
        indexu</strong>, bez přepočtu kurzem. Vaše portfolio je vedle ní v měně zobrazení. Při zobrazení v korunách
        proto rozdíl obsahuje i pohyb kurzu koruny k dolaru nebo euru.
      </p>
      <p>
        <strong>Stránka Analýza.</strong> Tady se časově vážený výnos portfolia porovnává s denními výnosy zvoleného
        benchmarku. <strong>Obě strany se počítají v dolarech.</strong> Benchmark kótovaný v jiné měně se převede
        denním kurzem, takže kurzový pohyb je v obou stranách stejný. Pokud kurz pro benchmark chybí, zůstane
        v měně kotace. Porovnávají se jen dny, pro které existují data na obou stranách.
      </p>
      <ul>
        <li>
          <strong>Aktivní výnos</strong> = kumulativní výnos portfolia − kumulativní výnos benchmarku, v procentních
          bodech.
        </li>
        <li>
          <strong>Beta, alfa, tracking error, information ratio a zachycení růstů a poklesů</strong> se počítají
          z denních výnosů a potřebují aspoň 10 společných obchodních dní. Alfa (Jensenova) i Sharpeův poměr počítají
          s pevnou bezrizikovou sazbou <strong>5 % ročně</strong>, která nemusí odpovídat aktuálním sazbám.
        </li>
        <li>
          <strong>Předvolby:</strong> S&amp;P 500, NASDAQ 100, Dow Jones, STOXX 50, MSCI World a MSCI ACWI (oba přes
          fondy ETF, které tyto indexy sledují: URTH a ACWI) a kombinace 60/40 (60 % URTH, 40 % dluhopisového ETF
          AGG). Kombinace se počítá jako vážený průměr denních výnosů, tedy jako by se každý den vyvažovala. Když u
          některé složky chybí data, váhy zbylých složek se přepočtou.
        </li>
        <li>
          <strong>Výchozí benchmark</strong> je ten, který si u portfolia nastavíte, jinak S&amp;P 500. Vlastní
          benchmark (jeden ticker nebo košík s váhami) si můžete vytvořit v plánu Pro.
        </li>
      </ul>
      <p>
        Hodnoty indexů a fondů Portfyl bere tak, jak je poskytuje zdroj dat, a nic k nim nepřidává. Na co dát při
        srovnání pozor (vklady, měna, dividendy v indexu), vysvětlují články
        {" "}<a href="/porovnani-portfolia-s-indexem/">jak porovnat portfolio s indexem</a> a
        {" "}<a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání s indexem</a>.
      </p>

      <h2>Příklad s čísly</h2>
      <p>
        Všechna čísla jsou smyšlená a slouží jen k vysvětlení výpočtu. Investor má účet vedený v korunách, zobrazení
        v CZK a jednu americkou akcii XYZ.
      </p>

      <h3>2. 1. 2025</h3>
      <p>Vloží 46&nbsp;000 Kč a koupí 10 akcií XYZ po 200 USD při kurzu 23,00 Kč/USD.</p>
      <ul>
        <li>
          Pořizovací cena: 10 × 200 × 23,00 = <strong>46&nbsp;000 Kč</strong>. Hotovost je 0 Kč, hodnota účtu
          46&nbsp;000 Kč.
        </li>
      </ul>

      <h3>2. 6. 2025</h3>
      <p>Akcie stojí 210 USD, kurz je 22,00 Kč/USD. Od ledna žádný vklad ani výběr.</p>
      <ul>
        <li>
          Hodnota: 10 × 210 × 22,00 = <strong>46&nbsp;200 Kč</strong>.
        </li>
        <li>
          Výnos úseku: (46&nbsp;200 − 46&nbsp;000) / 46&nbsp;000 = <strong>+0,4348 %</strong>. Mezitím se denní výnosy
          řetězí, a protože žádné peníze nepřišly ani neodešly, výsledek je stejný jako 46&nbsp;200 / 46&nbsp;000 − 1.
        </li>
      </ul>

      <h3>3. 6. 2025</h3>
      <p>
        Přijde dividenda a investor vloží dalších 22&nbsp;000 Kč, které nechá v hotovosti. Akcie stojí 205 USD, kurz
        zůstává 22,00 Kč/USD.
      </p>
      <ul>
        <li>
          Dividenda: hrubá 10 × 1,00 USD = 10,00 USD, srážka 15 % = 1,50 USD, čistá 8,50 USD. Na účet přijde
          8,50 × 22,00 = <strong>187 Kč</strong>. Sazba srážky je jen příklad.
        </li>
        <li>
          Hodnota pozice: 10 × 205 × 22,00 = 45&nbsp;100 Kč. Hotovost: 22&nbsp;000 + 187 = 22&nbsp;187 Kč. Hodnota
          účtu: <strong>67&nbsp;287 Kč</strong>.
        </li>
        <li>
          Výnos dne: (67&nbsp;287 − 46&nbsp;200 − 22&nbsp;000) / (46&nbsp;200 + 0,5 × 22&nbsp;000) = −913 /
          57&nbsp;200 = <strong>−1,5962 %</strong>.
        </li>
      </ul>

      <h3>Výsledky</h3>
      <p>
        <strong>Časově vážený výnos (TWR)</strong> za celé období: 1,004348 × 0,984038 − 1 = <strong>−1,17 %</strong>.
      </p>
      <p>
        <strong>Zisk.</strong> Předpokládejme, že dnešní cena a kurz jsou stejné jako 3. 6.
      </p>
      <ul>
        <li>nerealizovaný zisk: 45&nbsp;100 − 46&nbsp;000 = −900 Kč;</li>
        <li>dividendy: +187 Kč;</li>
        <li>
          celkový zisk: −900 + 187 = <strong>−713 Kč</strong>, tedy −713 / 46&nbsp;000 = <strong>−1,55 %</strong> z
          nákupů;
        </li>
        <li>totéž ukáže graf vývoje: hodnota 67&nbsp;287 Kč minus vklady 68&nbsp;000 Kč = −713 Kč.</li>
      </ul>
      <p>
        <strong>Vliv kurzu.</strong> V dolarech akcie vydělala 2,5 % (z 2&nbsp;000 na 2&nbsp;050 USD). Dolar ale vůči
        koruně ztratil 4,35 % (22 / 23 − 1). V korunách: 1,025 × (22 / 23) − 1 = <strong>−1,96 %</strong>, tedy přesně
        45&nbsp;100 / 46&nbsp;000 − 1.
      </p>
      <p>
        <strong>Roční výnos IRR (XIRR).</strong> Toky: −46&nbsp;000 Kč 2. 1., −22&nbsp;000 Kč a +67&nbsp;287 Kč 3. 6.,
        což je o 152 dní později. Hledáme r, pro které −46&nbsp;000 + 45&nbsp;287 / (1 + r)<sup>152/365</sup> = 0.
        Vyjde 1 + r = (45&nbsp;287 / 46&nbsp;000)<sup>365/152</sup>, tedy <strong>r ≈ −3,68 % ročně</strong>. Za pět
        měsíců jde o ztrátu zhruba 1 %, roční přepočet ji ale zvětší. Proto u krátké historie berte roční čísla
        s rezervou.
      </p>
      <p>
        <strong>Váhy.</strong> V tabulce pozic má XYZ váhu 100 %, protože je jedinou pozicí a hotovost se do základu
        nepočítá. V rozložení podle sektorů nebo měn je hotovost samostatná skupina: XYZ 45&nbsp;100 / 67&nbsp;287 =
        67,03 %, hotovost 32,97 %.
      </p>

      <h2>Známá omezení</h2>
      <ul>
        <li>
          <strong>Ceny a kurzy pocházejí z veřejně dostupného zdroje.</strong> Historie používá denní zavírací ceny,
          dnešní hodnota pozic aktuální cenu, která může být zpožděná. U méně obchodovaných titulů mohou data chybět.
          Chybějící cena znamená neúplnou křivku nebo nulovou hodnotu pozice.
        </li>
        <li>
          <strong>Stránka Analýza počítá v dolarech</strong>, i když máte zobrazení v jiné měně.
        </li>
        <li>
          <strong>XIRR se počítá v dolarech s dnešním kurzem</strong> pro historické toky (viz výše).
        </li>
        <li>
          <strong>TWR je denní přiblížení.</strong> Toky se berou, jako by přišly v polovině dne.
        </li>
        <li>
          <strong>Bez vkladů a výběrů v historii</strong> neobsahuje časově vážený výnos dividendy ani poplatky.
        </li>
        <li>
          <strong>Poplatky nejsou v pořizovací ceně</strong>, odečítají se jen samostatně evidované poplatky.
        </li>
        <li>
          <strong>Bezriziková sazba 5 %</strong> pro alfu a Sharpeův poměr je pevná.
        </li>
        <li>
          <strong>Prodeje bez nákupu v historii</strong> se v IRR a v jednoduchém výnosu vynechají.
        </li>
        <li>
          <strong>Dostupnost podle plánu.</strong> Graf vývoje a křivky indexů jsou ve všech plánech. Stránka Analýza
          s TWR, CAGR a srovnáním s indexem a roční výnos IRR jsou v plánech Investor a Pro.
        </li>
        <li>Výpočty slouží k orientaci ve vašem portfoliu. Nejsou podkladem pro daňové přiznání.</li>
      </ul>

      <h2>Související</h2>
      <p>
        Rozdíl mezi časově váženým a peněžně váženým výnosem na příkladu:
        {" "}<a href="/twr-vs-xirr/">TWR vs XIRR</a>. K dividendám
        {" "}<a href="/yield-on-cost/">yield on cost</a> a
        {" "}<a href="/sledovani-dividend/">sledování dividend po měsících</a>. Ukázku a ceník najdete
        na <a href="/">úvodní stránce</a>.
      </p>
    </>
  );
}
