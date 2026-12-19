---
slug: o-nas
target_query: unverified # trust page, not a query target (keyword-research-cs.md S6 point 4); brand query "portfyl" has zero visible demand today
title: "O nás | Portfyl"
meta_description: "Co je Portfyl, kdo ho provozuje, co aplikace pro sledování portfolia umí a co nedělá, jak se financuje, co dělá s daty a jak nás kontaktovat."
h1: "O Portfylu a o tom, kdo za ním stojí"
language: cs
status: published-in-code-2026-12-19 # live text: frontend/src/pages/content/bodies/o-nas.jsx and en-about.jsx; this file is the research record
owner_inputs_needed:
  - "Provozovatel: forma (OSVČ, nebo s.r.o.) a celé jméno nebo obchodní firma (plán O5, revenue-launch plán §2.1)"
  - "IČO, případně DIČ a plátcovství DPH"
  - "Adresa místa podnikání nebo sídla (a zápis v obchodním rejstříku, pokud jde o s.r.o.)"
  - "Kdo za Portfylem stojí: jméno, role a krátký medailon (jen pokud s tím vlastník souhlasí, plán O5)"
  - "Autor a odborný recenzent obsahu: jméno, role a odbornost, kterou lze doložit"
  - "Rok vzniku a krátký příběh, proč Portfyl vznikl (vlastními slovy vlastníka)"
  - "Stav plateb v den zveřejnění: jsou placené tarify už spuštěné?"
  - "Jak se Portfyl financuje kromě předplatného (vlastní zdroje, investor, nic dalšího)"
  - "Odkazy na oficiální profily (sameAs: LinkedIn, X, GitHub, ...), pokud existují"
  - "Telefon nebo jiný kontakt kromě e-mailu, pokud ho chcete uvádět"
verified_against:
  - CLAUDE.md (product scope, editions, supported brokers, billing state)
  - docs/legal/podminky-uzivani-cs.md (čl. 1, 2.1-2.3, 3.6; support@portfyl.com)
  - docs/legal/zasady-ochrany-osobnich-udaju-cs.md (čl. 1, 4, 8)
  - docs/legal/security-cs.md
  - docs/legal/poznamky-pro-pravnika.md ("Rozhodnutí provozovatele 2026-10-18")
  - docs/compliance/data-processing-inventory.md (operator and release status)
  - backend/plans.py (MINIMUM_PLAN)
  - backend/importers/formats/ (degiro_account.py, degiro_transactions.py, ibkr_flex.py, xtb.py)
  - backend/routers/portfolio.py (Trading 212 CSV, _T212_CASH_ACTIONS)
  - backend/routers/ibkr.py, backend/routers/etoro.py, backend/t212_sync.py (API sync exists)
  - backend/billing_config.py (billing off until PORTFYL_BILLING_ENABLED=1, per CLAUDE.md)
  - frontend/src/lib/displayCurrency.js (DISPLAY_CURRENCIES)
  - frontend/src/i18n/messages/ (cs, de, es, fr, it, nl, pl, pt + English source)
---

# O Portfylu a o tom, kdo za ním stojí

Portfyl je webová aplikace pro přehled a analýzu vlastního investičního portfolia. Nahrajete do ní historii obchodů od svého brokera a uvidíte na jednom místě hodnotu portfolia, výnos, rozložení podle sektorů a měn, dividendy a srovnání s indexem. Hodnoty můžete sledovat v korunách i v dalších měnách.

## Kdo Portfyl provozuje

Portfyl provozuje **[DOPLNIT: celé jméno nebo obchodní firma provozovatele]**, [DOPLNIT: fyzická osoba podnikající podle živnostenského zákona / společnost s ručením omezeným].

- IČO: [DOPLNIT: IČO]
- [DOPLNIT: DIČ a plátce / neplátce DPH]
- Adresa: [DOPLNIT: místo podnikání nebo sídlo]
- [DOPLNIT: u s.r.o. zápis v obchodním rejstříku, oddíl a vložka]
- E-mail: **support@portfyl.com**

Stejné údaje najdete v obchodních podmínkách na adrese portfyl.com/terms a v zásadách ochrany osobních údajů na adrese portfyl.com/privacy.

## Kdo za Portfylem stojí

[DOPLNIT: jméno, role a krátký medailon člověka nebo lidí za Portfylem, pokud s tím souhlasí. Jen fakta, která lze doložit, například vlastní investiční zkušenost nebo odbornost.]

**Kdo píše a kontroluje obsah.** Články na tomto webu píše [DOPLNIT: jméno a role autora] a odborně je kontroluje [DOPLNIT: jméno, role a odbornost recenzenta]. Každý článek má datum poslední aktualizace. Když najdete chybu, napište nám na support@portfyl.com a opravíme ji.

## Proč Portfyl vznikl

Portfyl vznikl jako nástroj pro sledování jednoho vlastního portfolia u Trading 212 a Interactive Brokers a postupně se z něj stává služba pro další investory. [DOPLNIT: rok vzniku a vlastními slovy, proč vznikl a co chcete investorům usnadnit.]

## Co Portfyl umí

- **Import od brokera.** Soubory z Trading 212 (CSV), Interactive Brokers (Flex XML), Degiro (CSV) a XTB (XLSX), nebo vlastní CSV. U Trading 212, Interactive Brokers a eToro jde data načítat i přes API, ve vyšším tarifu.
- **Hodnota a výnos.** Vývoj hodnoty portfolia, časově vážený výnos a roční výnos IRR (XIRR). Jak přesně je počítáme, popisuje [metodika výpočtů](/metodika-vypoctu/).
- **Srovnání s indexem**, například s S&P 500. Viz [Výkonnost portfolia a srovnání s indexem](/vykonnost-portfolia-vs-benchmark/).
- **Rozložení portfolia** podle pozic, sektorů, zemí a měn. Viz [Rozložení portfolia podle sektorů a měn](/rozlozeni-portfolia/).
- **Dividendy** po měsících, kalendář a odhad na další rok. Viz [Sledování dividend po měsících](/sledovani-dividend/).
- **Více měn.** Zobrazení v CZK, USD, EUR, GBP nebo PLN.
- **Více jazyků.** Aplikace je v češtině, angličtině a dalších sedmi jazycích.

## Co Portfyl nedělá

- **Není investiční poradce ani obchodník s cennými papíry.** Neposkytuje investiční doporučení ani daňové či účetní poradenství.
- **Nezadává obchody ani výběry.** Data od brokera jen čte. Doporučujeme pro Portfyl vytvořit u brokera klíč jen pro čtení, pokud to broker umožňuje.
- **Nedrží vaše peníze ani cenné papíry.** Ty zůstávají u vašeho brokera.
- **Neslibuje výnosy.** Všechny výpočty mají informativní charakter a minulé výsledky nezaručují budoucí.

## Jak se Portfyl financuje

Portfyl má bezplatný tarif a placené tarify Investor a Pro s měsíčním předplatným. Platby za ně přijímá platební partner ze skupiny Stripe, který vystavuje i doklady. [DOPLNIT: zda jsou placené tarify v den zveřejnění už spuštěné; jinak větu přeformulovat do budoucího času.] [DOPLNIT: případné další zdroje financování, například vlastní zdroje provozovatele.]

Na Portfylu nejsou reklamy a vaše data neprodáváme. Ceny tarifů najdete na [úvodní stránce](/).

## Co děláme s vašimi daty

Krátce: data o portfoliu používáme jen k tomu, abychom vám mohli zobrazit výpočty. Neprodáváme je a nepoužíváme reklamní ani sledovací cookies třetích stran. Klíče k brokerům ukládáme šifrovaně. Účet si můžete kdykoli smazat sami v nastavení a data se smažou okamžitě. Analytiku používání spouštíme jen s vaším souhlasem.

Podrobnosti, včetně toho, odkud bereme ceny a kurzy, jsou na stránce [Zdroje dat a soukromí](/zdroje-dat-a-soukromi/). Závazné znění jsou zásady ochrany osobních údajů na adrese portfyl.com/privacy.

## Kontakt

- Podpora, ochrana osobních údajů a hlášení bezpečnostních chyb: **support@portfyl.com**
- [DOPLNIT: telefon nebo jiný kontakt, pokud ho chcete uvádět; jinak odrážku smazat]
- [DOPLNIT: odkazy na oficiální profily Portfylu, pokud existují; jinak odrážku smazat]

<!-- KONEC TEXTU STRÁNKY. Vše níže je pracovní podklad pro vlastníka, nepublikovat. -->

## Ověření tvrzení

| # | Tvrzení v textu | Zdroj |
|---|---|---|
| 1 | Webová aplikace pro přehled a analýzu vlastního portfolia; import, výkonnost, alokace, dividendy | `docs/legal/podminky-uzivani-cs.md` 2.1, 2.4; CLAUDE.md (úvod) |
| 2 | E-mail support@portfyl.com | `podminky-uzivani-cs.md` čl. 1; `zasady-ochrany-osobnich-udaju-cs.md` čl. 1; `security-cs.md` čl. 5 |
| 3 | Vznikl pro jedno vlastní portfolio u T212 a IBKR, mění se ve službu | CLAUDE.md („Portfolio analytics for a Trading 212 / IBKR investor“, „converted from a single-user self-hosted app into a two-edition product“) |
| 4 | Importy: T212 CSV, IBKR Flex XML, Degiro CSV, XTB XLSX, vlastní CSV | `backend/importers/formats/` (ibkr_flex, degiro_transactions, degiro_account, xtb); `routers/portfolio.py` (T212 a nativní CSV) |
| 5 | API: T212, IBKR, eToro; ve vyšším tarifu | `t212_sync.py`, `routers/ibkr.py`, `routers/etoro.py`; `plans.py` `broker_sync = INVESTOR`; `csv_import = FREE` |
| 6 | Hodnota, TWR, XIRR, srovnání s indexem, rozložení, dividendy | viz `metodika-vypoctu.md` a ostatní koncepty; `plans.py` |
| 7 | Měny CZK, USD, EUR, GBP, PLN | `frontend/src/lib/displayCurrency.js` `DISPLAY_CURRENCIES` |
| 8 | Čeština, angličtina a dalších sedm jazyků | `frontend/src/i18n/messages/` (cs, de, es, fr, it, nl, pl, pt) + anglické zdrojové texty |
| 9 | Není poradce ani obchodník, neposkytuje doporučení ani daňové/účetní poradenství, nedrží peníze ani nástroje | `podminky-uzivani-cs.md` 2.2 |
| 10 | Nezadává obchody ani výběry; doporučení klíče jen pro čtení | `security-cs.md` (úvod a čl. 4) |
| 11 | Informativní charakter, minulé výsledky nezaručují budoucí | `podminky-uzivani-cs.md` 2.3 |
| 12 | Free, Investor, Pro, měsíčně; platební partner ze skupiny Stripe vystavuje doklady | CLAUDE.md („Free / Investor EUR 5.99 / Pro EUR 9.99 plans (monthly only)“, Stripe Managed Payments); `podminky-uzivani-cs.md` čl. 1 a 5.1; `zasady...` čl. 4 |
| 13 | Žádné reklamy; data neprodáváme; žádné reklamní ani sledovací cookies třetích stran | `zasady...` čl. 4 („Údaje neprodáváme“), čl. 8 („Reklamní ani sledovací cookies třetích stran nepoužíváme“); `security-cs.md` čl. 3. „Žádné reklamy“ odvozeno z absence reklamních cookies a SDK (`data-processing-inventory.md`, „no ... advertising ... SDK“) |
| 14 | Šifrované klíče, okamžité smazání, analytika jen se souhlasem | `security-cs.md` čl. 1 a 3; `zasady...` čl. 6 a 8; `backend/account_deletion.py` `delete_workspace_now` |

## Neověřeno a rozpory

- **Provozovatel už v právních návrzích je.** `docs/legal/podminky-uzivani-cs.md` čl. 1, `zasady-ochrany-osobnich-udaju-cs.md` čl. 1, `docs/legal/poznamky-pro-pravnika.md` („Rozhodnutí provozovatele 2026-10-18“) a `docs/compliance/data-processing-inventory.md` už jmenují OSVČ provozovatele s IČO a adresou. Revenue-launch plán §2.1 a SEO plán O5 to ale vedou jako otevřené. Údaje jsem do stránky **nepřebíral** (zadání to zakazuje). Vlastník musí rozhodnout, co platí; stránka O nás a právní texty musí uvádět totéž.
- **Stav plateb.** Billing je v kódu vypnutý, dokud se nenastaví `PORTFYL_BILLING_ENABLED=1` (CLAUDE.md). Věta o financování je proto zatím v přítomném čase s markerem.
- **Ceny tarifů** jsem do textu nedával (mohou se změnit). Stránka odkazuje na úvodní stránku, která má oddíl Ceník (`frontend/src/pages/welcomeCopy.js`, cs `pricing`).
- **„Na Portfylu nejsou reklamy.“** Kód ani dokumenty žádnou reklamu nezmiňují, ale výslovné rozhodnutí vlastníka „nikdy reklamy“ jsem nenašel. Pokud to nechcete slibovat, větu zkraťte na „vaše data neprodáváme“.
- **Příběh vzniku** je jen to, co říká CLAUDE.md. Osobní část je na vlastníkovi.
- **Interní dřívější název** produktu jsem záměrně nezmiňoval: na trhu existuje jiná služba s podobným jménem a zmínka by mátla.

## Rozhodnutí pro vlastníka

1. O5: kdo podepisuje obsah a zda chcete být na stránce jmenovitě.
2. OSVČ, nebo s.r.o., a sjednocení s právními texty.
3. Jestli stránka uvede ceny tarifů přímo, nebo jen odkáže na ceník.
4. JSON-LD `Organization`: doplnit `sameAs` až budou existovat reálné profily (keyword-research-cs.md, S6 bod 2).

## Related

- [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]] · [[2026-11-09-portfyl-seo]]
