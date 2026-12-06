# Ověření: kdo je prodávající při Stripe Managed Payments (Portfyl)

Datum ověření: 2026-12-06. Nejde o právní poradenství. Zdroje: primární dokumentace Stripe a Link
(načteno WebFetch dnes), kód repozitáře. Citace jsou krátké (do 15 slov), anglicky tak, jak stojí
ve zdroji. Co jsem neviděl na vlastní oči, je označeno **NEJISTÉ**.

## Shrnutí (verdikt)

| Nález | Verdikt | Jádro |
|---|---|---|
| PU-02 (rozpor kdo prodává) | **POTVRZENO, a je to horší** | Stripe ve vlastních podmínkách výslovně píše, že Link/SMP "is not the seller of record". Prodávajícím je Portfyl ("User is the Seller"). Čl. 5.1 podmínek a text na ceníku ("seller of record") jsou proto nejspíš věcně špatně, čl. 1 je blíž pravdě. |
| PU-03 / B1 (tlačítko a údaje před objednávkou) | **POTVRZENO (údaje v aplikaci), NEJISTÉ (tlačítko na stránce Stripe)** | Před přesměrováním není řečeno, že se předplatné obnovuje, není odkaz na podmínky ani správný prodávající. Tlačítko na hostované stránce jsem neviděl. Podle API dokumentace je výchozí štítek u subscription "Subscribe", ne "zavazující k platbě". |
| PU-08 (potvrzení na trvalém nosiči) | **ČÁSTEČNĚ POTVRZENO** | Stripe/Link posílá účtenky a faktury a trial/renewal e-maily. Kód Portfylu žádné potvrzení smlouvy s poučením neposílá. Obsah e-mailu z Link jsem neviděl. |
| B2 (sjednocení prodávajícího, pokladna) | **POTVRZENO** (viz PU-02, PU-03) | |
| D-1 (smazání Stripe Customer, retence `stripe_events`) | **POTVRZENO** | Kód Stripe Customer nikdy nemaže, `stripe_events` se nečistí. Stripe sám ale maže své objekty, když o výmaz požádá kupující u Link. |

Poznámka k označení B1/B2: v souboru `04-produkt-souhlasy.md` jsem našel jen "B1" (otázka L3
na řádku 132 a věta na řádku 150, že snímky Stripe Checkout se nedělaly) a "B2" jen jako
označení otázky L13 o "Unlimited". "B2" ze souhrnu (README, téma 2/4: 4-B2) jsem proto vyložil
jako nález o prodávajícím a údajích na pokladně. Pokud myslíš jiný nález, řekni.

---

## 1. Co je Stripe Managed Payments a kdo je kdo

### 1.1 Co to je

- "Managed Payments is the Stripe merchant of record solution" pro digitální produkty
  (SaaS, software). Zdroj: https://docs.stripe.com/payments/managed-payments/how-it-works
- Eligibility: Česko (CZ) je mezi podporovanými zeměmi obchodníka, produkty musí být plně
  automatizované digitální služby, daňový kód např. `txcd_10103000`. Zdroj:
  https://docs.stripe.com/payments/managed-payments/eligibility
- Zákazník vidí Link jako "merchant of record" a nákup jako "Sold through Link". Zdroj:
  https://docs.stripe.com/payments/managed-payments/how-it-works ("The customer sees Link as
  the merchant of record").

### 1.2 Kdo je "merchant of record" a kdo "prodávající" (klíčové zjištění)

Podmínky služby Stripe Managed Payments (Stripe Services Agreement, regionální verze CZ,
"last modified September 28, 2026"), část "Stripe Managed Payments":
https://stripe.com/en-cz/legal/ssa-service-terms (sekce je zhruba na znacích 400 000 až 500 000
stránky, anchor `#stripe-managed-payments`).

- §1.1: službu poskytuje afiliát Stripe, "Sold through Link, LLC" ("SMP"). Adresa v textu
  uvedena není.
- §2.1(a): "SMP is the merchant of record for Transactions" a zároveň "not the seller of
  record". Obchodník (Portfyl) "appoints and authorizes SMP to facilitate the sale".
  Obchodník je v definicích "Seller"/"User".
- §4.1(b): "SMP will issue an invoice to Customer on behalf of Seller in Seller's name."
  Faktura se tedy vystavuje **jménem Portfylu**, ne Linku.
- §3.2: obchodník musí před objednávkou nebo při ní "clearly and conspicuously" sdělit
  podmínky předplatného: částku a frekvenci, délku, zda se automaticky obnovuje, cenu při
  obnovení, další poplatky a způsob zrušení.
- §7(c): obchodník musí zajistit, aby jeho smlouvy se zákazníky obsahovaly "all necessary
  disclosures and links" (včetně odkazů na zákaznické podmínky Stripe/Link).
- §3.3 a Link podmínky: refund do 60 dní smí provést SMP i proti zásadám obchodníka; za
  vrácení, spory a zpětné zúčtování odpovídá obchodník finančně.
- §3.4(a): obchodník musí na dotaz SMP odpovědět do 48 hodin, jinak SMP může vrátit platbu
  bez něj.

Podmínky pro kupující ("Sold Through Link Terms", součást https://link.com/terms#sold-through-link-terms):

- "Link SMP provides Stripe Managed Payments services to the Business User."
- "The Business User remains responsible for the products that you purchase through Link SMP."
- "Your payment to Link SMP or its affiliates satisfies your payment obligations to the Business
  User for your Order."
- Pro daň: "Link SMP's sole supply to you is the product of the Business User."
- Právní název "Link SMP" se na stránce nerozvádí, a "Sold through Link, LLC" se v kupujících
  podmínkách nevyskytuje.

**Důsledek:** Jak Stripe, tak Link podmínky staví obchodníka (Portfyl) do role prodávajícího
a dodavatele služby. Link/SMP je zprostředkující a platební/daňová vrstva (merchant of record
ve smyslu odvodu DPH, plateb a podpory), ale **sám o sobě to není smluvní prodávající**. Text
Portfylu "Link ... as the seller of record" (`frontend/src/pages/Pricing.jsx:311`) a "jako
prodejce (tzv. Merchant of Record) je přijímá společnost ze skupiny Stripe" (čl. 5.1,
`docs/legal/podminky-uzivani-cs.md:189-191`) jsou s tím v rozporu.

Výhrada: Stripe dokumentace (how-it-works) říká, že zákazník "sees Link as the merchant of
record", a daňová věta "Link SMP's sole supply to you" naznačuje, že pro DPH se SMP může
považovat za dodavatele. Jak to kvalifikuje český spotřebitelský zákon (kdo je "podnikatel"
podle § 1820 OZ/čl. 6 směrnice 2011/83), je právní otázka pro advokáta. Moje čtení smluvních
textů: smlouvu o službě uzavírá spotřebitel s Portfylem, platbu a doklad zajišťuje SMP.
**NEJISTÉ** zůstává, zda české právo toto rozdělení uzná nebo bude vykládat Link jako
"podnikatele jednajícího jménem jiného" (čl. 6 odst. 1 písm. c) směrnice). V obou variantách
musí spotřebitel dostat identitu **obou**.

### 1.3 Právní subjekt a sídlo

- Subjekt: "Sold through Link, LLC", "the legal entity providing the Merchant of Record
  service". Zdroj: https://support.stripe.com/questions/why-is-sold-through-link-llc-the-legal-entity-on-my-invoice-for-stripe-managed-payments-fees
  (faktury před 6. 4. 2026 mohou nést "LemonSqueezy LLC", "both names refer to the same
  underlying" službu).
- **Sídlo/adresu jsem nenašel** na žádné stránce Stripe/Link, kterou jsem četl. **NEJISTÉ.**
  Nebylo to ani v SSA, ani v Link podmínkách (text, který jsem získal, adresu neobsahuje).
  Není to tedy ověřeno jako irský subjekt. Úkol: zjistit z účtenky/faktury Link
  v sandboxu nebo ze skutečné platební stránky a z podmínek, které Stripe zobrazí.
- Zpracování platby: "Stripe Technology Europe, Limited" (a další akviziční afiliáty) "processes
  your transactions". Zdroj: https://docs.stripe.com/payments/managed-payments/how-it-works
  ("Payment processing"). To je platební instituce (Irsko podle běžných údajů Stripe, v tomto
  zdroji nezmíněno), ne prodávající.

### 1.4 Kdo co řeší

| Co | Kdo (podle zdroje) | Zdroj |
|---|---|---|
| Smlouva o službě (prodávající) | Portfyl ("Seller/User") | SSA SMP §2.1(a); Link "Business User ... remains responsible" |
| Platba, výběr, odvod DPH | SMP/Link | how-it-works: "files and remits payments to the relevant tax authorities" |
| Faktura/účtenka | SMP vystaví "on behalf of Seller in Seller's name"; e-maily odesílá Link | SSA §4.1(b); how-it-works ("sent from Link", "PDF ... always attached") |
| Odstoupení do 14 dní | Link: kupující kontaktuje "Customer Support" a uvede "cooling off period", 14 dní od přístupu. Podle Stripe eligibility "Stripe applies ... regional cooling off periods". Zároveň odpovídá Portfyl jako prodávající (refund lze vydat v Dashboardu/API). | link.com/terms (Sold Through Link Terms); eligibility; how-it-works |
| Refundy | Link: "case-by-case"; politika Link má přednost, je-li přísnější než obchodníkova; do 60 dní i bez souhlasu obchodníka | link.com/terms; SSA §3.3; how-it-works |
| Vady/reklamace služby | Portfyl: "Business User remains responsible"; Link řeší jen "transaction-level" podporu | link.com/terms; how-it-works ("You retain full visibility and control for product-level support") |
| Správa předplatného | Zákazník přes link.com; Portfyl smí nabídnout i vlastní Customer Portal | how-it-works ("Manage orders") |
| Výmaz dat kupujícího | Na žádost kupujícího u Link Stripe zruší předplatné a smaže objekty Customer, PaymentMethod, Invoice, Subscription atd. i v účtu obchodníka | how-it-works ("Handle data deletion requests") |

Zajímavost pro § 1829 OZ: Link podmínky dávají 14 dní "from the date you receive access"
(zákon u služeb počítá od uzavření smlouvy). **NEJISTÉ**, jak to řeší v praxi (neověřeno).

---

## 2. Co ukáže pokladna Managed Payments

**Skutečnou stránku jsem neviděl** (hostovaná stránka Stripe, nelze otevřít bez živé session;
zakládat testovací session jsem nemohl, MCP Stripe vyžaduje autorizaci a repozitář je
read-only). Toto vyplývá z dokumentace:

- Patička: "The checkout page footer displays standardized payment terms. You can add a
  custom terms of service and privacy policy in your Checkout settings." (how-it-works).
  Tedy odkazy na vlastní podmínky a zásady **jdou nastavit**, pokud je Portfyl ve Stripe
  nakonfiguruje (v kódu ani v dokumentu `deploy/cloudrun.md` není potvrzeno, že se tak stalo;
  `docs/legal/poznamky-pro-pravnika.md:298-301` to uvádí jako úkol).
- Vlastní doména se nepodporuje: "Custom domains aren't supported on Managed Payments
  checkouts." (how-it-works). Stránka je tedy na doméně Stripe, ne Portfylu.
- Textu tlačítka: v API pro Checkout Session je `submit_type`: "`auto`: `pay` will used for
  `payment` mode sessions and `subscribe` will be used for `subscription` mode sessions";
  `subscribe` dává tlačítko s popiskem "Subscribe". Zdroj: https://docs.stripe.com/api/checkout/sessions/create
  Kód Portfylu `submit_type` neposílá (`backend/routers/billing.py:193-206`), takže platí
  výchozí "Subscribe" (lokalizované podle jazyka stránky). **Přesné znění pro češtinu jsem
  neviděl, NEJISTÉ.**
- Zda stránka uvádí automatické obnovení: Stripe sama podle SSA §3.2 přenáší povinnost sdělit
  "whether the subscription automatically renews" **na obchodníka**. Zda ji Stripe zároveň
  zobrazí sama, jsem nezjistil. **NEJISTÉ.** Zjistit snímkem.
- Identita prodávajícího na stránce: dokumentace uvádí "Sold through Link", ne název
  provozovatele. **NEJISTÉ.**
- "Nelze vložit vlastní text" (tvrzení v `CLAUDE.md`, `backend/routers/billing.py:68-71`,
  `deploy/cloudrun.md:1164-1167`): **Stripe dokumentace to nepotvrzuje.** Stránka "Update a
  Checkout integration" uvádí seznam parametrů, které s Managed Payments **nejsou** dostupné
  (`automatic_tax`, `tax_id_collection`, `payment_method_types`, `customer_update`,
  `shipping_*`, `invoice_creation` a další). `custom_text`, `consent_collection` ani
  `submit_type` v něm nejsou. Zdroj: https://docs.stripe.com/payments/managed-payments/update-checkout
  Znamená to: je možné, že `custom_text.submit` a `consent_collection.terms_of_service`
  fungují. **NEJISTÉ, nutno vyzkoušet v sandboxu** (`acct_1USLItDkvgExbOX4`).

### Je znění tlačítka v souladu s čl. 8 odst. 2 směrnice 2011/83 a § 1826a OZ?

- Požadavek: tlačítko musí být označeno "obsahující snadno čitelnou formulaci 'objednávka
  zavazující k platbě' nebo odpovídající jednoznačnou formulací" (čl. 8 odst. 2 směrnice
  2011/83/EU; text směrnice jsem nestahoval, **ověřit**). Při porušení "the consumer shall not
  be bound by the contract or order" (tamtéž, **ověřit**).
- Slovo "Subscribe" samo o sobě povinnost platit nevyjadřuje. SDEU C-249/21 (Fuhrmann-2,
  7. 4. 2022) k tlačítku "Buchen" uvedl, že formulace musí spotřebiteli jednoznačně říct, že
  objednávka zavazuje k platbě (z paměti, **ověřit** v textu rozsudku). Moje odhad: "Subscribe"
  je hraniční a nese riziko. Stripe sám v německém průvodci píše, že tlačítko musí být "clearly
  legible and explicitly indicates an obligation to pay", s příklady "Order with obligation to
  pay" (https://stripe.com/resources/more/withdrawal-button-2026-germany; marketingový článek,
  ne závazný výklad).
- Číslo § 1826a OZ jsem v primárním zdroji neověřoval (převzato z revize).
- Závěr: **NEJISTÉ, potenciálně nesoulad.** K posouzení potřeba snímek skutečné stránky.

**Snímky k pořízení (sandbox i živé prostředí, v češtině a angličtině):**
1. Celá stránka Checkout po přesměrování z Portfylu (nahoře, cena, období, "billed monthly").
2. Řádek/oddíl o automatickém obnovení (je-li) a o ceně při obnovení.
3. Patička: odkazy na podmínky/zásady (Portfyl nebo Stripe/Link), identita prodávajícího.
4. Tlačítko (přesný popisek), a zda se mění podle volby platební metody (Link, karta, Apple Pay).
5. Potvrzovací e-mail a PDF účtenka/faktura od Link (obsah: prodávající, IČO/DIČ, DPH,
   poučení o odstoupení, odkaz na podmínky, "cooling off").
6. Link účet (link.com) po nákupu: kde je zrušení a žádost o refund.
7. Stripe Dashboard → Settings → Public details / Checkout: zda jsou vyplněny URL podmínek a zásad.

---

## 3. Kód: co Portfyl ukazuje před přesměrováním, co se posílá a ukládá

| Otázka | Zjištění | Místo |
|---|---|---|
| Informace o automatickém obnovení před přesměrováním | **Chybí.** Zmíněno je jen "billed monthly" a "Cancel anytime; you keep your plan until the end of the paid month". Slovo obnovení/auto-renew v `Pricing.jsx` není. | `frontend/src/pages/Pricing.jsx:98`, `:311` |
| Odkaz na podmínky/zásady | **Žádný** (v `Pricing.jsx` se "terms", "/privacy" nevyskytují, 0 shod). | `Pricing.jsx` (celý soubor) |
| Identita prodávajícího | Uvedeno "Link, a Stripe company, as the seller of record" (což dle 1.2 nejspíš není pravda). Provozovatel (název, IČO, sídlo) není na stránce. | `Pricing.jsx:310-312` |
| Cena včetně DPH | Ano: "VAT included, billed monthly" u každého placeného tarifu; "Prices include VAT". | `Pricing.jsx:98`, `:514`; `deploy/cloudrun.md:1066` ("EUR, VAT included") |
| Souhlas s okamžitým zahájením | Zaškrtávací pole `consented` (výchozí `false`), text: "I want my subscription to start immediately. I can withdraw ... within 14 days ... and I will get the full amount back." Tlačítko "Upgrade to {plan}" je `disabled={... !consented ...}`. | `Pricing.jsx:270`, `:335-345`, `:400`, `:404` |
| `accept_immediate_start` natvrdo `true`? | **Ano formálně**: `startCheckout` vždy posílá `accept_immediate_start: true`. V praxi je klik možný jen po zaškrtnutí pole (UI brání), ale server tvrzení nemůže ověřit ani uložit zaškrtnutí. | `frontend/src/api.js:232-233` |
| Server | Odmítne bez `accept_immediate_start` (422). | `backend/routers/billing.py:172-173` |
| Parametry pokladny | `mode=subscription`, `managed_payments.enabled=true`, `customer`, `client_reference_id`, `metadata`; **žádné** `custom_text`, `consent_collection`, `submit_type`. | `billing.py:193-206` |
| Audit | `billing.checkout.created`, metadata `plan`, `immediate_start_consent: true`, `consent_version` (= `"2026-11-24"`); actor user, workspace. Neukládá znění odsouhlaseného textu, jen verzi. | `billing.py:217-228`; `backend/billing_config.py:31` |
| Nesoulad v popisu souhlasu | Komentář v kódu říká, že se potvrzuje vědomí "proportionate part of the price" při odstoupení; skutečný text pole slibuje plné vrácení. `deploy/cloudrun.md` mluví o "loss of the 14-day withdrawal right". Tři popisy se liší. | `billing.py:63-71`; `Pricing.jsx:343`; `deploy/cloudrun.md:1164-1167` |
| Smazání Stripe Customer při smazání účtu | **Ne.** `account_deletion.py` volá jen ukončení předplatného a refund (`:195-225`, `:300-336`) a maže řádky v DB (`db.delete(workspace)` `:520`, `db.delete(user)` `:532`). `StripeClientProtocol` nemá žádnou metodu mazání zákazníka (`backend/stripe_client.py:68-76`, jen create_customer `:144`, create_checkout_session `:152`...). Grep na `delete_customer` a `/customers/` v `backend/*.py`: bez nálezu. | viz levý sloupec |
| Retence `stripe_events` | **Žádná.** Model bez TTL (`backend/models.py:648-671`: `received_at`, `processed_at`, `last_error`); jediné použití je v `routers/billing.py:391-420`; nikde se nemaže (grep `StripeEvent` ve zbytku backendu: jen testy). Obsahuje jen Stripe ID (docstring řádek 650-651: "no payload and no customer data"). | `models.py:648-671` |
| Lhůta pro odstoupení | `WITHDRAWAL_DAYS = 14`, `withdrawal_ends_at = ordered_at + timedelta(days=14)`. Počítá se od `subscription.created_at`. | `backend/billing_config.py:37`, `:46-50`; `account_deletion.py:214` |

---

## 4. Závěry k nálezům a co mají říkat podmínky

### PU-02 / B2: POTVRZENO
Důkaz: Stripe SSA §2.1(a) "SMP is not the seller of record", obchodník "appoints" SMP; Link
podmínky "Business User remains responsible". Portfyl dnes říká dvě věci: čl. 1 (smlouvu
uzavíráte s Provozovatelem) je v souladu se Stripe, čl. 5.1 ("jako prodejce ... je přijímá
Stripe/Link") a `Pricing.jsx:311` nejsou. Kód i texty navíc nepočítají s tím, že faktura je
vystavena "in Seller's name" (SSA §4.1(b)): Portfyl musí zajistit, aby účtenky/faktury
splňovaly zákon (SSA §4.1(b), znění převzato z výtahu, **ověřit v plném znění**).

### PU-03 / B1: POTVRZENO pro údaje v aplikaci, NEJISTÉ pro tlačítko
Co chybí na straně Portfylu, kde ho Stripe (SSA §3.2, §7(c)) výslovně vyžaduje: auto-renewal,
cena po obnovení, způsob zrušení, odkazy na podmínky. Tlačítko na stránce Stripe neznám.
Výchozí "Subscribe" je hraniční. Nelze tvrdit "nesplňuje", ani "splňuje".

### PU-08: ČÁSTEČNĚ POTVRZENO
Link posílá účtenky, faktury, e-maily o obnovení a zrušení (how-it-works: "Stripe always sends
receipts, invoices ... from Link"). Portfyl neposílá žádné potvrzení smlouvy s poučením
o odstoupení, formulářem a potvrzením souhlasu se zahájením. Zda e-mail od Link toto obsahuje
(poučení, odkaz na podmínky), jsem neviděl. **NEJISTÉ.** Doporučení z revize (vlastní e-mail
po `checkout.session.completed`) zůstává rozumné, ale není to nutně povinné, pokud Link e-mail
splní čl. 8 odst. 7 (kdo je "podnikatel", viz výše).

### D-1: POTVRZENO
Portfyl Stripe Customer (e-mail + UUID workspace) při smazání účtu nemaže. `stripe_events`
nemá retenci. Polehčující: Stripe sám, když kupující požádá u Link o výmaz, maže Customer,
Subscription atd. i v účtu obchodníka (how-it-works, "Handle data deletion requests"), ale
spouští to jen kupující u Link, ne smazání účtu v Portfylu. Texty zásad ("smažou se okamžitě",
"doklady my neuchováváme") jsou proto nepřesné. Návrh: volat `DELETE /v1/customers/{id}`
při smazání účtu, pokud Managed Payments dovolí. **NEJISTÉ**: to je v dokumentaci pro
Managed Payments nepotvrzeno. Poznámka právníka (`poznamky-pro-pravnika.md:97-100`) uvádí
stejnou pochybnost pro `DELETE /v1/subscriptions`.

### Co mají říkat čl. 1 a 5 podmínek (návrh věcného obsahu, nikoli právního textu)

1. **Čl. 1:** Smlouvu o službě (včetně placených tarifů) uzavírá Uživatel s Provozovatelem
   jako prodávajícím. Provozovatel je vždy jmenován s údaji podle § 1820 odst. 1 OZ a § 435
   OZ. Platbu za předplatné přijímá a daň odvádí "Sold through Link, LLC" (Link/Stripe),
   které vystupuje jako **platební partner a merchant of record** na základě pověření
   Provozovatele. Slovo "prodejce" u Link vypustit. Identitu Link uvést spolu s adresou, až
   ji ověříme z účtenky (**NEJISTÉ**, dnes nenalezeno).
2. **Čl. 5.1:** přepsat "jako prodejce ... je přijímá" na "platbu zpracovává a přijímá jako
   merchant of record (platební partner), doklady vystavuje jménem Provozovatele" (podle SSA
   §4.1(b)). Doplnit, že Provozovatel odpovídá za službu, vady a odstoupení, a že Link řeší
   platební dotazy a může provést vrácení platby podle svých zásad.
3. **Čl. 5.2:** auto-renewal je tam už. Totéž musí být **před objednávkou** v aplikaci a pokud
   to umožní Stripe, i na stránce Checkout (SSA §3.2).
4. **Čl. 6:** odstoupení se uplatňuje u Provozovatele (je prodávající) a zároveň u Link
   podpory (kvůli "cooling off" mechanismu, který sám Link nabízí). Sjednotit, aby spotřebitel
   nemohl být odmítnut ani jedním z nich.
5. **Pricing/Checkout (mimo text podmínek):** přidat před tlačítko "Upgrade" větu o automatickém
   měsíčním obnovení (včetně ceny), odkaz na podmínky a zásady a identitu Provozovatele;
   přejmenovat tlačítko na jednoznačné ("Objednat s povinností platby"); ve Stripe vyplnit URL
   podmínek a zásad; v sandboxu vyzkoušet `custom_text.submit` a `submit_type`.

### Další nepřesnosti, které z ověření vyplynuly
- Daňová poznámka (`poznamky-pro-pravnika.md:220-222`): "provozovatel neprodává spotřebitelům,
  ale platformě Stripe". Stripe SSA §2.1(a) říká, že Portfyl je prodávající a SMP jen
  zprostředkuje prodej, a §4.5 zmiňuje "deemed supplies" a samofakturaci. **Daňové posouzení
  (kdo komu fakturuje, kde se DPH hlásí) musí potvrdit daňový poradce.** Nelze ho
  spolehlivě odvodit z těchto dokumentů.
- Soubor `deploy/cloudrun.md:1046-1048` ("Stripe, under the Link brand, is the merchant of
  record. It handles VAT, receipts, refunds, disputes") je pravdivý, ale zjednodušuje: refundy
  a spory řeší SMP, odpovědnost nese Portfyl.

## Zdroje (všechny načteny 2026-12-06)

- https://docs.stripe.com/payments/managed-payments (přehled)
- https://docs.stripe.com/payments/managed-payments/how-it-works
- https://docs.stripe.com/payments/managed-payments/eligibility
- https://docs.stripe.com/payments/managed-payments/update-checkout
- https://docs.stripe.com/payments/managed-payments/set-up
- https://stripe.com/en-cz/legal/ssa-service-terms (sekce Stripe Managed Payments, "last modified September 28, 2026")
- https://link.com/terms (sekce Sold Through Link Terms)
- https://support.link.com/questions/what-is-sold-through-link
- https://support.stripe.com/questions/why-is-sold-through-link-llc-the-legal-entity-on-my-invoice-for-stripe-managed-payments-fees
- https://docs.stripe.com/api/checkout/sessions/create (`submit_type`, `custom_text`)
- https://stripe.com/resources/more/withdrawal-button-2026-germany (marketingový článek, jen orientačně)

## Neověřeno / pro advokáta nebo další krok

1. Sídlo a identifikace "Sold through Link, LLC" pro EHP (NEJISTÉ, nenalezeno).
2. Skutečný vzhled stránky Checkout v češtině (tlačítko, auto-renewal, odkazy, identita).
3. Obsah e-mailu a účtenky od Link (poučení o odstoupení, prodávající, DIČ).
4. Funguje `custom_text`/`consent_collection` s Managed Payments? Sandbox test.
5. Lze mazat Stripe Customer při smazání účtu u Managed Payments?
6. Znění čl. 8 odst. 2 směrnice 2011/83, C-249/21, § 1826a OZ (převzato z revize, v primárním
   zdroji jsem neověřoval).
7. Daňové zařazení (prodávající vs. dodávka platformě) a povinnosti k fakturám "in Seller's name".
