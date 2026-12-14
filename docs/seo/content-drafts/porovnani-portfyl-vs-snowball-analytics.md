---
slug: porovnani-portfyl-vs-snowball-analytics
target_query: "snowball analytics vs portfyl" / "snowball analytics alternativa" (ODHAD, bez dat o hledanosti; značka Portfyl dnes nemá žádnou vyhledávanou poptávku, viz Rozhodnutí pro vlastníka)
title: "Portfyl vs Snowball Analytics: srovnání pro investory z Trading 212 a IBKR"
meta_description: "Věcné srovnání Portfyl a Snowball Analytics k 30. 11. 2026: podporovaní brokeři, bezplatný plán, benchmark, TWR a XIRR, měny, jazyk a cena. Včetně toho, v čem je lepší Snowball."
h1: "Portfyl vs Snowball Analytics"
language: cs
status: built-2026-12-14-needs-owner-review
superseded_by: frontend/src/pages/content/bodies/porovnani-portfyl-vs-snowball-analytics.jsx (facts re-read 2026-12-14; this draft keeps the 2026-11-30 text for history; claim review in comparison-review-checklist.md)
---

# Portfyl vs Snowball Analytics

Snowball Analytics je zavedený sledovač portfolia s automatickým napojením na velké množství brokerů. Portfyl je menší nástroj, který se soustředí na výkonnost, rozložení a dividendy pro investory z Trading 212, Interactive Brokers, XTB a DEGIRO a je celý česky. Tato stránka je srovnává podle toho, co obě firmy samy uvádějí na svých veřejných stránkách. **Údaje o Snowball Analytics jsou k 30. 11. 2026**, zdroje jsou v tabulce na konci. Portfyl je naše služba, takže berte srovnání s touto výhradou. Pokud je někde Snowball lepší volba, píšeme to přímo.

## Stručně

- **Snowball je lepší**, pokud chcete automatické napojení na co nejvíc brokerů, potřebujete jednu aplikaci pro účty rozeseté po světě, nebo vám nevadí angličtina.
- **Portfyl je lepší**, pokud chcete rozhraní česky, zobrazení v korunách a bezplatný plán bez limitu počtu pozic a transakcí, a stačí vám nahrát export z brokera.
- Portfyl daňové podklady nepřipravuje. U Snowball jsme na přečtených stránkách daňový report nenašli, ale úplnost jejich nabídky jsme neověřovali. Pokud hledáte daňové podklady, zvolte nástroj, který je k tomu určený, a ověřte to u něj.

## Srovnání v tabulce

| | Portfyl | Snowball Analytics |
|---|---|---|
| Trading 212 | Napojení přes API (klíč jen pro čtení, placené plány) a import CSV (všechny plány) | Import CSV reportu, bez automatického napojení |
| Interactive Brokers | Import Flex XML a synchronizace přes API (placené plány) | Podle seznamu změn od ledna 2026 nativní automatická integrace; nápověda k importu popisuje nahrání reportů |
| XTB | Import XLSX | Import reportu (Excel) |
| DEGIRO | Import CSV (Transactions a Account) | Stránka nápovědy s postupem exportu a importu |
| Ostatní brokeři | Vlastní CSV (date, ticker, type, shares, price) | Automatické napojení přes Plaid, Yodlee a SnapTrade, uváděno přes 1 000 brokerů; import vlastního CSV |
| Bezplatný plán | 1 portfolio, neomezené pozice a transakce, import CSV, bez napojení brokera | 1 portfolio, 10 pozic, bez napojení brokera |
| Placené plány | Investor a Pro | Starter, Investor, Expert (ceny viz níže) |
| Zkušební doba | 10 dní Pro bez karty | 14 dní bez karty |
| Srovnání s indexem | Graf na přehledu ve všech plánech (S&P 500, NASDAQ 100, STOXX 50); stránka Analýza v placených plánech | V bezplatném plánu „Limited Benchmarking“, širší srovnání v placených |
| Metodika výnosu | Růst v % jako TWR; roční IRR (XIRR) v placených plánech | TWR (od května 2025 v beta) a IRR |
| Dividendy | Dividendy po pozicích ve všech plánech; měsíční rozbor a odhad na 12 měsíců v placených | Dividendový kalendář i v bezplatném plánu |
| Měny | Zobrazení v Kč, USD, EUR, GBP nebo PLN | Více měn, výchozí měna portfolia; CZK jako základní měnu jsme neověřili |
| Export dat | Export celého pracovního prostoru ve formátu JSON | Export pozic a transakcí do CSV |
| Jazyk | Aplikace v 9 jazycích včetně češtiny | Angličtina; němčina, portugalština a španělština přibyly 30. 11. 2026, češtinu jsme v seznamu nenašli |

## Kde je lepší Snowball

Snowball uvádí automatické napojení přes poskytovatele Plaid, Yodlee a SnapTrade na „přes 1 000 brokerů“ z USA, Evropy, Británie a Asie. Portfyl má automatickou synchronizaci jen u Trading 212, Interactive Brokers a eToro a u ostatních brokerů používá soubory. Snowball také uvádí rebalancování a rozložení podle sektorů, odvětví, zemí a tříd aktiv, včetně pohledu skrz fondy ETF. Portfyl rozložení podle sektorů, typů aktiv a měn ukazuje, rozklad zemí je jen na dashboardu v placených plánech. Snowball je také starší: podle stránky o společnosti vznikl v roce 2021 ve francouzském Lyonu.

## Kde může být lepší Portfyl

- **Čeština.** Aplikace i stránky jsou česky. Snowball je podle jazykového přepínače anglický (a od 30. 11. 2026 německý, portugalský a španělský).
- **Koruny.** Portfyl počítá a zobrazuje hodnotu v Kč a ukazuje měnovou expozici pro investora, který počítá v korunách.
- **Bezplatný plán bez limitu pozic.** Free plán Portfylu má neomezený počet pozic a transakcí (omezuje počet portfolií na jedno a napojení brokera). Snowball Free má limit 10 pozic.
- **Import bez klíče API.** CSV z Trading 212 stačí nahrát, žádný klíč neposkytujete. Před uložením vidíte náhled a import lze do 24 hodin vrátit zpět.

## Cena

<!-- PŘEPÍNAČ CENY: použijte variantu A, jakmile jsou platby zapnuté (PORTFYL_BILLING_ENABLED=1) a cenová stránka je veřejná. Do té doby varianta B. -->

**Varianta A (platby zapnuté):** Portfyl Investor stojí 5,99 EUR měsíčně a Pro 9,99 EUR měsíčně, ceny včetně DPH, pouze měsíční platba. Nové účty mají 10 dní Pro zdarma bez karty.

**Varianta B (platby vypnuté):** Portfyl je v uzavřené betě a platby zatím nejsou zapnuté. Plánované ceny jsou 5,99 EUR (Investor) a 9,99 EUR (Pro) měsíčně včetně DPH a nejsou závazné.

Snowball uvádí ceny v USD a má plány Starter, Investor a Expert s ročním placením a 14denní zkouškou. Měsíční ceny jsme na jejich stránce nepřečetli a roční ceny se v den čtení zobrazovaly jako výprodej Black Friday, proto je tady neuvádíme. Aktuální ceník najdete na [snowball-analytics.com/pricing](https://snowball-analytics.com/pricing).

## Jak přejít

Nejčistší cesta není exportovat ze Snowball, ale nahrát data přímo od brokera. U Trading 212 zvolíte export historie (CSV) nebo klíč API, u Interactive Brokers Flex Query a u XTB a DEGIRO jejich exporty. Portfyl před uložením ukáže náhled: kolik řádků přibude a kolik se odebere. CSV z Trading 212 nahradí obsah portfolia, a proto nahrávejte kompletní historii. Soubor Portfyl odmítne celý, pokud obsahuje akci, kterou neumí přečíst, a vaše data zůstanou beze změny. Jestli lze exportní soubor Snowball nahrát do Portfylu bez úprav, jsme neověřili.

## Co si ohlídat

Oba nástroje počítají z dat, která jim dodáte, a ceny berou z veřejných zdrojů. Rozdíl ve výnosech mezi nástroji může vzniknout metodikou (TWR, IRR), kurzy a tím, zda se započítají dividendy. Srovnávejte proto stejné období a stejnou měnu.

*Není investiční poradenství.* Stránka srovnává software a nedoporučuje žádný investiční produkt. Údaje konkurenta mohou být zastaralé: ceny, plány a funkce se mění. Pokud najdete chybu, napište nám a opravíme ji.

**Odkazy:** [Sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/) · [Metodika výpočtů](/metodika-vypoctu/) · [Alternativy ke Snowball Analytics](/alternativy-ke-snowball-analytics/)

## Zdroje

Všechny údaje o Snowball Analytics jsou z jejich vlastních stránek, přečteno 30. 11. 2026. Stránky byly zpracovány nástrojem, který vrací shrnutí textu, ne surové HTML.

| Tvrzení | URL | Datum | Jistota |
|---|---|---|---|
| Plány Free, Starter, Investor, Expert; ceny v USD; roční placení; výprodej Black Friday | https://snowball-analytics.com/pricing | 2026-11-30 | vysoká |
| Free: 1 portfolio, 10 pozic, „Limited Benchmarking“, dividendový kalendář, bez napojení brokera | https://snowball-analytics.com/pricing | 2026-11-30 | střední (tabulka čtená nástrojem) |
| Zkouška 14 dní bez karty | https://snowball-analytics.com/pricing | 2026-11-30 | vysoká |
| Trading 212 jen import CSV | https://help.snowball-analytics.com/import-trading212/ | 2026-11-30 | vysoká (ověřeno dvakrát) |
| Automatická napojení, přes 1 000 brokerů, Plaid/Yodlee/SnapTrade | https://snowball-analytics.com/ a https://help.snowball-analytics.com/features/ | 2026-11-30 | vysoká |
| IBKR nativní automatická integrace (20. 1. 2026); XTB report import; TWR beta (21. 5. 2025) | https://help.snowball-analytics.com/changelog/ | 2026-11-30 | vysoká |
| IBKR nápověda popisuje import reportů | https://help.snowball-analytics.com/import-ibkr/ | 2026-11-30 | střední (může být starší než změna) |
| DEGIRO stránka s exportem | https://help.snowball-analytics.com/import-degiro/ | 2026-11-30 | střední (stránka neříká výslovně „podporováno“) |
| Jazyk: angličtina, od 30. 11. 2026 DE, PT-BR, ES | https://snowball-analytics.com/ a changelog | 2026-11-30 | vysoká |
| Export do CSV | https://snowball-analytics.com/pricing | 2026-11-30 | střední |
| Rozložení (sektor, odvětví, země, třída aktiv), ETF look-through, rebalancování | https://snowball-analytics.com/portfolio-tracker | 2026-11-30 | střední (shrnutí nástroje, ne doslovná citace) |
| Společnost: Lyon, 2021 | https://snowball-analytics.com/about | 2026-11-30 | střední |

Údaje o Portfylu: plány a limity `backend/plans.py`, dostupnost funkcí `backend/edition.py`, publikované české stránky (Trading 212, benchmark, dividendy, rozložení), ceny `docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md`.

## Neověřeno

- **Měsíční ceny Snowball** (stránka se načetla bez číslic) a zda ceny zahrnují DPH. Ceny proto nejsou v textu.
- **Zda Snowball podporuje Degiro a XTB aktuálně** tak, jak naznačují stránky nápovědy (XTB: seznam změn ano; Degiro: stránka s postupem, ne výslovné prohlášení).
- **IBKR:** seznam změn a nápověda si odporují (automatická integrace vs. import reportů). Text uvádí obě.
- **Čeština, CZK jako základní měna a daňové reporty u Snowball:** na přečtených stránkách nic z toho není, ale nepřítomnost není důkaz. Text říká „nenašli jsme“.
- **Kompatibilita exportu Snowball s importem Portfylu.**
- Importéry Portfylu pro IBKR, DEGIRO a XTB jsou zatím ověřeny na syntetických vzorcích, ne na skutečných exportech (viz CLAUDE.md a plán Task 0). Před zveřejněním ověřte, že tvrzení „umí XTB, DEGIRO, IBKR“ drží.
- Že Portfyl nemá nativní mobilní aplikaci: text to netvrdí.

## Rozhodnutí pro vlastníka

1. **Právní komfort s pojmenováním konkurenta** (srovnávací reklama, obchodní značka). Text je věcný a nikoho nehodnotí, ale rozhodnutí je vaše.
2. **Cenová varianta A/B** podle toho, kdy zapnete platby.
3. **Cíl stránky:** značka Portfyl dnes nemá žádnou hledanost, takže dotaz „portfyl vs snowball“ nikdo nehledá. Realisticky stránka zachytí dotazy typu „snowball analytics alternativa“ a buduje důvěru, ne návštěvnost.
4. **Aktualizace:** čtvrtletní kontrola a kontrola při každé změně ceníku konkurenta (viz `comparison-notes.md`).

## Related

[[2026-11-09-portfyl-seo]] · [[Portfyl]]
