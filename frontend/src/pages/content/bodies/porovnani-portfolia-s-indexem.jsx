// Body of /porovnani-portfolia-s-indexem/ (see seo/pages/porovnani-portfolia-s-indexem.js).
// The explainer: how to compare a portfolio with an index fairly. Every number
// in the worked examples was recomputed by hand on 2026-11-28 (draft:
// docs/seo/content-drafts/porovnani-portfolia-s-indexem.md). The product is
// mentioned only as a pointer to /vykonnost-portfolia-vs-benchmark/, which owns
// the product claims. The layout owns the h1, the "updated" line, the advice
// note and the call to action.
export default function PorovnaniPortfoliaSIndexem() {
  return (
    <>
      <p>
        „Porazil jsem trh?“ je nejčastější otázka investora. Odpověď ale závisí na tom, jak porovnání uděláte. Špatně
        zvolený výnos, jiná měna nebo index, který nepočítá dividendy, mohou závěr obrátit naruby. Tady je postup, jak
        srovnání udělat férově, s příklady a čísly.
      </p>

      <h2>Proč srovnávat s indexem</h2>
      <p>
        Index (benchmark) je měřítko: ukazuje, kolik by vydělal pasivní nákup celého trhu nebo jeho části. Smyslem
        není „vyhrát“, ale zjistit, jestli vaše rozhodnutí (výběr akcií, načasování) přinesla něco navíc oproti
        jednoduché alternativě. Pokud držíte hlavně americké akcie, je rozumné srovnávat s americkým indexem.
        Srovnávat evropské dividendové akcie s indexem technologických firem nedává smysl.
      </p>

      <h2>Pravidlo 1: srovnávejte stejné období</h2>
      <p>
        Index i portfolio musí být měřeny od stejného dne do stejného dne. Pokud jste většinu peněz vložili před třemi
        měsíci, srovnání s indexem za poslední rok vás zmate, protože v prvních devíti měsících jste peníze v portfoliu
        neměli.
      </p>
      <p>
        <strong>Příklad (vymyšlená čísla).</strong> Index za poslední rok vzroste o 12 %, z toho za poslední tři měsíce
        o 3 %. Vaše portfolio vzniklo před třemi měsíci a od té doby vyrostlo o 3,5 %. Porovnání s ročními 12 % by
        vypadalo jako zaostání o 8,5 procentního bodu. Správné srovnání je za stejné tři měsíce: 3,5 − 3 = 0,5
        procentního bodu ve váš prospěch.
      </p>

      <h2>Pravidlo 2: odstraňte vliv vkladů</h2>
      <p>
        Index nemá žádné vklady a výběry, vaše portfolio ano. Proto nelze prostě podělit konečnou hodnotu počáteční.
        Použijte výnos, který vklady neutralizuje: časově vážený výnos (TWR). Funguje tak, že období rozdělíte na
        úseky podle vkladů a výběrů, spočítáte výnos každého úseku a výnosy vynásobíte.
      </p>
      <p>
        <strong>Příklad (vymyšlená čísla).</strong> Začnete se 100&nbsp;000 Kč. Po půl roce má portfolio
        108&nbsp;000 Kč (+8 %), vložíte 50&nbsp;000 Kč a na konci roku máte 168&nbsp;000 Kč. Index za stejné dva úseky
        vzroste o 8 % a o 6 %.
      </p>
      <ul>
        <li>
          Naivní výpočet „konec děleno začátek“: 168&nbsp;000 / 100&nbsp;000 − 1 = +68 %. To je nesmysl, většinu z toho
          tvoří váš vklad.
        </li>
        <li>Skutečný zisk je 168&nbsp;000 − 100&nbsp;000 − 50&nbsp;000 = 18&nbsp;000 Kč.</li>
        <li>
          TWR: druhý úsek začíná s 158&nbsp;000 Kč (108&nbsp;000 + 50&nbsp;000) a končí na 168&nbsp;000 Kč, tedy
          168&nbsp;000 / 158&nbsp;000 = 1,0633. Celkem 1,08 × 1,0633 − 1 = <strong>+14,84 %</strong>.
        </li>
        <li>Index: 1,08 × 1,06 − 1 = <strong>+14,48 %</strong>.</li>
        <li>Rozdíl: 14,84 − 14,48 = <strong>0,36 procentního bodu</strong> ve váš prospěch.</li>
      </ul>
      <p>
        Existuje i peněžně vážený výnos (IRR, XIRR), který časování vkladů zahrnuje do výsledku. Odpovídá na jinou
        otázku: jak si vedly vaše peníze, tedy včetně toho, kdy jste je vložili. Pro srovnání s indexem se hodí TWR,
        protože index žádné vklady nemá.
      </p>

      <h2>Pravidlo 3: rozdíl počítejte v procentních bodech</h2>
      <p>
        Portfolio +12 % a index +9 % znamená náskok 3 procentní body (12 − 9). Poměr výnosů je ale
        1,12 / 1,09 − 1 = 2,75 %. Obě čísla jsou správně, každé odpovídá jiné otázce. Pro čitelnost se obvykle uvádí
        rozdíl v procentních bodech. Důležité je napsat to jasně, aby bylo vidět, o které číslo jde. Věta „o 3 % lepší“
        se čte jako poměr, i když autor myslel body.
      </p>

      <h2>Pravidlo 4: stejná měna</h2>
      <p>
        Index v dolarech porovnávaný s portfoliem v korunách srovnává dvě různé věci. Příklad: index vzroste o 10 % v
        USD, ale koruna za rok posílí z 24 na 22,8 Kč za dolar, tedy dolar ztratí vůči koruně 5 % (22,8 / 24 = 0,95).
        V korunách vyjde 1,10 × 0,95 − 1 = <strong>+4,5 %</strong>, ne 10 %. Pokud vaše portfolio vyšlo v korunách +8 %,
        vypadá proti indexu v dolarech (+10 %) slabě: o 2 procentní body. Proti indexu přepočtenému do korun (+4,5 %)
        je naopak o 3,5 procentního bodu napřed. Stejné portfolio, opačný závěr.
      </p>
      <p>
        Měřte proto portfolio i index ve stejné měně a u obou počítejte kurzový pohyb stejně. Která měna je správná,
        záleží na tom, v čem utrácíte a spoříte. Důležité je jen použít pro obě strany tutéž.
      </p>

      <h2>Pravidlo 5: cenový index, nebo total return?</h2>
      <p>
        Cenový index sleduje jen změnu cen akcií. Total return index navíc zahrnuje reinvestované dividendy. Portfolio,
        kterému přicházejí dividendy, se správně srovnává s total return variantou, jinak se mu připíše výhoda, která
        tam není.
      </p>
      <p>
        <strong>Příklad (hypotetický a zjednodušený).</strong> Cenový index za tři roky vzroste o 30 %. Firmy v indexu
        vyplácejí 1,5 % ročně a dividendy se reinvestují. Total return: 1,30 × 1,015³ − 1 = <strong>+35,94 %</strong>.
        Rozdíl necelých 6 procentních bodů (5,94) vzniká jen kvůli dividendám. Skutečné číslo se bude trochu lišit,
        protože výše dividend i cena se v průběhu let mění.
      </p>
      <p>
        Zkontrolujte tedy vždy, jestli je ukazatel, se kterým srovnáváte, cenový, nebo total return, a podle toho ho
        vyberte. Pokud to u zvoleného indexu nevíte, počítejte s tím, že srovnání je orientační. Samotný výnos
        z dividend (například <a href="/yield-on-cost/">yield on cost</a>) celkový výnos portfolia nenahrazuje.
      </p>

      <h2>Co ještě stojí za pohled</h2>
      <p>
        Samotný výnos neříká všechno. Dvě portfolia se stejným výnosem se mohou lišit rizikem. Proto se k srovnání
        přidávají míry jako beta (jak moc se portfolio hýbe s indexem), tracking error (jak moc se od indexu
        odchyluje) nebo největší pokles. Beta 1,2 znamená, že portfolio v minulosti pohyby indexu zesilovalo. Je to
        historický údaj, ne předpověď. Také si pamatujte, že rok nebo dva jsou krátké období: dobrý nebo špatný rok
        o dovednosti mnoho neříká.
      </p>

      <h2>Rychlá kontrola před závěrem</h2>
      <ol>
        <li>Je období portfolia a indexu stejné?</li>
        <li>Je výnos portfolia očištěný o vklady a výběry (TWR)?</li>
        <li>Je rozdíl uvedený v procentních bodech?</li>
        <li>Jsou portfolio i index ve stejné měně?</li>
        <li>Je index cenový, nebo total return, a odpovídá to tomu, jestli portfolio dostává dividendy?</li>
      </ol>

      <h2>Jak to vypadá v Portfylu</h2>
      <p>
        Portfyl umí výnos portfolia počítat jako časově vážený a porovnat ho s indexy S&amp;P 500, NASDAQ 100
        a STOXX 50. Co přesně ukazuje, v kterých plánech a jaké má limity, popisuje
        stránka <a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia vs benchmark</a>. Data z Trading 212
        do Portfylu dostanete podle stránky <a href="/sledovani-portfolia-trading-212/">sledování portfolia
        z Trading 212</a>. Přehled produktu je na <a href="/">úvodní stránce</a>.
      </p>
    </>
  );
}
