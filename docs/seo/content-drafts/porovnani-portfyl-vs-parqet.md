---
slug: porovnani-portfyl-vs-parqet
target_query: "parqet alternativa" / "parqet vs portfyl" (ODHAD, bez dat o hledanosti; značka Portfyl nemá dnes žádnou poptávku)
title: "Portfyl vs Parqet: srovnání sledovačů portfolia"
meta_description: "Věcné srovnání Portfyl a Parqet k 30. 11. 2026: napojení brokerů, bezplatný plán, ceny, srovnání s benchmarkem, TTWROR a jazyk. Včetně toho, v čem je lepší Parqet."
h1: "Portfyl vs Parqet"
language: cs
status: built-2026-12-14-needs-owner-review
superseded_by: frontend/src/pages/content/bodies/porovnani-portfyl-vs-parqet.jsx (facts re-read 2026-12-14; this draft keeps the 2026-11-30 text for history; claim review in comparison-review-checklist.md)
---

# Portfyl vs Parqet

Parqet je hamburský sledovač portfolia s aplikacemi pro iOS a Android a velkou uživatelskou základnou v německy mluvících zemích. Portfyl je menší nástroj s českým rozhraním, zaměřený na výkonnost, rozložení a dividendy pro investory z Trading 212, Interactive Brokers, XTB a DEGIRO. Tady je srovnáváme podle toho, co obě služby samy uvádějí na veřejných stránkách. **Údaje o Parqet jsou k 30. 11. 2026.** Portfyl je naše služba, takže počítejte s naším úhlem pohledu. Kde je lepší Parqet, píšeme to.

## Stručně

- **Parqet je lepší**, pokud chcete nativní mobilní aplikaci, automatické napojení na německé brokery (Trade Republic, Scalable Capital, ING a další) a pokročilé analýzy včetně X-Ray (pohled skrz fondy ETF).
- **Portfyl je lepší**, pokud chcete rozhraní česky, zobrazení v korunách a bezplatný plán, ve kterém je srovnání s indexem na grafu přehledu.
- Pro Trading 212 vám oba nástroje nabídnou import CSV. Portfyl navíc umí napojení přes API.

## Srovnání v tabulce

| | Portfyl | Parqet |
|---|---|---|
| Trading 212 | API klíč jen pro čtení (placené plány) a import CSV (všechny plány) | Import CSV souboru |
| Interactive Brokers | Flex XML a API synchronizace (placené plány) | Import Flex Query CSV; automatická synchronizace (Autosync) uvedena jako beta od 2. 10. 2026, stránka Autosync ji stále označuje „Soon“ |
| XTB | Import XLSX | V seznamech, které jsme četli, jsme XTB nenašli |
| DEGIRO | Import CSV (Transactions a Account) | Stránky si odporují: FAQ uvádí import PDF, seznam změn z listopadu 2026 uvádí import CSV a Autosync v beta |
| Počet brokerů | Trading 212, IBKR, eToro, DEGIRO, XTB a vlastní CSV | „Přes 50“ přes import nebo Autosync |
| Bezplatný plán | 1 portfolio, neomezené pozice a transakce | Basic: 1 portfolio, 2 napojení, neomezené cenné papíry, 5 ostatních aktiv |
| Placené plány | Investor a Pro | Plus a Investor (ceny níže) |
| Zkušební doba | 10 dní Pro bez karty | 14 dní |
| Srovnání s indexem | Graf na přehledu ve všech plánech; stránka Analýza v placených | Srovnání výkonnosti od plánu Plus; benchmarkem může být index, ETF, akcie, zlato i krypto |
| Metodika výnosu | Růst v % jako TWR; roční IRR (XIRR) v placených plánech | Výchozí výnos z investovaného kapitálu; TTWROR, graf TTWROR od plánu Plus |
| Dividendy | Přijaté dividendy po pozicích ve všech plánech; měsíční rozbor a odhad na 12 měsíců v placených | Dividendový kalendář: Basic oznámené dividendy na 3 měsíce, Plus a Investor očekávané do konce příštího roku |
| Rozložení | Pozice, sektory, typ aktiva a měny ve všech plánech; země v placených plánech na dashboardu | X-Ray (země a sektory skrz fondy ETF) od plánu Plus |
| Měny | Zobrazení v Kč, USD, EUR, GBP nebo PLN | „40+“ měn; CZK jako základní měnu jsme neověřili |
| Daně | Neposkytuje | Přehled zaplacené srážkové daně po letech a zemích (placené plány); český report jsme nenašli |
| Export dat | JSON celého pracovního prostoru | Export aktivit do CSV pro Plus a Investor (podle staršího článku) |
| Jazyk | Aplikace v 9 jazycích včetně češtiny | Web: němčina, angličtina, dánština, španělština, francouzština, italština, polština, portugalština; čeština v seznamu není |
| Mobilní aplikace | Webová aplikace | iOS a Android |

## Kde je lepší Parqet

- **Mobilní aplikace** a widgety.
- **Autosync německých brokerů:** Trade Republic, Scalable Capital, ING, comdirect, Consorsbank a další, dostupný podle jejich stránky všem uživatelům.
- **Analýza:** X-Ray, srovnání s libovolným benchmarkem včetně vlastního portfolia, TTWROR a dividendová data k více než 35 000 akcií.
- **Velikost:** Parqet uvádí přes 400 000 uživatelů a 18 miliard EUR sledovaných aktiv.
- **Aktivní vývoj importů:** seznam změn Parqet uvádí v roce 2026 několik úprav importu, například podporu českých exportů z DEGIRO (květen 2026).

## Kde může být lepší Portfyl

- **Čeština v rozhraní a koruny.** Aplikace je česky. V seznamu jazyků Parqet jsme češtinu nenašli.
- **Srovnání s indexem zdarma.** Křivky S&P 500, NASDAQ 100 a STOXX 50 jsou na grafu přehledu ve všech plánech. Pokročilejší srovnání je od plánu Investor.
- **Bezplatný plán bez limitu transakcí.** Free plán Portfylu neomezuje počet pozic ani transakcí. Free plán Portfylu ale nepropojuje brokera.
- **Napojení Trading 212 přes API** v placených plánech.

## Cena

<!-- PŘEPÍNAČ CENY: varianta A po zapnutí plateb, do té doby varianta B. -->

**Varianta A (platby zapnuté):** Portfyl Investor stojí 5,99 EUR měsíčně a Pro 9,99 EUR měsíčně včetně DPH, jen měsíční platba. Nové účty mají 10 dní Pro zdarma bez karty.

**Varianta B (platby vypnuté):** Portfyl je v uzavřené betě, platby zatím nejsou zapnuté. Plánované ceny 5,99 EUR (Investor) a 9,99 EUR (Pro) měsíčně včetně DPH nejsou závazné.

Parqet uvádí v EUR: Basic zdarma, **Plus 11,99 EUR měsíčně** (5 portfolií, 5 napojení) a **Investor 29,99 EUR měsíčně** (20 portfolií, 20 napojení), u obou prvních 14 dní zdarma a při ročním placení slevu („3 měsíce zdarma“ u Plus, „1 měsíc zdarma“ u Investor). Zda ceny zahrnují DPH, stránka neříká. Plány nejsou stejné, proto nejde o srovnání jedna ku jedné. Pro srovnání: Portfyl Investor má 5 portfolií a 2 napojení brokera, Pro 15 portfolií a 5 napojení.

## Jak přejít

Doporučujeme nahrát data přímo od brokera. U Trading 212 zvolte export historie (CSV) nebo klíč API, u Interactive Brokers Flex Query, u XTB a DEGIRO jejich exporty. Portfyl před uložením ukáže náhled. CSV z Trading 212 nahradí obsah portfolia, proto nahrávejte kompletní historii. Jestli lze CSV export z Parqet nahrát do Portfylu bez úprav, jsme neověřili.

## Co si ohlídat

Číslo výnosu se mezi nástroji liší metodikou. Parqet například zobrazuje výchozí výnos z investovaného kapitálu a TTWROR zvlášť, Portfyl ukazuje TWR a IRR. Srovnávejte stejné období a měnu.

*Není investiční poradenství.* Stránka srovnává software. Údaje konkurenta se mění, pokud najdete chybu, napište nám a opravíme ji.

**Odkazy:** [Porovnání portfolia s indexem](/porovnani-portfolia-s-indexem/) · [Sledování dividend](/sledovani-dividend/) · [Alternativy ke Snowball Analytics](/alternativy-ke-snowball-analytics/)

## Zdroje

Všechny údaje o Parqet jsou z jejich vlastních stránek, přečteno 30. 11. 2026 (nástrojem, který vrací shrnutí textu).

| Tvrzení | URL | Datum | Jistota |
|---|---|---|---|
| Plány Basic 0, Plus 11,99 EUR/měs., Investor 29,99 EUR/měs.; 14 dní zdarma; sleva při ročním placení | https://parqet.com/en/pricing | 2026-11-30 | vysoká (ověřeno dvakrát) |
| Limity plánů (portfolia, napojení, aktiva); X-Ray, srovnání, daňový přehled jen Plus/Investor | https://parqet.com/en/pricing | 2026-11-30 | střední (tabulka čtená nástrojem) |
| „Přes 50“ brokerů | https://parqet.com/en/press a https://parqet.com/en/autosync | 2026-11-30 | střední |
| Trading 212: import CSV | https://faq.parqet.com/en/articles/765626-trading-212-csv-import | 2026-11-30 | střední |
| IBKR: import Flex Query; Autosync beta (2. 10. 2026), „Soon“ na stránce Autosync | https://parqet.com/en/blog/interactive-brokers (2022), https://parqet.com/en/changelog, https://parqet.com/en/autosync | 2026-11-30 | střední (zdroje si odporují) |
| DEGIRO: FAQ PDF vs. changelog CSV a Autosync beta | https://faq.parqet.com/en/articles/871912-degiro-pdf-import, https://parqet.com/en/changelog | 2026-11-30 | nízká až střední (rozpor) |
| Autosync: Trade Republic, Scalable Capital, ING, comdirect, Consorsbank, finanzen.net ZERO | https://parqet.com/en/autosync | 2026-11-30 | střední |
| Srovnání s benchmarkem, TTWROR od plánu Plus | https://parqet.com/en/performance-comparison, https://faq.parqet.com/en/articles/650587-return-vs-ttwror | 2026-11-30 | střední |
| Dividendový kalendář (3 měsíce vs. do konce příštího roku) | https://faq.parqet.com/en/articles/870896-dividend-calendar-see-upcoming-dividends-and-sync-them-with-your-calendar | 2026-11-30 | střední |
| X-Ray (země a sektory skrz ETF) | https://parqet.com/en/x-ray | 2026-11-30 | střední |
| Jazyky webové aplikace | https://faq.parqet.com/de/articles/650610-wie-kann-ich-die-sprache-andern | 2026-11-30 | střední |
| Aplikace iOS a Android | https://parqet.com/en/app | 2026-11-30 | vysoká |
| Hamburk; 400 000+ uživatelů; 18 mld. EUR sledovaných aktiv | https://parqet.com/en/data-protection, https://parqet.com/en/press | 2026-11-30 | střední |
| Export CSV pro Plus/Investor | https://parqet.com/en/blog/export (2022) | 2026-11-30 | nízká (starý článek) |
| Daňový přehled: srážková daň po letech a zemích | https://parqet.com/en/blog/tax-dashboard (2024) | 2026-11-30 | střední |

Údaje o Portfylu: `backend/plans.py`, `backend/edition.py`, publikované české stránky, cenový plán SaaS.

## Neověřeno

- **XTB u Parqet:** nenalezeno, ale nepřítomnost není důkaz. Text říká „nenašli jsme“.
- **DEGIRO u Parqet:** FAQ a seznam změn si odporují (FAQ může být zastaralé).
- **IBKR Autosync u Parqet:** seznam změn říká beta, stránka Autosync „Soon“.
- **DPH v cenách Parqet**, roční ceny, základní měna CZK, český daňový report, zdroj dividendových dat, aktuální podmínky exportu CSV (starý článek).
- Importéry Portfylu pro IBKR, DEGIRO a XTB jsou zatím ověřeny na syntetických vzorcích, ne na skutečných exportech. Před zveřejněním ověřte.
- Že Portfyl nemá nativní mobilní aplikaci: tabulka uvádí jen „webová aplikace“. Potvrďte.

## Rozhodnutí pro vlastníka

1. Právní komfort s pojmenováním konkurenta.
2. Cenová varianta A/B podle zapnutí plateb.
3. Parqet je silný hlavně v německém trhu. Zvažte, zda tuto stránku nesloučit se stránkou alternativ, aby nevznikla slabá stránka bez hledanosti.
4. Čtvrtletní kontrola a kontrola při změně ceníku Parqet.

## Related

[[2026-11-09-portfyl-seo]] · [[Portfyl]]
