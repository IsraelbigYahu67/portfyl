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
- **Stav:**

---

## 2. Objednávka a potvrzení smlouvy

### [ ] 2.1 Informace před objednávkou a souhlas s okamžitým startem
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
- **Stav:**

### [ ] 2.2 Text tlačítka v checkoutu Link (snímek)
- **Proč:** tlačítko, kterým se platí, musí jasně říkat, že objednávka zavazuje
  k platbě (čl. 8 odst. 2). Checkout je Stripe/Link, ne náš kód.
- **Postup:** pokračuj z 2.1 do checkoutu, **neplať**, udělej snímek obrazovky celé
  stránky checkoutu a ulož ho do `docs/compliance/` (název s datem).
- **Má vyjít:** tlačítko zní např. „Subscribe“ / „Předplatit“ / „Pay“ (ne
  „Pokračovat“ ani „Další“). Přesný text zapiš sem. Pokud zní neutrálně, řekni
  Claudovi.
- **Stav:**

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
- **Stav:**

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
- **Stav:**

### [ ] 2.5 Účtenka od Link (snímek)
- **Proč:** kontrola, že potvrzení smlouvy a účtenka nejsou v rozporu.
- **Postup:** e-mail s účtenkou od Stripe/Link po platbě z 2.3 ulož jako snímek do
  `docs/compliance/`.
- **Má vyjít:** účtenka ukazuje částku včetně DPH a prodávajícího; zapiš sem, co
  obsahuje.
- **Stav:**

### [ ] 2.6 První faktura pokrývá zaplacený měsíc
- **Proč:** zaplacené období faktury (`lines.data[].period`) určuje, co zákazník
  zaplatil; od 2026-12-08 se z něj už nepočítá žádná poměrná část (vrací se
  všechno), ale kontrola potvrdí, že jde o jedinou měsíční platbu.
- **Postup:** ve Stripe Dashboardu (test) otevři fakturu z 2.3 a v JSON zobrazení se
  podívej na `lines.data[0].period.start` a `.end`.
- **Má vyjít:** začátek = čas objednávky, konec = o měsíc později (28–31 dní).
- **Stav:**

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
- **Stav:**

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
- **Stav:**

### [ ] 3.3 Tlačítko je vidět i po zrušení předplatného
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
- **Stav:**

### [ ] 3.4 Lhůta skončí po 14 dnech
- **Proč:** po lhůtě se odstoupit nedá; konec lhůty je v kódu nastavený velkoryse.
- **Postup:**
  1. Ve Stripe Dashboardu (test) → Billing → **Test clocks** vytvoř hodiny a na nich
     zákazníka; objednej za tohoto zákazníka.
  2. Posuň hodiny o 14 dní a 1 hodinu a obnov stránku Tarify.
  3. Posuň hodiny o další 2 dny a obnov stránku.
- **Má vyjít:** dokud běží 14. den (a pokud připadne na víkend nebo český svátek,
  až do konce dalšího pracovního dne), tlačítko je vidět; po uplynutí lhůty zmizí
  a `/api/billing/withdraw` vrátí `withdrawal_window_closed`. Stránka ukazuje
  poslední den lhůty podle českého data.
- **Stav:**

### [ ] 3.5 Verze souhlasu nemění vrácenou částku
- **Proč:** od 2026-12-08 se vrací všechno bez ohledu na verzi souhlasu u objednávky
  (dřívější verze `2026-11-24` a `2026-12-07` se nesmí chovat jinak než aktuální
  `2026-12-08`). Verze se jen ukládá do auditu.
- **Postup:** objednej; v testovací DB u posledního řádku `billing.checkout.created`
  v `audit_logs` změň `consent_version` na `2026-12-07` (pak zkus ještě na
  `2026-11-24` a na prázdnou hodnotu u dalších objednávek); pak odstup.
- **Má vyjít:** při každé verzi okno ukáže vrácení celé částky a ve Stripe je refund
  **celé** částky.
- **Stav:**

### [ ] 3.6 Smazání pracovního prostoru ve lhůtě
- **Proč:** smazání ve lhůtě je odstoupení; zákazník musí vidět částky a dostat
  potvrzení i po smazání účtu.
- **Postup:** nová objednávka → **Nastavení → Data a soukromí → Smazat** → projdi
  okno (odpočet 10 s) → potvrď.
- **Má vyjít:** okno výslovně říká, že smazáním odstupuješ, a ještě před potvrzením
  ukazuje „vrátíme X“ (celou zaplacenou částku); po smazání se ukáže vrácená částka;
  ve Stripe je refund celé částky; e-mail o odstoupení přišel na adresu účtu, i když
  účet už neexistuje.
- **Stav:**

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
- **Stav:**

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
- **Stav:**

---

## 4. Ostatní funkce z právní aktualizace 2026-12-07

### [ ] 4.1 E-mail při zablokování účtu (DSA)
- **Postup:** z `backend/` s admin `DATABASE_URL` a proměnnými Brevo spusť
  `python manage_beta.py revoke <testovací e-mail> --reason "Test: porušení čl. 10.3"`.
  Pak to samé zkus bez `--reason` u jiného testovacího účtu.
- **Má vyjít:** přihlášení zablokovaného účtu skončí chybou 401; na e-mail přijde
  zpráva s tím, co bylo omezeno, důvodem, článkem podmínek, informací, že rozhodl
  člověk, a jak podat námitku (support@portfyl.com). V auditu jsou
  `account.restricted` a `account.restriction_notice.sent`. Bez `--reason` příkaz
  odmítne a nic nezmění.
- **Stav:**

### [ ] 4.2 Export dat pro účet, který se nepřihlásí
- **Postup:** pro účet zablokovaný v 4.1 spusť
  `python manage_beta.py export <e-mail> --output-dir C:\temp\export-test`.
- **Má vyjít:** ve složce je JSON a ZIP s CSV za každý pracovní prostor; data
  odpovídají tomu, co účet měl; v auditu je řádek s `via: operator`.
- **Stav:**

### [ ] 4.3 Export na tarifu Free
- **Postup:** účet, který je po odstoupení z 3.1 na Free → Nastavení → Data
  a soukromí → stáhni JSON i ZIP.
- **Má vyjít:** oba soubory se stáhnou zdarma a obsahují i data funkcí, které Free
  nenabízí.
- **Stav:**

---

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
- **Stav:**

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

---

## 6. Technika

### [ ] 6.1 PostgreSQL sada (izolace tenantů)
- **Postup:** spusť Docker Desktop →
  `docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait` →
  `cd backend` → `python -m pytest tests/postgres/ -v`.
- **Má vyjít:** všechno zelené. Je to go/no-go brána pro betu.
- **Stav:**

### [ ] 6.2 Rychlé testy a buildy
- **Postup:** `cd backend` → `python -m pytest tests/ -q --ignore=tests/postgres`;
  `cd frontend` → `npm test`, `npm run test:cloud`, `npm run build`,
  `npm run build:cloud`; z kořene repozitáře
  `python scripts/build_obsidian_architecture.py --verify`.
- **Má vyjít:** všechno projde a poslední příkaz napíše „architecture graph is up to
  date“.
- **Stav:**

### [ ] 6.3 Zapnutí plateb v produkci
- **Předpoklad:** oddíly 1–5 a body 6.1–6.2 jsou odškrtnuté.
- **Postup:** podle `deploy/cloudrun.md`, oddíl „Stripe Managed Payments“ (ostré
  klíče, ceny, webhook, `PORTFYL_BILLING_ENABLED=1`); migrace před deployem.
- **Má vyjít:** první skutečná objednávka (tvou kartou, nejnižší tarif) projde body
  2.1, 2.3 a 3.1; po odstoupení dostaneš zpět celou zaplacenou částku.
- **Stav:**
