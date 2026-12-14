---
slug: porovnani-portfyl-vs-sharesight
target_query: "sharesight alternativa" / "sharesight vs portfyl" (ODHAD, bez dat o hledanosti; značka Portfyl nemá dnes žádnou poptávku)
title: "Portfyl vs Sharesight: srovnání sledovačů portfolia"
meta_description: "Věcné srovnání Portfyl a Sharesight k 30. 11. 2026: brokeři Trading 212, IBKR, XTB a DEGIRO, ceny v EUR, limity bezplatného plánu, metodika výnosu a měny. Včetně toho, v čem je lepší Sharesight."
h1: "Portfyl vs Sharesight"
language: cs
status: built-2026-12-14-needs-owner-review
superseded_by: frontend/src/pages/content/bodies/porovnani-portfyl-vs-sharesight.jsx (facts re-read 2026-12-14; this draft keeps the 2026-11-30 text for history; claim review in comparison-review-checklist.md)
---

# Portfyl vs Sharesight

Sharesight je dlouho zavedený sledovač portfolia z Nového Zélandu a Austrálie, který uvádí napojení na stovky brokerů. Portfyl je menší nástroj zaměřený na výkonnost, rozložení a dividendy pro investory z Trading 212, Interactive Brokers, XTB a DEGIRO, s českým rozhraním. Obě služby tady srovnáváme podle toho, co samy uvádějí na svých veřejných stránkách. **Údaje o Sharesight jsou k 30. 11. 2026.** Portfyl je naše služba, takže počítejte s naším úhlem pohledu. Kde je lepší Sharesight, píšeme to.

## Stručně

- **Sharesight je lepší**, pokud potřebujete širokou podporu brokerů, daňové reporty pro země, které je podporují, a nástroj s dlouhou historií.
- **Portfyl je lepší**, pokud chcete česky mluvící rozhraní, zobrazení v korunách a bezplatný plán bez limitu 10 pozic.
- Rozdílná je metodika: Sharesight počítá výnos jako peněžně vážený (varianta Modified Dietz), Portfyl ukazuje časově vážený růst a roční IRR (XIRR).

## Srovnání v tabulce

| | Portfyl | Sharesight |
|---|---|---|
| Trading 212 | API klíč jen pro čtení (placené plány) a import CSV (všechny plány) | Napojení přes SnapTrade, denní import nákupů a prodejů; ruční nahrání CSV |
| Interactive Brokers | Flex XML a API synchronizace (placené plány) | Automatický přenos nových obchodů dvakrát denně, historie přes Flex Query CSV |
| XTB | Import XLSX | Nahrání CSV |
| DEGIRO | Import CSV (Transactions a Account) | Import CSV nebo e-maily s potvrzením obchodu |
| Počet brokerů | Trading 212, IBKR, eToro, DEGIRO, XTB a vlastní CSV | „Přes 200 brokerů“ |
| Bezplatný plán | 1 portfolio, neomezené pozice a transakce | 1 portfolio, 10 pozic (včetně uzavřených) |
| Placené plány | Investor a Pro | Starter, Standard, Premium (ceny níže) |
| Srovnání s indexem | Graf na přehledu ve všech plánech; stránka Analýza v placených | Dostupné od plánu Starter |
| Metodika výnosu | Růst v % jako TWR; roční IRR (XIRR) v placených plánech | Peněžně vážený výnos (varianta Modified Dietz) |
| Dividendy | Přijaté dividendy po pozicích ve všech plánech; měsíční rozbor a odhad na 12 měsíců v placených | Sledování dividend, odhad až 3 roky dopředu v plánech Standard a Premium |
| Měny | Zobrazení v Kč, USD, EUR, GBP nebo PLN | Přes 100 měn včetně CZK; CZK jako základní měnu portfolia jsme neověřili |
| Daňové reporty | Neposkytuje | Podle zemí; CGT report jen pro portfolia s australským nebo kanadským daňovým rezidentstvím; český report jsme nenašli |
| Export dat | JSON celého pracovního prostoru | Tabulka, PDF nebo Google Drive |
| Jazyk | Aplikace v 9 jazycích včetně češtiny | Jazyky rozhraní jsme neověřili |

## Kde je lepší Sharesight

- **Šíře napojení.** Sharesight uvádí přes 200 brokerů. Portfyl pokrývá pět brokerů a zbytek přes vlastní CSV.
- **Daňové reporty.** Sharesight je nabízí pro více zemí (například kapitálové zisky pro Austrálii a Kanadu). Portfyl daňové podklady nepřipravuje. Český daňový report jsme u Sharesight nenašli, takže pro české daňové přiznání nejspíš nebude řešením ani jeden z nás.
- **Dividendová data.** Sharesight uvádí dividendy ze 700 000 cenných papírů a odhad až tři roky dopředu.
- **Historie a velikost.** Podle stránky o společnosti kolem sebe Sharesight uvádí přes 200 tisíc aktivních investorů a časovou osu od roku 2006.
- **Měny.** Má podporu přes 100 měn, včetně CZK.

## Kde může být lepší Portfyl

- **Čeština.** Aplikace je česky a umí zobrazit hodnotu v Kč.
- **Bezplatný plán.** Free plán Portfylu neomezuje počet pozic a transakcí. Sharesight Free uvádí 10 pozic včetně uzavřených, plán Starter 30.
- **TWR.** Sharesight na stránce o výpočtu uvádí peněžně vážený přístup a TWR zmiňuje jen jako alternativu. Portfyl ukazuje růst jako TWR a navíc roční IRR.
- **Import bez klíče.** CSV z Trading 212 stačí nahrát. Před uložením uvidíte náhled a import do 24 hodin vrátíte.

## Cena

<!-- PŘEPÍNAČ CENY: varianta A po zapnutí plateb, do té doby varianta B. -->

**Varianta A (platby zapnuté):** Portfyl Investor stojí 5,99 EUR měsíčně a Pro 9,99 EUR měsíčně včetně DPH, platba jen měsíčně. Nové účty mají 10 dní Pro zdarma bez karty.

**Varianta B (platby vypnuté):** Portfyl je v uzavřené betě, platby zatím nejsou zapnuté. Plánované ceny 5,99 EUR (Investor) a 9,99 EUR (Pro) měsíčně včetně DPH nejsou závazné.

Sharesight uvádí na své evropské stránce ceny v EUR včetně DPH:

| Plán | Měsíčně při ročním placení | Měsíčně při měsíčním placení | Pozice | Portfolia |
|---|---|---|---|---|
| Free | 0 | 0 | 10 | 1 |
| Starter | 7 EUR | 9,33 EUR | 30 | 1 |
| Standard | 17 EUR | 22,67 EUR | neomezeně | 4 |
| Premium | 23 EUR | 30,67 EUR | neomezeně | 10 |

Ceny nejsou srovnatelné jedna ku jedné, protože plány obsahují jiné funkce. Sharesight zkušební dobu na stránce s cenami neuvádí (Free je trvalý). Pro srovnání: Portfyl Investor má až 5 portfolií a 2 napojení brokera a Pro 15 portfolií a 5 napojení.

## Jak přejít

Doporučujeme nahrát data přímo od brokera, ne přes export ze Sharesight. U Trading 212 zvolte export historie (CSV) nebo klíč API, u Interactive Brokers Flex Query a u XTB a DEGIRO jejich exporty. Před uložením uvidíte náhled. CSV z Trading 212 nahradí obsah portfolia, proto nahrávejte kompletní historii. Sharesight sám uvádí, že Trading 212 omezuje web export na jedno roční období, takže historii je třeba nahrát po částech. Jestli lze export ze Sharesight nahrát do Portfylu bez úprav, jsme neověřili.

## Co si ohlídat

Rozdíly ve výnosech mezi nástroji vznikají metodikou, kurzy a tím, jestli se započítají dividendy a poplatky. Srovnávejte stejné období a stejnou měnu. Sharesight u Trading 212 importuje jen standardní nákupy a prodeje a krátké prodeje nepodporuje (podle jejich stránky pro Trading 212).

*Není investiční poradenství.* Stránka srovnává software. Údaje konkurenta se mění, pokud najdete chybu, napište nám a opravíme ji.

**Odkazy:** [Sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/) · [TWR vs XIRR](/twr-vs-xirr/) · [Alternativy ke Snowball Analytics](/alternativy-ke-snowball-analytics/)

## Zdroje

Všechny údaje o Sharesight jsou z jejich vlastních stránek, přečteno 30. 11. 2026 (nástrojem, který vrací shrnutí textu).

| Tvrzení | URL | Datum | Jistota |
|---|---|---|---|
| Ceny v EUR včetně DPH; plány Starter 7/9,33, Standard 17/22,67, Premium 23/30,67 | https://www.sharesight.com/eu/pricing/ | 2026-11-30 | vysoká (ověřeno dvakrát) |
| Free: 1 portfolio, 10 pozic včetně uzavřených; Starter 30 pozic; Standard 4 portfolia; Premium 10 portfolií | https://www.sharesight.com/eu/pricing/ | 2026-11-30 | vysoká |
| Zkouška není uvedena | https://www.sharesight.com/eu/pricing/ | 2026-11-30 | střední (absence) |
| Trading 212 přes SnapTrade, denní import, jen nákupy a prodeje, CSV ruční; limit exportu na rok | https://www.sharesight.com/partners/trading-212/ | 2026-11-30 | vysoká |
| IBKR: nové obchody dvakrát denně, historie Flex Query CSV | https://www.sharesight.com/partners/interactive-brokers/ | 2026-11-30 | vysoká |
| DEGIRO: CSV a e-maily s potvrzením | https://www.sharesight.com/partners/degiro/ | 2026-11-30 | vysoká |
| XTB: nahrání CSV | https://www.sharesight.com/partners/xtb/ | 2026-11-30 | střední (stránka je stručná) |
| „Přes 200 brokerů“ | https://www.sharesight.com/blog/supported-brokers-global/ | 2026-11-30 | střední (blog, datum článku neznámé) |
| Srovnání s benchmarkem od plánu Starter | https://help.sharesight.com/benchmarking/ | 2026-11-30 | vysoká |
| Metodika: peněžně vážený výnos, varianta Modified Dietz | https://help.sharesight.com/performance_calculation_method/ | 2026-11-30 | vysoká |
| Dividendy ze 700 000 papírů, odhad až 3 roky; Future Income od plánu Standard | https://www.sharesight.com/dividend-tracker/ a https://www.sharesight.com/pricing/ | 2026-11-30 | vysoká / střední |
| Přes 100 měn včetně CZK | https://help.sharesight.com/supported-fx-currencies/ | 2026-11-30 | vysoká |
| CGT report jen pro AU/CA rezidentství | https://help.sharesight.com/eu/capital_gains/ | 2026-11-30 | vysoká |
| Export do tabulky, PDF, Google Drive | https://help.sharesight.com/exporting-a-report/ | 2026-11-30 | vysoká |
| 200 tisíc investorů; časová osa od 2006; Wellington a Sydney | https://www.sharesight.com/about-us/ | 2026-11-30 | vysoká |

Údaje o Portfylu: `backend/plans.py`, `backend/edition.py`, publikované české stránky, cenový plán SaaS.

## Neověřeno

- **Zda lze v Sharesight vytvořit portfolio se základní měnou CZK** (podporuje CZK jako měnu, ale u České republiky jsme základní měnu neověřili).
- **České daňové reporty** a odkaz na komunitní fórum jsme nepoužili (není to oficiální stránka produktu).
- **Jazyky rozhraní Sharesight**, **zkušební doba**, **plánová dostupnost API**, **vlastnictví společnosti**: nepoužito.
- Rozpor v nápovědě Sharesight, zda Free plán obsahuje „základní daňové reporty“: nepoužito.
- Importéry Portfylu pro IBKR, DEGIRO a XTB jsou ověřeny na syntetických vzorcích, ne na skutečných exportech. Před zveřejněním ověřte.

## Rozhodnutí pro vlastníka

1. Právní komfort s pojmenováním konkurenta.
2. Cenová varianta A/B podle zapnutí plateb.
3. Dotaz „sharesight alternativa“ má nejspíš větší hledanost než „portfyl vs sharesight“. Rozhodněte, zda přejmenovat H1 a title na „Alternativa ke Sharesight“.
4. Čtvrtletní kontrola a kontrola při každé změně ceníku Sharesight.

## Related

[[2026-11-09-portfyl-seo]] · [[Portfyl]]
