---
plan_format: 1
title: "Právní aktualizace 2: poměrná část při odstoupení a návrhy z posouzení 2026-12-07"
status: draft
created: 2026-12-07
updated: 2026-12-07
spec: ../../compliance/2026-12-07-posouzeni/2026-12-07-navrhy-zneni-podminek.md
phases:
  - name: "Fáze 0 – texty v0.3 (varianta B, celé vrácení): HOTOVO na větvi, čeká na commit"
    status: done
  - name: "Fáze 1 – přepsat texty na variantu A (poměrná část)"
    status: pending
  - name: "Fáze 2 – kód: výpočet a částečné vrácení přes Stripe"
    status: pending
  - name: "Fáze 3 – kód: tlačítko odstoupení, potvrzení smlouvy, export, DSA"
    status: pending
  - name: "Fáze 4 – ověření ve Stripe test režimu a rozhodnutí vlastníka"
    status: pending
needs_user:
  - "Potvrdit variantu A (poměrná část do 14 dnů). Dosud jen předběžně ('asi bych si vybral')."
  - "Telefon do kontaktů (čl. 1) nebo rozhodnout, že nebude."
  - "Rozhodnout o hodnocení analytiků (ponechat se zdrojem a datem, nebo skrýt v cloud edici)."
  - "Dodat snímky Stripe Checkout z test režimu a ověřit, co obsahuje účtenka (čl. 5.6)."
  - "Ověřit u Link, jak jejich podpora posuzuje žádosti o vrácení po 14 dnech (Service Terms §3.3, 60 dní)."
---

# Právní aktualizace 2

**Cíl:** zapracovat do textů i kódu všechny body z posouzení 2026-12-07
(`docs/compliance/2026-12-07-posouzeni/`). Nejde o právní poradenství; texty zůstávají
koncepty se značkami `[[…]]`, dokud je neschválí advokát.

## Rozhodnutí: smazání nebo odstoupení do 14 dnů

Zákon umožňuje zadržet jen poměrnou část ceny za dny užívání (§ 1834 OZ, C-234/25).
Doporučená a předběžně zvolená **varianta A**: vrátit cenu sníženou o poměrnou část.
Po 14 dnech se zbytek období nevrací, s výjimkami v čl. 8.3a písm. c).

Vzorec: `zadržení = round(cena_období × dny_do_odstoupení / dny_období)`, kde
`dny_do_odstoupení` počítá den objednávky jako první den a `dny_období` je skutečný počet
dní daného fakturačního období. Vrací se `platba − zadržení` (hrubá částka včetně DPH,
zaokrouhleno na celé centy). Příklad: 9,99 EUR, odstoupení 5. den měsíce o 30 dnech,
zadrženo 1,67 EUR.

## Fáze 1 – texty (disjunktní soubory: `docs/legal/*.md`, `frontend/src/i18n/messages/*.js`)

1. `podminky-uzivani-cs.md` a `terms-of-service-en.md`:
   - čl. 6.3: „vrátíme vám zaplacenou cenu **sníženou o poměrnou část** za dobu do odstoupení
     (čl. 8.3a písm. a)); smazat odstavec o „politice nad rámec zákona“;
   - čl. 8.3a písm. a): znění varianty A z `2026-12-07-navrhy-zneni-podminek.md`, oddíl A4;
   - odstranit značku `[[ROZHODNOUT]]` na konci čl. 8.3a a odkaz na `poznamky` bod 34.
2. Políčko na ceníku (`Pricing.jsx`, klíč v `i18n/messages/*.js`, dnes „Chci, aby předplatné
   začalo hned … Portfyl mi vrátí celou částku“): nové znění „… zaplatím poměrnou část ceny za
   dny, kdy jsem předplatné používal(a), a zbytek mi Portfyl vrátí.“ Všech 9 jazyků; testy
   `Pricing.test.jsx`, `Pricing.billing.test.jsx`.
3. `poznamky-pro-pravnika.md`, bod 34: přepsat na „rozhodnuto: varianta A“.
4. `deploy/cloudrun.md` a komentáře v `routers/billing.py` ř. 78–85 (tvrdí „plné vrácení“).

## Fáze 2 – kód: poměrné vrácení (hotspot: `backend/` billing, jeden task naráz)

Soubory: `backend/billing_config.py`, `backend/stripe_client.py`, `backend/account_deletion.py`,
`backend/routers/billing.py`, `backend/billing_notices.py`, `backend/emails/`, jejich testy.

1. `billing_config.py`: funkce `withdrawal_retained_cents(payment_cents, period_start,
   period_end, ordered_at, withdrawn_at)` podle vzorce výše. Dny počítat v Europe/Prague
   (jako `withdrawal_ends_at`). Čistá funkce, plné jednotkové testy včetně hranic (den 1,
   den 14, přestupný rok, období 28 a 31 dnů, cena 0).
2. `stripe_client.py`: `create_refund(..., amount: int | None = None)`; `amount` předat jako
   parametr `/refunds`. Protokol `StripeClientProtocol` doplnit. Idempotency klíč musí zahrnout
   částku.
3. `account_deletion._refund_subscription_payments`: pro každou platbu spočítat zadržení;
   pošlet `amount = payment.amount_cents − retained`. Platba `payment["amount_cents"]` už je
   v seznamu z `list_paid_payments`. Pokud zadržení vyjde 0 nebo ≥ platba, ošetřit okraje
   (0 ⇒ celá platba, ≥ platba ⇒ nevracet nic a nezablokovat smazání).
4. `RefundOutcome` doplnit o `retained_cents`; zapsat do audit logu
   (`billing.withdrawal.completed`) a do potvrzovacího e-mailu.
5. `routers/billing.py` `/billing/withdraw` a smazání účtu ve lhůtě: stejná funkce.
6. UI: okno pro smazání a potvrzení odstoupení ukážou vracenou i zadrženou částku.
7. PostgreSQL integrační testy beze změny schématu; **žádná migrace**.

## Fáze 3 – ostatní změny z posouzení

| Bod | Úkol | Kód? | Soubory |
|---|---|---|---|
| 1 Data Act, čl. 8.6 | držet data 30 dní po skončení smlouvy jinak než smazáním z vůle uživatele; export i pro zablokovaný účet | ano | `account_deletion.py`, `workspace_export.py`, `routers/account.py`, test; **forward-compatible**, žádné destruktivní změny schématu |
| 2 DSA, čl. 10.3, 15.2 | e-mail s odůvodněním při blokaci účtu; kontaktní postup už je (support@) | ano (malý) | `backend/emails/catalog.py` + `locales/` |
| 3 § 1820 odst. 1 písm. i) | informace o tlačítku a jeho umístění na ceníku před objednávkou | ano | `Pricing.jsx`, i18n |
| 4 Čl. 5.6, potvrzení smlouvy | vlastní e-mail po první platbě s podmínkami v PDF, poučením a formulářem; nebo ověřit účtenku Stripe a text přepsat | ano | `backend/emails/`, `billing_notices.py`, webhook v `routers/billing.py` |
| 5 Čl. 6.2 | ověřit skutečné umístění tlačítka (`[[OVĚŘIT]]`) a doplnit do textu; od 1. 1. 2027 | ne | `docs/legal/*` |
| 6 Čl. 9.3 | doplnit skutečné zpoždění cen a frekvenci fundamentů | ne | `docs/legal/*` |
| 7 Analytici (čl. 2.3) | u widgetu v `StockDetail.jsx` (ř. ~899) zobrazit zdroj a datum | ano | `StockDetail.jsx`, i18n |
| 8 Telefon (čl. 1) | doplnit číslo | ne | `docs/legal/*` |
| 9 Zásady, Google | text už opraven podle kódu (v0.3); po ověření odstranit `[[PRÁVNÍK]]` | ne | `docs/legal/*` |

Pořadí: Fáze 1 a 2 spolu (jeden PR), Fáze 3 po bodech podle priority 1, 4, 3, 2, 7.

## Fáze 4 – ověření

1. **Stripe test režim (Managed Payments):** vytvořit předplatné, zavolat částečné vrácení
   s `amount` a ověřit: (a) částka se projeví tak, jak čekáme (včetně daně z prodeje, kterou
   Managed Payments do vrácení zahrnuje), (b) dopad na doklad/účtenku, (c) idempotenci při
   opakování. Do ověření **nezapínat** `PORTFYL_BILLING_ENABLED`.
2. U Link ověřit, jak podpora řeší žádosti o vrácení po 14 dnech (§3.3 Service Terms).
3. Backend: `python -m pytest tests/ -v` a `tests/postgres/`; frontend `npm test`,
   `npm run test:cloud`, `npm run build`, `npm run build:cloud`;
   `python scripts/build_obsidian_architecture.py --verify`.
4. Právník: výsledné texty CS+EN, otevřené body v `poznamky-pro-pravnika.md` (34–37).

## Otevřená rizika

- **Stripe Managed Payments a částečné vrácení**: chování `amount` s daní nepotvrzeno,
  viz Fáze 4 bod 1.
- **Spor u banky** není omezen našimi podmínkami; pomáhá čl. 5.6 a upozornění při smazání.
- **Data Act** se na spotřebitelský tracker nemusí vztahovat; čl. 8.6 je preventivní.
- **Hodnocení analytiků** (MAR, 2016/958): nutné rozhodnutí vlastníka.

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]] · [[legal/poznamky-pro-pravnika]] · [[compliance/2026-12-07-posouzeni/2026-12-07-navrhy-zneni-podminek]]
