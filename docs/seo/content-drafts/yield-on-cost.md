---
slug: yield-on-cost
target_query: "yield on cost" (ODHAD autora konceptu, neověřeno klíčovými slovy; jiný agent dělá keyword research)
title: "Yield on cost: co to je a jak ho číst"
meta_description: "Yield on cost je roční dividenda dělená tím, co jste za akcie zaplatili. Příklad s čísly, rozdíl proti běžnému dividendovému výnosu a úskalí."
h1: "Yield on cost: co to je a jak ho číst"
language: cs
status: draft-needs-owner-review
---

# Yield on cost: co to je a jak ho číst

Dividendoví investoři často říkají věty typu „moje akcie dnes vynáší 5 %“, přestože běžný dividendový výnos téže akcie je 2,5 %. Nelžou, jen mluví o jiném ukazateli: o **yield on cost** (výnosu z pořizovací ceny). Tady je, co přesně znamená, jak se počítá a co z něj nevyčtete.

## Co je yield on cost

Yield on cost (YoC) říká, kolik procent z toho, co jste do pozice vložili, vám ročně přinášejí dividendy:

YoC = roční dividendy z pozice / pořizovací cena pozice × 100

Pořizovací cena je to, co jste za akcie skutečně zaplatili (v případě více nákupů průměr podle počtu kusů). Dnešní cena akcie ve vzorci není.

**Běžný dividendový výnos (current yield)** se naopak počítá z dnešní ceny: roční dividenda na akcii děleno aktuální cena akcie. Říká, kolik by vám dividenda vynášela, kdybyste akcii koupili dnes.

## Příklad s čísly

Čísla jsou smyšlená a slouží jen k vysvětlení. Koupíte 100 akcií po 40 USD, celkem 4 000 USD. V prvním roce firma vyplatí 1,20 USD na akcii.

- Dividendy za rok 1: 100 × 1,20 = 120 USD.
- YoC v roce 1: 120 / 4 000 = **3,0 %**. Je stejný jako dividendový výnos při nákupu (1,20 / 40).

O pět let později firma vyplácí 2,00 USD na akcii a akcie stojí 80 USD.

- Dividendy za rok: 100 × 2,00 = 200 USD.
- YoC: 200 / 4 000 = **5,0 %**.
- Běžný dividendový výnos: 2,00 / 80 = **2,5 %**.
- Hodnota pozice: 100 × 80 = 8 000 USD.

Obě čísla jsou správná. YoC porovnává dividendu s tím, co jste kdysi zaplatili. Běžný výnos ji porovnává s tím, kolik je pozice dnes opravdu hodna. Pokud byste pozici prodali za 8 000 USD, vzdali byste se příjmu 200 USD, tedy 2,5 % z peněz, které byste měli v ruce.

### Když dokupujete

Doplníte dalších 100 akcií za 80 USD (8 000 USD). Pořizovací cena pozice je 12 000 USD (200 akcií, průměr 60 USD). Roční dividendy při 2,00 USD na akcii: 200 × 2,00 = 400 USD. YoC pozice je 400 / 12 000 = **3,33 %**, zatímco běžný výnos zůstává 2,5 %. Nová akcie sama „vydělává“ jen 2,5 %, ale starší nákup YoC celé pozice táhne nahoru.

## Co YoC říká a co ne

**Říká:** jak se vyvíjel dividendový příjem z vašich peněz. Pomáhá vidět, jak firma zvyšuje dividendu a jak dlouho už akcii držíte.

**Neříká:**

- **Nic o růstu ceny.** Akcie z příkladu zdvojnásobila cenu. Zisk z ceny je 4 000 USD a v YoC není.
- **Nic o tom, zda je držení výhodné dnes.** Peníze zamčené v pozici za 8 000 USD vynášejí 2,5 %, ne 5 %. Pro srovnání s alternativou (jiná akcie, spořicí účet) použijte hodnotu pozice, ne původní cenu.
- **Nic o tom, že dividenda zůstane.** YoC počítá s dnešní výší dividendy, ta se ale může snížit nebo zrušit.
- **Žádný „výnos celého portfolia“.** YoC je ukazatel příjmu. Celkový výnos (cena plus dividendy) počítají jiné ukazatele, například [TWR a XIRR](/twr-vs-xirr/).

YoC s věkem pozice téměř vždy roste, i když firma jen drží dividendu a akcie klesá. Pomalu rostoucí číslo proto samo nic nedokazuje.

## Detaily, na kterých se výpočty liší

**Hrubé, nebo čisté dividendy?** Z dividend se často strhává srážková daň. Aby čísla šla porovnat, používejte pořád totéž. Při hypotetické srážce 15 % by z 400 USD zbylo 340 USD a YoC pozice by byl 340 / 12 000 = **2,83 %**, ne 3,33 %. (Sazba je jen příklad. Skutečná závisí na zemi a vašem postavení.) Portfyl ukládá u každé výplaty jednu částku, ta ale není u všech brokerů totéž: u Interactive Brokers, Degiro a XTB je to čistá dividenda po srážkové dani, u Trading 212 částka, kterou export nebo API uvádí jako připsanou. Zda Trading 212 uvádí hrubou, nebo čistou částku, Portfyl neověřuje.

**Měna.** Při zahraniční akcii přepočítáváte kurzy. Pořizovací cena se přepočte kurzem v den nákupu, dividenda kurzem v den výplaty. Příklad: 4 000 USD při kurzu 22 Kč/USD je 88 000 Kč, dividenda 200 USD při kurzu 24 Kč/USD je 4 800 Kč. YoC v korunách je 4 800 / 88 000 = **5,45 %**, v dolarech 5,0 %. Rozdíl vznikl jen pohybem kurzu.

**Za jaké období?** Můžete počítat dividendy skutečně přijaté za posledních 12 měsíců, nebo odhad na další rok (dividenda na akcii × počet akcií). Odhad se opírá o údaj, který se může změnit.

## Jak to vidí Portfyl

Portfyl yield on cost jako samostatné číslo zatím neukazuje. U každé pozice ale zobrazuje nákupní cenu a přijaté dividendy (součet za celou dobu) a stránka Dividendy ukazuje přijaté dividendy za letošní rok i za celou dobu, takže YoC si podle vzorce výše spočítáte sami. Průměrná nákupní cena se v Portfyl počítá průběžným průměrem: při dokoupení se cena váží počtem kusů, při prodeji se z pozice odebere část nákladů podle průměru. Přepočet do vybrané měny používá kurz dne transakce. Dividendový výnos na přehledu je odhad ročního příjmu vůči aktuální hodnotě portfolia, tedy běžný výnos, ne YoC.

Do Portfyl můžete nahrát export z Trading 212 (CSV) a nákupní ceny i dividendy uvidíte po pozicích bez ručního přepisování.

*Není investiční poradenství.* Text je jen vzdělávací. Příklady jsou smyšlené a nic nenaznačují o skutečných akciích.

**Odkazy:** [domovská stránka Portfyl](/) · [TWR vs XIRR](/twr-vs-xirr/) · [Jak porovnat portfolio s indexem](/porovnani-portfolia-s-indexem/)

## Výpočet

Každé číslo bylo přepočítáno v Pythonu (Python 3.14), výsledky jsou níže.

- Nákup: 100 × 40 = 4 000 USD. Rok 1: 100 × 1,20 = 120 → 120 / 4 000 = 3,0 %.
- Rok 5: 100 × 2,00 = 200 → 200 / 4 000 = 5,0 %. Běžný výnos 2,00 / 80 = 2,5 %. Hodnota 100 × 80 = 8 000.
- Po dokoupení: 4 000 + 100 × 80 = 12 000 USD; 200 akcií; průměr 12 000 / 200 = 60. Dividendy 200 × 2,00 = 400 → 400 / 12 000 = 3,333 %.
- Čisté (srážka 15 % hypoteticky): 400 × 0,85 = 340 → 340 / 12 000 = 2,833 %.
- Měna: 4 000 × 22 = 88 000 Kč; 200 × 24 = 4 800 Kč; 4 800 / 88 000 = 5,4545 %; USD: 200 / 4 000 = 5,0 %.
- Zisk z ceny v příkladu: 100 × (80 − 40) = 4 000 USD.

## Ověření tvrzení

| Tvrzení | Zdroj v kódu |
|---|---|
| Průměrná cena = průběžný vážený průměr, při prodeji se odebírá podíl nákladů | `routers/portfolio.py` `_build_holdings` (running `cost`, `avg = cost / shares`) |
| Cena se přepočítává kurzem dne transakce, dividenda kurzem dne výplaty | `_DisplayFx` (docstring), `_received_dividend_in_currency` |
| Dividenda je uložena jako jedna částka: IBKR, Degiro a XTB čistá po srážce, T212 připsaná částka (hrubá/čistá neověřena) | `importers/dividends.net_dividend_rows` (používají jen IBKR Flex, Degiro a XTB: hrubá + srážka do jednoho čistého řádku); T212: CSV `_normalize_t212_detailed` (`cash_amount = abs(total)`), API `t212_sync._finalize_dividend_event` (`amount`); `cash_ledger.signed_cash` |
| Pozice vrací `cost_basis`, `avg_cost` a `dividends` (celkem přijaté za celou dobu) | `routers/portfolio.py` `get_holdings` (pole `cost_basis`, `avg_cost`, `dividends`) |
| Dividendový výnos na přehledu = odhad ročního příjmu / aktuální hodnota | `frontend/src/lib/dashboardSummaries.js` `summarizePassiveIncome` (`yieldPct = annualIncome / totalValue`), `annual_income = shares * rate` v `_normalize_dividend_row` (sazba z Yahoo Finance) |
| Portfyl nemá metriku yield on cost | prohledán backend i `frontend/src` (žádný výskyt `yield on cost`/`yoc`) |

**K rozhodnutí vlastníka:** (1) Text přiznává, že YoC v Portfyl není. Buď CTA zůstane takto střízlivé, nebo se metrika přidá (pole `dividends` v `get_holdings` je součet za celou historii, takže YoC za 12 měsíců by potřeboval nový výpočet). (2) Údaj o sazbě 15 % je výslovně hypotetický a nic o reálné srážce netvrdí.

## Neověřeno

- **Že částka dividendy z Trading 212 je čistá po srážce.** Kód ukládá připsanou částku (`Total` z CSV, `amount` z API), ale na reálném řádku se srážkou to ověřeno nebylo. Text proto říká „připsaná“, ne „čistá“.
- Jaká srážková daň se uplatní na dividendy u konkrétního uživatele. Záměrně mimo text (daňová otázka, YMYL); v textu je jen hypotetických 15 % jako ilustrace.
- Vzhled stránky Dividendy pro reálná data (popis vychází z kódu `Dividends.jsx`, ne ze screenshotu).
- Jakákoli reálná čísla firem, dividend nebo cen: nepoužita.

## Related

[[Portfolio analytics]] · [[Portfyl]] · [[2026-11-09-portfyl-seo]]
