# CHECK – co ověřit před spuštěním (launch)

Sem patří **všechno, co je potřeba ručně ověřit nebo udělat před spuštěním** cloud
edice pro veřejnost a před zapnutím plateb (`PORTFYL_BILLING_ENABLED=1`). Každá
položka má postup krok po kroku a výsledek, který má vyjít. Pravidlo je v `CLAUDE.md`
(oddíl „Ověření před spuštěním: CHECK.md“).

**Jak s tím pracovat**

- Postupuj shora dolů. Položku odškrtni (`[x]`) a k ní napiš datum, kdo ověřil
  a skutečný výsledek (stačí jedna věta, u Stripe ID objektu nebo snímek).
- Když výsledek **nesedí**, položku neodškrtávej. Napiš, co vyšlo jinak, a oprav to
  (nebo řekni Claudovi). Platby se nezapínají, dokud nejsou odškrtnuté všechny
  položky v oddílech 2 a 3.
- Hotové položky nemaž; slouží jako důkaz, co a kdy se ověřilo.
- Nové položky přidávej do správného oddílu ve stejném tvaru: **Proč**, **Postup**,
  **Má vyjít**, **Stav**.
- Podrobnější technická tabulka pro Stripe test režim (3D Secure při obnovení,
  pozastavené předplatné, důvod zrušení) je v `deploy/cloudrun.md`, oddíl „Payment
  readiness test-mode checklist“; projdi i ji.
- **Poznámka k záznamům z 2026-12-13 (metoda).** Položky označené „lokální cloud edice +
  Stripe sandbox“ Claude prošel takto: lokální backend v cloud edici proti jednorázové testovací
  PostgreSQL (`portfyl_stripe_test`, v názvu je `test`), Stripe sandbox „Portfyl sandbox“ (test
  režim), `stripe listen` na lokální webhook. **Přihlášení přes Firebase se nezkoušelo**: session
  účtů se vytvořily přímo v testovací databázi. **Brevo lokálně není nastavené**, takže obsah a
  doručení e-mailů (potvrzení smlouvy, dunning, odstoupení, zablokování) tímto průchodem ověřené
  nejsou; kde to znamená, že položka zůstala neúplná, je to u ní napsané a položka zůstává
  neodškrtnutá. Co je jen „OK“, ale neodškrtnuté, má ještě něco otevřeného (uvedeno v řádku Stav).

---

## 1. Příprava testovacího prostředí (jednou)

### [ ] 1.1 Lokální cloud edice napojená na Stripe test režim
- **Proč:** platby a odstoupení se dají ověřit jen v cloud edici se skutečným Stripe
  v test režimu (`sk_test_…`). Ostrý účet se nepoužívá.
- **Postup:**
  1. Ve Stripe Dashboardu přepni vpravo nahoře **Test mode**.
  2. Zkopíruj testovací tajný klíč (`Developers → API keys`, začíná `sk_test_`).
  3. V test režimu vytvoř dva produkty s měsíční cenou 5,99 EUR (Investor)
     a 9,99 EUR (Pro), cena **včetně DPH**, a opiš si jejich `price_…` ID.
  4. Nainstaluj Stripe CLI (https://docs.stripe.com/stripe-cli) a přihlas se
     příkazem `stripe login`.
  5. Spusť Docker Desktop a lokální PostgreSQL migrovaný na head
     (`cd backend` → `alembic upgrade head`).
  6. Backend spusť s proměnnými:
     `PORTFYL_EDITION=cloud`, `PORTFYL_BILLING_ENABLED=1`,
     `STRIPE_SECRET_KEY=sk_test_…`, `PORTFYL_STRIPE_PRICE_INVESTOR=price_…`,
     `PORTFYL_STRIPE_PRICE_PRO=price_…`, `PORTFYL_APP_URL=http://localhost:5173`,
     `PORTFYL_TURNSTILE_DISABLED=1` a proměnné pro e-maily přes Brevo (viz
     `deploy/cloudrun.md`, oddíl „Portfyl e-mails“), aby chodily skutečné e-maily na
     tvou adresu.
  7. V druhém okně spusť `stripe listen --forward-to localhost:8000/api/billing/webhook`
     a vypsaný `whsec_…` dej backendu jako `STRIPE_WEBHOOK_SECRET` (backend restartuj).
  8. Frontend: `cd frontend` → `npx vite --mode edition-cloud`.
  9. Otevři http://localhost:5173 a zaregistruj se testovacím e-mailem, ke kterému
     máš přístup.
- **Má vyjít:** stránka **Tarify** ukazuje placené tarify s tlačítkem „Objednat
  s povinností platby“; `stripe listen` vypisuje přijaté události bez chyb 4xx/5xx.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK pro to, co má vyjít. Sandbox „Portfyl sandbox“ má produkty a měsíční ceny Investor 5,99 EUR a Pro 9,99 EUR; backend v cloud edici s `PORTFYL_BILLING_ENABLED=1` a `stripe listen` na webhook běžely bez chyb 4xx/5xx; Vite v režimu cloud, stránka Tarify ukazuje placené tarify s tlačítkem „Objednat s povinností platby“. Odlišnosti od postupu: místo registrace e-mailem přes Firebase se účty a session vytvořily přímo v testovací DB (krok 9), proměnné Brevo (krok 6) nebyly nastavené. Proto zůstává neodškrtnuto: až bude lokálně Brevo, ověř e-maily v 2.3, 2.4 a 8.1.

### [ ] 1.2 Oprávnění restricted klíče Stripe (sandbox i ostrý)
- **Proč:** klíč `portfyl-stripe-secret-key-sandbox` v Secret Manageru (je to ten, který
  produkční služba dnes používá jako `STRIPE_SECRET_KEY`) je restricted a nemá všechna
  oprávnění. 2026-12-13 selhal refund: `GET /v1/refunds` vrací 403
  `more_permissions_required`. Odstoupení (3.1), smazání ve lhůtě (3.6 až 3.8) a refund
  (8.4) bez toho nefungují: aplikace vrátí 503 `subscription_refund_failed`. Stejné
  oprávnění musí mít ostrý klíč, než se zapnou platby.
- **Postup:**
  1. Stripe Dashboard → přepni na sandbox „Portfyl sandbox“ → Developers → API keys →
     u restricted klíče **Edit** (nebo vytvoř nový restricted klíč).
  2. Nastav oprávnění: **Customers** Write, **Checkout Sessions** Write, **Customer
     portal** Write, **Subscriptions** Write, **Subscription schedules** Write,
     **Invoices** Read, **Invoice payments** Read, **Refunds** Write. Ostatní nech
     na None.
  3. Kdyby ses rozhodl klíč vyměnit za nový, ulož ho jako novou verzi tajného klíče
     v Secret Manageru a uprav Cloud Run (rotace klíče vyžaduje tvoje schválení,
     Claude ji sám nedělá).
  4. Zkouška čtení (PowerShell, klíč se nikam nevypisuje):
     `$k = gcloud secrets versions access latest --secret=portfyl-stripe-secret-key-sandbox`
     a potom pro každý z `customers`, `checkout/sessions`, `subscriptions`,
     `subscription_schedules`, `invoices`, `invoice_payments`, `refunds`:
     `curl.exe -s -o NUL -w "%{http_code}" -u "${k}:" "https://api.stripe.com/v1/<cesta>?limit=1"`
  5. Zápisová oprávnění se čtením neověří; ověří je opakování položek níže.
  6. Před spuštěním plateb udělej totéž u **ostrého** klíče (Dashboard v ostrém režimu).
  7. Znovu projdi 3.1, 3.2, 3.5 až 3.8 a 8.4.
- **Má vyjít:** v kroku 4 všech sedm čtení vrátí `200` (ne `403`); odstoupení
  v 3.1 vytvoří ve Stripe refund celé částky.
- **Stav:** 2026-12-13, Claude: NEPROŠLO, příčina potvrzená. `GET /v1/refunds` 403 `more_permissions_required`
  u sandbox klíče. Zbývá na majiteli (nastavení klíče v Dashboardu), potom opakování 3.1, 3.2, 3.5 až 3.8 a 8.4.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): Klíč `portfyl-stripe-secret-key-sandbox` už má všech 8 oprávnění: čtení ověřeno 2026-12-13 voláním GET, `POST /v1/refunds` ověřen skutečnými refundy (3.1, 3.5, 3.8: 8 refundů, všechny `succeeded`). OPRAVENO pro sandbox. ZBÝVÁ: stejná oprávnění nastavit u **ostrého** klíče (Dashboard v ostrém režimu) před zapnutím plateb a zkoušku zopakovat; proto položka zůstává neodškrtnutá.
  2026-12-17, majitel a Claude: ostrý klíč `portfyl-backend-live` vytvořen ve Stripe (ostrý režim, 8 oprávnění, typ „Building your own integration“, Custom permissions; v novém UI Subscriptions Write kryje i schedules a Invoices Read i invoice payments), uložen v Secret Manageru jako `portfyl-stripe-secret-key` (verze 1, konzolí), `portfyl-runtime` má `secretAccessor`. Zkouška čtením: customers, checkout/sessions, subscriptions, subscription_schedules, invoices, refunds vrátily 200, invoice_payments s neplatným id 400 (ne 403). Služba ostrý klíč zatím nepoužívá (běží na sandbox klíči, platby vypnuté). ZBÝVÁ: zápisová oprávnění (hlavně Refunds Write) se čtením neověří; ověří se opakováním 3.1, 3.2, 3.5 až 3.8 a 8.4 až při přepnutí na ostrý klíč (CHECK.md 6.3), proto položka zůstává neodškrtnutá.

---

### [ ] 1.3 Customer Portal v ostrém režimu Stripe před zapnutím plateb
- **Proč:** ostrý režim Stripe nemá Customer Portal nastavený (Setup guide ukazuje „Create a customer portal“
  jako nedokončený). Bez něj by tlačítko „Spravovat předplatné“ a „Update payment method“ v ostrém režimu
  skončilo chybou. Sandbox portál (`bpc_1UVZbrDkvgExbOX4ueVGRGYR`) má nastavení, která se mají zopakovat.
- **Postup:** (1) Stripe Dashboard v **ostrém** režimu, Settings, Billing, Customer portal; (2) nastav stejně jako
  v sandboxu podle `deploy/cloudrun.md`, „Stripe Managed Payments“, krok 3 (změna plánu a pozastavení vypnuté,
  zrušení povolené, odkazy na `https://portfyl.com/terms` a `/privacy`); (3) ulož.
- **Má vyjít:** v ostrém režimu je portál aktivní a Setup guide už „Create a customer portal“ nenabízí; zkouška
  „Spravovat předplatné“ po zapnutí plateb otevře portál.
- **Stav:**

## 2. Objednávka a potvrzení smlouvy

### [x] 2.1 Informace před objednávkou a souhlas s okamžitým startem
- **Proč:** směrnice 2011/83 čl. 8 odst. 2 a 8 – bez toho zákazník není smlouvou
  vázán a mohl by žádat všechno zpět.
- **Postup:**
  1. Otevři stránku **Tarify** (česky).
  2. Prohlédni kartu tarifu Investor.
  3. Zkus kliknout na „Objednat s povinností platby“, aniž zaškrtneš políčko.
  4. Zaškrtni políčko „Chci, aby předplatné začalo ihned po zaplacení…“.
  5. Totéž zkontroluj v onboardingu (krok připojení brokera, nabídka upgradu).
  6. Přepni jazyk na angličtinu a na jeden další jazyk.
- **Má vyjít:**
  - Přímo **nad** tlačítkem je text: cena 5,99 EUR měsíčně včetně DPH, automatické
    obnovování každý měsíc, zrušení kdykoli na stránce Tarify ke konci zaplaceného
    měsíce, žádná minimální doba závazku, platba kartou přes Link.
  - Políčko je na začátku **nezaškrtnuté** a tlačítko je do zaškrtnutí neaktivní.
  - Pod políčkem je věta, že od smlouvy lze odstoupit tlačítkem „Zde odstoupit od
    smlouvy“ v přehledu „Vaše předplatné“ na stránce Tarify.
  - Text u políčka říká, že při odstoupení do 14 dnů vrátíme **celou** zaplacenou
    cenu; **nezmiňuje** žádnou poměrnou část ani odečet za využití (pravidlo
    od 2026-12-08).
  - V onboardingu je stejné políčko, stejný text a stejné tlačítko.
  - V dalších jazycích jsou texty přeložené; nic nezůstalo česky ani jako
    anglický klíč.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK na stránce Tarify. Políčko „Chci, aby předplatné začalo ihned po zaplacení…“ je na začátku nezaškrtnuté, tlačítko „Objednat s povinností platby“ je do zaškrtnutí neaktivní, text u políčka říká, že při odstoupení do 14 dnů se vrací celá zaplacená cena (bez poměrné části). Neověřeno v tomto průchodu: onboarding (krok 5) a další jazyky (krok 6); zkontroluj okem.
  2026-12-13 večer, Claude (Playwright, lokální cloud edice): doplněno, zbytek OK. Onboarding (nový uživatel bez portfolia, `/onboarding` → Trading 212 → „Připojit Trading 212“, krok „Automatická synchronizace je součástí plánu Investor“): stejné políčko, stejný text o plném vrácení do 14 dnů, věta o tlačítku „Zde odstoupit od smlouvy“ pod ním, nad tlačítkem cena a podmínky, políčko na začátku nezaškrtnuté a „Objednat s povinností platby“ je neaktivní (`disabled`), po zaškrtnutí se aktivuje (neklikáno dál do Stripe). Stejně i na `/pricing` (obě karty, Investor i Pro). Jazyky cs, en a de: na obou místech vše přeloženo (en „Order with obligation to pay“, de „Zahlungspflichtig bestellen“, de text „… den vollen von mir gezahlten Betrag erstattet“), nic česky ani jako anglický klíč; políčko vždy nezaškrtnuté a tlačítko neaktivní. Snímky: `ui-checks/A-*.png` ve scratchpadu relace. Drobnost bez vlivu na tuto položku: cena v textu nad tlačítkem je ve všech jazycích ve tvaru „€5.99“ (pevně `en` v `CheckoutDisclosure.jsx` `euro()`), zatímco věta nad ní má „5,99 €“; názvy tarifů „Free/Investor/Pro“ se nepřekládají. Rodilý mluvčí pro další jazyky se hlídá v 5.5.

### [x] 2.2 Text tlačítka v checkoutu Link (snímek)
- **Proč:** tlačítko, kterým se platí, musí jasně říkat, že objednávka zavazuje
  k platbě (čl. 8 odst. 2). Checkout je Stripe/Link, ne náš kód.
- **Postup:** pokračuj z 2.1 do checkoutu, **neplať**, udělej snímek obrazovky celé
  stránky checkoutu a ulož ho do `docs/compliance/` (název s datem).
- **Má vyjít:** tlačítko zní např. „Subscribe“ / „Předplatit“ / „Pay“ (ne
  „Pokračovat“ ani „Další“). Přesný text zapiš sem. Pokud zní neutrálně, řekni
  Claudovi.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Tlačítko v checkoutu Link zní „Zaplatit a předplatit“ (česky; je jasně závazné, ne „Pokračovat“). Snímky: `docs/compliance/2026-12-13-stripe-test/2-2-checkout-top.jpg` a `2-2-checkout-button.jpg`. Pozor: je to checkout ze Stripe sandboxu; ostrý checkout Link se může lišit, při první skutečné objednávce (6.3) ho zkontroluj znovu.

### [ ] 2.3 Potvrzovací e-mail přijde dřív, než se zapnou placené funkce
- **Proč:** čl. 8 odst. 7 – potvrzení smlouvy na trvalém nosiči nejpozději před
  zahájením služby. Kód: `billing_sync.apply_subscription` → e-mail
  `subscription_confirmed`.
- **Postup:**
  1. Dokonči platbu testovací kartou `4242 4242 4242 4242` (libovolné datum
     v budoucnu, libovolné CVC).
  2. Počkej na návrat do Portfylu.
  3. Otevři e-mailovou schránku.
  4. V databázi spusť
     `select action, created_at from audit_logs where action like
     'billing.contract_confirmation%' order by created_at desc limit 3;`
     a `select status, created_at, updated_at from subscriptions order by
     created_at desc limit 1;`
  5. Ve výpisu `stripe listen` najdi ID události `customer.subscription.created`
     a pošli ji znovu: `stripe events resend <id>`.
- **Má vyjít:**
  - Přišel e-mail s potvrzením smlouvy, který obsahuje: tarif, cenu včetně DPH,
    datum a čas objednávky, automatické obnovování a jak zrušit, poučení
    o odstoupení a o tlačítku „Zde odstoupit od smlouvy“ (kde je), vzorový
    formulář, záznam žádosti o okamžitý start (datum, čas, verze 2026-12-08)
    a odkaz na podmínky.
  - Audit `billing.contract_confirmation.sent` má čas **dřívější nebo stejný** jako
    první uložení aktivního předplatného.
  - Stránka Tarify ukazuje „Vaše předplatné: Investor“ a placené funkce fungují.
  - Po opakovaném doručení události (krok 5) **nepřišel** druhý e-mail.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): ČÁSTEČNĚ. Platba kartou `4242 4242 4242 4242` prošla a předplatné se aktivovalo, ale e-mail nelze lokálně ověřit (Brevo není nastavené): v auditu je `billing.contract_confirmation.failed`, ne `.sent`. Neověřeno: obsah e-mailu, čas `.sent` oproti prvnímu uložení aktivního předplatného, že opakované doručení události (`stripe events resend`) nepošle druhý e-mail. Zbývá udělat s nastaveným Brevo (lokálně nebo na stagingu) a ve schránce na testovací adrese.

### [ ] 2.4 Výpadek e-mailu neblokuje přístup
- **Proč:** zákazník, který zaplatil, nesmí zůstat bez služby.
- **Postup:**
  1. Zastav backend, nastav neplatný klíč Brevo a backend spusť znovu.
  2. Druhým testovacím účtem objednej tarif.
  3. Klíč vrať, backend restartuj.
  4. Zavolej denní reconcile (`POST /internal/jobs/billing_reconcile` s tokenem
     úloh, viz `deploy/cloudrun.md`, oddíl 9).
- **Má vyjít:** tarif se aktivuje i bez e-mailu; v auditu je
  `billing.contract_confirmation.failed`; po reconcile přijde e-mail právě jednou
  a v auditu přibude `.sent`.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): ČÁSTEČNĚ (první polovina OK). Bez fungujícího e-mailu se předplatné přesto aktivovalo a v auditu je `billing.contract_confirmation.failed`. Neověřeno: že po opravě e-mailu a `POST /internal/jobs/billing_reconcile` přijde potvrzení právě jednou a v auditu přibude `.sent` (potřebuje Brevo).

### [ ] 2.5 Účtenka od Link (snímek)
- **Proč:** kontrola, že potvrzení smlouvy a účtenka nejsou v rozporu.
- **Postup:** e-mail s účtenkou od Stripe/Link po platbě z 2.3 ulož jako snímek do
  `docs/compliance/`.
- **Má vyjít:** účtenka ukazuje částku včetně DPH a prodávajícího; zapiš sem, co
  obsahuje.
- **Stav:**

### [x] 2.6 První faktura pokrývá zaplacený měsíc
- **Proč:** zaplacené období faktury (`lines.data[].period`) určuje, co zákazník
  zaplatil; od 2026-12-08 se z něj už nepočítá žádná poměrná část (vrací se
  všechno), ale kontrola potvrdí, že jde o jedinou měsíční platbu.
- **Postup:** ve Stripe Dashboardu (test) otevři fakturu z 2.3 a v JSON zobrazení se
  podívej na `lines.data[0].period.start` a `.end`.
- **Má vyjít:** začátek = čas objednávky, konec = o měsíc později (28–31 dní).
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Faktura 5,99 EUR, období 13. 12. 2026 až 13. 1. 2027 (31 dní), jediná měsíční platba.

---

## 3. Odstoupení od smlouvy (14 dní)

### [ ] 3.1 Tlačítko a plné vrácení peněz
- **Proč:** čl. 11a směrnice 2011/83 (tlačítko); podmínky čl. 6.2, 6.3, 8.3a. Od
  2026-12-08 se při odstoupení do 14 dnů vrací **celá** zaplacená cena, nic se
  nezadržuje (rozhodnutí provozovatele, nahradilo poměrnou část z 2026-12-07).
- **Postup:**
  1. Se zaplaceným předplatným z 2.3 počkej aspoň 1 hodinu.
  2. Na stránce **Tarify** v kartě „Vaše předplatné“ klikni na **„Zde odstoupit od
     smlouvy“**.
  3. V okně zkontroluj předvyplněné jméno, smlouvu, e-mail a částky.
  4. Klikni na **„Potvrdit odstoupení od smlouvy“**.
  5. Ve Stripe Dashboardu (test) otevři platbu → Refunds.
  6. Otevři e-mail.
  7. Klikni znovu na tlačítko (pokud je ještě vidět) nebo obnov stránku.
- **Má vyjít:**
  - Okno ukáže „vrátíme X“ dřív, než jde potvrdit, a X je **celá zaplacená částka**
    (u Investora 5,99 EUR, u Pro 9,99 EUR). Nikde není řeč o „zadržíme“ ani
    o poměrné části.
  - Ve Stripe je refund **celé** částky (bez ohledu na to, kolik hodin uplynulo
    od objednávky).
  - Předplatné je `canceled`, pracovní prostor je na Free, data zůstala.
  - E-mail o přijetí odstoupení obsahuje obsah odstoupení, datum a čas a vrácenou
    částku (celou); neobsahuje zadrženou částku.
  - V auditu jsou `billing.withdrawal.requested` a `billing.withdrawal.completed`
    (s `amount_cents` rovnou zaplacené částce a bez `retained_cents`).
  - Po odstoupení tlačítko zmizí; další pokus vrátí chybu `withdrawal_already_done`.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): BLOKOVÁNO oprávněními klíče. Klíč `portfyl-stripe-secret-key-sandbox` (je to ten, který produkční služba dnes používá jako `STRIPE_SECRET_KEY`) je restricted a nemá oprávnění Refunds: `GET /v1/refunds` vrací 403 `more_permissions_required`. Aplikace se zachovala správně: vrátila 503 `subscription_refund_failed` a nic nezměnila. Opravit klíč viz položka 1.2, potom tuto položku znovu projít. Neověřeno všechno z „Má vyjít“ (částka refundu, předplatné `canceled`, e-mail, audit `.completed`, `withdrawal_already_done`).
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): OK kromě e-mailu. Uživatel `a` (Investor 5,99 EUR, zrušený ke konci období a potom okamžitě ve Stripe, ve lhůtě; předplatné `sub_1UmAl7DkvgExbOX4WEM7zoDG`). `GET /api/billing/withdrawal-preview` 200: `refund_cents` 599, `paid_cents` 599, `currency` eur. `POST /api/billing/withdraw` s tělem jako posílá frontend (`lang`, `full_name`, `contact_email` jen když je vyplněný) 200: `withdrawal.refunded` true, `amount_cents` 599, `currency` eur, plán `free`, `subscription` null, `withdrawal_window` null. Stripe: refund `re_3UmAl6DkvgExbOX41brwBFL4` 599 EUR `succeeded`, důvod `requested_by_customer`, platba `pi_3UmAl6DkvgExbOX415fQ3WEq`, poplatek `ch_3UmAl6DkvgExbOX417FcJSdG` `amount_refunded` 599. Předplatné v DB i ve Stripe `canceled`. Audit: `billing.withdrawal.requested` (`received_at` 12:24:21Z; první, selhaný pokus z dopoledne má vlastní `.requested` bez `.completed`) a `billing.withdrawal.completed` s `amount_cents` 599, `currency` eur, `refunded` true, bez `retained_cents`. Druhý pokus: 409 `withdrawal_already_done` (preview taky). Dialog v prohlížeči se neprocházel, volalo se přímo API stejným tělem. NEOVĚŘENO: e-mail `withdrawal_confirmed` (lokálně není Brevo, odpověď `confirmation_sent` false); proto zůstává neodškrtnuto.

### [ ] 3.2 Plný refund a DPH u Managed Payments
- **Proč:** u Stripe Managed Payments je prodávajícím Link a odvádí DPH; nevíme
  jistě, zda refund bez zadané částky vrátí celou platbu včetně daně a co ukáže
  zákazníkovi.
- **Postup:** u refundu z 3.1 otevři v Dashboardu detail refundu a doklad
  (faktura / dobropis); podívej se i na e-mail, který zákazníkovi poslal Stripe/Link.
- **Má vyjít:** zákazník dostal zpět přesně zaplacenou částku (celkem včetně DPH)
  a doklad o vrácení ukazuje stejnou částku. Pokud Stripe vrátí jinou částku nebo
  jinak rozdělí daň, zapiš
  sem čísla a **nezapínej platby**, dokud se to nevyřeší.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): BLOKOVÁNO oprávněními klíče. Klíč `portfyl-stripe-secret-key-sandbox` (je to ten, který produkční služba dnes používá jako `STRIPE_SECRET_KEY`) je restricted a nemá oprávnění Refunds: `GET /v1/refunds` vrací 403 `more_permissions_required`. Aplikace se zachovala správně: vrátila 503 `subscription_refund_failed` a nic nezměnila. Opravit klíč viz položka 1.2, potom tuto položku znovu projít. Neověřeno: plná částka včetně DPH a doklad o vrácení u Managed Payments.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): Refund `re_3UmAl6DkvgExbOX41brwBFL4` (faktura `in_1UmAl5DkvgExbOX4wIBn0iem`, sandbox účet Link, DPH 21 % v ceně): faktura `total` 599, z toho daň 104 (`tax_behavior` inclusive, základ 495), `amount_paid` 599, měna eur. Refund 599 EUR = celé zaplacené včetně DPH, poplatek `amount_refunded` 599 `refunded` true, bez druhého refundu. Dobropis (credit note) se u refundu nevytvořil (`credit_notes` pro fakturu prázdné, `post_payment_credit_notes_amount` 0), faktura zůstala `paid` s `amount_paid` 599. NEOVĚŘENO: doklad o vrácení a e-mail od Stripe/Link zákazníkovi (sandbox je neposílá, `receipt_number` null); zkontrolovat na ostrém účtu nebo v Dashboardu, kdyby šlo o zákonný doklad.

### [x] 3.3 Tlačítko je vidět i po zrušení předplatného
- **Proč:** funkce pro odstoupení musí být dostupná po celou lhůtu (čl. 11a).
- **Postup:**
  1. Nový testovací účet, nová objednávka.
  2. Na stránce Tarify klikni na **Zrušit předplatné** (ke konci období) a obnov
     stránku.
  3. Ve Stripe Dashboardu předplatné zruš okamžitě (Cancel immediately) a obnov
     stránku.
  4. Klikni na „Zde odstoupit od smlouvy“ a odstup.
- **Má vyjít:** po kroku 2 i 3 je tlačítko stále vidět; odstoupení projde
  s plným vrácením a okamžitě zrušené předplatné se znovu neruší (jen se vrátí
  peníze).
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): ČÁSTEČNĚ. Tlačítko „Zde odstoupit od smlouvy“ je vidět po zrušení ke konci období i po okamžitém zrušení ve Stripe (obojí OK). Samotné odstoupení s plným vrácením nešlo dokončit, viz blokace refundů v 3.1 a položka 1.2; po opravě klíče zopakuj krok 4.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): OK. Uživatel `a`: zrušení ke konci období a okamžité zrušení ve Stripe (stav `canceled`) už dopoledne ukázaly tlačítko; teď odstoupení po okamžitém zrušení prošlo 200 s plným refundem 599 EUR (`re_3UmAl6DkvgExbOX41brwBFL4`), a protože předplatné bylo už `canceled`, aplikace ho podruhé nerušila: `canceled_at` ve Stripe zůstalo z původního zrušení (1797160889, `cancellation_requested`, komentář z původního zrušení), nové zrušení se nezapsalo.

### [x] 3.4 Lhůta skončí po 14 dnech
- **Proč:** po lhůtě se odstoupit nedá; konec lhůty je v kódu nastavený velkoryse.
- **Postup:**
  1. Objednej testovací předplatné (viz 2.3). **Stripe test clocks tady nepomůžou:**
     lhůtu měří server svými hodinami proti `subscriptions.created_at` v lokální DB,
     ne proti času ve Stripe.
  2. V lokální testovací DB posuň `subscriptions.created_at` zpět, např.
     `update subscriptions set created_at = created_at - interval '14 days 1 hour'
     where id = <id>;` a obnov stránku Tarify (nebo zavolej `GET /api/billing/status` a
     `GET /api/billing/withdrawal-preview`).
  3. Posuň `created_at` o další 2 dny zpět a obnov stránku. Po zkoušce hodnotu vrať.
- **Má vyjít:** dokud běží 14. den (a pokud připadne na víkend nebo český svátek,
  až do konce dalšího pracovního dne), tlačítko je vidět; po uplynutí lhůty zmizí
  a `/api/billing/withdraw` vrátí `withdrawal_window_closed`. Stránka ukazuje
  poslední den lhůty podle českého data.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Metoda: Stripe test clock nepomůže, okno měří serverový čas proti `subscriptions.created_at` v lokální DB, proto se `created_at` posouvalo zpět v DB (po zkoušce vráceno). Výsledky (konec lhůty je konec dne D+14 podle UTC-4, u víkendu až další pracovní den): beze změny okno otevřené, `withdrawal_ends_at` 2026-12-29T04:00Z, `/api/billing/withdrawal-preview` 200 s vracenými 599 centy z 599; `created_at` o 14 d 1 h zpět: stále otevřené (konec 2026-12-15T04:00Z, víkend); o 15 d zpět: otevřené; o 16 d zpět (27. 11., pátek): okno zavřené, `withdrawal_window` je null a `/api/billing/withdrawal-preview` i `/api/billing/withdraw` vrací 409 `withdrawal_window_closed`. Lhůta u objednávky z 13. 12. končí 28. 12. (27. 12. je neděle). Odstoupení při otevřeném okně se nezkoušelo (blokace refundů, 1.2).

### [x] 3.5 Verze souhlasu nemění vrácenou částku
- **Proč:** od 2026-12-08 se vrací všechno bez ohledu na verzi souhlasu u objednávky
  (dřívější verze `2026-11-24` a `2026-12-07` se nesmí chovat jinak než aktuální
  `2026-12-08`). Verze se jen ukládá do auditu.
- **Postup:** objednej; v testovací DB u posledního řádku `billing.checkout.created`
  v `audit_logs` změň `consent_version` na `2026-12-07` (pak zkus ještě na
  `2026-11-24` a na prázdnou hodnotu u dalších objednávek); pak odstup.
- **Má vyjít:** při každé verzi okno ukáže vrácení celé částky a ve Stripe je refund
  **celé** částky.
- **Stav:** 2026-12-13, Claude: NEOVĚŘENO, závisí na refundu (blokace oprávněním klíče, položka 1.2). Po opravě klíče projdi.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): OK, všechny tři varianty, nic nezbývá (nejde o e-mail). Metoda: předplatné se zakládalo přes Stripe CLI (hostovaný Checkout s Managed Payments nejde lokálně proklikat), proto jsem do `audit_logs` vložil řádek `billing.checkout.created` s požadovanou `consent_version` a odstoupil přes API. Uživatel `d` (`2026-12-07`): preview a refund 1198 EUR-centů = všechno zaplacené (dvě faktury po 599: první platba a obnova z dřívější zkoušky 8.5), refundy `re_3UmAtmDkvgExbOX441N5Fqgr` 599 a `re_3UmAulDkvgExbOX42zkiv7IB` 599, `amount_cents` 1198, předplatné `canceled`. Uživatel `g` (`2026-11-24`): preview 599/599, refund `re_3UmBqhDkvgExbOX43sLOpWjF` 599 EUR, `amount_cents` 599. Uživatel `h` (bez `consent_version` v řádku): preview 599/599, refund `re_3UmBqqDkvgExbOX43bLP8Lrt` 599 EUR, `amount_cents` 599. Verze souhlasu částku neovlivnila (kód ji při odstoupení vůbec nečte), pracovní prostory na Free.

### [ ] 3.6 Smazání pracovního prostoru ve lhůtě
- **Proč:** smazání ve lhůtě je odstoupení; zákazník musí vidět částky a dostat
  potvrzení i po smazání účtu.
- **Postup:** nová objednávka → **Nastavení → Data a soukromí → Smazat** → projdi
  okno (odpočet 10 s) → potvrď.
- **Má vyjít:** okno výslovně říká, že smazáním odstupuješ, a ještě před potvrzením
  ukazuje „vrátíme X“ (celou zaplacenou částku); po smazání se ukáže vrácená částka;
  ve Stripe je refund celé částky; e-mail o odstoupení přišel na adresu účtu, i když
  účet už neexistuje.
- **Stav:** 2026-12-13, Claude: BLOKOVÁNO stejnou příčinou jako 3.1 (klíč bez oprávnění Refunds, položka 1.2). Po opravě klíče projdi.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): BLOKOVÁNO, nelze lokálně. `POST /api/settings/account/deletion` vyžaduje čerstvé opětovné přihlášení: `reauth_id_token` ověřuje `FirebaseIdentityVerifier.verify_id_token` (skutečný Firebase) a smazání při posledním pracovním prostoru maže i Firebase identitu (`routers/account.py`, `delete_workspace`). Lokální testovací uživatelé nemají Firebase účet. Nepředstíráno ani nepodvrženo ověřovačem. Prověřit na prostředí s Firebase (staging nebo ostrý test účet). Předplatné a refund při smazání používají stejný `billing_withdrawal.refund_all_payments` jako tlačítko, které je ověřené v 3.1.

### [ ] 3.7 Smazání ve lhůtě po zrušení v Customer Portalu vrátí celou částku, podruhé nic
- **Proč:** zákazník, který zaplatil, zrušil předplatné v Customer Portalu a do 14 dnů
  smaže pracovní prostor, má stejné právo na plné vrácení jako ten, kdo předplatné
  nezrušil (od 2026-12-08 se vrací všechno). Zároveň se nikdy nesmí vrátit jedna
  objednávka dvakrát. Kód to ověřují jen mockované testy, ne skutečný Stripe.
- **Postup:**
  1. Nový testovací účet, nová objednávka (karta `4242 4242 4242 4242`).
  2. Na stránce **Tarify** otevři **Spravovat předplatné** (Customer Portal) a zruš
     předplatné. Ve Stripe Dashboardu (test) ho pro rychlost zruš ještě **okamžitě**
     (Cancel immediately), aby bylo `canceled`.
  3. Obnov aplikaci. Na stránce Tarify má být vidět tlačítko „Zde odstoupit od
     smlouvy“ (viz 3.3).
  4. Jdi do **Nastavení → Data a soukromí → Smazat**, projdi okno (odpočet 10 s)
     a před potvrzením si přečti text a částku.
  5. Potvrď smazání.
  6. Ve Stripe Dashboardu otevři platbu → Refunds.
  7. Zopakuj postup 1–3 s novým účtem, ale místo smazání nejdřív klikni na
     **„Zde odstoupit od smlouvy“** a odstup (vrátí se peníze). Potom (pokud to jde,
     například druhým oknem prohlížeče otevřeným před odstoupením) zkus smazat
     pracovní prostor.
- **Má vyjít:**
  - V kroku 4 okno říká, že smazáním odstupuješ od smlouvy, a ukazuje „vrátíme X“
    (celá zaplacená částka). Nepíše, že se předplatné ruší (už je zrušené).
  - Ve Stripe je jeden refund celé částky, předplatné se podruhé neruší,
    po smazání se ukáže vrácená částka a e-mail o odstoupení přišel.
  - V kroku 7 po odstoupení už smazání **nevrátí nic podruhé**: ve Stripe je stále
    jen jeden refund, okno před smazáním už vrácení neslibuje (nebo smazání skončí
    hláškou, že vrácení už neplatí a nic se nesmazalo).
- **Stav:** 2026-12-13, Claude: BLOKOVÁNO stejnou příčinou jako 3.1 (klíč bez oprávnění Refunds, položka 1.2). Po opravě klíče projdi.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): BLOKOVÁNO, stejná příčina jako 3.6 (smazání vyžaduje Firebase reauth, nejde lokálně). Co jde ověřit bez smazání a prošlo: u zrušeného předplatného a odstoupení po okamžitém zrušení (3.3) vznikl jeden refund a podruhé `withdrawal_already_done` (uživatel `a`, také `i`), takže stejný mechanismus (`find_withdrawable_order`) by smazání po odstoupení druhý refund neposlal; samotné smazání ale ne.

### [ ] 3.8 Odstoupení nebo smazání po dřívějším částečném vrácení téže platby
- **Proč:** Link nebo podpora mohou platbu vrátit jen zčásti, ještě než zákazník
  odstoupí. Refund bez zadané částky má vrátit přesně zbytek a nesmí selhat. Částka,
  kterou aplikace ukazuje, znamená „celkem se zákazníkovi vrátí zaplacená částka“
  (předtím vrácená část + zbytek), ne jen to, co poslala sama aplikace.
- **Postup:**
  1. Nová objednávka v testovacím režimu (např. 5,99 EUR).
  2. Ve Stripe Dashboardu otevři platbu → **Refund** a vrať ručně jen část
     (např. 2,00 EUR).
  3. V aplikaci odstup tlačítkem „Zde odstoupit od smlouvy“ (nebo smaž pracovní
     prostor ve lhůtě).
  4. Ve Stripe Dashboardu otevři platbu a prohlédni všechny refundy.
  5. Zkontroluj měnu refundu a měnu faktury.
- **Má vyjít:**
  - Okno před potvrzením ukazuje celou zaplacenou částku (5,99 EUR).
  - Odstoupení **neskončí chybou**; druhý refund je přesně zbytek (3,99 EUR),
    dohromady 5,99 EUR, žádný další refund se nevytvoří.
  - Částka v e-mailu, v odpovědi a v auditu (`amount_cents`) je 5,99 EUR (celkem
    vráceno).
  - Měna refundu je stejná jako měna faktury (EUR).
- **Stav:** 2026-12-13, Claude: BLOKOVÁNO stejnou příčinou jako 3.1 (klíč bez oprávnění Refunds, položka 1.2). Po opravě klíče projdi.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): OK kromě e-mailu. Uživatel `i` (Investor 599, platba `pi_3UmBqvDkvgExbOX43m5Myga4`): ručně přes CLI nejdřív částečný refund `re_3UmBqvDkvgExbOX43Y92EgLn` 200 EUR-centů (bez důvodu), potom `withdrawal-preview` 599/599 EUR (ukazuje celou zaplacenou částku) a `POST /api/billing/withdraw` 200 bez chyby: druhý refund `re_3UmBqvDkvgExbOX43WGp1DNC` přesně zbytek **399** EUR (`requested_by_customer`), celkem 599, `amount_refunded` 599, jiný refund se nevytvořil, `amount_cents` v odpovědi i v auditu `.completed` je **599**, měna refundu eur = měna faktury eur. Bonus: uživatel `e` s dřívějším částečným refundem 100 (`re_3UmAtsDkvgExbOX43aLlArYP`): odstoupení vrátilo zbytek 499 (`re_3UmAtsDkvgExbOX43lvDPXhg`), celkem 599, `amount_cents` 599. NEOVĚŘENO: částka v e-mailu (lokálně není Brevo); proto zůstává neodškrtnuto.

---

## 4. Ostatní funkce z právní aktualizace 2026-12-07

### [ ] 4.1 E-mail při zablokování účtu (DSA)
- **Předpoklad:** na `main` bez opravy (commit `63ed5d7` na větvi
  `worktree-agent-ae9d98eaf2c9af0f9`, sloučeno do `main` 2026-12-13) `revoke` vyžaduje řádek
  v `beta_invites`, i když účet už existuje; jinak skončí „no beta invitation exists“.
  Nejdřív tedy `python manage_beta.py invite <e-mail>`. Po sloučení opravy to
  potřeba není (zablokovat jde i účet bez pozvánky, `--reason` zůstává povinné).
- **Postup:** z `backend/` s admin `DATABASE_URL` a proměnnými Brevo spusť
  `python manage_beta.py revoke <testovací e-mail> --reason "Test: porušení čl. 10.3"`.
  Pak to samé zkus bez `--reason` u jiného testovacího účtu.
- **Má vyjít:** přihlášení zablokovaného účtu skončí chybou 401; na e-mail přijde
  zpráva s tím, co bylo omezeno, důvodem, článkem podmínek, informací, že rozhodl
  člověk, a jak podat námitku (support@portfyl.com). V auditu jsou
  `account.restricted` a `account.restriction_notice.sent`. Bez `--reason` příkaz
  odmítne a nic nezmění.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): ČÁSTEČNĚ. OK: bez `--reason` příkaz skončí kódem 1 s textem o odůvodnění (DSA čl. 17) a nic nezmění (pozvánka zůstala `invited`, účet nezablokovaný, session platí); s `--reason` se v DB uloží blokace (`beta_invites.status = revoked`, `users.disabled_at`), stará session dostane 401 `authentication_required` a v auditu je `account.restricted` (`via: operator`, `reason`, `notice_owed: true`). NEOVĚŘENO: obsah a doručení e-mailu (bez Brevo) a `account.restriction_notice.sent` (jen `.failed` při zkoušce s vypnutým Firebase voláním). NALEZENO: (1) když Firebase `revoke_refresh_tokens` selže (výpadek nebo neexistující uid), příkaz po commitu blokace spadne a odůvodnění se nikdy neodešle ani nezapíše jako selhané; oprava je na větvi `worktree-agent-ae9d98eaf2c9af0f9` (commit `63ed5d7`), po sloučení znovu projít. (2) `revoke` na `main` vyžaduje pozvánku, viz Předpoklad. (3) Lokální zkouška bez Firebase proměnných přesto zavolala skutečný Firebase projekt (nejspíš z přihlášení gcloud), vrátil jen USER_NOT_FOUND a nic se nezměnilo; při lokálních zkouškách `revoke` a mazání na to pamatuj.

### [x] 4.2 Export dat pro účet, který se nepřihlásí
- **Postup:** pro účet zablokovaný v 4.1 spusť
  `python manage_beta.py export <e-mail> --output-dir C:\temp\export-test`.
- **Má vyjít:** ve složce je JSON a ZIP s CSV za každý pracovní prostor; data
  odpovídají tomu, co účet měl; v auditu je řádek s `via: operator`.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. `python manage_beta.py export <e-mail> --output-dir <složka>` prošel i pro zablokovaný účet. Ve složce JSON (schema_version 11, 31 bloků včetně účtu, portfolií, 6 transakcí demo portfolia, session bez tokenů, billing) a ZIP s CSV (README, account, legal_acceptance, membership, portfolios, sessions, transactions, workspace; prázdné tabulky se nevypisují). Data odpovídají účtu. V auditu je jeden řádek `account.data.exported` s `via: operator`.

### [x] 4.3 Export na tarifu Free
- **Postup:** účet, který je po odstoupení z 3.1 na Free → Nastavení → Data
  a soukromí → stáhni JSON i ZIP.
- **Má vyjít:** oba soubory se stáhnou zdarma a obsahují i data funkcí, které Free
  nenabízí.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Účet na Free (plán `free`, jediné předplatné `canceled`): `GET /api/settings/account/export` (JSON, 200) i `?format=csv` (ZIP, 200) bez omezení tarifem, žádné 402/403. Export obsahuje všech 31 bloků (i prázdné bloky funkcí, které Free nenabízí: alerty, brokeři, options, benchmarky…), historii zrušeného placeného předplatného a obě portfolia, i když Free dovoluje jedno. Poznámka: testovací účet neměl data ve funkcích mimo Free, takže „data těchto funkcí se exportují“ je prokázané jen strukturou a kódem bez omezení podle tarifu. Audit: `account.data.exported` pro JSON i CSV.

---

### [x] 4.4 E-mail o přihlášení z nového zařízení (changelog 2026-12-01)
- **Proč:** changelog slibuje, že pošleme e-mail při přihlášení z neznámého zařízení; funguje jen
  s nastaveným Brevo a `PORTFYL_EMAIL_APP_URL`.
- **Postup:** (1) přihlas se ke svému účtu z jiného zařízení nebo prohlížeče než obvykle; (2) v Cloud
  Logging hledej `new_sign_in_notice`.
- **Má vyjít:** přijde e-mail a v logu je `outcome=sent` (u známého zařízení `skipped_familiar`).
- **Stav:** 2026-12-11, majitel (mobil) + Claude (log): OK. E-mail přišel; log
  `new_sign_in_notice outcome=sent`, `account_notice kind=new_sign_in lang=en outcome=sent`,
  `POST https://api.brevo.com/v3/smtp/email 201 Created`. Předtím 5× `skipped_familiar` ze známého zařízení.

### [ ] 4.5 Ceník: věta o zpoždění dat odpovídá skutečnosti
- **Proč:** čl. 9.3 podmínek označuje zpoždění a obnovování dat za sjednanou vlastnost Služby
  (směrnice 2019/770 čl. 8 odst. 5) a odkazuje na stránku Ceník. Pokud některá burza zpožďuje
  víc než 15 minut, věta na ceníku by byla nepravdivá a odchylka by potřebovala samostatný souhlas.
  Věta se na ceník dostala 2026-12-13 (větev právní aktualizace 2, commit `710c124`).
- **Postup:**
  1. Spusť cloud edici lokálně (CHECK 1.1) a otevři `/pricing` v češtině a v angličtině.
  2. Najdi nad poznámkou o férovém užívání odstavec „Tržní data pocházejí od třetích stran…“
     (EN: „Market data comes from third parties…“).
  3. Otevři detail jedné akcie z NYSE, jedné z Xetra a jedné z pražské burzy (nebo jiné
     burzy, kterou běžně používáš) a přečti pod cenou „zpoždění až N min“.
  4. Porovnej N s větou na ceníku (až 15 minut).
  5. Hodnoty cache ověř v kódu: `backend/market_data.py` (`_OK_TTL`), `backend/routers/market.py`
     (`_FX_TTL`, `_FUNDAMENTALS_TTL`).
- **Má vyjít:** věta je na ceníku (cs i en), číslo N u každé zkoušené burzy je nejvýše 15,
  hodnoty v kódu jsou 300 s, 600 s a 3600 s. Je-li N větší, uprav větu na ceníku i čl. 9.3
  a poraď se s advokátem o samostatném souhlasu.
- **Stav:**

### [ ] 4.6 Zablokování placícího účtu upozorní provozovatele
- **Proč:** čl. 15.2 slibuje poměrné snížení ceny za dobu blokace, kdy účet nebyl zablokován
  pro podstatné porušení podmínek. Příkaz `manage_beta.py revoke` předplatné neruší, takže karta
  by dál byla strhávána. Varování má zajistit, že se na vrácení nezapomene (kód `710c124`,
  `_warn_about_paid_workspaces`).
- **Postup:**
  1. Na testovací databázi s migrací na head (CHECK 1.1) vytvoř uživatele s placeným
     předplatným ve Stripe test režimu (a pozvánku, viz předpoklad u 4.1).
  2. V adresáři `backend` spusť s administrátorským `DATABASE_URL`:
     `python manage_beta.py revoke <e-mail> --reason "zkouška" --lang cs`.
  3. Přečti výstup příkazu.
  4. Totéž zkus s účtem bez předplatného.
- **Má vyjít:** u placícího účtu příkaz vypíše `WARNING: workspace <id> of <e-mail> has a live paid
  subscription …` a předplatné ve Stripe zůstane beze změny; u účtu bez předplatného žádné
  takové varování není.
- **Stav:**

### [ ] 4.7 Limit stahování exportu dat (10 za hodinu na pracovní prostor)
- **Proč:** export sestavuje celý pracovní prostor, takže opakované volání (skript, smyčka)
  zbytečně zatěžuje server a databázi. Limit 10 exportů za hodinu na pracovní prostor to zastaví,
  ale běžnému uživateli nebrání získat svá data (přenositelnost, čl. 20 GDPR a Podmínky 8.6;
  čl. 12 odst. 5 GDPR dovoluje odmítat zjevně nadměrné opakované žádosti). Limit je stejný pro
  všechny tarify a platí jen v cloud edici. Kód: `backend/routers/account.py` (`EXPORT_RATE_LIMIT`,
  `export_rate_limit`), sloučeno 2026-12-13.
- **Postup:**
  1. Přihlas se na https://app.portfyl.com testovacím účtem a otevři Nastavení, oddíl „Data a soukromí“.
  2. Otevři vývojářské nástroje prohlížeče (F12), záložku Network.
  3. Stáhni export 10krát za sebou, třeba 5× JSON a 5× CSV. Každý pokus musí stáhnout soubor.
  4. Klikni po jedenácté (JSON nebo CSV).
  5. V Network u posledního požadavku `account/export` zkontroluj stav a hlavičku `Retry-After`.
  6. Na stránce zkontroluj červenou hlášku pod tlačítky (v češtině i v angličtině).
  7. Přihlas se jiným účtem (jiný pracovní prostor) a ověř, že export jde stáhnout hned.
  8. Volitelně v administraci nebo auditu ověř 10 záznamů `account.data.exported` a žádný další po 11. pokusu.
- **Má vyjít:** prvních 10 exportů projde (stav 200, soubor se stáhne). Jedenáctý skončí stavem 429
  s tělem `{"code":"rate_limit_exceeded","rule":"account_export"}` a kladnou hlavičkou `Retry-After`
  (nejvýš 3600 s). Na stránce se ukáže „V poslední hodině jste export dat spustili několikrát. Zkuste
  to prosím později.“ (EN „You have exported your data several times in the last hour. Please try
  again later.“). Druhý pracovní prostor omezený není. Okno je pevné po celých hodinách, takže přes
  hranici hodiny projde krátce až kolem 20 exportů; po jejím uplynutí export znovu funguje.
- **Stav:**

### [ ] 4.8 Hodnocení analytiků ukazuje zdroj a datum (čl. 2.3, B3)
- **Proč:** čl. 2.3 podmínek slibuje, že hodnocení analytiků a cílové ceny zobrazujeme „s uvedením
  zdroje a data“ a že nejde o doporučení Portfylu. Widget je do 2026-12-16 ukazoval bez obojího.
  Kód teď vrací `analyst.source` a `analyst.as_of` (den načtení dat, odpověď se drží v cache nejvýš
  hodinu; Yahoo datum zveřejnění nedává) a detail akcie ukazuje pod oběma kartami poznámku.
  Vlastník dál rozhoduje, zda widget v cloudu raději neskrýt (`needs_user` plánu právní
  aktualizace 2, B3).
- **Postup:**
  1. Spusť cloud edici (CHECK 1.1) a otevři detail akcie s pokrytím analytiků (např. AAPL),
     záložka s oceněním (Hodnocení analytiků, Cílové ceny).
  2. Pod kartou Cílové ceny najdi malou šedou poznámku.
  3. Přepni jazyk aplikace na češtinu a angličtinu a přečti poznámku v obou.
  4. Otevři detail akcie bez pokrytí analytiků (drobný ticker) a ověř, že se poznámka neukazuje.
- **Má vyjít:** poznámka říká zdroj (Yahoo Finance), že jde o názory třetích stran a ne o
  doporučení Portfylu, a dnešní datum načtení dat (EN „Data fetched {date}“, CS „Data načtena
  {date}“). U akcie bez pokrytí poznámka není. Překlady do dalších šesti jazyků (de, es, fr, it,
  nl, pl, pt) nejsou nativně zkontrolované (CHECK 5.5).
- **Stav:** 2026-12-19, rozhodnutí majitele: hodnocení analytiků ve veřejné verzi zůstává, se zdrojem, datem a větou, že nejde o investiční doporučení. Konečné slovo má právník a licence na data.

## 5. Texty a právo

### [ ] 5.1 Telefonní číslo v podmínkách
- **Proč:** čl. 6 odst. 1 písm. c) směrnice 2011/83 – telefon je povinný.
- **Postup:** doplň skutečné číslo do `docs/legal/podminky-uzivani-cs.md`
  a `terms-of-service-en.md` (čl. 1, čl. 6.2 a příloha se vzorovým formulářem)
  místo `[[DOPLNIT]]`; zavolej na něj a ověř, že se dovoláš nebo že ti někdo zavolá
  zpět.
- **Má vyjít:** číslo je na všech třech místech v obou jazycích a funguje.
- **Stav:**

### [ ] 5.2 Ve zveřejňovaných textech nezbyla žádná značka `[[…]]`
- **Postup:** z `frontend/` spusť v PowerShellu
  `$env:VITE_PUBLIC_SIGNUP="true"; npm run check:legal`.
- **Má vyjít:** skript skončí bez chyby. Když vypíše značky, každou vyřeš (doplnit,
  nebo nechat posoudit advokáta) a spusť znovu.
- **Stav:** 2026-12-11, Claude: NEPROŠLO, jak se čekalo (texty jsou ještě návrhy). `$env:VITE_PUBLIC_SIGNUP="true"; npm run check:legal` hlásí 112 problémů v podmínkách CS/EN, zásadách CS/EN (hlavička „NÁVRH – NEZVEŘEJŇOVAT“ a značky `[[DOPLNIT]]`, `[[PRÁVNÍK]]`, `[[OVĚŘIT]]`, `[[ROZHODNOUT]]`). Mezi nimi telefonní číslo (podmínky CS řádek 20, EN řádek 21), datum zveřejnění a URL ceníku. Bez doplnění nebo právníka se veřejná registrace nezapne.

### [ ] 5.3 Advokát schválil texty CS + EN
- **Postup:** předej advokátovi `docs/legal/podminky-uzivani-cs.md`,
  `terms-of-service-en.md`, zásady CS/EN a `docs/legal/poznamky-pro-pravnika.md`
  (otevřené body 34–37 a otázku, zda v potvrzovacím e-mailu stačí hlavní obsah
  podmínek + odkaz, nebo je třeba přiložit PDF).
- **Má vyjít:** písemné schválení nebo seznam změn; změny jsou zapracované.
- **Stav:**

### [ ] 5.4 Verze podmínek v aplikaci
- **Postup:** při zveřejnění v0.3 zvedni `LEGAL_TERMS_VERSION` v
  `backend/legal_acceptance.py` (dnes `2026-11-24`) na datum vydání a spusť testy.
- **Má vyjít:** nová registrace i potvrzovací e-mail (2.3) uvádějí novou verzi.
- **Stav:**

### [ ] 5.5 Kontrola překladů
- **Postup:** rodilý mluvčí nebo překladatel projde e-maily `subscription_confirmed`,
  `withdrawal_confirmed` a `account_restricted` (`backend/emails/locales/*.py`)
  a texty ceníku a odstoupení (`frontend/src/i18n/messages/*.js`) v DE, ES, FR, IT,
  NL, PL a PT; zvlášť vzorový formulář pro odstoupení podle oficiálního znění
  přílohy I B směrnice 2011/83 v daném jazyce.
- **Má vyjít:** žádné chyby ve smyslu; právní pojmy odpovídají oficiálnímu znění
  směrnice (např. DE „widerrufen“, ne „zurücktreten“).
- **Stav:**

### [ ] 5.6 Texty slibují jen to, co aplikace dělá (5 rozporů)
- **Proč:** nesplněný slib v podmínkách je vada plnění a zavádějící informace. Audit právní
  aktualizace 2 (fáze A a B, 2026-12-13) našel pět míst, kde se text a aplikace rozcházejí.
- **Postup:**
  1. Otevři `docs/compliance/2026-12-07-posouzeni/2026-12-13-stav-A-B.md` (je na větvi
     `worktree-agent-a4abbe19833e205c8`, commit `710c124`), oddíl „Rozpory mezi texty a aplikací“.
  2. U každého z pěti bodů zapiš rozhodnutí: upravit text (přes advokáta), nebo upravit
     aplikaci (zadat jako úkol): (a) čl. 13.2 „v poznámkách k verzi“ vs. odstraněná stránka
     Co je nového; (b) čl. 2.3 „s uvedením zdroje a data“ vs. widget Hodnocení analytiků bez
     zdroje a data (skrýt v cloudu, nebo doplnit zdroj a datum); (c) čl. 6.6 (změna tarifu =
     nová lhůta?) vs. výpočet lhůty od vzniku předplatného; (d) telefon v čl. 1: značka „hlasová
     schránka stačí“ vs. výhrada, že podle čl. 6 odst. 1 písm. c) nemusí stačit; (e) čl. 8.6 „po
     30 dnech data smažeme“ vs. kód bez automatického mazání po skončení smlouvy.
  3. Po úpravě znovu prohlédni příslušné místo (čl. 13.2, čl. 2.3 a detail akcie, čl. 6.6 a okno
     odstoupení, čl. 1 a 8.6).
- **Má vyjít:** u všech pěti bodů je zapsáno rozhodnutí s datem a text i aplikace říkají totéž.
  Bod (b) je od 2026-12-16 v aplikaci vyřešen variantou „doplnit zdroj a datum“ (CHECK 4.8);
  zbývá jen rozhodnutí vlastníka, zda widget přesto neskrýt.
- **Stav:** 2026-12-19, rozhodnutí majitele: (a) stránka „Co je nového“ se vrací do aplikace; (b) hodnocení analytiků zůstává, doplněno „nejde o investiční doporučení“; (c) nová lhůta při změně tarifu zůstává OTEVŘENÁ otázka pro právníka; (e) kdo přestane platit, přejde na Free a data zůstávají, čl. 8.6 je upravený. Zbývá (c), (d) telefon a ruční smazání dat, když smlouvu ukončí provozovatel (nejdřív po 30 dnech).

### [ ] 5.7 Advokát ověří závěry DirectCase (2026-12-19)
- **Proč:** DirectCase.ai je rešeršní nástroj, ne advokát; u řady bodů sám píše „k ověření“.
  Plán `docs/superpowers/plans/2026-12-19-portfyl-soulad-directcase.md` z jeho závěrů vychází.
- **Postup:** spolu s 5.3 předej advokátovi oddíl „Výsledky DirectCase.ai (2026-12-19)“ v
  `docs/legal/poznamky-pro-pravnika.md` a požádej o stanovisko hlavně k bodům 2 (PDF podmínek
  v potvrzení), 5 (upgrade jako nová smlouva), 11 (Spojené království a USA), 12 (jazyky),
  13 (hodnocení analytiků podle MAR), 22 (přiznání odměny doporučovatelem) a 36 (strop
  odpovědnosti vůči firmám).
- **Má vyjít:** u každého ze 7 bodů písemně „souhlasí“, nebo konkrétní změna; změny zapsané
  do plánu.
- **Stav:**

### [ ] 5.8 Dotazy na podporu Stripe k Link (DirectCase body 4 a 31)
- **Proč:** odstoupení může zákazník uplatnit i přes podporu Link; Portfyl ho musí zachytit a
  potvrdit (§ 1830 OZ). Zásady musí u předání do USA uvést skutečný právní titul (čl. 13
  odst. 1 písm. f) GDPR).
- **Postup:** (1) Stripe Dashboard, vpravo nahoře **?**, **Contact support**; (2) polož čtyři
  otázky: jak a jak rychle se Portfyl dozví o odstoupení, které zákazník uplatní u podpory
  Link (stačí událost `charge.refunded`?); jaká je adresa sídla Link (Sold through Link, LLC)
  pro naše podmínky; zda podle podmínek Managed Payments Link vůči zákazníkovi není
  prodávajícím; na jakém základě předává Link osobní údaje do USA (DPF, nebo standardní
  smluvní doložky); (3) odpověď ulož jako PDF do `docs/compliance/` (název s datem).
- **Má vyjít:** uložená písemná odpověď se všemi čtyřmi body; co chybí, zapiš sem.
- **Stav:**

### [ ] 5.9 Smlouvy o zpracování a výpisy z Data Privacy Framework
- **Proč:** zásady mají u každého dodavatele v USA uvádět konkrétní titul předání (čl. 44–46
  GDPR). Rozsudek T-553/23 Latombe rámec DPF potvrdil, ale běží odvolání C-703/25 P, proto
  je potřeba mít i standardní smluvní doložky jako zálohu.
- **Postup:** pro Stripe, Sentry, Cloudflare, PostHog, Brevo a Google (Firebase, Cloud Run):
  (1) na https://www.dataprivacyframework.gov vyhledej firmu, otevři její záznam a ulož ho
  jako PDF; (2) v administraci služby stáhni podepsanou smlouvu o zpracování (DPA) s
  doložkami; (3) obojí ulož do `docs/compliance/dpa/` (název `<dodavatel>-<datum>.pdf`).
- **Má vyjít:** u každého ze šesti dodavatelů výpis DPF se stavem „Active“ (nebo poznámka,
  že ho nemá) a DPA; seznam s datem zapsaný sem.
- **Stav:**

### [ ] 5.10 Schránka podpory: uchování 1 rok, reklamace, odstoupení a žádosti GDPR 3 roky; evidence žádostí o výmaz
- **Proč:** zásady (čl. 6) slibují, že běžnou komunikaci s podporou smažeme 1 rok po vyřízení a
  reklamace, odstoupení, stížnosti a žádosti podle GDPR držíme 3 roky (čl. 5 odst. 1 písm. e)
  GDPR, omezení uložení; DirectCase odpověď 9.6). Slib platí jen tehdy, když se ve schránce
  opravdu maže. Adresa `support@portfyl.com` není samostatná schránka: je to přeposílací adresa
  Cloudflare Email Routing (viz `deploy/cloudrun.md`), zprávy končí ve tvé vlastní poštovní
  službě, a tam je třeba nastavit pořádek. Zásady také slibují stručnou evidenci žádostí o
  výmaz a námitek (datum, druh, výsledek), bez smazaného e-mailu.
- **Postup:**
  1. Otevři poštovní schránku, do které `support@portfyl.com` přeposílá (v Cloudflare:
     Email → Email Routing → Routes, sloupec „Destination“; nevíš-li, ve své poštovní službě).
  2. Založ dva štítky (v Gmailu) nebo dvě složky (v jiné službě): `Podpora-1rok` a
     `Podpora-3roky`. V Gmailu: vlevo **Vytvořit nový štítek**.
  3. Každou zprávu z podpory po vyřízení zařaď: běžný dotaz do `Podpora-1rok`; reklamaci,
     odstoupení od smlouvy, stížnost a žádost podle GDPR (přístup, výmaz, námitka) do
     `Podpora-3roky`.
  4. Do kalendáře si nastav opakovanou připomínku **jednou za čtvrt roku** („Uklidit schránku
     podpory“). Při ní otevři `Podpora-1rok`, vyhledej starší než rok (v Gmailu do
     vyhledávání napiš `label:Podpora-1rok older_than:1y`), označ všechny a smaž je včetně
     koše. Stejně v `Podpora-3roky` s `older_than:3y`.
  5. Založ tabulku (např. soubor `evidence-zadosti.csv` mimo repozitář) se sloupci: datum,
     druh žádosti (výmaz, námitka proti otisku, přístup), výsledek, datum výmazu. Nikdy do ní
     nepiš smazaný e-mail ani otisk. Při každé žádosti o výmaz nebo námitce přidej řádek.
- **Má vyjít:** ve schránce jsou oba štítky nebo složky, v kalendáři je čtvrtletní připomínka,
  po prvním úklidu nezůstala žádná zpráva podpory starší než rok mimo `Podpora-3roky`, a
  evidence žádostí existuje.
- **Stav:**

---

## 6. Technika

### [x] 6.1 PostgreSQL sada (izolace tenantů)
- **Postup:** spusť Docker Desktop →
  `docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait` →
  `cd backend` → `python -m pytest tests/postgres/ -v`.
- **Má vyjít:** všechno zelené. Je to go/no-go brána pro betu.
- **Stav:** 2026-12-11, Claude: OK. PostgreSQL 16 v Dockeru, `python -m pytest tests/postgres/ -q`: 592 passed, 0 failed (jen DeprecationWarning), `main` @ 9ab4bec. Stejně prošly joby CI „PostgreSQL/RLS integration suite“ na Pythonu 3.12 i 3.14.

### [x] 6.2 Rychlé testy a buildy
- **Postup:** `cd backend` → `python -m pytest tests/ -q --ignore=tests/postgres`;
  `cd frontend` → `npm test`, `npm run test:cloud`, `npm run build`,
  `npm run build:cloud`; z kořene repozitáře
  `python scripts/build_obsidian_architecture.py --verify`.
- **Má vyjít:** všechno projde a poslední příkaz napíše „architecture graph is up to
  date“.
- **Stav:** 2026-12-11, Claude: OK na `main` @ 9ab4bec. `npm test` 2577 passed (6 skipped), `npm run test:cloud` 2582 passed, `npm run build` i `npm run build:cloud` bez chyby, `python scripts/build_obsidian_architecture.py --verify` hlásí „architecture graph is up to date“. Rychlá backend sada prošla v CI na Pythonu 3.12 i 3.14 (běh 48878871502, všech 9 jobů zelených).

### [ ] 6.3 Zapnutí plateb v produkci
- **Předpoklad:** oddíly 1–5 a body 6.1–6.2 jsou odškrtnuté.
- **Postup:** podle `deploy/cloudrun.md`, oddíl „Stripe Managed Payments“ (ostré
  klíče, ceny, webhook, `PORTFYL_BILLING_ENABLED=1`); migrace před deployem.
- **Má vyjít:** první skutečná objednávka (tvou kartou, nejnižší tarif) projde body
  2.1, 2.3 a 3.1; po odstoupení dostaneš zpět celou zaplacenou částku.
- **Stav:**

### [ ] 6.4 `SENTRY_DSN` na Cloud Run
- **Proč:** bez `SENTRY_DSN` je hlášení chyb backendu vypnuté (`backend/error_monitoring.py`
  je bez něj no-op), takže neošetřené výjimky v produkci nikdo nevidí. 2026-12-13 se při kontrole
  produkční služby (read-only) ukázalo, že proměnná není nastavená.
- **Postup:**
  1. Ve Sentry založ projekt pro backend (Python/FastAPI) a zkopíruj DSN.
  2. Nastav ho službě `portfyl` (viz `deploy/cloudrun.md`, „Optional: `--set-env-vars=SENTRY_DSN=…`“;
     raději přes Secret Manager než jako prostou proměnnou).
  3. Po nasazení vyvolej zkušební chybu (např. adresa, která vrací 500, nebo Sentry
     „test event“) a otevři projekt ve Sentry.
- **Má vyjít:** ve Sentry se objeví událost s prostředím `cloud`, bez těl požadavků a bez
  osobních údajů (`send_default_pii=False`).
- **Stav:** 2026-12-13, Claude (Cloud Run, read-only): `SENTRY_DSN` NENÍ nastavené. Čeká na majitele
  (účet ve Sentry).
  2026-12-17, majitel a Claude: projekt `portfyl-backend` (region EU, jen Error monitoring) založen, DSN v Secret Manageru `portfyl-sentry-dsn`, běhový účet má `secretAccessor`, služba `portfyl` má `SENTRY_DSN` z tajemství (revize `portfyl-00048-ckr`, `/livez` 200, v logu revize žádné chyby). Zkušební událost z PC (prostředí `cloud-test`) Sentry přijal a vrátil id události; v Sentry Issues se zobrazila (potvrzeno majitelem 2026-12-17, issue „Portfyl Sentry test“, 1 událost). ZBÝVÁ: událost s prostředím `cloud` z ostré služby (přijde s první skutečnou chybou; zkušební adresa neexistuje) a ověřit, že v ní nejsou těla požadavků ani osobní údaje. Frontendové Sentry (`VITE_SENTRY_DSN`) zůstává vypnuté.

### [ ] 6.5 Stripe sandbox webhook míří na produkci, která ho odmítá
- **Proč:** v sandboxu je endpoint `https://app.portfyl.com/api/billing/webhook`. Dokud je
  `PORTFYL_BILLING_ENABLED` vypnuté, produkce odpovídá 503 a Stripe po opakovaných neúspěších
  endpoint sám vypne (a pošle e-mail). Po zapnutí plateb by pak webhook nechodil.
- **Postup:**
  1. Stripe Dashboard (sandbox) → Developers → Webhooks → endpoint pro `app.portfyl.com`.
  2. Rozhodni: **buď** ho do spuštění plateb vypni (Disable) a před zapnutím znovu zapni,
     **nebo** ho nech zapnutý a před zapnutím plateb zkontroluj, že je „Enabled“ a poslední
     doručení je 200.
  3. Před zapnutím plateb v ostrém režimu vytvoř totéž pro ostrý endpoint a `whsec_…`
     ulož podle `deploy/cloudrun.md`, „Stripe Managed Payments“.
- **Má vyjít:** v den zapnutí plateb je endpoint Enabled a „Recent deliveries“ ukazuje 200.
- **Stav:** 2026-12-13, Claude (Stripe CLI, read-only): endpoint dostává 503 (billing je vypnutý),
  zatím je zapnutý. Čeká na rozhodnutí majitele (vypnout do spuštění, nebo před zapnutím hlídat).

### [ ] 6.6 Souhrn portfolia s jedním tickerem nepadá na 500
- **Proč:** portfolio s právě jednou akcií shodilo načtení Dashboardu (HTTP 500). Oprava je
  na větvi `fix/single-ticker-closes` (commit `47a82b3`); ověřená lokálně i proti živému Yahoo,
  v produkci zatím ne.
- **Postup:** po nasazení opravy otevři účet s portfoliem, které má přesně jednu akcii
  (např. jen AAPL), a otevři Dashboard. V Cloud Logging hledej `500` na `/api/portfolio/summary`.
- **Má vyjít:** Dashboard se načte, souhrn ukáže hodnotu; v logu žádné 500.
- **Stav:**


## 7. Data, výkon a provoz (W4, 2026-12-08)

### [x] 7.1 Migrace 0035 (nové sloupce `_num`) na Neon
- **Proč:** přidává 36 prázdných sloupců vedle peněz; ostrou databázi nejde otestovat
  lokálně a chyba by zablokovala tabulku `transactions`.
- **Postup:** (1) před nasazením služby spusť migrační Job (`deploy/run-migrations.ps1`);
  (2) v Neon konzoli: `SELECT count(*) FROM information_schema.columns WHERE
  table_name='transactions' AND column_name LIKE '%\_num';` a
  `SELECT version_num FROM alembic_version;`.
- **Má vyjít:** první dotaz vrátí 5, `alembic_version` je `0035_money_numeric_shadow`,
  migrace doběhla do pár sekund a aplikace za běhu nehlásila chyby.
- **Stav:** 2026-12-11, Claude (read-only SQL): OK. `information_schema` hlásí 5 sloupců `%_num` v `transactions`, `alembic_version` je teď `0036_w10_notifications_feedback` (0035 prošla dřív, migrační Job `portfyl-migrate` doběhl i při nasazení 2026-12-11, revize `portfyl-00042-zth`).

### [x] 7.2 Doplnění starých řádků (backfill) a kontrola shody
- **Proč:** řádky vzniklé před nasazením mají nové sloupce prázdné; než se začnou číst
  (vlna 2), musí být všude stejné jako staré, jinak by uživatelé viděli jiná čísla.
- **Postup:** po nasazení služby spusť jednorázový Cloud Run Job s migračním
  `DATABASE_URL` a příkazem `python manage_money_numeric.py backfill`; až poběží jen
  nová revize, spusť ho znovu; potom `python manage_money_numeric.py check`.
  Podrobně `docs/operations/money-numeric-migration.md`.
- **Má vyjít:** při druhém backfillu je u každé tabulky `0 rows updated`; `check` vypíše
  `OK: every shadow column agrees with its Float column` a skončí kódem 0. Jakýkoli řádek
  `MISMATCH` znamená, že vlnu 2 nenasazovat. Zapiš si dobu běhu na ostrých datech.
- **Stav:** 2026-12-09 večer + 2026-12-11, Claude (logy Cloud Run Jobu `portfyl-money-numeric`): OK. První backfill `transactions: 1583 rows updated` (celý běh asi 45 s), druhý `0 rows updated` u všech tabulek, `check` vypsal `OK: every shadow column agrees with its Float column` a skončil kódem 0. Read-only SQL 2026-12-11: z 1583 transakcí žádná s prázdným `price_num` ani `fx_to_czk_num`.

### [x] 7.3 Nový zápis plní oba sloupce
- **Proč:** ověří, že se nové sloupce plní i při běžné práci a při hodinovém doplňování kurzů.
- **Postup:** (1) v aplikaci přidej ručně transakci v USD; (2) v Neon konzoli
  `SELECT price, price_num, fx_to_czk, fx_to_czk_num FROM transactions ORDER BY id DESC
  LIMIT 1;`.
- **Má vyjít:** dvojice hodnot se shodují (`price_num` má 10 desetinných míst,
  `fx_to_czk_num` 12).
- **Stav:** 2026-12-11, majitel přidal ručně nákup AAPL, 1 ks, 100 USD; Claude (read-only SQL): OK. Řádek `id` 2578: `price` 100.0 a `price_num` 100.0000000000 (10 desetinných míst), `fx_to_czk` 22.69569969177246 a `fx_to_czk_num` 22.695699691772 (12 desetinných míst), `shares_num` 1.0000000000. Aplikace běžela na revizi `portfyl-00043-28f`.

### [x] 7.4 Denní kontrola součtů: zapnutí v cloudu
- **Proč:** ztracený nebo zdvojený řádek z importu poznáme dřív než uživatel; bez zapnutí
  nic nehlídá (výchozí stav je vypnuto, aby nasazení nezpůsobilo degradovaný `/health`).
- **Postup:** (1) po nasazení vytvoř v Cloud Scheduler job `portfyl-consistency-check`
  (příkaz v `deploy/cloudrun.md`, „Daily consistency check“); (2) `gcloud run services
  update $SERVICE --region=$REGION --update-env-vars=PORTFYL_CONSISTENCY_CHECK=1`;
  (3) `gcloud scheduler jobs run portfyl-consistency-check --location=$REGION`;
  (4) otevři `/health`.
- **Má vyjít:** job vrátí `{"job":"consistency_check","events":N}`; v `/health` je
  `consistency_check` v pořádku s čerstvým `last_success_at`.
- **Stav:** 2026-12-11, Claude: OK. Scheduler job `portfyl-consistency-check` (37 5 * * *) je ENABLED, `PORTFYL_CONSISTENCY_CHECK=1` je v produkční službě, `POST /internal/jobs/consistency_check` vrátil 200 dne 2026-12-10 i 2026-12-11 v 05:37. `/health` jsem neviděl (za Cloudflare Access), čerstvost `last_success_at` tedy ověř ručně.

### [ ] 7.5 První nálezy kontroly součtů a ladění tolerance
- **Proč:** hotovost z Trading 212 může obsahovat „pies“ nebo rezervace a legitimně se lišit
  od ledgeru (falešné poplachy).
- **Postup:** v Cloud Run logu najdi `consistency_check_mismatch`; u každého nálezu
  zkontroluj tentýž workspace; jsou-li nálezy jen kolem hotovosti, uvolni
  `CASH_TOLERANCE_REL` v `backend/consistency_check.py`. Log-based alert je už definovaný
  v repozitáři: dvě politiky „Portfyl consistency check mismatch“ a „Portfyl consistency
  check failed“ v `deploy/monitoring-policies.json` a plán jobu `consistency_check`
  v `deploy/operations.json`. V cloudu je ještě nutné politiky nasadit: v každé
  nahraď `__NOTIFICATION_CHANNEL__` názvem svého notifikačního kanálu a každou pošli do
  Cloud Monitoring (např. `gcloud alpha monitoring policies create
  --policy-from-file=<upravený soubor jedné politiky>`; postup viz
  `docs/operations/scheduler-monitoring.md` a „Daily consistency check“ v
  `deploy/cloudrun.md`). Do ticketů nikdy nekopíruj syrová data portfolia, jen id
  workspace a počty.
- **Má vyjít:** nálezy odpovídají skutečným chybám v datech, nebo je tolerance upravená
  a opakovaný běh je čistý; obě politiky jsou v Cloud Monitoring zapnuté
  (`gcloud alpha monitoring policies list --filter='displayName:"consistency check"'`).
- **Stav:** 2026-12-11, Claude (read-only, po doinstalování `gcloud alpha`): NEHOTOVO. V `portfyl-prod-f6shqb` jsou 4 politiky (repeated HTTP server errors, unavailable or dependency degraded, scheduler execution error, T212 history import blocked) a kanál „Portfyl operator e-mail“. Politiky „Portfyl consistency check mismatch“ a „Portfyl consistency check failed“ tam NEJSOU, je potřeba je nasadit z `deploy/monitoring-policies.json`. Log `consistency_check_mismatch` se zatím neprověřoval.
  2026-12-11 později, Claude (na pokyn majitele): obě politiky vytvořeny v Cloud Monitoringu s kanálem „Portfyl operator e-mail“ a zapnuté: „Portfyl consistency check mismatch“ (`alertPolicies/13757098815312250980`) a „Portfyl consistency check failed“ (`alertPolicies/6013050131732046053`). Definice v `deploy/monitoring-policies.json` byla neplatná (`\S+` v extraktoru štítku, Monitoring ji odmítl), opraveno na `[^ ]+` (stejná chyba byla i u politiky „billing sync quarantined“). Log prověřen (Claude, read-only): za 8 dní jsou jen tři běhy jobu (2026-12-09 18:07 ruční, 2026-12-10 05:37, 2026-12-11 05:37), všechny `POST /internal/jobs/consistency_check` 200 OK, žádný řádek `consistency_check_mismatch` ani `consistency_check_failed` (za posledních 48 h jsem hledal i samostatně). Cloud Logging u širších dotazů občas vrací chybu 500, nález by ale mezi vrácenými řádky byl. Falešné poplachy tedy zatím nejsou, ladění tolerance `CASH_TOLERANCE_REL` se neřeší; vrať se k tomu, až kontrola poběží u více uživatelů s brokerem. ZBÝVÁ vytvořit zbylé dvě politiky z téhož souboru (billing sync quarantined, Stripe webhook rejected) před zapnutím plateb.
  2026-12-13, Claude (produkce, read-only): stále NEHOTOVO. Potvrzeno, že v Cloud Monitoringu chybí dvě politiky z `deploy/monitoring-policies.json`: „billing sync quarantined“ a „Stripe webhook rejected“. Zbývá je vytvořit s kanálem „Portfyl operator e-mail“ (příkaz je v záznamu z 2026-12-11) před zapnutím plateb. Politiky „consistency check mismatch“ a „failed“ existují.
  2026-12-17, majitel (podle návodu Claude): vytvořena politika „Portfyl billing sync quarantined“ s kanálem „Portfyl operator e-mail“; `gcloud alpha monitoring policies list` ukazuje 7 politik, všechny `enabled True`. Test doručení e-mailu z kanálu (tlačítko „Send test notification“) zatím neproveden. ZBÝVÁ jen „Stripe webhook rejected“: vytvořit až po CHECK.md 6.5 a nejpozději před zapnutím plateb (dokud je billing vypnutý, webhook odpovídá 503 a politika by hned posílala e-maily).

### [x] 7.6 Oprava heartbeatu `billing_reconcile`
- **Proč:** endpoint dosud padal na „Unknown recurring job“ a 26h heartbeat v `/health`
  se nikdy nezapsal.
- **Postup:** po nasazení `gcloud scheduler jobs run portfyl-billing-reconcile
  --location=$REGION`, pak `/health`.
- **Má vyjít:** job vrátí 200 a `billing_reconcile` má čerstvé `last_success_at`.
- **Stav:** 2026-12-11, Claude: OK. `portfyl-billing-reconcile` (43 4 * * *) běží denně, v logu `billing_reconcile pass: 1 event(s)` a `POST /internal/jobs/billing_reconcile 200 OK` v 04:43. Zbývá jen pohled na `/health` (za Access).

### [ ] 7.7 Import se nezasekne na pomalém Yahoo; kurzy se doplní samy
- **Proč:** při pomalém Yahoo nesmí import držet spojení ani zámek pracovního prostoru;
  řádky bez kurzu se mají doplnit hodinovým jobem.
- **Postup:** (1) na stagingu nebo lokálně nastav `PORTFYL_IMPORT_FX_BUDGET_SECONDS=1`;
  (2) importuj soubor s transakcemi v USD bez kurzu a potvrď import; (3) spusť job
  `broker_backfill`; (4) `SELECT count(*) FROM transactions WHERE fx_to_czk IS NULL AND
  currency <> 'CZK'`; (5) znovu otevři Import.
- **Má vyjít:** import skončí do pár sekund, odpověď má `fx_pending` větší než 0 a tlačítko
  Zpět je dostupné; po jobu počet klesne na 0 (nebo na řádky, které Yahoo nezná) a Zpět
  pořád platí.
- **Stav:**

### [ ] 7.8 Limit placených API na pracovní prostor
- **Proč:** jeden uživatel nesmí vyčerpat sdílenou kvótu placeného API.
- **Postup:** (1) na stagingu `PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI=1`; (2) importuj Degiro
  soubor s více než 10 ISIN; (3) druhý uživatel (jiný workspace) zkusí import.
- **Má vyjít:** první dostane chybu „Your workspace reached its daily limit…“, druhý projde;
  v logu je `provider=openfigi workspace=… daily workspace budget reached`.
- **Stav:**

### [ ] 7.9 Dlouhé seznamy se nezkrátí
- **Proč:** seznamy mají strop a UI musí donačíst zbytek.
- **Postup:** v síťovém panelu prohlížeče otevři Cash nebo Alerts u účtu s mnoha záznamy
  (nebo lokálně sniž `*_LIST_MAX`) a najdi hlavičku `X-Total-Count`.
- **Má vyjít:** hlavička je v odpovědi a UI ukazuje všechny záznamy.
- **Stav:**

### [ ] 7.10 Migrace 0037 (CHECK na konečná čísla v `transactions`) na Neonu před dalším nasazením
- **Proč:** migrace `0037_transactions_finite_numbers` přidá `ck_transactions_finite_numbers`, který
  databázi zakáže NaN a nekonečno v `shares`, `price`, `amount`, `cash_amount`, `fx_to_czk`. Kód
  v `main` už `EXPECTED_ALEMBIC_HEAD = 0037_...` očekává, takže služba po nasazení bez migrace
  při startu odmítne naběhnout. Migrace jde nejdřív `NOT VALID` (jen krátký zámek) a potom se
  validuje ve vlastní transakci (čtení i zápisy dál běží); kdyby validace našla špatný řádek,
  migrace selže, verze zůstane 0036 a constraint chrání nové zápisy. Produkce měla 2026-12-13
  0 takových řádků. Lokálně migrace neběžela proti ostré databázi.
- **Postup:** (1) **před** nasazením služby spusť migrační Job `deploy/run-migrations.ps1`
  (migrační údaje, ne runtime); (2) v Neon SQL editoru `SELECT version_num FROM alembic_version;`;
  (3) `SELECT conname, convalidated FROM pg_constraint WHERE conname = 'ck_transactions_finite_numbers';`;
  (4) teprve potom nasaď službu; (5) kdyby migrace selhala na validaci, spusť dotaz z přílohy A
  plánu `docs/superpowers/plans/2026-10-14-portfyl-code-review-fixes.md`, špatné řádky oprav a Job
  spusť znovu (krok 1 je idempotentní).
- **Má vyjít:** `0037_transactions_finite_numbers`; dotaz na constraint vrátí jeden řádek
  s `convalidated = true`; po nasazení aplikace nehlásí chyby a import i ruční přidání transakce
  fungují.
- **Stav:** 2026-12-17, Claude: migrační Job `portfyl-migrate` (execution `portfyl-migrate-q9b8m`) skončil úspěšně a potom se nasadila revize `portfyl-00047-p7h`, která naběhla (kontrola hlavy Alembicu při startu prošla, `/livez` 200, v logu revize žádné chyby). Nezkoušeno: dotaz na `convalidated = true` v Neon SQL editoru a ruční import i přidání transakce.

### [ ] 7.11 Záloha databáze mimo Neon (denní `pg_dump`), před veřejným spuštěním
- **Proč:** dnes je jediná záloha Neon point-in-time restore s oknem 6 hodin (plán Free; Protected branches a delší okno
  jsou až od plánu Launch). Chybu v datech zjištěnou později než za 6 hodin nebo ztrátu celého Neon projektu pak nejde
  vrátit. Majitel 2026-12-17 rozhodl: pro uzavřenou betu to stačí, kopii mimo Neon postavit **před veřejným spuštěním**
  (plán `2026-12-06-portfyl-erasure-backups.md`, roadmapa položky 38 až 40). Slib v zásadách ochrany osobních údajů
  (čl. 6) a v dialogu mazání účtu je „ze záloh nejpozději do 7 dní“, takže kopie mimo Neon smí žít nejvýše 7 dní.
- **Postup:** (podrobně `docs/operations/offsite-backup.md`)
  1. V PowerShellu v kořeni repa nejdřív nanečisto (nic nezmění, jen vypíše 10 kroků):
     `$env:CLOUDSDK_ACTIVE_CONFIG_NAME='newgcp'; .\deploy\setup-offsite-backup.ps1 -ProjectId portfyl-prod-f6shqb -WhatIf`
  2. Naostro tentýž příkaz bez `-WhatIf`. Skript založí servisní účet, privátní bucket v EU, úlohu a denní spouštění
     (04:05 UTC). Nejdřív jednou zálohuje ručně; když něco nesedí, zastaví se a nic nenaplánuje.
  3. Google Cloud Console, Cloud Storage, bucket `portfyl-prod-f6shqb-portfyl-offsite-backup`: Lifecycle má jediné pravidlo
     Delete po 6 dnech, **soft delete je vypnuté**, veřejný přístup zakázaný, uvnitř je dnešní soubor `portfyl-….dump`.
  4. Přidat alert „Portfyl off-site backup failed“ z `deploy/monitoring-policies.json` (stejně jako v 7.5) a jednou ho
     vyzkoušet úmyslně rozbitým během.
  5. Zkušební obnova staženého souboru do jednorázové databáze a `reapply-erasures` podle návodu výše.
  6. Po 7 dnech zkontrolovat, že nejstarší soubor má méně než 7 dní. Potom říct Claudovi, ať v
     `docs/compliance/data-processing-inventory.md` zálohu přepne na aktivní.
- **Má vyjít:** v bucketu je každý den nový soubor, soubory starší než 7 dní zmizí samy, zkušební obnova se povede
  a smazaný účet se po obnově znovu neobjeví.
- **Stav:** 2026-12-19, Claude: skript a návod HOTOVÉ, v cloudu NENÍ NIC založeno. V Dockeru na PostgreSQL 18 prošlo 24 testů (záloha, obnova do druhé databáze, špatná role, chybějící tabulka, promazání starých souborů). Běh v Cloud Run, připojení bucketu a obnova skutečného dumpu z Neonu ověřené nejsou.

### [ ] 7.12 První načtení Dashboardu po nečinnosti (oprava 2026-12-18)
- **Proč:** první načtení trvalo v produkci asi 20 s, protože se historie cen stahovala z Yahoo skoro
  po jednom titulu. Oprava je změřená jen na vývojovém počítači; rychlost na Cloud Run se dá ověřit
  až po nasazení.
- **Postup:**
  1. Po nasazení nové revize počkej aspoň 10 minut, aby vypršely ceny v paměti.
  2. Přihlas se do aplikace a otevři Dashboard s portfoliem, které má víc titulů.
  3. V Google Cloud Console otevři Cloud Run → `portfyl` → Logs a vyhledej `/api/portfolio/performance`.
     U prvního dotazu po přihlášení si přečti dobu odpovědi (latency). Totéž udělej pro
     `/api/portfolio/summary`.
  4. Na Dashboardu zkontroluj, že nechybí žádná cena a hodnota portfolia odpovídá brokerovi.
- **Má vyjít:** oba dotazy do 10 s (dřív 19 až 28 s), žádný titul bez ceny. Když vyjde víc než 10 s
  nebo ceny chybí, položku neodškrtávej a pošli časy Claudovi.
- **Stav:** 2026-12-19, Claude (logy Cloud Run, jen čtení): ZATÍM NEZMĚŘENO. Nasazená revize `portfyl-00050-tgr` s opravou od nasazení neobsloužila žádné načtení Dashboardu. Pro srovnání předchozí revize `portfyl-00049-jcm` 2026-12-18: výkon 21,7 s, souhrn 21,0 s. Stačí, když se majitel přihlásí a otevře Dashboard; časy pak z logu přečte Claude.

## 8. Platby: dunning, pozastavení, důvod zrušení, ceník (W6, 2026-12-10)

Kód W6 byl z velké části hotový už 6. 12. (odstoupení 3.1–3.8). Tady je to, co jde
dokázat jen ve Stripe test režimu nebo okem. Platby zůstávají vypnuté.

### [ ] 8.1 Dunning a SCA u obnovy (roadmapa 127, 128)
- **Proč:** karta se u měsíční obnovy může zeptat na 3-D Secure nebo selhat; zákazník musí
  dostat e-mail i upozornění v aplikaci, jinak přijde o placené funkce bez vysvětlení. Bez
  zapnutého nastavení ve Stripe platba tiše selže.
- **Postup:**
  1. Stripe Dashboard v test režimu: Settings → Billing → Subscriptions and emails. Zapni
     „Send emails when card payments require 3D Secure“ a nastav Smart Retries.
  2. V lokální cloud edici (viz 1.1) si předplať Investor testovací kartou
     `4000 0025 0000 3155`.
  3. V test clocks posuň čas za konec měsíce.
  4. Ve Stripi otevři fakturu. V aplikaci otevři Tarify.
  5. Zaplať fakturu přes odkaz ve Stripe e-mailu.
  6. V DB: `SELECT status, past_due_notified_at FROM subscriptions;`
- **Má vyjít:** po kroku 3 přijde Stripe e-mail s ověřovacím odkazem a jeden e-mail od
  Portfylu „payment_failed“ (druhý se neposílá, ani když čas posuneš znovu).
  `GET /api/billing/status` vrací `"past_due": true` a v aplikaci je banner, který jde
  zavřít jen do konce session. Po kroku 5 je `past_due` false, banner zmizí a
  `past_due_notified_at` je prázdné. Při dalším selhání přijde nový e-mail.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod) + Stripe test clock: ČÁSTEČNĚ. OK: s kartou `pm_card_chargeCustomerFail` jako výchozí se po posunu hodin o období + 1 den přijaly události (`invoice.payment_failed` …), lokálně `subscriptions.status = past_due`, `grace_ends_at` = 14 dní (27. 12. 2026), `GET /api/billing/status` má `past_due: true`, `in_grace: true`, plán zůstává Investor po dobu odkladu; po dalším posunu a opakovaných pokusech Stripe zůstal řádek beze změny; po zaplacení faktury (`stripe invoices pay` s novou kartou, ta musí být zadaná výslovně) je `status = active`, `grace_ends_at` a `past_due_notified_at` prázdné a `past_due` je false. NEOVĚŘENO (bez Brevo): e-mail „payment_failed“ (`past_due_notified_at` zůstalo prázdné, protože odeslání lokálně není k dispozici; „žádný druhý e-mail“ šlo ověřit jen s ručně nastaveným příznakem) a Stripe e-mail s ověřovacím odkazem 3-D Secure (zkoušela se selhávající karta, ne SCA karta `4000 0025 0000 3155`, takže část SCA zůstává neověřená). Poznámka: aby se událost předplatného napojila na pracovní prostor, musí být `workspace` v metadatech **předplatného**, ne zákazníka, a musí existovat řádek `billing_customers`.
  2026-12-13 večer, Claude (Stripe sandbox, 3DS karta): ČÁSTEČNĚ, SCA část ověřena. Test clock + zákazník + předplatné Investor s kartou `pm_card_visa` (první platba prošla; varianta „SCA už u první platby“ se nezkoušela), pak výchozí karta `pm_card_threeDSecure2Required` (4000 0025 0000 3220, vyžaduje ověření při každé platbě; v postupu uvedená 3155 se ověřuje jen při založení a mimo ně platí off-session bez ověření, proto pro test obnovy je lepší 3220). Po posunu hodin o období + 1 den: faktura `open` (amount_due 599, bez dalšího pokusu), PaymentIntent `requires_action` (`next_action.type = use_stripe_sdk`), předplatné Stripe `past_due` (ne `incomplete`, to je jen u první faktury). Webhooky, všechny `processed`, 0 chyb: `invoice.created`, `customer.subscription.updated`, `invoice.updated`, `invoice.finalized`, `invoice.payment_failed`, `invoice.payment_action_required`, `customer.subscription.updated`. Lokálně `subscriptions.status = past_due`, `grace_ends_at` +14 dní, `GET /api/billing/status` má `past_due: true`, `in_grace: true`, plán Investor; banner `PastDueBanner` se podle kódu zobrazí (UI nefotografováno). `past_due_notified_at` zůstalo PRÁZDNÉ, protože lokálně není nastavené Brevo (odeslání vrací False, příznak se nastaví jen po odeslání). Zaplacení: `stripe invoices pay` s nově přiděleným `pm_card_visa` (musí být předtím připojený k zákazníkovi) vedlo k `invoice.paid` + `invoice.payment_succeeded`, `status = active`, `grace_ends_at` prázdné, `past_due: false`, `past_due_notified_at` prázdné. Pozorování: Stripe posílá `invoice.payment_failed` i u čekajícího ověření (SCA), takže by Portfyl poslal i e-mail „payment_failed“ (text „platba selhala“) vedle Stripe e-mailu s ověřovacím odkazem; banner a e-mail nabízejí „aktualizovat platební metodu“, ne „ověřit platbu“. NEOVĚŘENO (nejde bez Brevo a poštovní schránky): Stripe e-mail s odkazem na 3-D Secure (záleží na nastavení „Send emails when card payments require 3D Secure“ v Dashboardu), e-mail „payment_failed“ od Portfylu a že druhý nepřijde, skutečné ověření v prohlížeči na stránce faktury. Proto nechat nezaškrtnuté.

### [x] 8.2 Pozastavené předplatné a refund bez zrušení (roadmapa 133)
- **Proč:** Portfyl reaguje jen na stav předplatného. Pozastavení nebo ruční refund ve
  Stripi nesmí nechat zákazníka na placeném tarifu zdarma ani ho omylem smazat.
- **Postup:**
  1. U testovacího předplatného ve Stripe Dashboardu zvol „Pause payment collection“.
  2. Po příchodu webhooku otevři Tarify a zkontroluj `GET /api/billing/status`.
  3. Pokračuj v placení („Resume subscription“).
  4. Ve Stripi udělej částečný refund jedné platby, předplatné nerušit.
- **Má vyjít** (podle rozhodnutí majitele 2026-12-17): po kroku 1 je ve Stripi u předplatného
  nastavené `pause_collection`, předplatné zůstává `active` a workspace **zůstává na placeném
  tarifu** (`subscriptions.status = 'active'`, `past_due: false`); `customer.subscription.paused`
  nepřijde. Po kroku 3 se nic nezmění. Po kroku 4 se v Portfylu také nic nezmění a `stripe_events`
  nemá chybové záznamy. Stav `paused` ve Stripi vzniká jen u konce zkušební doby bez platební
  metody a ten Portfyl dál převádí na Free.
- **Rozhodnutí majitele (2026-12-17):** pozastavení plateb z Dashboardu je jen výjimka provozovatele,
  zákazníkům se nenabízí (v Customer Portalu je vypnuté) a Portfyl na `pause_collection` nereaguje.
  Pravidlo: platby ve Stripi nepozastavuji; kdo chce skončit, ruší předplatné. Kdyby se pozastavení
  někdy mělo nabídnout zákazníkům, vrátí se to jako úkol doplnit obsluhu `pause_collection`
  v `billing_sync`.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): NEODPOVÍDÁ očekávání v „Má vyjít“. Ve Stripe Dashboardu „Pause payment collection“ je `pause_collection` (u testu `behavior=void`): předplatné zůstane ve stavu `active`, nepřijde `customer.subscription.paused` a Portfyl na `pause_collection` nijak nereaguje (v backendu žádná obsluha). Pracovní prostor tedy zůstane na placeném tarifu a `subscriptions.status` je `active`, ne `paused`/Free. Obnovení (`pause_collection=` prázdné) a částečný refund bez zrušení (nic se v Portfylu nezmění, `stripe_events` bez chyb) odpovídají očekávání. Stav `paused` ve Stripe vzniká jen u konce zkušební doby bez platební metody. Je to OTEVŘENÉ ROZHODNUTÍ MAJITELE, viz poznámka u položky; pravidlo produktu se nezměnilo. 2026-12-17, majitel: rozhodnuto přijmout chování popsané výše, očekávaný výsledek přepsán a položka odškrtnuta; výsledek testu z 2026-12-13 s ním souhlasí.

### [x] 8.3 Důvod zrušení (roadmapa 190)
- **Proč:** jedna nepovinná otázka při rušení; kód důvodu se ukládá bez volného textu
  kvůli osobním údajům (komentář jde jen do Stripe, max 500 znaků).
- **Postup:**
  1. Na Tarifech klikni na „Zrušit předplatné“, vyber důvod, napiš krátký komentář a potvrď.
  2. Zopakuj bez výběru důvodu (přeskoč).
  3. `SELECT metadata FROM audit_logs WHERE action = 'billing.cancellation.requested' ORDER BY created_at DESC LIMIT 2;`
- **Má vyjít:** předplatné má `cancel_at_period_end`. Ve Stripi je v detailu předplatného
  zrušení s důvodem (`cancellation_details`). V `audit_logs` je `reason` jako kód (nebo
  `skipped`) a `has_comment`, text komentáře tam není.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Zrušení ke konci období s důvodem a komentářem i bez důvodu: předplatné má `cancel_at_period_end`, komentář je jen ve Stripe (`cancellation_details`), v `audit_logs.billing.cancellation.requested` je kód důvodu (nebo `skipped`) a `has_comment`, text komentáře tam není.

### [ ] 8.4 Odstoupení: refund proti Stripe a výsledek zapsat do dokumentace (roadmapa 111, 130)
- **Proč:** doplňuje 3.1 a 3.2. Pokud Stripe Managed Payments odmítne
  `DELETE /v1/subscriptions` nebo `POST /v1/refunds`, odstoupení skončí chybou a vrácení
  peněz musí udělat majitel ručně.
- **Postup:** po odstoupení otevři ve Stripe test Dashboardu refund a porovnej částku s
  e-mailem `withdrawal_confirmed`. Pak zkus „Odstoupit“ ještě jednou. Výsledek zapiš do
  tabulky v `deploy/cloudrun.md` (řádky 128, 130, 133, 190 jsou tam „not run“).
- **Má vyjít:** částka refundu je přesně **celá zaplacená cena** (od 2026-12-08 se žádná poměrná část
  neodečítá), včetně DPH, bez druhého refundu. Opakovaný pokus vrátí 409 `withdrawal_already_done`. Když Stripe
  odmítne, vrátí 503 `subscription_refund_failed` nebo `subscription_cancel_failed`, audit
  `billing.withdrawal.requested` zůstane a `.completed` ne; majitel pak vrátí peníze a
  zruší předplatné ručně a zákazníkovi to potvrdí e-mailem.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): BLOKOVÁNO oprávněním klíče (Refunds, 403 `more_permissions_required`, viz 1.2). Aplikace vrátila 503 `subscription_refund_failed`, audit `.requested` bez `.completed` a nic nezměnila (to je očekávané chování při odmítnutí Stripem). Neověřeno: částka refundu proti e-mailu a opakovaný pokus (409). Po opravě klíče zopakovat a výsledek zapsat do tabulky v `deploy/cloudrun.md`.
  2026-12-13 odpoledne, Claude (Stripe sandbox, klíč s Refunds, lokální cloud edice): OK kromě e-mailu. Refund proti Stripe: celá zaplacená cena, bez druhého refundu (uživatel `a`: 599 EUR `re_3UmAl6DkvgExbOX41brwBFL4`, DPH 104 v ceně vrácena v rámci 599; viz 3.1, 3.2). Opakovaný pokus: 409 `withdrawal_already_done`. Dřívější ranní výsledek (403 `more_permissions_required` ze Stripe, aplikace 503 `subscription_refund_failed`, audit `.requested` bez `.completed`, nic se nezměnilo) potvrdil chování při odmítnutí. Do tabulky v `deploy/cloudrun.md` (řádek „Withdrawal refund (item 130)“) zapsáno. NEOVĚŘENO: porovnání s e-mailem `withdrawal_confirmed` (lokálně není Brevo); řádky 128, 133, 190 tabulky jsou jiné zkoušky a zůstaly „not run“.

### [x] 8.5 Banner při neúspěšné platbě v aplikaci (roadmapa 191)
- **Proč:** uživatel se musí včas dozvědět, že platba selhala, jinak přijde o plán.
- **Postup:**
  1. Ve Stripe test mode vytvoř předplatné kartou `4000 0000 0000 0341` (první platba
     projde, obnova selže).
  2. Vyvolej obnovu (Test clock, posun o měsíc) nebo ručně nastav stav na `past_due`.
  3. `GET /api/billing/status` musí mít `past_due: true`.
  4. Otevři aplikaci jako vlastník workspace na šířce 375 px i na desktopu.
- **Má vyjít:** nahoře je banner „Payment failed“ s termínem; „Update payment method“
  otevře Stripe Customer Portal; křížek banner skryje jen do konce session; člen, který
  není vlastník, vidí text bez tlačítka; v local edici banner není.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK pro vlastníka. Po neúspěšné obnově (viz 8.1) je v aplikaci banner „Payment failed“ s termínem na desktopu i na šířce 375 px, křížek ho skryje jen do konce session (`sessionStorage`), „Update payment method“ otevře Stripe Customer Portal (odpověď 200). Neověřeno v tomto průchodu: pohled člena, který není vlastník (text bez tlačítka), a lokální edice bez banneru.
  2026-12-13 večer, Claude (Playwright, lokální cloud edice): doplněno, zbytek OK. Člen, který není vlastník (role `member`, `GET /api/billing/status` má `past_due: true`, `can_manage_billing: false`): banner „Payment failed“ s textem „Your last payment failed. The workspace owner needs to update the payment method by December 27, 2026 to keep the plan.“, tlačítko „Update payment method“ chybí, zůstává jen křížek „Hide payment notice for now“; na 375 px bez horizontálního přetékání. Vlastník stejného workspace vidí text „Update your payment method by …“ a tlačítko „Update payment method“. Stav past_due byl nasimulován v DB (jednorázový uživatel `q`, řádek `subscriptions` se simulovaným `sub_SIMULATED_…`, `grace_ends_at` +14 dní, člen `r` vložen do `memberships`; po zkoušce smazáno), ne skutečným selháním ve Stripe; skutečné selhání vlastníka viz 8.1. Pozn.: aplikace nemá přepínač workspace, člen vidí jako první workspace ten, jehož členství je nejstarší (`/auth/me` řadí podle `created_at`), proto jsem členství zpětně datoval. Lokální edice bez banneru ověřena z kódu, ne během běhu: `frontend/src/editions/local.jsx` `EditionShell()` vrací `null`, banner `PastDueBanner` je jen v `CloudShell.jsx` (`editions/cloud.jsx` `EditionShell = CloudShell`). Snímky: `ui-checks/B-*.png` ve scratchpadu relace.

### [x] 8.6 Ceník: doporučený plán, limity, podmínky, tlačítko objednávky (roadmapa 112, 134)
- **Proč:** EU „button solution“ (tlačítko musí říkat, že objednávka zavazuje k platbě) a
  srozumitelné limity před koupí.
- **Postup:** otevři `/pricing` jako vlastník bez předplatného, na 375 px i na desktopu;
  zaškrtni souhlas se zahájením; projdi karty a odkaz na podmínky.
- **Má vyjít:** karta Investor má štítek „Recommended“ a tenký obrys, aktuální plán silnější;
  každá karta má seznam limitů; nad tlačítkem je cena, obnova a odkaz „Terms of Service“
  (`/terms`); tlačítko říká „Order with obligation to pay“ (česky „Objednat s povinností
  platby“); nic nepřetéká na 375 px. Překlad tlačítka v de, es, fr, it, nl, pl, pt
  zkontroluje rodilý mluvčí.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Karta Investor má štítek „Recommended“, každá karta má limity, nad tlačítkem je cena, obnova a odkaz na podmínky, tlačítko „Objednat s povinností platby“, na 375 px nic nepřetéká. Rodilý mluvčí pro překlad tlačítka v dalších jazycích se hlídá v 5.5.

### [x] 8.7 Downgrade a zrušení: náhled, co přejde do read-only (roadmapa 129)
- **Proč:** uživatel má před snížením plánu vidět, co ztratí.
- **Postup:** ve Stripe test mode předplať Pro, vytvoř víc portfolií nebo alertů, než
  dovoluje Investor; na `/pricing` klikni na přechod na Investor a pak na „Cancel
  subscription“.
- **Má vyjít:** dialog ukáže „No longer available“ a „Becomes read-only“ s počty (použito,
  limit). Při chybě načtení náhledu je hláška a „Try again“, potvrdit jde dál. Nic se
  nezmění, dokud uživatel nepotvrdí.
- **Stav:** 2026-12-13, Claude (lokální cloud edice + Stripe sandbox, metoda viz úvod): OK. Dialog ukáže „No longer available“ / „Becomes read-only“ s počty (Používáno 2, povoleno 1, jen ke čtení 1); nic se nezměnilo do potvrzení.

## 9. CI a okraj sítě (W2, W9, 2026-12-10)

### [x] 9.1 Kontrola mapy architektury v CI (roadmapa 79)
- **Proč:** CI má blokovat změny kódu, u kterých někdo zapomněl přegenerovat
  `docs/architecture/generated/`, jinak mapa zastará.
- **Postup:**
  1. Na GitHubu otevři PR s touto změnou, záložka Actions, workflow CI, job „Architecture
     notes are current“. Ověř, že je zelený.
  2. Na zkušební větvi změň libovolný backendový `.py` soubor (třeba přidej import),
     nepřegeneruj poznámky a pushni.
  3. Zkušební větev smaž.
- **Má vyjít:** v kroku 1 zelený job; v kroku 2 červený job s výpisem
  `architecture graph is out of date` a seznamem souborů.
- **Stav:** 2026-12-11, Claude: OK. Krok 1: job „Architecture notes are current“ je zelený (běh 48878871502 na `main` @ 9ab4bec). Krok 2 se nemusel zkoušet na zkušební větvi, červený výsledek s výpisem `stale: …` a `architecture graph is out of date (8 files)` jsme viděli na ostrém běhu 48877746126. Příčina: generátor řadil `Path` objekty, což na Windows ignoruje velikost písmen a na Linuxu ne, takže se uložené složkové poznámky lišily od těch, které CI sestavilo. Job proto na `main` padal od 2026-12-10 20:33 (od zavedení). Opraveno v commitu 9ab4bec (řazení přes `as_posix()`, přegenerováno 8 poznámek).

### [x] 9.2 Report duplicitního kódu (roadmapa 77, jen měření)
- **Proč:** chceme sledovat, kolik kódu se opakuje, zatím bez blokování buildu.
- **Postup:** v Actions otevři běh CI a job „Duplicate code report (not a gate)“; dole v
  sekci Artifacts stáhni `jscpd-report`, otevři `jscpd-report.json` a najdi
  `statistics.total.percentage`.
- **Má vyjít:** job je zelený nebo žlutý (nezablokuje merge), artefakt existuje a procento
  je blízko lokálních 0,13 %.
- **Stav:** 2026-12-11, Claude: OK. Job „Duplicate code report (not a gate)“ je zelený, artefakt `jscpd-report` se stáhl, `statistics.total.percentage` = 0.13 (7 klonů, 102 duplicitních řádků z 81 470).

### [x] 9.3 Přesměrování HTTP na HTTPS v Cloudflare (roadmapa 173)
- **Proč:** bez něj jde web otevřít přes nešifrované `http://` a vyhledávač může indexovat
  dvě verze adresy.
- **Postup:** (1) Cloudflare, zóna portfyl.com, SSL/TLS, Edge Certificates, zapni „Always
  Use HTTPS“; (2) HSTS zapni až později, když je jisté, že HTTPS běží všude (špatně se
  vrací); (3) `curl -sI http://portfyl.com/`.
- **Má vyjít:** `301` (nebo `308`) s `location: https://portfyl.com/`.
- **Stav:** 2026-12-11, Claude: `curl -sI http://portfyl.com/` → `301`, `location: https://portfyl.com/`
  (přesměrování už funguje, v Cloudflare nic měněno). Dashboard: „Always Use HTTPS“ je zapnuté
  (naposledy změněno před 19 dny). HSTS zatím vypnuté, jak postup říká. OK.

### [x] 9.4 Přesměrování www na apex v Cloudflare (roadmapa 173)
- **Proč:** `www.portfyl.com` a `portfyl.com` jsou pro vyhledávač dva různé weby.
- **Postup:** (1) Cloudflare, DNS: musí existovat záznam `www` (CNAME na portfyl.com) s
  oranžovým obláčkem (Proxied); (2) Rules, Redirect Rules, nové pravidlo „www to apex“;
  (3) Když: Hostname equals `www.portfyl.com`; (4) Pak: Dynamic,
  `concat("https://portfyl.com", http.request.uri.path)`, kód 301, zaškrtnout „Preserve
  query string“; (5) `curl -sI "https://www.portfyl.com/pricing?a=1"`.
- **Má vyjít:** `301` a `location: https://portfyl.com/pricing?a=1` (cesta i dotaz zůstaly).
- **Stav:** 2026-12-11, Claude: ráno NEPROŠLO (`www` bez DNS záznamu). Majitel přidal CNAME `www`
  (Proxied) a pravidlo „www to apex“; Claude v pravidle zaškrtl „Preserve query string“. Ověřeno:
  `https://www.portfyl.com/pricing?a=1` → `301`, `location: https://portfyl.com/pricing?a=1`;
  `http://www.portfyl.com/en/?x=2` → `301` na `https://portfyl.com/en/?x=2`. OK.

### [x] 9.5 Skutečná 404 pro neexistující adresy po nasazení (roadmapa 173)
- **Proč:** dřív web vracel 200 s prázdnou aplikací (měkká 404), vyhledávače pak indexují
  nesmysly.
- **Postup:** po nasazení `curl -sI https://portfyl.com/neexistuje-xyz`, pak
  `curl -sI https://portfyl.com/` a `curl -sI https://portfyl.com/en/`.
- **Má vyjít:** u neexistující cesty `HTTP/2 404` a `x-robots-tag: noindex, nofollow`; u `/`
  a `/en/` `HTTP/2 200`. Aplikace za Cloudflare Access (`/dashboard`) odpoví 302 na
  přihlášení, to je v pořádku.
- **Stav:** 2026-12-11, Claude: OK. `/neexistuje-xyz` → 404 + `x-robots-tag: noindex, nofollow`;
  `/` a `/en/` → 200; `/dashboard` → 302 na Cloudflare Access.

### [x] 9.6 Cache `/assets` je immutable, HTML není (po nasazení)
- **Proč:** hashované soubory se mají cachovat rok, `index.html` a prerenderované stránky
  nikdy, jinak lidé dostanou starou verzi.
- **Postup:** (1) `view-source:https://portfyl.com/` a najdi `/assets/index-XXXX.js`;
  (2) `curl -sI` na tento soubor; (3) `curl -sI https://portfyl.com/`;
  (4) `curl -sI https://portfyl.com/assets/neexistuje-123.js`.
- **Má vyjít:** u 2. `cache-control: public, max-age=31536000, immutable`; u 3. `no-cache`
  a ne `immutable`; u 4. status 404 bez `immutable`. Když Cloudflare hlavičku přepíše,
  zapiš skutečnou hodnotu a zkontroluj zónu Caching, Browser Cache TTL.
- **Stav:** 2026-12-11, Claude: OK. `/assets/index-DBx_qWba.js` → `public, max-age=31536000, immutable`;
  `/` → `no-cache`; `/assets/neexistuje-123.js` → 404 s `max-age=14400` (bez `immutable`; hodnotu
  doplňuje Cloudflare Browser Cache TTL, neškodí).

### [ ] 9.7 Veřejné `/pricing` bez Cloudflare Access (až se zveřejní ceník, roadmapa 177)
- **Proč:** Access dnes přesměrovává anonymy i roboty na přihlášení, stránku nikdo nevidí.
- **Postup:** až ve chvíli, kdy má být ceník veřejný. Přesný postup je v `deploy/cloudrun.md`,
  sekce „Public /pricing on portfyl.com (Cloudflare Access path list)“: uložit si aplikaci
  „Portfyl testing“ pro návrat, smazat jen řádek destinace `portfyl.com/pricing`, žádný
  wildcard ani apex bypass; `curl -sI https://portfyl.com/pricing` bez cookies.
- **Má vyjít:** `200` a `x-robots-tag: noindex, nofollow` (indexovatelné až po přidání do
  `frontend/src/seo/publicPages.js`); `/dashboard`, `/login`, `/api/auth/me`, `/settings`
  dál 302 na Access.
- **Stav:**

### [x] 9.8 JSON-LD bez Offer při vypnutých platbách (po nasazení, roadmapa 175)
- **Proč:** nabídka s cenou ve strukturovaných datech, která nejde koupit, by byla zavádějící.
- **Postup:** `curl -s https://portfyl.com/ | grep -o '"offers"'`, případně Google Rich
  Results Test.
- **Má vyjít:** žádný výskyt `"offers"`; Offer přidat až po zapnutí plateb a zveřejnění
  `/pricing`.
- **Stav:** 2026-12-11, Claude: OK, 0 výskytů `"offers"` na `https://portfyl.com/`.

### [x] 9.9 SEO: Google Search Console a odeslání sitemap (plán SEO, S1)
- **Proč:** bez registrace nevíme, co Google indexuje a na jaké dotazy se stránky zobrazují; plán SEO na tom staví výběr dalších stránek.
- **Postup:** podle `docs/operations/2026-12-14-seo-registrace-vyhledavacu.md`, část Google: doménová vlastnost `portfyl.com` (TXT záznam v Cloudflare), pak `https://portfyl.com/sitemap.xml`.
- **Má vyjít:** vlastnost je ověřená, sitemap má stav „Úspěch“ a zjistila 38 adres (35 obsahových stránek a 3 úvodní; po nasazení nových stránek víc).
- **Stav:** 2026-12-17, vlastník + Claude: OK. Search Console, vlastnost `portfyl.com` (TXT záznam v DNS je); sitemap `https://portfyl.com/sitemap.xml` odeslaná 2026-11-22, poslední čtení 2026-12-15, stav „Úspěšné“, 40 objevených stránek.

### [x] 9.10 SEO: Bing Webmaster Tools (S1)
- **Proč:** Bing a z něj navazující vyhledávače a asistenti berou odsud pokrytí.
- **Postup:** `docs/operations/2026-12-14-seo-registrace-vyhledavacu.md`, část Bing (import z Search Console, až je 9.9 hotová). IndexNow zatím nezapínej (doporučení v návodu).
- **Má vyjít:** web ověřený, sitemap přijatá.
- **Stav:** 2026-12-17, vlastník + Claude: OK. Bing Webmaster Tools, sitemap `https://portfyl.com/sitemap.xml` odeslaná 2026-11-22, poslední procházení 2026-12-13, stav Success, 38 URL, 0 chyb a 0 varování.

### [ ] 9.11 SEO: Seznam Webmaster (S1)
- **Proč:** v git je jen ověřovací značka `seznam-wmt` (commit 6a604f3, na živém webu je); z repozitáře nepoznáš, zda ověření doběhlo a zda je odeslaná sitemap.
- **Postup:** `docs/operations/2026-12-14-seo-registrace-vyhledavacu.md`, část Seznam. Značku nenahrazuj novou.
- **Má vyjít:** `https://portfyl.com/` ověřený, sitemap odeslaná; výsledky zapsané do nového souboru v `docs/operations/` (struktura je na konci návodu).
- **Stav:** 2026-12-17, vlastník + Claude: web `https://portfyl.com/` je ověřený (Webmaster ukazuje přehled: 47 stránek objevených robotem, 3 v indexu). Seznam při opakovaném přidání webu vydal nový kód a starou meta značku neuznal, proto ověření proběhlo souborem `frontend/public/seznam-wmt-fPPmtA91dyf6SK3sdk1z0ajuZWh2iqha.txt` (commit `d70e0ea1`, nasazeno v revizi `portfyl-00047-p7h`). Zbývá: zjistit, jestli je v nástroji odeslaná sitemapa (jinak se čte z `robots.txt`) a zapsat výsledek do nového souboru v `docs/operations/`.

### [ ] 9.12 SEO: stránka „Zdroje dat a soukromí“ před nasazením (S6, CS i EN)
- **Proč:** stránka je zaregistrovaná v `main`, ale tvrdí věci o logování, zálohách a právních textech, které Claude nemůže ověřit v konzolách.
- **Postup:** 1) Google Cloud, Logging, bucket `_Default`: retence 30 dní. 2) Neon, PITR: retence nejvýše 7 dní (stránka říká „zálohy nejpozději do 7 dní“). 3) Ověř, že `/privacy`, `/terms`, `/security` jsou veřejné a nemají hlavičku „NÁVRH – NEZVEŘEJŇOVAT“ (stránka na ně odkazuje jako na závazné znění). 4) Přečti českou (`/zdroje-dat-a-soukromi/`) i anglickou (`/en/data-sources-and-privacy/`) verzi. 5) Po nasazení je projdi v prohlížeči (tabulky, odkaz v patičce) a zkontroluj, že výpadek zdroje dat ukáže poslední cenu, ne nulu.
- **Má vyjít:** všechna čísla na stránce odpovídají skutečnosti; jinak stránku oprav nebo ji nenasazuj.
- **Stav:** 2026-12-14, Claude: nasazeno jako revize portfyl-00046-2xw (main cf2f501), obě stránky vrací 200 a jsou v sitemap (40 adres). Ověřeno: retence bucketu `_Default` je 30 dní (gcloud). ZBÝVÁ: Neon PITR ≤ 7 dní, `/privacy` `/terms` `/security` bez označení návrhu, přečtení obou verzí, kontrola vzhledu v prohlížeči a chování při výpadku dat.
  2026-12-19, Claude (prohlížeč bez přihlášení, jen čtení): Neon okno 6 hodin vyhovuje (≤ 7 dní); obě stránky se načtou, nemají vodorovný posuv a patička na ně odkazuje. NEPROŠLO: `/privacy` a `/terms` nahoře stále ukazují „Pracovní verze. Text ještě kontroluje advokát.“ a „Účinnost od: DOPLNÍ SE“, zatímco stránka o datech je nazývá závazným zněním. Vyřeší se schválením textů (5.3). Zbývá přečtení obou verzí majitelem a chování při výpadku dat.

### [ ] 9.13 SEO: návod na export z Trading 212 s reálným souborem (S8)
- **Proč:** kroky v draftu `docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212.md` jsou z oficiální nápovědy, ne z účtu; 13 tvrzení kód potvrdit nemůže. Draft proto není zaregistrovaný.
- **Postup:** projdi checklist v `docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212-overeni.md` se skutečným exportem (snímek každého kroku, porovnání hlaviček sloupců, import přes náhled). Pak řekni Claudovi, ať stránku opraví a zaregistruje.
- **Má vyjít:** každé tvrzení v tabulce ověření je „potvrzeno“; neověřená věta „History, Export history“ je i v `BrokerGuides.jsx` a v nápovědném článku, tam se oprava udělá také.
- **Stav:**

### [ ] 9.14 SEO: srovnávací stránky konkurence (S12), větev čeká na schválení
- **Proč:** stránky jmenují konkurenty a tvrdí o nich fakta; chybné tvrzení stojí důvěru i právní riziko (srovnávací reklama). Proto nejsou v `main`.
- **Postup:** větev `worktree-agent-a37255e6e5c70b00e` (commit 7c89e0b). Projdi `docs/seo/content-drafts/comparison-review-checklist.md` (tabulka tvrzení s odkazy a daty), odškrtni ověřené a rozhodni o větě „novější, zkontrolujte náhled“ u importérů. Potvrď, že Portfyl nemá nativní aplikaci v obchodech. Pak řekni Claudovi, ať větev sloučí.
- **Má vyjít:** všechna tvrzení odškrtnutá; údaje mají datum „k 14. 12. 2026“ a po sloučení je třeba je před nasazením aktualizovat.
- **Stav:** 2026-12-19, Claude: stránky už v `main` jsou (merge `f0b1ed2d`), ale commit `5813b854` je záměrně vynechává z buildu, takže na webu nejsou. Sloučení větve odpadá; po schválení tvrzení stačí stránky znovu zaregistrovat v `frontend/src/seo/pages/index.js`.

### [ ] 9.15 SEO: plán získávání odkazů (S14) a jméno autora (O5)
- **Proč:** odkazy a zmínky jsou jediná část plánu mimo kód; texty jsou připravené, ale nic se bez tvého jména a souhlasu neodesílá.
- **Postup:** `docs/seo/2026-12-14-earned-links-plan.md`: nejdřív rozhodni O5 (kdo se podepíše pod obsah, jméno na stránce „O nás“), pak projdi, které cíle jdou hned a které čekají na veřejnou registraci a platby.
- **Má vyjít:** rozhodnutí O5 zapsané v plánu SEO; první odeslané pitche uvedené v tabulce plánu odkazů.
- **Stav:** 2026-12-19, rozhodnutí majitele (O5): pod články a na „O nás“ bude jméno a role zakladatele, bez fotky a osobních údajů. Zbývá dodat rok vzniku a krátký příběh. Sociální sítě a komunity naopak jen pod značkou Portfyl. Doplněno týž den: rok 2026 a příběh dodal majitel, stránky `/o-nas/` a `/en/about/` i podpis pod články jsou v kódu, čekají na nasazení. Zbývá jen odesílání podle plánu odkazů.

## 10. Růst a interní nástroje (W10, 2026-12-10)

Platí pro vše níže: **nejdřív** spusť migraci 0036 (10.1), nové funkce na ni spoléhají.

### [x] 10.1 Migrace 0036 na Neonu
- **Proč:** tabulky `email_preferences`, `feedback_messages`, `lifecycle_email_log` musí existovat dřív,
  než se nasadí kód, který je používá. Aplikace při startu ověří `alembic_version` a při neshodě
  se nespustí.
- **Postup:** (1) `deploy/run-migrations.ps1` (migrační údaje, ne runtime); (2) v Neon SQL editoru
  `SELECT version_num FROM alembic_version;`; (3) `SELECT relname, relrowsecurity, relforcerowsecurity
  FROM pg_class WHERE relname IN ('email_preferences','feedback_messages','lifecycle_email_log');`
- **Má vyjít:** `0036_w10_notifications_feedback`; `feedback_messages` má obě hodnoty `true`, zbylé dvě `false`.
- **Stav:** 2026-12-11, Claude (read-only dotaz přes migrační údaje): OK. `alembic_version` =
  `0036_w10_notifications_feedback`; `feedback_messages` true/true, `email_preferences` a
  `lifecycle_email_log` false/false.

### [x] 10.2 PostgreSQL sada s novými testy RLS
- **Proč:** izolaci tenantů, forced RLS a admin čtení přes workspaces lze ověřit jen na skutečném
  PostgreSQL. Testy `test_admin_panel_rls.py` a `test_feedback_rls.py` psali agenti bez možnosti
  je spustit; při integraci 2026-12-10 prošla celá sada (592 testů, 0 selhání), tady ji
  zopakuj nad nasazenou verzí.
- **Postup:** `docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait`, pak
  `cd backend && python -m pytest tests/postgres/ -v`.
- **Má vyjít:** vše zelené, bez skipů. Případnou chybu v nově napsaných testech oprav v testu, ne v asercích o RLS.
- **Stav:** 2026-12-11, Claude: OK, `main` @ `068271a1`, PostgreSQL 16 v Dockeru: 592 passed, 0 failed,
  0 skipped (jen 10 DeprecationWarning na `datetime.utcnow()`).

### [x] 10.3 Admin panel: nastavení a přístup (195)
- **Proč:** panel je jen pro provozovatele; bez proměnné prostředí nikomu neodpoví. Překlep v ID by
  zamkl provozovatele nebo dal přístup jinému.
- **Postup:** (1) `SELECT id, email_verified_at FROM users WHERE email = '<tvůj e-mail>';`; (2) v Cloud Run
  nastav `PORTFYL_ADMIN_USER_IDS` na toto UUID, nasaď revizi; (3) jako admin otevři menu účtu → Admin
  (`/admin`); (4) jako běžný uživatel `/admin` a `/api/admin/overview`; (5) po nasazení
  `curl -i -X POST https://portfyl.com/api/admin/overview` a `curl -i -X POST https://portfyl.com/api/nope`
  (a totéž pro GET).
- **Má vyjít:** admin vidí Overview, Time to first value, Health a Users s e-maily jako `a***@domena`
  a bez dat portfolií, tokenů a IP; běžný uživatel nevidí položku Admin a API dá 404 (nikdy 403) shodné
  s `/api/admin/nope`; nenastavená proměnná znamená 404 i pro admina; u (5) shodný status, `Allow` a tělo.
- **Stav:** 2026-12-11, Claude: kroky (1) a (2) hotové. `PORTFYL_ADMIN_USER_IDS` =
  `6310c624-cf92-41f3-a061-46d99fe17ae4` (tom.zoubek@gmail.com, e-mail ověřený), revize
  `portfyl-00041-wm8`, `/livez` 200. (5) zvenku: `/api/admin/overview` a `/api/nope` odpovídají
  shodně (GET 403 `untrusted_edge` přímo na run.app, POST 411 z Google frontendu).
  (3) majitel 2026-12-11: panel se otevře, Users ukazuje 7 uživatelů s e-maily `t***@jzd.cz`,
  `t***@gmail.com` atd., bez portfolií a IP. OK. (4) majitel 2026-12-11: běžný uživatel (tom@jzd.cz) nevidí
  položku Admin a `/admin` dá 404. OK. Audit potvrzuje, že jiný aktér než majitel nemá žádný řádek
  `admin.view.*`.

### [ ] 10.4 Admin panel: audit, čerstvá session, rate limit, rychlost
- **Proč:** každé zobrazení musí být dohledatelné; limity chrání databázi před zahlcením.
- **Postup:** (1) otevři panel a přepni stránku v Users; (2) `SELECT created_at, actor_user_id, action,
  metadata FROM audit_logs WHERE action LIKE 'admin.view.%' ORDER BY created_at DESC LIMIT 20;`;
  (3) jako běžný uživatel zkus `/api/admin/users` a dotaz zopakuj; (4) obnov stránku víc než 30× za
  minutu; (5) session starší než 12 h (odhlásit a přihlásit, případně v DB posunout
  `auth_sessions.created_at` o 13 h zpět); (6) změř dobu odpovědi overview při velkém počtu workspaců.
- **Má vyjít:** po každém zobrazení řádek `admin.view.*` s tvým ID a metadaty nejvýše `page`, `page_size`;
  pokus běžného uživatele řádek nevytvoří; nad 30 požadavků/min 429 s `Retry-After`; stará session dá
  404 a po novém přihlášení panel funguje; první načtení pod 15 s, další do 60 s z cache.
- **Stav:** 2026-12-11, Claude: (2) OK, po otevření panelu majitelem 4 řádky `admin.view.overview`,
  `.health`, `.users` (`{"page": 1, "page_size": 25}`), `.first-value` s ID majitele. Zbývá (1)
  stránkování (jen 1 stránka uživatelů), (3) až (6).
  2026-12-11 odpoledne, Claude (read-only SQL): `audit_logs` má 8 řádků `admin.view.*`, všechny s
  ID majitele (jiný aktér žádný), metadata jen `page`, `page_size`. Pokus běžného uživatele
  z kroku (3) je ještě potřeba udělat ručně a dotaz zopakovat. Krok (5), posun
  `auth_sessions.created_at`, je zápis do produkce; Claude ho bez výslovného souhlasu neudělal.
  2026-12-11 večer, majitel + Claude: (3) OK. Z anonymního okna `GET /api/admin/users` dvakrát 404 Not Found
  (21:13:30 a 21:13:33 UTC, log Cloud Run), `{"detail":"Not Found"}`. V `audit_logs` mezi těmito pokusy a dalším
  otevřením panelu nevznikl žádný řádek `admin.view.*`. Po otevření panelu majitelem v 21:14:43 přibyly
  4 řádky (`overview`, `health`, `users` s `{"page": 1, "page_size": 25}`, `first-value`); celkem 16 řádků,
  jediný aktér je majitel. Poznámka: nebylo z logu poznat, zda anonymní okno bylo přihlášené jako běžný
  uživatel; stejný výsledek pro přihlášeného běžného uživatele ověřila položka 10.3. Stránkování (1) nejde
  vyzkoušet, v databázi je 6 uživatelů (jedna stránka po 25). ZBÝVÁ (4) 429 nad 30 požadavků/min, (5) session
  starší než 12 h, (6) rychlost při velkém počtu workspaců.

### [ ] 10.5 Admin panel: lokální edice a zásady
- **Proč:** panel je jen cloud; admin vidí pseudonymizované údaje uživatelů, což může vyžadovat zmínku
  v zásadách.
- **Postup:** (1) lokálně (`start.bat`) s nastaveným `PORTFYL_ADMIN_USER_IDS` otevři `/api/admin/overview`
  a `/admin` a menu účtu; (2) s právníkem rozhodni, zda doplnit privacy text (maskovaný e-mail, datum
  registrace, tarif, poslední aktivita, souhrnná čísla), zapiš do `docs/legal`.
- **Má vyjít:** API 404, `/admin` nenalezeno, v menu není Admin, `openapi.json` nemá `/api/admin`;
  rozhodnutí o textu je zapsané s datem.
- **Stav:**

### [x] 10.6 Help & contact (183, 184); What's new zrušeno
- **Proč:** uživatel má mít jasný kontakt a slíbenou dobu odpovědi (závazek vůči zákazníkům, musí ho potvrdit majitel).
- **Postup:** (1) otevři `/help` v obou editionách; (2) mailto předvyplní předmět; (3) šířka 375 px a desktop,
  všech 9 jazyků, motiv Premium a jeden Classic; (4) majitel potvrdí slib a že `support@portfyl.com` někdo čte.
- **Má vyjít:** stránka bez chyb v konzoli, čistý layout, mailto funguje, majitel slib schválil. `/whats-new`
  už neexistuje (menu ji nenabízí).
- **Stav:** 2026-12-12, majitel: stránku „What's new“ včetně tečky „New“ v menu zrušit celou (zbytečná, další
  veřejné tvrzení, které by se muselo udržovat). Slib doby odpovědi je jen „Ideálně se ozveme do 48 hodin.“,
  věta o 2 pracovních dnech a konstanta `SUPPORT_RESPONSE_BUSINESS_DAYS` jsou smazané. Majitel čte
  `support@portfyl.com` sám. Kód smazán v main (testy 2561 zelených, `build` i `build:cloud` projdou),
  NENASAZENO. Zbývá po nasazení krok (1) až (3) okem.

### [ ] 10.7 E-mailová upozornění v Nastavení (182)
- **Proč:** volitelné e-maily smíme posílat jen na výslovný souhlas; uživatel ho musí kdykoli vypnout a
  nesmí vypnout povinné zprávy (bezpečnost, platby, účet). Tabulka nemá RLS, izolace stojí na filtru
  `user_id` v kódu.
- **Postup:** (1) Nastavení → Oznámení → „E-mail notifications“: čerstvý účet má oba přepínače vypnuté;
  (2) zapni, obnov stránku (F5), stav zůstane; (3) zablokuj v DevTools požadavek `email-preferences` a
  klikni, přepínač se vrátí a objeví se chyba; (4) 375 px, desktop, 9 jazyků; (5) SQL:
  `SELECT ep.lifecycle_emails, ep.product_updates FROM email_preferences ep JOIN users u ON u.id = ep.user_id
  WHERE u.email = '<e-mail>';` a audit `settings.email_preferences.updated`; (6) druhý uživatel vidí
  vlastní nastavení, ne cizí.
- **Má vyjít:** všechno podle popisu; audit má jen `true/false` a bez e-mailu, `workspace_id` je NULL.
  Majitel rozhodne, zda zůstane opt-in a kde se souhlas nabízí (jen Nastavení, nebo i onboarding).
- **Stav:** 2026-12-11, Claude (read-only SQL po klikání majitele): (5) OK. `email_preferences` má řádek
  uživatele, `PUT /api/settings/email-preferences` 6× 200, 6 řádků auditu `settings.email_preferences.updated`
  s `old`/`new` jen jako `true/false`, bez e-mailu, `workspace_id` NULL. Majitel mezitím požádal o animaci
  přepínače a klik na celý řádek (commit 884f53b, zatím nenasazeno). NASAZENO 2026-12-11 jako revize `portfyl-00042-zth` (animace přepínače, klik na celý řádek). ZBÝVÁ (3) chyba při blokovaném
  požadavku, (4) 375 px a 9 jazyků, (6) druhý uživatel, rozhodnutí o opt-inu.
  2026-12-12, majitel + Claude: (3) OK. Chyba načtení: s blokovaným `email-preferences` ukáže karta hlášku „Portfyl se nepodařilo kontaktovat“ a tlačítko „Zkusit znovu“, bez přepínačů. Chyba uložení (Claude v prohlížeči v aplikaci, selhání simulováno ve stránce, server nezasažen): po kliku přepínač zůstal vypnutý, objevila se hláška „Nepodařilo se uložit vaše nastavení e-mailů. Zkuste to prosím znovu.“ a po obnovení stránky byly oba přepínače pořád vypnuté. ZBÝVÁ (4) 9 jazyků a 375 px, (6) druhý uživatel, rozhodnutí o opt-inu.

### [ ] 10.8 Zpětná vazba a roadmapa (185)
- **Proč:** formulář ukládá volný text uživatele (osobní údaj); musí skončit ve správném workspace, v
  auditu je jen kategorie, a roadmapa je veřejný příslib produktu.
- **Postup:** (1) Nápověda → „Send feedback“, kategorie Bug, text `check-185 <script>alert(1)</script>`,
  odeslat; (2) `SELECT category, message, page_path, status, workspace_id, user_id FROM feedback_messages
  ORDER BY id DESC LIMIT 1;` a `SELECT action, target_id, metadata FROM audit_logs WHERE
  action='feedback.created' ORDER BY id DESC LIMIT 1;`; (3) v cloudu odešli 5 zpráv a šestou; (4) 375 px a
  desktop, Tab klávesnicí, čeština a jiný jazyk; (5) majitel přečte 7 položek v
  `frontend/src/lib/roadmap.js` (anglicky i česky) a škrtne, co nechce slíbit; (6) doplnit zásady
  ochrany osobních údajů o uchovávání zpětné vazby a rozhodnout, jak často se čte
  (`SELECT created_at, category, page_path, message FROM feedback_messages WHERE status='new' ORDER BY created_at;`).
- **Má vyjít:** potvrzení „Thank you!“, jeden řádek se `status = new` a správným workspace; zpráva jako
  prostý text; audit `{"category": "bug"}` bez textu; šestá zpráva dá 429 a nevznikne řádek; roadmapa
  schválená; zásady zmiňují zpětnou vazbu.
- **Stav:** 2026-12-11, majitel odeslal zprávu, Claude (read-only SQL): (2) OK. `feedback_messages`
  má 1 řádek: kategorie `idea` (výchozí, ne Bug), text `check-185`, `page_path` `/help`, `status` `new`,
  `workspace_id` a `user_id` vyplněné. Audit `feedback.created` má jen `{"category": "idea"}`, bez textu.
  Majitel dále požádal o strop výšky pole zprávy (měří se pro 2000 znaků + 10 %, commit ef08b31, zatím
  nenasazeno). ZBÝVÁ (1) zpráva se `<script>` jako prostý text, (3) šestá zpráva dá 429, (4) 375 px a
  Tab klávesnicí, (5) schválení 7 položek roadmapy, (6) zásady a četnost čtení zpětné vazby.
  2026-12-11 (později), Claude (read-only SQL): (1) a (3) OK. `feedback_messages` má 5 řádků, text se
  `<script>` je uložený jako prostý text, šestý POST dal 429 a řádek nevznikl, audit má jen
  `{"category": ...}`. (5) OK: majitel roadmapu prošel a rozhodl. Zůstalo 5 položek (pozvánky = plánováno,
  „Týdenní nebo měsíční přehled e-mailem“ nahradil „Upozornění e-mailem“, volitelné užitečné e-maily,
  další brokeři, všechna portfolia v jednom pohledu = hotovo). Položky „Cíle dividend a scénáře“ a
  „Texty zkontrolované rodilými mluvčími“ jsou smazané a test hlídá, že žádný text netvrdí kontrolu
  rodilým mluvčím. Roadmapa je ve všech 9 jazycích (commity 9f7b82d, 3f7b8a6, zatím nenasazeno). Pod
  formulářem je věta „Ideálně se ozveme do 48 hodin.“ (commit 8f07c92). Tab v poli zprávy: majitel
  rozhodl nechat standardní chování (přesun na další prvek, kvůli přístupnosti). NASAZENO 2026-12-11 jako revize `portfyl-00042-zth` (main 1cf44c9, `PORTFYL_BILLING_ENABLED=0`). ZBÝVÁ (4) kontrola na
  375 px a v jiném jazyce, (6) zásady ochrany osobních údajů o zpětné vazbě (právník) a
  rozhodnutí, jak často se zpětná vazba čte.
  2026-12-11 večer, majitel po nasazení: (4) část 375 px a přepínač e-mailových upozornění OK, věta „Ideálně se
  ozveme do 48 hodin.“ je v Nápovědě pod e-mailem (ne pod formulářem), majitel to nechal. Majitel dále rozhodl,
  že stránka „What's new“ má ukazovat jen vydané změny, ne plány: sekce Roadmap je z aplikace odstraněná
  (kód `RoadmapSection` a `lib/roadmap.js` smazán, je v historii gitu před commitem tohoto zápisu), takže
  bod (5) schválení roadmapy je bezpředmětný. Roadmapa tedy veřejně není a nic neslibuje.

### [ ] 10.9 Lifecycle e-maily: právní základ, překlady, Scheduler (192)
- **Proč:** zákon č. 480/2004 Sb. § 7 a ePrivacy vyžadují souhlas nebo jiný platný základ; texty
  v 9 jazycích psal Claude a nerevidoval je rodilý mluvčí; bez Scheduler jobu se nic neodešle.
- **Postup:** (1) předej právníkovi tři e-maily (`backend/emails/catalog.py`: WELCOME_TIPS, IMPORT_NUDGE,
  TRIAL_ENDING) a plán `2026-12-10-portfyl-w10-lifecycle-emails.md`, ověř zásady; (2) rodilí mluvčí projdou
  `backend/emails/locales/<jazyk>.py` a texty stránky odhlášení (`_TEXTS` v
  `backend/routers/email_unsubscribe.py`); (3) vytvoř Cloud Scheduler job `portfyl-lifecycle-emails` podle
  sekce „Lifecycle e-mails“ v `deploy/cloudrun.md` a spusť ho ručně.
- **Má vyjít:** písemné potvrzení základu (opt-in stačí, nebo jiný základ); opravy překladů zapracované;
  odpověď `{"job":"lifecycle_emails","events":0}` a v logu „skipped, PORTFYL_LIFECYCLE_EMAILS_ENABLED is
  not 1“ (příznak je zatím vypnutý).
- **Stav:** 2026-12-11, Claude (na pokyn majitele): (3) hotovo. Cloud Scheduler job `portfyl-lifecycle-emails` vytvořen v `portfyl-prod-f6shqb` (europe-west1), `11 8 * * *` UTC, ENABLED, stejné nastavení jako `portfyl-consistency-check`. Ruční běh: `POST /internal/jobs/lifecycle_emails` 200 OK a v logu `lifecycle_emails: skipped, PORTFYL_LIFECYCLE_EMAILS_ENABLED is not 1`. Příznak zůstává vypnutý, nic se neodeslalo. ZBÝVÁ (1) právník a (2) revize překladů.

### [ ] 10.10 Lifecycle e-maily: zkušební běh a odhlášení z reálného klienta (192)
- **Proč:** ověřit skutečné odeslání přes Brevo, odkaz pro odhlášení, hlavičky `List-Unsubscribe` a že
  předčítání odkazu klientem nikoho neodhlásí. Teprve potom se příznak zapíná všem.
- **Postup:** (1) na stagingu mít migraci 0036, `PORTFYL_BREVO_API_KEY`, `PORTFYL_EMAIL_APP_URL`,
  `PORTFYL_ACCOUNT_FINGERPRINT_KEY`; (2) testovací účet s vlastní adresou, ověřený e-mail, v
  `email_preferences` `lifecycle_emails = true`; (3) `users.created_at` posunout na před 36 hodinami;
  (4) `PORTFYL_LIFECYCLE_EMAILS_ENABLED=1`, `PORTFYL_LIFECYCLE_EMAILS_MAX_PER_RUN=5`, spusť job dvakrát;
  (5) v e-mailu klikni na „Unsubscribe“ (nejdřív jen stránka s tlačítkem, hodnota se nemění), pak na
  tlačítko; (6) v Gmailu „Zobrazit originál“: hlavičky `List-Unsubscribe` a `List-Unsubscribe-Post`,
  nativní „Odhlásit odběr“; (7) job znovu.
- **Má vyjít:** přijde právě jeden e-mail `welcome_tips`, v `lifecycle_email_log` je jeden řádek, druhý
  běh nepošle nic; po tlačítku je `lifecycle_emails = false`, audit `email.unsubscribed` a další e-mail
  nepřijde; obě hlavičky jsou přítomné. Pokud je Brevo odmítne nebo přepíše, je to nový nález.
- **Stav:**

### [ ] 10.11 Zapnutí lifecycle e-mailů v produkci (192)
- **Proč:** příznak je výchozí vypnutý, aby se nikomu neposlalo nic předčasně.
- **Postup:** až po 10.9 a 10.10 nastav `PORTFYL_LIFECYCLE_EMAILS_ENABLED=1`, spusť job jednou ručně a
  zkontroluj `/health`.
- **Má vyjít:** `/health` ukazuje `lifecycle_emails` s čerstvým `last_success_at` (limit 26 h) a počet
  odeslaných odpovídá stropu a okénkům.
- **Stav:**

### [ ] 10.12 Export dat obsahuje zpětnou vazbu a předvolby (čl. 15 a 20 GDPR)
- **Proč:** nové osobní údaje musí být v exportu (schéma verze 11).
- **Postup:** Nastavení → Export dat (JSON i CSV) u účtu, který odeslal zpětnou vazbu a uložil předvolby.
- **Má vyjít:** JSON má `schema_version: 11` a bloky `feedback_messages`, `email_preferences`,
  `lifecycle_emails_sent`; CSV archiv má tabulku zpětné vazby; nikde nejsou cizí údaje.
- **Stav:** 2026-12-11, Claude: JSON export OK (soubor od majitele): `schema_version` 11, bloky `feedback_messages` (6 vlastních zpráv), `email_preferences` (`lifecycle_emails` false, `product_updates` false) a `lifecycle_emails_sent` (prázdné) jsou přítomné, `account` obsahuje jen e-mail majitele. CSV archiv OK (majitel poslal snímek): tabulka zpětné vazby má 6 vlastních zpráv a sloupce `id, category, message, page_path, status, created_at`, žádná cizí data; `backend/workspace_export_csv.py` předřazuje apostrof textu začínajícímu `=`, `+`, `-` nebo `@` (ochrana proti vzorcům v Excelu). ZBÝVÁ export na tarifu Free.

## 11. Přihlášení a účty (2026-12-11)

### [ ] 11.1 Účet smazaný jen ve Firebase se dá znovu zaregistrovat
- **Proč:** když se účet smaže jen ve Firebase konzoli, zůstane v Portfylu uživatel se starým
  Firebase uid. Nová registrace stejným e-mailem dřív skončila chybou `identity_conflict`
  („different sign-in method“). Oprava se Firebase Admin zeptá, jestli starý uid ještě existuje,
  a jen když ne, převede účet (i s daty) na nový uid. Ověřit to jde jen se skutečným Firebase.
- **Postup:**
  1. Po nasazení se zaregistruj na portfyl.com testovacím e-mailem (musí mít beta pozvánku),
     ověř e-mail a přidej jednu ruční transakci.
  2. Odhlas se. Ve Firebase konzoli (projekt Portfylu → Authentication → Users) tento účet smaž.
  3. Zaregistruj se znovu stejným e-mailem a heslem a ověř e-mail.
  4. V Cloud Run lozích služby `portfyl` vyhledej `identity_relink`.
  5. Kontrola, že to nejde obejít: zaregistruj druhý účet, ve Firebase ho **nemaž** a zkus
     se přihlásit Googlem se stejným e-mailem (vznikne jiný uid). Pokud Firebase pro jeden
     e-mail pustí jen jeden účet, tenhle krok přeskoč a napiš to do Stavu.
- **Má vyjít:** v kroku 3 se otevře aplikace bez chyby a transakce z kroku 1 tam je (stejný účet).
  V logu je `identity_relink outcome=old_identity_gone` a v audit logu řádek
  `auth.identity_relinked` bez e-mailu a uid. Nový zkušební Pro trial se nepřidá. V kroku 5
  se ukáže chyba o jiném způsobu přihlášení a v logu `outcome=old_identity_exists`.
- **Stav:**

### [ ] 11.2 Země u přihlášených zařízení (hlavička `CF-IPCountry` přes Worker), dodělat před launchem
- **Proč:** Nastavení, Zabezpečení má u každé relace ukazovat zemi (dvoupísmenný kód z `CF-IPCountry`, IP
  se neukládá) a e-mail „Nové přihlášení“ ji má porovnávat. Dnes všech 5 relací ukazuje „Neznámé místo“
  (`country: null` v `GET /api/auth/sessions`), i když je v Cloudflare zapnuté **Add visitor location
  headers** (Rules, Settings, Managed Transforms; zapnuto 2026-12-17, relace vzniklé po zapnutí zemi
  pořád nemají) a `https://app.portfyl.com/cdn-cgi/trace` ukazuje `loc=CZ`. Cloudflare tedy zemi zná,
  ale hlavička se přes Worker `portfyl-beta-proxy` (`deploy/cloudflare/proxy.js`) k backendu nedostane.
  Bez ní e-mail o novém přihlášení porovnává jen prohlížeč a systém: nic nepadá, jen je to slabší.
- **Postup:** (1) Claude upraví Worker, aby zemi doplnil sám z `request.cf.country` do vlastní hlavičky
  (klientskou kopii předem smaže), a backend ji čte jen u požadavků s edge tokenem; testy. (2) Nasazení
  Workeru (`npm run deploy` v `deploy/cloudflare/`) je na tobě a nasadí i novou stránku o výpadku (oddíl
  „Outage page“ v `deploy/cloudrun.md`), takže ji nejdřív zkontroluj. (3) Nasadit backend. (4) Odhlas se
  a znovu přihlas na telefonu i na PC, Nastavení, Zabezpečení.
- **Má vyjít:** u „Toto zařízení“ stojí země (Česko); `GET /api/auth/sessions` vrací `country: "CZ"`.
  Při přihlášení z jiné země přijde e-mail „Nové přihlášení“.
- **Stav:** 2026-12-17, rozhodnutí vlastníka: odloženo na dobu před launchem, beta to neblokuje.
  2026-12-19, Claude: krok (1) HOTOVÝ v kódu. Worker posílá `X-Portfyl-Country` z `request.cf.country` a kopii od klienta maže,
  backend ji čte jen za kontrolou edge tokenu; testy Workeru 29/29. NENASAZENO, se skutečným Cloudflare neověřeno. Pořadí kroků
  (2) a (3) je libovolné. Počítej s tím, že po zapnutí dostane každý stávající uživatel při prvním dalším přihlášení **jednou**
  e-mail „Nové přihlášení“, i ze známého zařízení: jeho starší relace zemi nemají, takže se s novou neshodují.

### [x] 11.3 Odesílání pošty z `support@portfyl.com` (Gmail přes Brevo SMTP), nastavit před launchem
- **Proč:** `support@portfyl.com` není schránka, Cloudflare Email Routing na ni poštu jen přijímá a
  přeposílá do Gmailu vlastníka. Odpověď zákazníkovi dnes odejde ze soukromé gmailové adresy. K 2026-12-17
  je v Brevu ověřená jen doména `mail.portfyl.com`, ne `portfyl.com`, a `portfyl.com` nemá DMARC záznam.
- **Postup** (na počítači; názvy menu podle nápovědy Breva a Googlu z 2026-12-17):
  1. https://app.brevo.com → název účtu → **Settings → Senders, Domains, IPs → Domains** →
     **Add a domain** → `portfyl.com` (bez `mail.`) → **Add domain**.
  2. **Authenticate the domain automatically** → **Continue** → přihlas se do Cloudflare a potvrď přidání
     záznamů (Brevo code, DKIM, DMARC). MX záznamy `route1` až `route3.mx.cloudflare.net` **nemaž**, jinak
     přestane chodit pošta na `support@`.
  3. Počkej na stav **Authenticated** (může trvat až 48 hodin).
  4. Brevo → **Settings → SMTP & API → SMTP → Generate a new SMTP key**: název `Gmail support`, varianta
     **Standard**, **No expiration**. Klíč se ukáže jen jednou, ulož ho do správce hesel a nikomu ho
     neposílej. Stávající klíče nemaž, jeden z nich používá Firebase.
  5. Gmail → ozubené kolo → **Zobrazit všechna nastavení → Účty a import → Odesílat poštu jako → Přidat
     další e-mailovou adresu**: jméno `Portfyl`, e-mail `support@portfyl.com`.
  6. Server `smtp-relay.brevo.com`, port `587`, TLS; uživatelské jméno je **SMTP login** ze stránky SMTP & API
     (tvar `…@smtp-brevo.com`), heslo je SMTP klíč z kroku 4. **Přidat účet** a klikni na odkaz v
     potvrzovacím e-mailu, který přijde přes `support@` do Gmailu (i spam).
  7. V **Účty a import** zapni **Odpovídat ze stejné adresy, na kterou byla zpráva odeslána**.
  8. Test: z Gmailu pošli z `support@portfyl.com` zprávu na **jinou** schránku (Seznam, Outlook; ne sám sobě,
     Gmail takovou zprávu deduplikuje), otevři její hlavičky a z té schránky odpověz.
  9. Když přihlášení k SMTP selže i se správným klíčem, vygeneruj variantu **Short** (některé programy
     dlouhý klíč oříznou). Když nejde spojení, zkus port `465` a SSL.
- **Má vyjít:** příjemce vidí odesílatele `support@portfyl.com`, v hlavičkách je DKIM a DMARC `pass` pro
  `portfyl.com`, odpověď dorazí do Gmailu. Pošta poslaná zvenku na `support@` chodí dál.
- **Pozor potom:** tyhle zprávy se počítají do denního limitu Breva, Brevo v nich může přepisovat odkazy
  a klíč vypne, když přes něj 90 dní nic neodejde (znovu se aktivuje v SMTP & API).
- **Stav:** HOTOVO, 2026-12-17 (majitel a Claude): odpověď ze školní schránky na test dorazila do Gmailu majitele, tedy příjem na `support@` i odesílání fungují. Zbývající krok 7 („Odpovídat ze stejné adresy") majitel nepotvrdil; ověří se tím, že příští odpověď půjde z `support@portfyl.com`. Průběh: kroky 1 až 6 hotové. V Brevu je `portfyl.com` ve stavu Authenticated (DMARC `p=none` přibyl, MX `route1` až `route3.mx.cloudflare.net` zůstaly, ověřeno `nslookup`), SMTP klíč vytvořen, adresa přidána v Gmailu. Test z `support@portfyl.com` na školní schránku v Outlooku (`gymjh.cz`): v hlavičkách `spf=pass` (`gx.d.sender-sib.com`), `dkim=pass header.d=portfyl.com`, `dmarc=pass header.from=portfyl.com`, zpráva prošla serverem Breva a skončila v Doručené poště (SCL 1; Outlook ji označil `BulkCategory: Promotions`). Zpráva nese Brevo `List-Unsubscribe`.
### [ ] 11.4 Brevo: přepisování odkazů, odhlášení z resetu hesla a placený tarif
- **Proč:** Brevo přepisuje odkazy v ověřovacím e-mailu a resetu hesla přes `sendibt2.com` a ke každému
  transakčnímu e-mailu přidává `List-Unsubscribe`. Není jasné, jestli kliknutí na odhlášení zablokuje
  i další resety hesla. Tarif Free má 300 e-mailů denně, dalších až 1 000 čeká ve frontě, zbytek se
  nedoručí; to na veřejnou registraci nestačí.
- **Postup:**
  1. Pošli podpoře Breva tiket přímo z účtu Brevo. Text je v
     `docs/superpowers/plans/2026-12-14-portfyl-co-udelat-majitel.md`, položka B7.
  2. Odpověď zapiš sem do Stavu a řekni ji Claudovi (případné `contactPixelTrackingConsent: false` je
     změna v `backend/emails/transport.py`).
  3. Před veřejnou registrací přejdi na placený tarif: Starter ruší denní limit, pro tento účet od 9 USD
     měsíčně za 5 000 e-mailů **měsíčně** (cena z účtu 2026-12-17). Kartu zadáváš sám.
  4. Zaregistruj testovací účet, v Gmailu **Zobrazit originál** a podívej se na odkaz tlačítka.
  5. Až když podpora neodpoví jasně: na testovací adrese klikni v Gmailu na „Odhlásit odběr“ u resetu hesla a
     vyžádej si další reset. Adresu pak v Brevu odblokuj.
- **Má vyjít:** odpověď podpory je zapsaná. Odkaz míří přímo na `app.portfyl.com/auth/action#…`, nebo je tu
  rozhodnutí vlastníka přepisování přijmout, či změnit poskytovatele. Je známo, co udělá odhlášení, a
  tarif nemá denní limit.
- **Stav:** 2026-12-17, Claude: prošel nápovědu, API dokumentaci a fórum Breva (závěry v `deploy/cloudrun.md`, oddíl „Portfyl e-mails“). 2026-12-17, majitel: tiket podpoře Breva odeslán z účtu Brevo (předmět „Link rewriting in password reset e-mails (transactional API)", kategorie API, Integrations & Plugins, téma API, endpoint `/v3/smtp/email`, metoda POST; text z `docs/superpowers/plans/2026-12-14-portfyl-co-udelat-majitel.md`, položka B7). Odpověď přišla ještě téhož dne, napsal ji AI agent Breva („Max"), ne člověk; jde o tvrzení, která se dají ověřit až v praxi:
  1. **Přepisování odkazů:** vypnutí sledování kliků prý není jen pro Enterprise ani nezávisí na tarifu. Podpora ho na žádost zváží (i na Free), nejdřív ale doporučuje jednorázový kód (OTP) nebo ověření na vlastní stránce. Ke zvážení chce odpověď se třemi věcmi: (a) rozsah (jen transakční e-maily; jestli se týká i sledování otevření), (b) příklad dotčeného odkazu a co se stane po kliknutí, (c) výslovné potvrzení, že přijímáš ztrátu statistik, automatizací a segmentů podle kliků. **ČEKÁ NA ROZHODNUTÍ VLASTNÍKA**, jestli odpovědět (koncept níže v plánu B7).
  2. **`contactPixelTrackingConsent: false`:** týká se jen otevíracího pixelu (0 otevření na kontaktu), **odkazy se přepisují dál**. Je dostupné na Free i Starter (Settings > Contacts > Per-contact pixel tracking consent, nebo parametr API). Změna v `backend/emails/transport.py` by tedy odkazy nevyřešila, **neděláme ji**.
  3. **Odhlášení:** hlavička `List-Unsubscribe` je u všech e-mailů Breva povinná a nejde vypnout. Když příjemce klikne v Gmailu na „Odhlásit odběr", adresa se přidá na transakční blocklist a další e-maily (i reset hesla) se zobrazí jako Blocked. Odblokování: Settings > Transactional emails > Blocked or Unsubscribed contacts. Tím je krok 5 vyřešen z dokumentu, test na živé adrese není nutný.
  **Test 2026-12-17 (majitel, Claude):** v Brevu nastavena branded subdomain `em.mail.portfyl.com` pro `mail.portfyl.com` (Automatic, Individual DNS records; CNAME míří na `em-mail-portfyl-com.brand.brevosend.com`, v Cloudflare DNS only; MX `route1` až `route3` a ověřovací záznamy beze změny). Ověřovací e-mail testovacího účtu přišel s DKIM `d=mail.portfyl.com`, SPF, DKIM a DMARC `pass`. **Odkaz tlačítka i List-Unsubscribe pořád míří na `sendibt2.com`**, branding se u transakčního e-mailu přes API (zatím) neprojevil; HTTPS adresy `em.mail.portfyl.com` neodpovídalo (timeout). Textová část e-mailu nese přímý odkaz `app.portfyl.com/auth/action#…`, přepisuje se jen HTML. Kliknutí na tlačítko v Chrome na PC: „Váš e-mail je ověřený" (část za `#` přežila, stejný výsledek jako 2026-11-17); pokračování do aplikace přihlásilo hlavní účet, protože v běžném okně už běžela jeho relace (registrace byla v anonymním okně), chyba to není.
  ZBÝVÁ: opakovat test za hodinu až den (jestli se branding projeví), kliknutí v Gmailu na telefonu, v Outlooku a Seznamu; podle výsledku odpovědět podpoře (bod 1, koncept v plánu B7) nebo přepisování přijmout; přejít na placený tarif (krok 3).

### [ ] 11.5 Přihlášení po přechodu na Firebase 13 (2026-12-13)
- **Proč:** frontend přešel z knihovny `firebase` 12 na 13 (hlavní verze, merge Dependabotu
  2026-12-13). Automatické testy Firebase jen napodobují, takže skutečné přihlášení, registraci,
  ověřovací e-mail a Google okno ověří až živá aplikace. Když nefunguje přihlášení, nikdo se
  do aplikace nedostane.
- **Postup:**
  1. Po nasazení otevři portfyl.com v anonymním okně a přihlas se e-mailem a heslem.
  2. Odhlas se a přihlas se tlačítkem Google (otevře se malé okno Googlu, ne přesměrování).
  3. Zaregistruj nový testovací účet (s beta pozvánkou), klikni na odkaz v ověřovacím e-mailu.
  4. Na stránce přihlášení použij „Zapomenuté heslo“ a heslo změň přes odkaz z e-mailu.
  5. V konzoli prohlížeče (F12 → Console) zkontroluj, že během kroků 1–4 nejsou červené chyby
     `auth/...` ani `FirebaseError`.
- **Má vyjít:** všechny čtyři kroky skončí v aplikaci bez chyby, Google okno se samo zavře,
  ověřovací i resetovací e-mail přijde a odkazy fungují. Kdyby něco selhalo, vrať v
  `frontend/package.json` `firebase` na `^12.18.0`, spusť `npm install` a nasaď znovu.
- **Stav:**

## 12. Trading 212: automatická synchronizace a indikátor importu (2026-12-12)

### [ ] 12.1 Automatická synchronizace Trading 212 už nekončí chybou „Instance … has been deleted“
- **Proč:** job na pozadí volal funkci `sync_transactions`, která po commitu ztratila kontext workspace pro RLS;
  následné čtení vrátilo 0 řádků a běh skončil chybou. Po 5 selháních se autosync sám vypnul a uživatel
  viděl text výjimky. Opraveno uchováním kontextu workspace na job session (`jobs._set_job_workspace_context`).
  Dokázáno testem na PostgreSQL s RLS (`tests/postgres/test_job_autosync_rls_commit.py`), ne na živé službě.
- **Postup:** (1) po nasazení v Nastavení → Připojení u Trading 212 zapni „Auto-sync“ (smaže starou hlášku a
  počítadlo selhání); (2) spusť job ručně: Cloud Scheduler `portfyl-autosync` → Force run (nebo počkej na
  hodinový běh); (3) v logu Cloud Run hledej `auto-sync failed`; (4) obnov Nastavení a zkontroluj kartu T212;
  (5) SQL (read-only): `SELECT consecutive_failures, needs_attention, auto_sync, last_error, last_synced_at
  FROM broker_connections WHERE broker = 'trading212';`
- **Má vyjít:** v logu žádné `auto-sync failed`; karta nemá červené „Připojení vyžaduje pozornost“;
  `consecutive_failures = 0`, `needs_attention = false`, `auto_sync = true`, `last_error` prázdné,
  `last_synced_at` čerstvé.
- **Stav:** ČÁSTEČNĚ, 2026-12-12 (Claude, prohlížeč, nasazeno jako revize `portfyl-00044-cfw`).
  Ověřeno: po nasazení karta T212 ukazovala starou chybu „Instance … has been deleted“ a autosync byl
  vypnutý; po zapnutí „Automatická synchronizace“ (POST `/auto-sync` 200) chyba zmizela. Ruční
  „Synchronizovat“ doběhlo (Dokončeno 15:02:27, „Naposledy synchronizováno“ se po obnovení aktualizovalo).
  Cloud Scheduler `portfyl-autosync` jsem pustil ručně: `/internal/jobs/autosync` a `broker_backfill`
  vrátily 200, v logu revize žádné varování ani `auto-sync failed`. **Neověřeno:** plán uživatele je
  „Denně v 2:00“, takže ruční běh jobu T212 připojení nezpracoval (není na řadě). Opravená cesta přes job
  se skutečně projeví až v 2:00 dne 13. 12. 2026: ráno zkontrolovat kartu (bez chyby, „Poslední
  synchronizace“ kolem 2:00) a log `auto-sync failed`. SQL z kroku 5 nespuštěno (potřebuje tajný
  přístup k produkční DB).

### [ ] 12.2 Indikátor běžícího importu v kartě Trading 212 (vizuálně)
- **Proč:** majitel chtěl jasně vidět, jestli import ještě běží. Kód je otestován (vitest), ale nikdo
  ho zatím neviděl v prohlížeči (spacing, motivy Premium/Classic, reduced motion).
- **Postup:** (1) Nastavení → Připojení, připojené portfolio Trading 212; (2) klikni „Sync now“ a sleduj
  kolečko a text „Syncing with Trading 212…“; (3) při běžícím importu historie ověř stavy „Queued /
  Downloading history… / Waiting for Trading 212… / Finalizing history…“ s kolečkem; (4) po dokončení
  zelená fajfka „History imported“ a čas dokončení; (5) šířka 375 px a desktop, motiv Premium a jeden
  Classic, čeština a jiný jazyk; (6) v OS zapni „snížit pohyb“: kolečko se netočí, text zůstane.
- **Má vyjít:** v každém stavu je z karty na první pohled jasné, jestli import běží, čeká, skončil, nebo
  selhal; nic se nepřekrývá na 375 px.
- **Stav:** ČÁSTEČNĚ, 2026-12-12 (Claude, prohlížeč, produkce, čeština, motiv Premium). Ověřeno: po
  „Synchronizovat“ hned kolečko + „Synchronizujeme s Trading 212…“ + štítek „Probíhá“, tlačítko
  vypnuté, po pár sekundách zelená fajfka „Historie importována“ + „Dokončeno“ + čas dokončení; na
  375 px (emulace) se nic nepřekrývá. **Neověřeno:** stavy Queued / Downloading history / Waiting for
  Trading 212 / Finalizing history / Failed (potřebují dlouhý nebo selhávající import), Classic
  motivy, jiné jazyky, „snížit pohyb“ v OS.

### [x] 12.3 Staré hlášky v `broker_connections.last_error`
- **Proč:** oprava nepřepisuje už uložené texty výjimek. Připojení, která byla označena jako vyžadující
  pozornost, je ukazují, dokud uživatel autosync znovu nezapne nebo se sync nepovede.
- **Postup:** SQL (read-only): `SELECT count(*) FROM broker_connections WHERE last_error LIKE 'Instance %';`
  Pokud je výsledek nenulový, rozhodni, jestli stačí nechat to vyčistit uživatelům, nebo jednorázově
  vynulovat (zápis do produkce, jen po výslovném souhlasu majitele).
- **Má vyjít:** počet řádků zapsaný do Stavu a rozhodnutí s datem.
- **Stav:** NESPUŠTĚNO, 2026-12-12: SQL potřebuje přístup k produkční DB (tajný přístup). Z prohlížeče vidět
  jen to, že hláška z karty majitele zmizela po zapnutí autosyncu.
  2026-12-13, Claude (produkce, read-only SQL): dotaz `SELECT count(*) FROM broker_connections WHERE last_error LIKE 'Instance %';` vrátil 2 řádky. ROZHODNUTÍ MAJITELE ČEKÁ: nechat to vyčistit uživatelům (zapnutí autosyncu nebo úspěšný sync hlášku smaže), nebo jednorázově vynulovat `last_error` u těch 2 řádků (zápis do produkce, jen po výslovném souhlasu majitele). Neodškrtávat do rozhodnutí.
  2026-12-19, rozhodnutí majitele „smaž“, Claude (zápis do produkce): `last_error` vynulován přesně u 2 řádků, kontrola po zápisu vrátila 0. Obě připojení mají dál vypnutou automatickou synchronizaci (vypnula se sama po 5 neúspěších) a kartu „Připojení vyžaduje pozornost“; obojí zmizí, až ji tester v Nastavení znovu zapne.

### [ ] 12.4 Písemný souhlas Trading 212 s použitím API a loga (před otevřením registrací)
- **Proč:** API Terms Trading 212 (verze 12.11.2026) čl. 6.3 zakazují bez předchozího písemného souhlasu
  vyvíjet aplikaci, která jejich API používá pro další uživatele; čl. 4.2(a) a 6.2 omezují API na osobní
  a nekomerční použití. Portfyl synchronizuje přes API klíč uživatele. Riziko: Trading 212 může
  uživatelům bez upozornění zrušit přístup k API a uplatnit nároky. Import CSV se to netýká.
  K logu jsme žádná pravidla ani press kit nenašli, proto ho bez souhlasu nepoužívat.
- **Postup:** (1) otevři https://trading212.com/legal-documentation/API-Terms_EN.pdf a přečti čl. 4.2, 6.2, 6.3;
  (2) pošli žádost o písemný souhlas na `info@trading212.com`, v kopii `press@trading212.com`
  (co Portfyl dělá, že používá API klíč uživatele jen ke čtení historie, že chceš uvést název a logo
  ve videu a na webu); (3) rozhodni, jestli do odpovědi necháš synchronizaci přes API v cloudu zapnutou.
- **Má vyjít:** písemná odpověď Trading 212 (souhlas, nebo odmítnutí) uložená v `docs/legal/` a zapsané
  rozhodnutí o synchronizaci přes API.
- **Stav:** 2026-12-19, Jakub Zoubek: žádost o souhlas Trading 212 odeslána, čeká se na odpověď
  (souhlas zatím není).

### [ ] 12.5 Dotaz na IBKR: Flex Web Service a logo (před otevřením registrací)
- **Proč:** IBKR vyžaduje u dodavatelů třetích stran schválení Compliance pro Web API; zda to platí i pro
  čtení reportů přes Flex Web Service s tokenem uživatele, jsme nezjistili. Obsah jejich webu (i logo) smí
  být bez písemného souhlasu použit jen pro osobní nekomerční účely.
- **Postup:** (1) pošli dotaz na `webapionboarding@interactivebrokers.com` a `media@ibkr.com` (co Portfyl čte,
  zda to vyžaduje schválení, žádost o použití názvu a loga); (2) odpověď ulož do `docs/legal/`.
- **Má vyjít:** písemná odpověď, zda je potřeba schválení (a případně zahájená žádost) a zda smíme použít logo.
- **Stav:** 2026-12-19, Jakub Zoubek: dotaz na IBKR odeslán, čeká se na odpověď (souhlas zatím není).

## 13. Frontend a PWA: ruční kontroly (W8, 2026-12-13)

Kód W8 je hotový a ověřený testy a buildy (report `docs/reports/2026-12-13-w8-verification.md`
na větvi `worktree-agent-a130fbd3ab9a0fba2`). Tady je to, co jde ověřit jen na skutečném
zařízení nebo s přihlášením a nasazenou verzí.
  2026-12-19, Claude (produkce, read-only): obě hlášky patří testerům, ne majiteli, a obě připojení je pořád ukazují. Čeká na rozhodnutí majitele: napsat jim, nebo text jednorázově vymazat.

### [ ] 13.1 Přihlášená aplikace na šířce 375 px
- **Proč:** veřejné stránky se na 375 px ověřily, přihlášená aplikace ne (potřebuje backend a účet).
- **Postup:** na skutečném telefonu (nebo emulaci 375 px) se přihlas a projdi Dashboard,
  Transakce, Cash a Nastavení; zkus i otevřít dialogy a tabulky.
- **Má vyjít:** nic nepřetéká do strany, nic se nepřekrývá, vše jde zmáčknout a přečíst.
- **Stav:**

### [ ] 13.2 Ikona na ploše, barva lišty a číselná klávesnice
- **Proč:** ikony, `manifest.webmanifest`, `theme-color` a `inputMode` se dají poznat jen na zařízení.
- **Postup:** (1) na iOS (Safari) i Androidu (Chrome) přidej web na plochu; (2) sleduj barvu
  horní lišty prohlížeče; (3) v poli s částkou (např. Cash) zkontroluj, že naskočí číselná klávesnice.
- **Má vyjít:** na ploše je ikona Portfylu (ne generický čtvereček), lišta má barvu motivu,
  u polí s částkou je číselná klávesnice.
- **Stav:**

### [ ] 13.3 Offline stránka
- **Proč:** minimální service worker (`frontend/public/sw.js`) má při výpadku sítě ukázat
  stránku „Jste offline / You're offline“ místo chyby prohlížeče. Funguje jen v cloud edici
  v produkčním buildu.
- **Postup:** po nasazení otevři web, v DevTools → Network zapni Offline (nebo zapni režim
  letadlo) a obnov stránku; potom síť vrať a obnov znovu.
- **Má vyjít:** offline se ukáže stránka „Jste offline“ (v jazyce prohlížeče); po obnovení sítě
  se načte normální aplikace a nezůstane zacachovaná stará verze (`sw.js` má `Cache-Control: no-cache`).
- **Stav:**

### [ ] 13.4 Web-vitals v PostHogu se souhlasem i bez něj
- **Proč:** měření rychlosti (`web_vital`) smí běžet jen po souhlasu s analytikou.
- **Postup:** po nasazení (1) v čistém okně souhlas s analytikou **odmítni**, projdi pár
  stránek a v PostHogu (Activity/Events) hledej `web_vital`; (2) v dalším čistém okně souhlas
  **přijmi**, projdi pár stránek a hledej `web_vital` znovu.
- **Má vyjít:** bez souhlasu žádná událost `web_vital`; se souhlasem události s hodnotami
  (LCP, CLS, INP…) a bez osobních údajů.
- **Stav:**

### [ ] 13.5 Čtečka obrazovky u grafů
- **Proč:** grafy mají textovou alternativu (`role="img"` s popisem z `lib/chartSummary.js`);
  jestli popis dává smysl, musí poslechnout člověk.
- **Postup:** zapni VoiceOver (macOS/iOS) nebo NVDA (Windows) a projdi graf výkonnosti, alokaci,
  cash a dividendy.
- **Má vyjít:** čtečka přečte srozumitelný popis (co graf ukazuje, rozsah, trend), ne „obrázek“
  nebo seznam čísel bez souvislosti.
- **Stav:**

## 14. Doporučovací program (W3-a, růstový plán G5)

Program je hotový v kódu a za vypínačem: `PORTFYL_REFERRALS_ENABLED` je ve výchozím stavu **vypnuté**
a zapíná se **až po** `PORTFYL_BILLING_ENABLED=1` (odměna se váže na platícího zákazníka).
Podmínky zapnutí jsou v `deploy/cloudrun.md`, oddíl „Referral program switches“. Nic z tohoto oddílu
se nedá dokázat jen testy: potřebuje skutečné přihlášení přes Firebase a Stripe sandbox.

### [ ] 14.1 Celý průchod: odkaz, registrace, první platba, odměna
- **Proč:** odměna (1 měsíc Pro) vzniká až po první zaplacené faktuře pozvaného. Řetěz
  odkaz, `/auth/session`, `referrals`, `billing_sync`, `entitlements` prověřují automatické testy
  jen po částech; jen živý průchod ukáže, že kód cestou nezmizí (například při přechodu mezi
  `portfyl.com` a `app.portfyl.com`).
- **Postup:**
  1. Na **zkušebním prostředí** (ne v produkci) nastav `PORTFYL_REFERRALS_ENABLED=1`, platný
     `PORTFYL_TRIAL_FINGERPRINT_KEY` (aspoň 32 znaků) a Stripe test klíče (CHECK 1.1, 1.2).
  2. Přihlas se účtem A (bez předplatného) a otevři Nastavení, kartu „Doporučte Portfyl“.
     Zkopíruj odkaz tlačítkem „Kopírovat odkaz“.
  3. V novém anonymním okně z **jiné sítě nebo zařízení než účet A** otevři zkopírovaný odkaz
     (`…/?ref=<kód>`). V adrese po načtení už `?ref=` nemá být.
  4. Klikni na registraci, zaregistruj účet B a dokonči e-mailové ověření **ve stejném okně,
     bez opětovného načtení stránky** (viz poznámka níže).
  5. U účtu B objednej Investor testovací kartou `4242 4242 4242 4242` a nech doběhnout webhook.
  6. Přihlas se zpět jako A: Nastavení, karta „Doporučte Portfyl“. Zkontroluj tarif ve Stripe
     a na stránce Plány.
  7. V PostHogu (po souhlasu) hledej `referral_link_copied` a `signup_started` se
     `source_surface = referral`.
- **Má vyjít:** karta u A ukazuje „Přátelé, kteří se přidali: 1“ a po platbě „Získané odměny: 1“;
  A má Pro na 30 dní (zdroj `referral grant`, ne Stripe), B má normální 10denní zkušební období
  a po zaplacení Investor. Karta nikdy neukáže, kdo se přidal. V DevTools, záložka Application
  (Local storage, Session storage, Cookies), není nikde uložený referral kód ani odkaz.
  Poznámka: plné načtení stránky nebo ověřovací odkaz z e-mailu kód zapomene (záměr, ePrivacy), takový
  zápis se k doporučovateli nepřiřadí. Pokud ten kód přesto zůstane, je to chyba.
- **Stav:**

### [ ] 14.2 Kontrola zneužití tiše odmítne a nic neprozradí
- **Proč:** doporučení sebe sama, stejný e-mail (včetně aliasu `jmeno+1@…`) nebo stejná IP
  se mají odmítnout bez jakéhokoli viditelného rozdílu (podmínky čl. 4a.6).
- **Postup:**
  1. Se zapnutým programem (CHECK 14.1, bod 1) zkopíruj odkaz účtu A.
  2. Ze **stejné sítě** jako A (stejná domácí nebo firemní IP) zaregistruj účet C přes odkaz.
  3. Zaregistruj účet D s e-mailem, který je aliasem e-mailu účtu A (`a+x@…`), přes odkaz.
  4. Porovnej, co C a D při registraci vidí, s tím, co vidí B z CHECK 14.1.
  5. U C i D objednej Investor testovací kartou.
  6. U A zkontroluj kartu a v databázi (jen čtení, zkušební) `referrals.status` obou řádků.
- **Má vyjít:** registrace C a D proběhne stejně jako B, bez hlášky. U A karta ukazuje
  „Přátelé, kteří se přidali“ včetně C a D (odmítnutí nikde nevidět), ale „Získané odměny“ se
  nezvýší. V databázi mají C a D `status = rejected` a důvod `ip_match`, resp. `email_match`.
- **Stav:**

### [ ] 14.3 Faktura zdarma pro platícího doporučovatele
- **Proč:** kdo už platí, má podle rozhodnutí z 2026-12-19 příští měsíc zdarma a potom zase platí. Kód je
  hotový a vypnutý. Ve zkušebním Stripe prošel na běžném předplatném, **ne** na předplatném přes Managed
  Payments, které Portfyl používá.
- **Postup:**
  1. Ve Stripe sandboxu vytvoř kupón podle `deploy/cloudrun.md`, „Free invoice for a referrer who already
     pays“ (sleva 100 %, Duration: Once), a jeho ID nastav jako `PORTFYL_REFERRAL_COUPON_ID`.
  2. Ve zkušebním prostředí zapni `PORTFYL_REFERRALS_ENABLED=1` a `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1`.
  3. Účet A si koupí předplatné. Účet B se zaregistruje přes odkaz A a zaplatí.
  4. Ve Stripe otevři předplatné A a zkontroluj slevu. Potom v sandboxu posuň čas (test clock) za další
     platbu a ještě jednou o měsíc dál.
- **Má vyjít:** další faktura A je 0 EUR, ta následující má zase plnou cenu. Když Stripe slevu odmítne pro
  chybějící oprávnění, přidej klíči *Coupons: Read* a zkus to znovu. Když ji odmítne kvůli Managed Payments,
  nech `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=0` a zapiš to sem.
- **Stav:**

### [ ] 14.4 Vrácení peněz pozvanému zruší odměnu
- **Proč:** rozhodnutí majitele z 2026-12-19: když pozvaný dostane peníze zpět, odměna doporučovatele se hned
  zruší, aby program nešel zneužít. Pozvanému se vrací celá částka jako dosud.
- **Postup:**
  1. Se zapnutým programem (14.1) nech B zaplatit a ověř, že A má odměnu.
  2. Na účtu B klikni na „Zde odstoupit od smlouvy“ (3.1).
  3. Zopakuj to s novým účtem, který místo odstoupení do 14 dnů smaže účet.
  4. Zopakuj to s doporučovatelem, který sám platí (14.3), dokud slevu ještě nevyužil.
- **Má vyjít:** B dostane celou částku zpět. A odměnu ztratí (Pro skončí, nebo ve Stripe zmizí sleva). Už
  využitá faktura zdarma se A zpětně neúčtuje. Zrušená odměna se dál počítá do limitu 12 za rok.
- **Stav:**

### [ ] 14.5 Po nasazení je program vypnutý a nikde se nic neukazuje
- **Proč:** program nesmí být vidět ani nic ukládat, dokud ho vlastník nezapne (fail closed).
- **Postup:**
  1. Na produkci (nebo zkušebním prostředí bez `PORTFYL_REFERRALS_ENABLED`) se přihlas.
  2. V DevTools, záložka Network, otevři Nastavení a zkontroluj odpověď `GET /api/referrals/me`.
  3. V Nastavení hledej kartu „Doporučte Portfyl“.
  4. Zaregistruj nový testovací účet přes odkaz `…/?ref=cokoli` a zkontroluj, že registrace proběhla
     bez chyby.
- **Má vyjít:** odpověď je `{"enabled": false}`, karta v Nastavení není a registrace s
  libovolným kódem proběhla normálně. V databázi nevznikl žádný řádek v `referral_codes` ani
  `referrals`.
- **Stav:**

### [ ] 14.6 Bezpečnostní kontrola tří globálních tabulek a právník
- **Proč:** `referral_codes`, `referrals` a `referral_rewards` jsou globální tabulky bez RLS (nesou jen ID
  uživatelů). Matice izolace má řádky označené „k potvrzení bezpečnostní revizí“; podmínky čl. 4a
  a zásady OOÚ jsou nerevidovaný návrh se značkami `[[PRÁVNÍK]]`/`[[ROZHODNOUT]]`.
- **Postup:**
  1. Nech projít `docs/security/tenant-isolation-matrix.md` (řádky Referral) a migraci
     `0030_referrals` bezpečnostní revizí; výsledek zapiš do matice.
  2. Pošli advokátovi čl. 4a, zásady OOÚ (čl. 2, 3, 6, 7) a poznámky bod 11 (otázky a až f).
  3. Rozhodni o době uchování `referrals` a `email_fingerprint` (návrh 365 dní) v
     `docs/compliance/zaznamy-o-cinnostech-zpracovani.md`.
- **Má vyjít:** matice izolace má potvrzení bez „k potvrzení“; z čl. 4a a zásad zmizely značky;
  doba uchování je rozhodnutá a zapsaná. Teprve potom smí být `PORTFYL_REFERRALS_ENABLED=1`.
- **Stav:**

