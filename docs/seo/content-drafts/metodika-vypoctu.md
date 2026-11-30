---
slug: metodika-vypoctu
target_query: "jak se počítá výnos portfolia" # keyword-research-cs.md, S6 point 5; demand unverified (weak suggest evidence only)
title: "Metodika: jak Portfyl počítá výnos, TWR a XIRR"
meta_description: "Jak Portfyl počítá výkonnost portfolia: TWR, XIRR, přepočet měn přes koruny, dividendy po srážce a srovnání s indexem. Vzorce, příklad i známá omezení."
h1: "Jak Portfyl počítá výnos portfolia"
language: cs
status: published-2026-11-30
# Published text: frontend/src/pages/content/bodies/metodika-vypoctu.jsx (source of truth; re-verified 2026-11-30).
# Changes vs this draft: page names Dashboard/Analýza; currency section split (tables via CZK, chart and Analýza
# via daily USD FX); XIRR end value = last daily close, not live price; T212 FX-fee paragraph dropped (unverified);
# links to non-existent /zdroje-dat-a-soukromi/ and /o-nas/ removed; custom benchmark = Pro.
verified_against:
  - backend/routers/analytics.py (_build_value_cashflow_series, _modified_dietz_daily_returns, _usd_series_to_display, _normalize_display_currency, _close_to_display, _ticker_daily_returns, _basket_daily_returns, _benchmark_daily_returns, resolve_benchmark, _benchmark_compare_metrics, risk_metrics, _lifetime_money_weighted, _load_close_panel, _allocation_totals, _weighted, RISK_FREE_RATE)
  - backend/routers/portfolio.py (_xirr, get_performance, get_benchmarks, BENCHMARK_TICKERS, _build_holdings, _DisplayFx, _live_fx_to_czk, _received_dividend_in_currency, get_holdings, get_summary, _normalize_t212_detailed, _prepare_import_transactions)
  - backend/routers/benchmarks.py (benchmark_comparison, custom benchmark capability)
  - backend/fx.py (fetch_fx_to_czk, bulk_fetch_fx, convert_amount)
  - backend/cash_ledger.py (TRADE_TYPES, EXTERNAL_FLOW_TYPES, signed_cash, has_external_cashflows)
  - backend/importers/dividends.py (net_dividend_rows)
  - backend/importers/formats/ibkr_flex.py (_fx)
  - backend/market_data.py (PRICE_SOURCE)
  - backend/plans.py (MINIMUM_PLAN)
  - backend/alembic/versions/0001_multiuser_schema.py (benchmark presets)
  - frontend/src/api.js (fetchRiskMetrics, fetchBenchmarkComparison, fetchPerformance, fetchBenchmarks)
  - frontend/src/pages/Analytics.jsx (PERIODS, INFO)
  - frontend/src/pages/Dashboard.jsx (PERIODS, BENCHMARKS, IRR line, convert shim)
  - frontend/src/lib/displayCurrency.js (DISPLAY_CURRENCIES)
---

# Jak Portfyl počítá výnos portfolia

Tato stránka popisuje, jak Portfyl počítá čísla, která v aplikaci vidíte: výnos v procentech (TWR), roční výnos IRR (XIRR), zisk, pořizovací cenu, váhy pozic, přepočet měn, dividendy a srovnání s indexem. Popis odpovídá tomu, co dnes dělá kód aplikace, včetně omezení. Když výpočet změníme, upravíme i tuto stránku.

## Z čeho se počítá

Portfyl vychází ze dvou druhů dat:

- **Vaše transakce.** Nákupy, prodeje, dividendy, vklady, výběry, poplatky, úroky, převody měn a splity, které do Portfylu nahrajete ze souboru nebo načtete z brokera. Jak to funguje u Trading 212, popisuje [stránka o sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/).
- **Tržní data.** Denní zavírací ceny, aktuální ceny a měnové kurzy z veřejně dostupného zdroje (Yahoo Finance). Podrobnosti jsou na stránce [Zdroje dat a soukromí](/zdroje-dat-a-soukromi/).

Pro většinu výpočtů je důležité, jestli historie obsahuje **vklady a výběry**. Pokud ano, Portfyl zná i vaši hotovost a počítá s celým účtem: s pozicemi i s penězi, které leží nevyužité. Pokud historie obsahuje jen obchody (například vlastní CSV jen s nákupy, prodeji a dividendami), počítá jen s pozicemi. Na několika místech níže proto popisujeme obě varianty.

## Přepočet měn: všechno přes koruny

Každá transakce si nese **kurz své měny ke koruně v den transakce**. Portfyl ho bere:

- z exportu brokera, pokud ho export uvádí (například Trading 212 u účtu vedeného v korunách, nebo Interactive Brokers, když je základní měnou účtu koruna);
- jinak z denního zavíracího kurzu daného dne. Pokud v ten den kurz není (víkend, svátek), použije se poslední předchozí.

Do jiné měny zobrazení (USD, EUR, GBP, PLN) se částky převádějí přes koruny, kurzem ze stejného dne:

částka v měně zobrazení = částka × (kurz měny transakce ke CZK) / (kurz měny zobrazení ke CZK)

Částka, která už je v měně zobrazení, se nepřepočítává. Americká akcie v zobrazení v dolarech má tedy svůj čistě dolarový výsledek, bez vlivu koruny. Ceny v pencích (londýnská burza) se dělí stem.

**Dnešní hodnota** pozic se počítá aktuální cenou a aktuálním kurzem. Pořizovací cena zůstává v kurzu dne nákupu, takže v korunách odpovídá tomu, co jste skutečně zaplatili, a rozdíl obsahuje i pohyb kurzu.

Když u transakce kurz chybí, použije se dnešní kurz.

## Pořizovací cena, zisk a váhy pozic

**Pořizovací cena** pozice je součet nákupů: počet kusů × cena za kus × kurz v den nákupu. **Průměrná nákupní cena** je vážený průměr. Při prodeji se z pozice odebere část nákladů podle průměrné ceny (nejde o metodu FIFO).

- **Realizovaný zisk** = prodané kusy × (prodejní cena × kurz v den prodeje − průměrná pořizovací cena na kus).
- **Nerealizovaný zisk** = dnešní tržní hodnota − pořizovací cena držených kusů.
- **Celkový zisk** na přehledu = nerealizovaný zisk + realizovaný zisk + dividendy + úroky − poplatky.
- **Celkový zisk v procentech** je celkový zisk vydělený součtem všech nákupů za celou historii. Není to roční výnos ani časově vážený výnos.

Poplatky do pořizovací ceny nevstupují. Poplatky, které jsou v historii jako samostatný řádek, se odečtou v celkovém zisku. U Trading 212 je poplatek za převod měny součástí celkové částky obchodu: sníží hotovost, ale pořizovací cenu ani položku poplatků nezmění.

**Váha pozice** v tabulce pozic = tržní hodnota pozice / součet tržních hodnot všech držených pozic. Hotovost se do základu nepočítá. V rozložení podle sektorů, typů aktiv a měn je hotovost samostatná skupina (pokud ji Portfyl zná), u zemí ne. Měnou se v rozložení rozumí měna, ve které se cenný papír obchoduje. Víc v článku [Rozložení portfolia podle sektorů a měn](/rozlozeni-portfolia/).

## Dividendy

Portfyl ukládá každou výplatu dividendy jako **jeden řádek s částkou, která vám přišla**:

- **Interactive Brokers, Degiro a XTB:** hrubá dividenda a srážková daň (případně i storno a nové vystavení téže výplaty) se sečtou do jednoho čistého řádku. Pokud soubor obsahuje srážku bez původní výplaty, nebo je srážka vyšší než dividenda, import takový řádek odmítne s chybou.
- **Trading 212:** částka, kterou export nebo synchronizace uvádí jako připsanou.
- **Vlastní CSV:** počet kusů × dividenda na kus, jak je zadáte.

Do měny zobrazení se dividenda převádí kurzem dne výplaty.

Kde se dividenda projeví:

- v celkovém zisku vždy;
- v časově váženém výnosu jen tehdy, když historie obsahuje vklady a výběry (dividenda zvýší hotovost, a tím hodnotu účtu);
- v ročním výnosu IRR pokaždé, jen jinou cestou (viz níže).

Ceny, ze kterých se počítá historická hodnota pozic, nejsou upravené o dividendy. Dividenda se tak nezapočítá dvakrát. Jak funguje přehled a odhad dividend, popisuje článek [Sledování dividend po měsících](/sledovani-dividend/).

## Výnos v procentech: časově vážený výnos (TWR)

Růst portfolia v procentech je časově vážený výnos. Měří, jak se dařilo samotným investicím, a nezávisí na tom, kdy jste peníze vložili nebo vybrali. Portfyl ho počítá po obchodních dnech metodou Modified Dietz a denní výnosy pak řetězí:

r(den) = (V dnes − V včera − C dnes) / (V včera + 0,5 × C dnes)

TWR = (1 + r₁) × (1 + r₂) × … × (1 + rₙ) − 1

V je hodnota portfolia na konci dne, C vnější tok peněz během dne. Polovina toku ve jmenovateli znamená předpoklad, že peníze přišly v půlce dne. Rozdíl proti „přesnému“ TWR tak může vzniknout jen uvnitř jednoho dne.

Co je V a co C, záleží na historii:

- **S vklady a výběry:** V = pozice + hotovost ve všech měnách. C = vklady − výběry (u Trading 212 se jako tok berou i platby kartou a cashback). Nákupy a prodeje jsou jen přesun mezi hotovostí a akciemi. Dividendy a úroky hodnotu zvyšují, poplatky ji snižují, ale tokem nejsou.
- **Jen obchody:** V = hodnota pozic. C = nákupy − prodeje v den obchodu, oceněné cenou obchodu. Dividendy ani poplatky se v tomto výnosu neprojeví, jde o cenový výnos pozic.

Výpočet začíná prvním dnem, kdy má portfolio kladnou hodnotu. Den, kdy je jmenovatel nulový nebo záporný, se přeskočí.

Stejný výpočet používá graf vývoje na přehledu (růst v procentech) i stránka Analytika (celkový výnos, CAGR, volatilita, propady). **CAGR** je TWR převedený na roční tempo: (1 + TWR)^(1 / počet let) − 1, kde počet let = počet dní / 365,25.

Rozdíl mezi TWR a XIRR na jednom příkladu vysvětluje článek [TWR vs XIRR](/twr-vs-xirr/).

## Roční výnos IRR (XIRR)

IRR je peněžně vážený roční výnos. Odpovídá na otázku, jakým ročním úrokem by se musely zhodnocovat vaše vklady, aby skončily na dnešní hodnotě. Portfyl hledá sazbu r, při které platí:

Σ CFᵢ / (1 + r)^(dᵢ / 365) = 0

CFᵢ je peněžní tok a dᵢ počet dní od prvního toku. Rovnice nemá vzorec pro výsledek, proto se řeší přibližně (Newtonova metoda, a když nestačí, půlení intervalu mezi −99,9 % a +1 000 %).

Které toky vstupují:

- **S vklady a výběry:** vklady (záporně), výběry (kladně) a na konci dnešní hodnota celého účtu včetně hotovosti (kladně). Dividendy jsou obsažené v hotovosti, a tím v konečné hodnotě.
- **Jen obchody:** nákupy (záporně), prodeje (kladně), dividendy (kladně) a na konci dnešní hodnota pozic (kladně). Prodej kusů, ke kterým v historii chybí nákup, se vynechá, protože není známá jeho pořizovací cena.

XIRR se počítá **vždy za celou historii portfolia**, ne za zvolené období.

**Měna.** XIRR se počítá v dolarech a historické toky se převádějí dnešním kurzem. Pokud vkládáte jen v jedné měně, třeba v korunách, vynásobí se všechny toky prakticky stejným kurzem a výsledek odpovídá výnosu v korunách. U historie jen s obchody vychází výnos v měnách samotných cenných papírů: dolarová akcie má dolarový výnos, bez vlivu kurzu koruny.

**Kdy XIRR není k dispozici.** Pokud jsou toky méně než dva, mají všechny stejné znaménko, nebo se řešení nenajde, Portfyl místo čísla ukáže pomlčku. U krátké historie může roční číslo vyjít velmi vysoké nebo velmi nízké, i když jde jen o malý pohyb, protože se přepočítává na celý rok.

## Srovnání s indexem

Portfyl porovnává s indexem na dvou místech a každé počítá trochu jinak.

**Graf na přehledu.** Ke grafu vývoje můžete přidat křivku S&P 500, NASDAQ 100, STOXX 50 nebo Bitcoinu. Křivka je procentní změna denní zavírací hodnoty od začátku zvoleného období, **v měně indexu**, bez přepočtu kurzem. Vaše portfolio je vedle ní v měně zobrazení. Při zobrazení v korunách proto rozdíl obsahuje i pohyb kurzu koruny k dolaru nebo euru.

**Stránka Analytika.** Tady se časově vážený výnos portfolia porovnává s denními výnosy zvoleného benchmarku. **Obě strany se počítají v dolarech.** Benchmark kótovaný v jiné měně se převede denním kurzem, takže kurzový pohyb je v obou stranách stejně. Pokud kurz pro benchmark chybí, zůstane v měně kotace. Porovnávají se jen dny, pro které existují data na obou stranách.

- **Rozdíl výnosů** = kumulativní výnos portfolia − kumulativní výnos benchmarku, v procentních bodech.
- **Beta, alfa, tracking error, information ratio, korelace a zachycení růstů a poklesů** se počítají z denních výnosů a potřebují aspoň 10 společných obchodních dní. Alfa (Jensenova) i Sharpeův poměr počítají s pevnou bezrizikovou sazbou **5 % ročně**, která nemusí odpovídat aktuálním sazbám.
- **Předvolby:** S&P 500, NASDAQ 100, Dow Jones, STOXX 50, MSCI World a MSCI ACWI (oba přes ETF fondy, které tyto indexy sledují: URTH a ACWI) a kombinace 60/40 (60 % URTH, 40 % dluhopisového ETF AGG). Kombinace se počítá jako vážený průměr denních výnosů, tedy jako by se každý den vyvažovala. Když u některé složky chybí data, váhy zbylých složek se přepočtou.
- **Výchozí benchmark** je ten, který si u portfolia nastavíte, jinak S&P 500. Vlastní benchmark (jeden ticker nebo košík s váhami) si můžete vytvořit ve vyšším tarifu.

Hodnoty indexů a fondů Portfyl bere tak, jak je poskytuje zdroj dat, a nic k nim nepřidává. Na co dát při srovnání pozor (vklady, měna, dividendy v indexu), vysvětlují články [Jak porovnat portfolio s indexem](/porovnani-portfolia-s-indexem/) a [Výkonnost portfolia a srovnání s indexem](/vykonnost-portfolia-vs-benchmark/).

## Příklad s čísly

Všechna čísla jsou smyšlená a slouží jen k vysvětlení výpočtu. Investor má účet vedený v korunách, zobrazení v CZK a jednu americkou akcii XYZ.

**2. 1. 2025.** Vloží 46 000 Kč a koupí 10 akcií XYZ po 200 USD při kurzu 23,00 Kč/USD.

- Pořizovací cena: 10 × 200 × 23,00 = **46 000 Kč**. Hotovost je 0 Kč, hodnota účtu 46 000 Kč.

**2. 6. 2025.** Akcie stojí 210 USD, kurz je 22,00 Kč/USD. Od ledna žádný vklad ani výběr.

- Hodnota: 10 × 210 × 22,00 = **46 200 Kč**.
- Výnos úseku: (46 200 − 46 000) / 46 000 = **+0,4348 %**. (Mezi tím se denní výnosy řetězí, a protože žádné peníze nepřišly ani neodešly, výsledek je stejný jako 46 200 / 46 000 − 1.)

**3. 6. 2025.** Přijde dividenda a investor vloží dalších 22 000 Kč, které nechá v hotovosti. Akcie stojí 205 USD, kurz zůstává 22,00 Kč/USD.

- Dividenda: hrubá 10 × 1,00 USD = 10,00 USD, srážka 15 % = 1,50 USD, čistá **8,50 USD**. Na účet přijde 8,50 × 22,00 = **187 Kč**. (Sazba srážky je jen příklad.)
- Hodnota pozice: 10 × 205 × 22,00 = 45 100 Kč. Hotovost: 22 000 + 187 = 22 187 Kč. Hodnota účtu: **67 287 Kč**.
- Výnos dne: (67 287 − 46 200 − 22 000) / (46 200 + 0,5 × 22 000) = −913 / 57 200 = **−1,5962 %**.

**Časově vážený výnos (TWR)** za celé období: 1,004348 × 0,984038 − 1 = **−1,17 %**.

**Zisk** (předpokládejme, že dnešní cena a kurz jsou stejné jako 3. 6.):

- nerealizovaný zisk: 45 100 − 46 000 = −900 Kč;
- dividendy: +187 Kč;
- celkový zisk: −900 + 187 = **−713 Kč**, tedy −713 / 46 000 = **−1,55 %** z nákupů;
- totéž ukáže graf vývoje: hodnota 67 287 Kč minus vklady 68 000 Kč = −713 Kč.

**Vliv kurzu.** V dolarech akcie vydělala 2,5 % (z 2 000 na 2 050 USD). Dolar ale vůči koruně ztratil 4,35 % (22 / 23 − 1). V korunách: 1,025 × (22 / 23) − 1 = **−1,96 %**, tedy přesně 45 100 / 46 000 − 1.

**Roční výnos IRR (XIRR).** Toky: −46 000 Kč 2. 1., −22 000 Kč a +67 287 Kč 3. 6., což je o 152 dní později. Hledáme r, pro které −46 000 + 45 287 / (1 + r)^(152/365) = 0. Vyjde (1 + r) = (45 287 / 46 000)^(365/152), tedy **r ≈ −3,68 % ročně**. Za pět měsíců jde o ztrátu zhruba 1 %, roční přepočet ji ale zvětší. Proto u krátké historie berte roční čísla s rezervou.

**Váhy.** V tabulce pozic má XYZ váhu 100 %, protože je jedinou pozicí a hotovost se do základu nepočítá. V rozložení podle sektorů nebo měn je hotovost samostatná skupina: XYZ 45 100 / 67 287 = 67,03 %, hotovost 32,97 %.

## Známá omezení

- **Ceny a kurzy pocházejí z veřejně dostupného zdroje.** Historie používá denní zavírací ceny, dnešní hodnota aktuální cenu, která může být zpožděná. U méně obchodovaných titulů mohou data chybět. Chybějící cena znamená neúplnou křivku nebo nulovou hodnotu pozice.
- **Graf vývoje se počítá v měně zobrazení** (Kč, USD, EUR, GBP nebo PLN), s denními kurzy. Pokud kurzová historie chybí, použije se dnešní kurz.
- **Stránka Analytika počítá v dolarech**, i když máte zobrazení v jiné měně.
- **XIRR se počítá v dolarech s dnešním kurzem** pro historické toky (viz výše).
- **TWR je denní přiblížení.** Toky se berou, jako by přišly v polovině dne.
- **Bez vkladů a výběrů v historii** neobsahuje časově vážený výnos dividendy ani poplatky.
- **Poplatky nejsou v pořizovací ceně**, odečítají se jen samostatně evidované poplatky.
- **Bezriziková sazba 5 %** pro alfu a Sharpeův poměr je pevná.
- **Prodeje bez nákupu v historii** se v IRR a v jednoduchém výnosu vynechají.
- Výpočty slouží k orientaci ve vašem portfoliu. **Nejsou daňovým podkladem.**

## Není investiční poradenství

Portfyl počítá s vašimi vlastními daty a s veřejnými tržními údaji. Výsledky slouží k orientaci a nejsou investičním doporučením. Minulé výnosy nezaručují budoucí. Rozhodnutí zůstávají na vás.

## Související

- [Úvodní stránka Portfylu](/)
- [TWR vs XIRR](/twr-vs-xirr/)
- [Výkonnost portfolia a srovnání s indexem](/vykonnost-portfolia-vs-benchmark/)
- [Jak porovnat portfolio s indexem](/porovnani-portfolia-s-indexem/)
- [Sledování dividend po měsících](/sledovani-dividend/)
- [Yield on cost](/yield-on-cost/)
- [Zdroje dat a soukromí](/zdroje-dat-a-soukromi/)
- [O nás](/o-nas/)

<!-- KONEC TEXTU STRÁNKY. Vše níže je pracovní podklad pro vlastníka, nepublikovat. -->

## Výpočet příkladu

Skript ve scratchpadu načetl funkce `_modified_dietz_daily_returns` (`backend/routers/analytics.py`) a `_xirr` (`backend/routers/portfolio.py`) přímo ze zdrojových souborů (přes `ast`, bez importu aplikace) a spustil je v `backend/.venv` (Python 3.12+, pandas).

- Řada V = [46 000, 46 200, 67 287] (2. 1., 2. 6., 3. 6. 2025), C = [46 000, 0, 22 000], začátek okna 2. 1. Funkce Portfylu vrátila denní výnosy [0,004348, −0,015962]; řetěz −1,1683 %.
- Ruční kontrola: r₁ = 200 / 46 000 = 0,0043478; r₂ = −913 / 57 200 = −0,0159615; 1,0043478 × 0,9840385 = 0,9883169, tedy −1,1683 %. Shoda.
- XIRR funkcí Portfylu: −3,6817 %; NPV při této sazbě = 0,0. Ručně: ln(45 287 / 46 000) = ln(0,98450) = −0,015621; / (152/365 = 0,41644) = −0,037511; e^−0,037511 = 0,963183, tedy −3,68 %. Shoda.
- XIRR po vynásobení všech toků stejným kurzem (1/22): opět −3,6817 % (podklad pro tvrzení, že jednotný přepočet výsledek nemění).
- `_xirr` vrací `None` pro jeden tok i pro toky stejného znaménka (ověřeno během skriptu).
- Váhy: 45 100 / 67 287 = 67,026 %, 22 187 / 67 287 = 32,974 %.
- Kurz: 1,025 × 22/23 − 1 = −1,9565 % = 45 100 / 46 000 − 1.
- Celkový zisk podle vzorce `get_summary`: −900 + 0 + 187 + 0 − 0 = −713; / 46 000 = −1,55 %. Graf (`get_performance`, pnl = V − základ − vklady): 67 287 − 46 000 − 22 000 = −713.

## Ověření tvrzení

| # | Tvrzení v textu | Zdroj v kódu |
|---|---|---|
| 1 | Vklady/výběry rozhodují o variantě výpočtu (celý účet vs jen pozice) | `cash_ledger.has_external_cashflows`, `EXTERNAL_FLOW_TYPES` = deposit, withdrawal, card_debit, cashback; větve v `analytics._build_value_cashflow_series` a `_lifetime_money_weighted` |
| 2 | Kurz ke CZK v den transakce, z exportu brokera, jinak denní zavírací kurz, o víkendu poslední předchozí | `fx.fetch_fx_to_czk` / `bulk_fetch_fx` (okno −10 dní, `series.index <= ts`); `portfolio._normalize_t212_detailed` (fx_to_czk z `exchange rate` jen pro `total_ccy == "CZK"`); `ibkr_flex._fx` (jen `base == "CZK"`); doplnění v `_prepare_import_transactions` |
| 3 | Převod do měny zobrazení přes CZK kurzem téhož dne; částka v měně zobrazení se nepřevádí | `portfolio._DisplayFx` (docstring a `rate`) |
| 4 | Pence ÷ 100 | `currency_codes.subunit` přes `fx._load_series`, `_live_fx_to_czk`; `portfolio._pence_to_pounds` |
| 5 | Dnešní hodnota aktuální cenou a aktuálním kurzem | `portfolio.get_holdings` (`live_fx = _live_fx_to_czk(...) / disp_rate`) |
| 6 | Chybí kurz u transakce → dnešní kurz | `_DisplayFx.rate` (větev bez `snapshot_to_czk`) |
| 7 | Pořizovací cena = kusy × cena × kurz dne nákupu; vážený průměr; prodej odebere náklady podle průměru | `portfolio._build_holdings` (`cost += shares * price * fx`, `avg = cost / shares`) |
| 8 | Realizovaný a nerealizovaný zisk | `_build_holdings` (`realized_pnl += sold * (price * fx - avg)`); `get_holdings` (`pnl = market_value - cost_basis`) |
| 9 | Celkový zisk = nerealizovaný + realizovaný + dividendy + úroky − poplatky; % vůči všem nákupům | `portfolio.get_summary` (`total_pnl`, `total_pnl_pct = total_pnl / cum_buys_cost`) |
| 10 | Poplatky nejsou v pořizovací ceně; T212 FX poplatek je v `Total` obchodu (hotovost), ne v položce poplatků | `_build_holdings` (cost bez poplatku); `get_summary` (`total_fees` jen typy fee/fee_refund); `_normalize_t212_detailed` docstring ("buy totals include the FX fee"), `cash_amount = abs(total)`; `cash_ledger.signed_cash` |
| 11 | Váha pozice bez hotovosti; rozložení s hotovostí u sektorů/typů/měn, u zemí ne; měna = měna kotace | `get_holdings` (`weight = market_value / total_value`); `analytics._allocation_totals` (komentáře "Cash is folded into sectors/asset_types/currencies (never countries)", "FX exposure groups by the security's native trading currency"); `_weighted` |
| 12 | IBKR/Degiro/XTB: hrubá + srážka do jednoho čistého řádku; storno se ruší; chyba při srážce bez výplaty nebo srážce nad dividendu | `importers/dividends.net_dividend_rows` (chybové hlášky, `skipped` pro plně stornované skupiny) |
| 13 | T212: připsaná částka | CSV: `_normalize_t212_detailed` (`cash_amount = abs(total)`); API: `t212_sync._finalize_dividend_event` (net_amount z pole `amount`), citováno v `sledovani-dividend.md` bod 4 |
| 14 | Vlastní CSV: kusy × dividenda na kus | `cash_ledger.signed_cash` (bez `cash_amount` je to `shares * price`) |
| 15 | Dividenda do měny zobrazení kurzem dne výplaty | `portfolio._received_dividend_in_currency` (docstring "converts at the pay date's rate") |
| 16 | Dividenda v TWR jen s vklady; v XIRR s vklady přes konečnou hodnotu, bez vkladů jako tok | `_build_value_cashflow_series` (cash-aware V obsahuje hotovost; větev `else` řeší jen buy/sell); `_lifetime_money_weighted` (cash-aware: dividendy mimo `xirr_flows`; `else`: `xirr_flows.append((txn.date, +received_usd))`) |
| 17 | Ceny nejsou upravené o dividendy | `analytics._load_close_panel` (`auto_adjust=False`, docstring "dividend-adjusted closes would double-count them") |
| 18 | Modified Dietz po dnech, vzorec, řetězení | `analytics._modified_dietz_daily_returns`; `portfolio.get_performance` (`cumulative_twr *= 1.0 + daily_return`); `risk_metrics` (`cumulative = (1 + daily_returns).cumprod()`) |
| 19 | S vklady: V = pozice + hotovost ve všech měnách, C = vklady − výběry (+ karta/cashback); nákupy/prodeje nejsou tok; dividendy/úroky/poplatky mění V | `_build_value_cashflow_series` docstring a cash-aware větev |
| 20 | Jen obchody: V = pozice, C = nákupy − prodeje cenou obchodu | `_build_value_cashflow_series` větev `else` (`cf_today += txn.shares * px_usd`, `-= sold * px_usd`) |
| 21 | Začátek prvním dnem s kladnou hodnotou; nekladný jmenovatel se přeskočí | `_modified_dietz_daily_returns` (`first_held = V[V > 0].first_valid_index()`, `if denom <= 0: continue`) |
| 22 | CAGR = (1 + TWR)^(1/roky) − 1, roky = dny / 365,25 | `risk_metrics` (`years = max(span_days / 365.25, ...)`) |
| 23 | XIRR rovnice dny/365, Newton + bisekce −0,999 až 10 | `portfolio._xirr` (`times = (d - d0).days / 365.0`, `lo, hi = -0.999, 10.0`) |
| 24 | Toky XIRR v obou variantách; prodej bez nákupu vynechán | `_lifetime_money_weighted` (obě větve; komentář "Unmatched portions ... are skipped") |
| 25 | XIRR za celou historii | `_lifetime_money_weighted` iteruje všechny transakce; `risk_metrics` předává všechny transakce |
| 26 | XIRR v USD, historické toky dnešním kurzem | `_lifetime_money_weighted` (`"currency": "USD"`, `_live_to_usd`, docstring "Uses live FX") |
| 27 | Jednotný kurz nemění XIRR | matematická vlastnost (homogenita NPV); ověřeno skriptem (−3,6817 % před i po vynásobení 1/22) |
| 28 | XIRR nedostupné → pomlčka | `_xirr` vrací `None`; `_lifetime_money_weighted` (`"xirr": ... if xirr_rate is not None else None`); `Analytics.jsx` (`Number.isFinite(metrics.lifetime.xirr)`), `Dashboard.jsx` (IRR jen při `Number.isFinite(irr)`) |
| 29 | Přehled: S&P 500, NASDAQ 100, STOXX 50, Bitcoin; % změna zavírací hodnoty od začátku období, v měně indexu | `Dashboard.jsx` `BENCHMARKS`; `portfolio.get_benchmarks` (`pct = (v - base) / base`, bez FX); `BENCHMARK_TICKERS` |
| 30 | Analytika: obě strany v USD, benchmark převeden denním kurzem; chybí kurz → měna kotace; jen společné dny | `benchmarks.benchmark_comparison` a `analytics.risk_metrics` (`currency` výchozí "USD"); `frontend/src/api.js` `fetchRiskMetrics`/`fetchBenchmarkComparison` neposílají `currency`; `_ticker_daily_returns`, `_close_to_display`, `BASIS_NATIVE`; `aligned = ... .dropna()` |
| 31 | Rozdíl výnosů = kumulativní rozdíl | `benchmark_comparison` (`active_cum = port_cum - bench_cum`, `active_return`) |
| 32 | Beta, alfa, TE, IR, korelace, capture; ≥ 10 dní; Rf 5 % | `_benchmark_compare_metrics` (`if len(aligned) < 10: return {}`); `RISK_FREE_RATE = 0.05`; Sharpe v `risk_metrics` |
| 33 | Předvolby a tickery (URTH, ACWI, 60/40 = URTH 0,6 + AGG 0,4) | `alembic/versions/0001_multiuser_schema.py` (benchmark_seed, component_seed) |
| 34 | Košík = vážený průměr denních výnosů, chybějící složka → přepočet vah | `_basket_daily_returns` (docstring "remaining weights renormalised", `w = w / w.sum()`) |
| 35 | Výchozí benchmark: vlastní výchozí, jinak S&P 500; vlastní benchmark ve vyšším tarifu | `resolve_benchmark`; `benchmarks.py` `require_capability("custom_benchmarks")`; `plans.py` `custom_benchmarks = PRO` |
| 36 | Graf vývoje v měně zobrazení (Kč, USD, EUR, GBP, PLN), denní kurzy, bez historie dnešní kurz | `analytics._usd_series_to_display` (převádí na kteroukoli měnu z `DISPLAY_CURRENCIES` = USD, CZK, EUR, GBP, PLN přes `_fx_to_usd_series`, bez historie `_ccy_to_usd`, neznámá měna zůstane USD); `get_performance(currency=...)`; `Dashboard.jsx` (`convert = (n) => n`, komentář "Server now returns values in the requested currency"); `displayCurrency.js` `DISPLAY_CURRENCIES`. Dřívější verze (jen CZK, EUR/GBP/PLN v USD s chybným označením) je opravená |
| 37 | Zdroj cen Yahoo Finance | `market_data.PRICE_SOURCE = "Yahoo Finance"`; `frontend/src/lib/priceFreshness.js` zobrazuje zdroj |

## Neověřeno

- **Že částka dividendy z Trading 212 je čistá po srážce.** Kód ukládá připsanou částku (`Total`, resp. `amount` z API). Na reálném řádku se srážkou ověřeno nebylo (stejný bod jako v `sledovani-dividend.md`). Text proto říká „připsaná“, ne „čistá po srážce“.
- **Že symboly ^GSPC, ^NDX, ^DJI a ^STOXX50E jsou cenové indexy bez dividend a že `auto_adjust=True` u ETF (URTH, ACWI, AGG) zahrnuje dividendy.** Jde o znalost chování Yahoo/yfinance, ne o vlastnost kódu. Text proto jen říká, že Portfyl bere hodnoty tak, jak je zdroj dává.
- **Že zdroj ceny u dnešní hodnoty bývá zpožděný.** Kód zpoždění měří (`market_data.price_freshness`), jeho velikost nikoli.
- **Odchylka denního Modified Dietz od přesného TWR** v praxi nebyla měřena; text tvrdí jen, kde vzniká.
- **České názvy oddílů v aplikaci** (Přehled, Analytika, Rozložení) jsem neporovnával s `frontend/src/i18n/messages/cs.js`.
- **Trading 212 API synchronizace a vklady.** Zda synchronizace přes API vždy zakládá řádky vkladů a výběrů (a tedy variantu „celý účet“), jsem nečetl (`t212_cash.py` jsem neotevřel).

## Rozhodnutí pro vlastníka

1. **Chyba měny grafu vývoje** (EUR/GBP/PLN počítané v USD, ale označené zvolenou měnou) je opravená: `_usd_series_to_display` převádí na všechny nabízené měny zobrazení. Ověřit na reálném portfoliu v EUR, GBP a PLN, než stránka vyjde (čteno z kódu, nespuštěno).
2. **Analytika jen v USD.** Backend už umí CZK (`currency` parametr u `risk-metrics` a `benchmarks/comparison`), frontend ho neposílá. Poslat zobrazovací měnu by srovnání pro českého investora zpřesnilo a zjednodušilo text.
3. **Popisky v aplikaci jsou zčásti nepřesné:** `Analytics.jsx` INFO u TWR říká „Cᵢ = net buys minus sells“ a u XIRR „every buy (−), sell (+), dividend (+)“. To platí jen pro historii bez vkladů. U historie z Trading 212 s vklady jsou toky vklady a výběry.
4. **Poplatek za převod měny u Trading 212** chybí v celkovém zisku na přehledu (je jen v hotovosti a v TWR). Rozhodnout, zda ho přičítat k pořizovací ceně nebo k poplatkům.
5. **Pevná bezriziková sazba 5 %** – ponechat, nebo nahradit aktuální sazbou?
6. **Podpis stránky** (autor nebo odborný recenzent, plán O5) chybí; viz `o-nas.md`.

## Related

- [[Portfolio analytics]] · [[Market data]] · [[Portfyl]] · [[2026-11-09-portfyl-seo]]
