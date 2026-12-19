# Záznamy o činnostech zpracování (čl. 30 odst. 1 GDPR)

Stav k 2026-12-06, oddíly 2.1, 2.3, 2.4, 2.11 a 4 doplněny 2026-12-19 podle DirectCase (odpovědi 7 až 9). Interní dokument správce. **Nejde o právní poradenství** a nejde o
zveřejněný text pro uživatele (ten jsou Zásady ochrany osobních údajů v `docs/legal/`).
Je to osnova, kterou má provozovatel před veřejným spuštěním projít a podepsat.

Co dokument je: záznam podle čl. 30 odst. 1 GDPR, tedy účel, kategorie subjektů a údajů,
příjemci, třetí země a záruky, lhůty výmazu a bezpečnostní opatření pro každou činnost.
Technický soupis tabulek a toků zůstává v
[data-processing-inventory.md](data-processing-inventory.md) (dále „inventář“). Inventář
čl. 30 sám nesplňuje (chybí účely, kategorie subjektů a třetí země; viz
[ověření, téma 14](2026-12-06-legal-review/overeni/05-mazani-ropa-dpia.md)). Tento dokument
ho doplňuje, nenahrazuje.

Výjimka z čl. 30 odst. 5 (méně než 250 zaměstnanců) se neuplatní, protože zpracování není
příležitostné a týká se finančních údajů. Záznam je proto povinný i pro jednoho
podnikatele.

Značení: **OVĚŘIT** = fakt, který z kódu ani z dokumentace nejde potvrdit a musí ho zjistit
provozovatel. `[[ROZHODNOUT: …]]` = rozhodnutí vlastníka, které zatím nepadlo.
`[[DOPLNIT: …]]` = údaj, který zná jen vlastník. Kód je zdrojem pravdy; kde se kód a
inventář liší, platí kód.

## 0. Správce a obecné údaje (čl. 30 odst. 1 písm. a)

| Položka | Hodnota |
|---|---|
| Správce | `[[DOPLNIT: provozovatel]]` (fyzická osoba podnikající, jméno, IČO, místo podnikání) |
| Kontakt pro ochranu osobních údajů a podporu | support@portfyl.com (adresa Cloudflare Email Routing, přeposílá do schránky provozovatele) |
| Společný správce | žádný. Stripe/Link je samostatný správce u vlastních účelů (platba, daně, podvody); jeho role u dat, která mu Portfyl předává, je **OVĚŘIT** (viz oddíl 4) |
| Zástupce v EU | nepoužije se (správce je v ČR) |
| Pověřenec (DPO) | nejmenován; povinnost nevzniká (zásady píšou „`[[PRÁVNÍK: ověřit]]`“). Přehodnotit při DPIA, viz [dpia-screening.md](dpia-screening.md) |
| Vedoucí dozorový úřad | Úřad pro ochranu osobních údajů (ÚOOÚ), Praha |
| Edice | tento záznam se týká **cloudové edice** (`PORTFYL_EDITION=cloud`). Lokální edice je soukromá instance vlastníka bez dalších subjektů údajů |
| Odpovědná osoba za aktualizaci | `[[DOPLNIT: provozovatel]]`; záznam se aktualizuje ve stejné změně jako inventář (viz „Change-review trigger“ v inventáři) |

### Použité zkratky pro bezpečnostní opatření (čl. 30 odst. 1 písm. g)

Opatření jsou společná, proto je u každé činnosti jen odkaz. Podrobnosti jsou v hubech
architektury.

| Kód | Opatření | Kde je popsáno |
|---|---|---|
| TOM-1 | Izolace tenantů: aplikační podmínky na workspace + vynucené PostgreSQL RLS na všech tenantových tabulkách; veřejná API používají UUID, ne celočíselné klíče | [[Tenancy and RLS]] |
| TOM-2 | Šifrování tajemství: API klíče brokerů a Discord webhook v obálkovém šifrování (Google Cloud KMS), konfigurace v Secret Manageru | [[Secrets and security]] |
| TOM-3 | Identita a relace: Firebase Authentication, vlastní neprůhledná odvolatelná relace (v databázi jen digest tokenu), CSRF token, limit nečinnosti 14 dní a platnost nejvýše 30 dní, e-mail o přihlášení z nového zařízení | [[Auth and sessions]] |
| TOM-4 | Okraj a zneužití: TLS a ochrana přes Cloudflare, bezpečnostní hlavičky (CSP), omezení počtu požadavků s HMAC klíči místo syrové IP, Turnstile při vzniku nové identity | [[Secrets and security]], [[Auth and sessions]] |
| TOM-5 | Logy a audit: redakce tajemství v logách, bez těl požadavků a obsahu portfolia; audit log bezpečnostních akcí | [[Secrets and security]], [[Jobs and Cloud Scheduler]] |
| TOM-6 | Klíčované otisky (HMAC-SHA256, oddělené verzí a účelem) místo syrových hodnot; klíč mimo databázi v Secret Manageru | [[Free trial]] |
| TOM-7 | Mazání: okamžité smazání workspace a identity na žádost uživatele, denní úklidová úloha s pevnými lhůtami | [[Account deletion and data lifecycle]] |
| TOM-8 | Zálohy: Neon PITR (dnes 6 hodin; zásady slibují „nejvýše 7 dní“) | [[Database and migrations]], [[private-test-retention-policy]] |
| TOM-9 | Organizační: jediný provozovatel s přístupem k produkci, přístup pro testery přes pozvánky, migrace jen explicitně, DPA s dodavateli (**OVĚŘIT**, viz oddíl 4) | [[Deploy and operations]] |

## 1. Přehled činností

| # | Činnost | Hlavní právní základ | Stav |
|---|---|---|---|
| 1 | Účet a přihlášení | smlouva; bezpečnost: oprávněný zájem | v provozu |
| 2 | Data portfolia a importy | smlouva | v provozu |
| 3 | Synchronizace přes API brokerů | smlouva (na pokyn uživatele) | v provozu |
| 4 | Fakturace (Stripe) | smlouva; zákonná povinnost | kód hotov, platby vypnuty do `PORTFYL_BILLING_ENABLED=1` |
| 5 | Otisky proti zneužití zkušebního období | oprávněný zájem | v provozu |
| 6 | Doporučovací program | smlouva; kontrola zneužití: oprávněný zájem | kód hotov, vypnut (`PORTFYL_REFERRALS_ENABLED`) |
| 7 | Pozvánky do bety | **OVĚŘIT** (oprávněný zájem, nebo předsmluvní krok) | v provozu |
| 8 | Transakční a bezpečnostní e-maily (Brevo) | smlouva; e-mail o novém přihlášení: oprávněný zájem | v provozu |
| 9 | Podpora | smlouva; zákonná povinnost; právní nároky | v provozu |
| 10 | Bezpečnostní logy a audit | oprávněný zájem | v provozu |
| 11 | Analytika (PostHog) | souhlas | **vypnuto** v produkci |
| 12 | Dotazy na tržní data | smlouva | v provozu |
| 13 | Korporátní akce brokerů | smlouva | v provozu |

---

## 2. Činnosti

### 2.1 Účet a přihlášení

| Položka | Obsah |
|---|---|
| Účel | Vytvoření a správa účtu, ověření e-mailu, přihlášení (e-mail a heslo, nebo Google), relace a seznam přihlášených zařízení, doložení věku 18+ a přijetí podmínek, kontrola proti robotům při vzniku nové identity |
| Právní základ | Účet a přihlášení: čl. 6 odst. 1 písm. b). Záznam o přijetí podmínek, seznam zařízení a Turnstile: čl. 6 odst. 1 písm. f) (zásady u záznamu o přijetí uvádějí `[[PRÁVNÍK: ověřit právní základ]]`) |
| Subjekty údajů | Uživatelé a zájemci s nedokončenou registrací |
| Kategorie údajů | E-mail, jméno z účtu Google (jen při přihlášení přes Google), Firebase UID, časy ověření a vytvoření, user agent, dvoupísmenný kód země, který backendu předává Cloudflare Worker v hlavičce `X-Portfyl-Country` (záložně `CF-IPCountry`; IP se s relací neukládá), digesty tokenů relace a CSRF, verze podmínek a zásad, potvrzení 18+, čas a způsob registrace. Heslo ukládá jen Firebase. Turnstile: token a IP klienta jdou jednorázově ke Cloudflare, Portfyl je neukládá |
| Příjemci a zpracovatelé | Google Firebase Authentication (zpracovatel), Google Cloud Run a Neon (zpracovatelé), Cloudflare (jedna role: zpracovatel pro DNS, CDN, TLS a ochranu; Turnstile je popsán zvlášť: Cloudflare může údaje z Turnstile využít i k vlastním účelům a pak by byl v této části samostatným správcem, **OVĚŘIT** podle aktuálních podmínek Turnstile a smlouvy o zpracování), Brevo (e-maily, viz 2.8). **Google Identity Services**: skript se načte až po kliknutí na „Pokračovat přes Google“ (v okně pro smazání pracovního prostoru po kliknutí na „Potvrdit přes Google“), ne při zobrazení stránky ani při najetí myší (závisí na úloze T3.5); Google tak dostane IP a údaje prohlížeče až po kliknutí a pak je samostatný správce |
| Třetí země | Firebase Authentication zpracovává data **výhradně v USA** (zásady chybně uvádějí „EU/USA“). Záruka: EU-U.S. DPF, Google LLC je aktivní do 13. 9. 2027, záložně SCC v DPA. Cloudflare, Inc.: DPF do 15. 9. 2027, SCC záloha. Cloud Run `europe-west1` (Belgie), Neon `aws-eu-central-1` (Frankfurt; region ověřil provozovatel v konzoli 2026-12-06) |
| Lhůty výmazu | Účet: po dobu existence, smazání je okamžité a nevratné včetně identity ve Firebase (při posledním workspace). Relace: platnost nejvýše 30 dní, záznam se maže 30 dní po konci platnosti. Nedokončená registrace (`terms_acceptances` bez uživatele): 14 dní (`PENDING_ACCEPTANCE_MAX_AGE_DAYS` v `legal_acceptance.py`). Neověřený účet ve Firebase se maže automaticky po 14 dnech (`UNVERIFIED_ACCOUNT_RETENTION` v `firebase_unverified_cleanup.py`) dalším krokem denní úlohy (`PORTFYL_FIREBASE_UNVERIFIED_CLEANUP`: nejdřív asi týden `dry_run`, pak `on`); **OVĚŘIT** v provozu po zapnutí. Zásady uvádějí 14 dní. |
| Bezpečnostní opatření | TOM-1, TOM-3, TOM-4, TOM-7 |
| Zdroje | Tabulky `users`, `memberships`, `workspaces`, `auth_sessions`, `terms_acceptances`, `user_settings`. Moduly `auth.py`, `routers/auth.py`, `firebase_identity.py`, `legal_acceptance.py`, `session_devices.py`, `turnstile.py`, `account_deletion.py` |

Otevřeno: e-mail o novém přihlášení (2.8) se opírá o oprávněný zájem, zásady ale u všech
transakčních e-mailů uvádějí smlouvu. Plný User-Agent v auditu viz 2.10.

### 2.2 Data portfolia a importy

| Položka | Obsah |
|---|---|
| Účel | Poskytování služby: výpočty výkonnosti a alokace, dividendy, daňové a hotovostní přehledy, import souborů z brokerů (T212 CSV, IBKR Flex XML, Degiro, XTB), poznámky, sledované tituly a cenová upozornění, JSON export, volitelná oznámení do Discordu |
| Právní základ | Čl. 6 odst. 1 písm. b). Export na žádost: čl. 20 |
| Subjekty údajů | Uživatelé; nepřímo osoby uvedené ve volných textech (poznámky, názvy brokerů v požadavcích), pokud je uživatel zadá. **OVĚŘIT**, zda importované soubory obsahují jméno držitele účtu a zda se ukládá |
| Kategorie údajů | Finanční údaje o majetku: portfolia, transakce, tickery, počty, ceny, měny, hotovost, dividendy, opce, poznámky, cílové alokace, požadavky na brokery (volný text), nastavení benchmarků, upozornění a watchlisty. Dočasný záznam pro vrácení posledního importu (24 hodin, uložen jako nastavení workspace). Zašifrovaná adresa Discord webhooku |
| Příjemci a zpracovatelé | Neon a Cloud Run (zpracovatelé). OpenFIGI (Bloomberg) dostává ISIN a burzu při převodu na ticker (samostatný správce, bez identifikátoru uživatele). Discord jen na pokyn uživatele |
| Třetí země | Neon: DPF Databricks, Inc. a Neon, LLC (zásady chybně uvádějí „Neon Inc.“). OpenFIGI: Bloomberg L.P. je v DPF, **OVĚŘIT**, zda je OpenFIGI mezi kryté entity. Discord, Inc.: stav „Re-certification under Review“, jde o cíl vybraný uživatelem |
| Lhůty výmazu | Po dobu existence workspace, smazání kaskádou při smazání účtu. Záznam pro vrácení importu 24 hodin. Dividendová deduplikace 400 dní, odeslané fronty oznámení 90 dní. PITR záloha viz TOM-8 |
| Bezpečnostní opatření | TOM-1, TOM-2, TOM-5, TOM-7, TOM-8 |
| Zdroje | Tabulky `portfolios`, `transactions`, `cash_interest_rates`, `options_trades`, `trade_notes`, `watchlists`, `watchlist_items`, `benchmarks`, `benchmark_components`, `allocation_targets`, `broker_requests`, `price_alerts`, `dividend_notifications`, `discord_webhooks`, `notification_outbox`, `usage_counters`, `usage_reservations`. Moduly `routers/portfolio.py`, `importers/`, `import_undo.py`, `workspace_export.py` |

### 2.3 Synchronizace přes API brokerů

| Položka | Obsah |
|---|---|
| Účel | Na pokyn uživatele stahovat transakce, zůstatky a pozice z Trading 212, IBKR (Flex) a eToro; u Polymarketu načíst pozice podle adresy peněženky (dnes v aplikaci žádné rozhraní pro Polymarket není) |
| Právní základ | Čl. 6 odst. 1 písm. b); připojení si uživatel zvolí sám a může ho kdykoli odpojit |
| Subjekty údajů | Uživatelé |
| Kategorie údajů | Zašifrované API klíče a tokeny, klíčovaný otisk čísla účtu u brokera (`account_fingerprint`), stav a pokrytí synchronizace, zůstatky a pozice, dočasné surové záznamy obchodů a dividend (`broker_sync_events`), historie běhů synchronizace. Polymarket: veřejná adresa peněženky (ukládá se v poli `api_key`, **OVĚŘIT**, zda je šifrovaná) |
| Příjemci a zpracovatelé | Google Cloud KMS a Cloud Tasks (zpracovatelé). Trading 212, Interactive Brokers, eToro a Polymarket jsou samostatní správci zvolení uživatelem. Neon |
| Třetí země | KMS klíč je v `europe-west3` (Frankfurt) v **jiném GCP projektu** (`portfyl-cloud-fstxby`) než Cloud Run. Brokeři a Polymarket: předání vychází z pokynu uživatele; místo zpracování u jednotlivých brokerů **OVĚŘIT**. Polymarket není na seznamu DPF; až bude rozhraní, předání adresy peněženky jen po výslovném informovaném souhlasu (čl. 49 odst. 1 písm. a), DirectCase 8.3) |
| Lhůty výmazu | Připojení se maže odpojením nebo smazáním workspace. Surové záznamy: 14 dní po dokončení, selhání nebo zrušení; superseded `needs_review` 90 dní; nedokončené běhy se nemažou podle stáří. Pozice se při každé synchronizaci atomicky nahrazují |
| Bezpečnostní opatření | TOM-1, TOM-2, TOM-5, TOM-6 (otisk účtu), TOM-7 |
| Zdroje | Tabulky `broker_connections`, `broker_balances`, `broker_positions`, `broker_sync_runs`, `broker_sync_events`, `polymarket_positions`. Moduly `routers/broker.py`, `routers/ibkr.py`, `routers/etoro.py`, `routers/polymarket.py`, `t212_sync.py`, `etoro_client.py`, `secrets_crypto.py`, `backfill_trigger.py` |

### 2.4 Fakturace (Stripe)

| Položka | Obsah |
|---|---|
| Účel | Prodej předplatného Investor a Pro přes Stripe Managed Payments (Link je merchant of record, prodávajícím je Portfyl), správa předplatného, odstoupení a vrácení peněz, e-mail o neúspěšné platbě a o odstoupení, denní sladění stavu se Stripe, vedení účetních záznamů |
| Právní základ | Čl. 6 odst. 1 písm. b). Naše účetní a daňové záznamy: čl. 6 odst. 1 písm. c). Ochrana nároků a audit souhlasu s okamžitým zahájením: čl. 6 odst. 1 písm. f) |
| Subjekty údajů | Uživatelé s placeným plánem nebo pokusem o objednávku |
| Kategorie údajů | Stripe ID zákazníka, předplatného a ceny, plán, stav, konec období, naplánovaná změna plánu, kopie e-mailu a jazyka pro e-mail o neúspěšné platbě (`billing_customers.notice_email`, `notice_lang`, příznak `past_due_notified_at`), záznamy o oznámeních Stripe (`stripe_events`: ID události, typ, ID objektu, stav, poslední chyba), audit souhlasu (`billing.checkout.created`: plán, příznak souhlasu, verze souhlasu). **Údaje o kartě Portfyl nikdy nedostane** |
| Příjemci a zpracovatelé | Stripe, LLC a Sold through Link, LLC (Stripe Managed Payments), Brevo (e-maily), Neon. Stripe dostává e-mail účtu, UUID workspace a plán. Role Stripe: zpracovatel u dat, která mu Portfyl předává, a samostatný správce u vlastních účelů; přesné rozdělení u Managed Payments je **OVĚŘIT** (otázka pro advokáta) |
| Třetí země | Stripe, LLC je v DPF aktivní, záložně SCC v Stripe DPA (Data Transfers Addendum). **Sold through Link, LLC není na seznamu DPF** pod tímto názvem, jak je předání kryto, je **OVĚŘIT**. Irské entity Stripe jako správce pro EHP |
| Lhůty výmazu | `billing_customers` a `subscriptions` kaskádou s workspace. `stripe_events` ve stavu `processed`/`ignored` maže denní úloha 90 dní po zpracování (`retention.purge_stripe_events`, `STRIPE_EVENT_RETENTION`, migrace 0034), shodně se zásadami (identifikátory objektů ze Stripe jsou pseudonymizované osobní údaje). Zákazník ve Stripe se maže hned po smazání účtu, při selhání ho denní úloha zkouší znovu (`stripe_erasure.py`). Doklady drží Link. Vlastní účetnictví Portfyl 5 let (§ 31 zák. 563/1991 Sb.), u daňových dokladů 10 let (§ 35 zák. 235/2004 Sb.), pokud je Portfyl plátce DPH (**OVĚŘIT**, daňový poradce) |
| Bezpečnostní opatření | TOM-1, TOM-2 (klíč Stripe a podpis webhooku v Secret Manageru), TOM-5, TOM-7 |
| Zdroje | Tabulky `billing_customers`, `subscriptions`, `stripe_events`. Moduly `routers/billing.py`, `billing_sync.py`, `billing_notices.py`, `billing_preview.py`, `stripe_client.py`, `account_deletion.py`. Hub [[Billing and Stripe]] |

Poznámka: sloupec `billing_customers.notice_email` (migrace `0032_billing_notice_state`)
v inventáři zatím chybí.

### 2.5 Otisky proti zneužití zkušebního období

| Položka | Obsah |
|---|---|
| Účel | Poskytnout jedno bezplatné 10denní zkušební období Pro na osobu a rozpoznat opakování |
| Právní základ | Čl. 6 odst. 1 písm. f). Posouzení: [trial-fingerprint-balancing-test.md](trial-fingerprint-balancing-test.md) |
| Subjekty údajů | Osoby, které se registrují, včetně těch, které už účet smazaly |
| Kategorie údajů | Klíčované HMAC otisky: kanonický e-mail (`trial_identities`), IP klienta, IPv6 zkrácená na /64 (`trial_ip_marks`), číslo účtu u brokera nebo identifikátory 5 nejstarších importovaných transakcí (`trial_broker_marks`). Dále `trial_grants` (začátek, konec, důvod ukončení) a příznak `trial_withheld`. Klíč je u nás, proto jde o **pseudonymizované osobní údaje**, ne o anonymní (C-413/23 P) |
| Příjemci a zpracovatelé | Neon a Cloud Run (zpracovatelé); klíč v Secret Manageru. Žádný jiný příjemce |
| Třetí země | Přímo žádné; infrastruktura viz 2.1 |
| Lhůty výmazu | **Rozhodnuto 2026-12-06:** e-mail a broker **90 dní**, IP 30 dní, denní úloha `account_deletion_cleanup`. Přežívají smazání účtu záměrně. Zásady CS a EN uvádějí 90 dní a konstanty `IDENTITY_RETENTION` a `BROKER_MARK_RETENTION` v `trials.py` jsou od 2026-12-06 také 90 dní. Limit zkušebních období z jedné IP: nejvýše 5 za 30 dní (`IP_TRIAL_LIMIT`, `IP_WINDOW`), shodně se zásadami |
| Bezpečnostní opatření | TOM-1 (tabulka `trial_grants`), TOM-6, TOM-7. Globální tabulky jsou mimo RLS (viz [tenant-isolation-matrix](../security/tenant-isolation-matrix.md)) |
| Zdroje | Tabulky `trial_grants`, `trial_identities`, `trial_ip_marks`, `trial_broker_marks`. Moduly `trials.py`, `account_identity.py`, `routers/auth.py`, `jobs.py`. Hub [[Free trial]] |

Námitka a výmaz se dnes řeší ručně: provozovatel znovu spočítá otisk z hodnoty, kterou mu
subjekt pošle, a řádek smaže; vyhoví se vždy, jakmile jde otisk dohledat (po výmazu může vzniknout
nárok na nové zkušební období). Evidence takových žádostí je ruční (viz 2.9).

### 2.6 Doporučovací program

| Položka | Obsah |
|---|---|
| Účel | Doporučovatel získá měsíc Pro, když pozvaný workspace poprvé zaplatí; kontrola zneužití (doporučení sebe sama, duplicitní účty) |
| Právní základ | Provoz programu: čl. 6 odst. 1 písm. b) (zásady: `[[PRÁVNÍK: ověřit právní základ vůči pozvanému]]`). Kontrola zneužití: čl. 6 odst. 1 písm. f) |
| Subjekty údajů | Doporučovatelé a pozvaní uživatelé |
| Kategorie údajů | Hash osobního kódu (`code_hash`), interní ID uživatelů a workspace, stav a důvod doporučení, časy, záznam odměny. Pro kontrolu zneužití se používá **živé porovnání** kanonického e-mailu pozvaného s e-mailem účtu doporučovatele (nic se neukládá) a **otisk brokera** ze zkušebního období (`trial_broker_marks`); IP se u doporučení nepoužívá. Sloupce `referral_codes.email_fingerprint` a `ip_fingerprint` se přestanou číst i psát a zruší se (plán T4.3, T5.1). Doporučovatel vidí jen počty (včetně „nesplnilo podmínky: N“), nikdy kdo se přidal |
| Příjemci a zpracovatelé | Neon a Cloud Run. Stripe kredit pro platícího doporučovatele **není implementován**, jen se eviduje |
| Třetí země | Žádné přímé |
| Lhůty výmazu | **Rozhodnuto 2026-12-19:** záznamy o doporučení (`referrals`, `referral_rewards`, kód) se drží **1 rok po přiznání odměny nebo po odmítnutí** doporučení a maží se nejpozději se smazáním účtu doporučovatele; **nevyužité odměny smazáním účtu doporučovatele zanikají** (podmínky čl. 4a a zásady čl. 6 to uvádějí). `referrals`: při smazání pozvaného zůstává řádek s `referred_*` = NULL (aby nešel vynulovat roční limit 12 odměn). `email_fingerprint` a `ip_fingerprint` se ruší (nic se neukládá, věkový purge odpadá). Provedení: plán T4.3 a T5.1. `[[PRÁVNÍK: ověřit 1 rok a zánik nevyužité odměny]]` |
| Bezpečnostní opatření | TOM-6, TOM-7. Globální tabulky bez RLS a bez DELETE oprávnění; **RLS postoj čeká na bezpečnostní revizi** |
| Zdroje | Tabulky `referral_codes`, `referrals`, `referral_rewards`. Moduly `referrals.py`, `routers/referrals.py`, `trials.py`, `billing_sync.py`. Hub [[Referrals]] |

Program je vypnutý. Zapnout se smí až po `PORTFYL_BILLING_ENABLED=1`, po rozšíření balancing
testu na tento účel a po opětovném screeningu DPIA ([dpia-screening.md](dpia-screening.md)).

### 2.7 Pozvánky do bety

| Položka | Obsah |
|---|---|
| Účel | Omezit vznik účtu v uzavřené betě na předem pozvané e-maily |
| Právní základ | **OVĚŘIT**: oprávněný zájem na řízeném přístupu (čl. 6 odst. 1 písm. f), nebo opatření před uzavřením smlouvy na žádost subjektu (písm. b). Zásady CS a EN uvádějí oprávněný zájem (čl. 6 odst. 1 písm. f) |
| Subjekty údajů | Pozvaní testeři |
| Kategorie údajů | Normalizovaný e-mail, stav (`invited`, `accepted`, `revoked`), `expires_at`, `accepted_at`, `revoked_at`, časy. Cloudflare Access navíc drží seznam povolených e-mailů pro jednorázový PIN (**OVĚŘIT**, zda je stále použit) |
| Příjemci a zpracovatelé | Neon (zpracovatel), Cloudflare Access (zpracovatel). Provozovatel přes `manage_beta.py` |
| Třetí země | Cloudflare viz 2.1 |
| Lhůty výmazu | **Rozhodnuto 2026-12-06:** e-mailová adresa se smaže **30 dní** poté, co pozvánka vyprší nebo je zrušena (`retention.purge_beta_invites`, `BETA_INVITE_RETENTION`, denní úloha; původních 90 dní zkráceno podle DirectCase 9.3); přijatá pozvánka zůstává, dokud existuje uživatel s tímto e-mailem (beta brána ji vyžaduje při každém přihlášení), a smaže se **ihned** se smazáním účtu (`account_deletion.py`). Zásady CS a EN to uvádějí |
| Bezpečnostní opatření | TOM-4 (Cloudflare Access), TOM-9. Tabulka je globální |
| Zdroje | Tabulka `beta_invites`. Moduly `beta_access.py`, `manage_beta.py`, `routers/auth.py` |

Tabulka je nyní v inventáři (`data-processing-inventory.md`) i v zásadách.

### 2.8 Transakční a bezpečnostní e-maily (Brevo)

| Položka | Obsah |
|---|---|
| Účel | Provoz a zabezpečení účtu: ověření e-mailu, reset hesla, upozornění na změnu hesla, oznámení o smazání účtu, upozornění na přihlášení z nového zařízení nebo země, potvrzení odstoupení, upozornění na neúspěšnou platbu. Nejde o marketing |
| Právní základ | Čl. 6 odst. 1 písm. b). **E-mail o novém přihlášení: čl. 6 odst. 1 písm. f)** (bezpečnost účtu), zásady dnes uvádějí smlouvu, **OVĚŘIT** a sjednotit |
| Subjekty údajů | Uživatelé |
| Kategorie údajů | E-mail příjemce, jazyk, obsah zprávy (jednorázový odkaz; u upozornění na přihlášení zařízení, země a čas; u neúspěšné platby plán a částka), druh zprávy jako štítek. Portfyl žádnou kopii ani frontu neukládá. Firebase fallback e-maily jdou rovněž přes Brevo SMTP |
| Příjemci a zpracovatelé | Brevo (smluvní strana Brevo SAS, Paříž, zpracovatel; DPA je Příloha 3 jejich podmínek a vzniká přijetím podmínek). Brevo přepisuje odkazy přes sledovací doménu (`sendibt2.com`) |
| Třetí země | Hosting OVH (Francie) a GCP (Belgie). Podzpracovatelé v USA, Indii a Německu: SCC a DPF (Brevo, Inc. je aktivní). `[[DOPLNIT: přesný název a sídlo smluvní strany podle faktury]]` |
| Lhůty výmazu | U nás nic. U Brevo jsou logy transakčních e-mailů ve výchozím nastavení uchovány bez omezení (**OVĚŘIT** na živém účtu) `[[ROZHODNOUT: nastavit retention rule v Brevo; návrh 30 dní, a podle toho upravit zásady]]` |
| Bezpečnostní opatření | TOM-2 (API klíč v Secret Manageru), TOM-3, TOM-5 (v logu jen druh, jazyk a kód důvodu) |
| Zdroje | Moduly `emails/` (`catalog.py`, `transport.py`, `notify.py`), `routers/auth_email.py`, `sign_in_alerts.py`, `billing_notices.py`. Hub [[Emails]] |

### 2.9 Podpora

| Položka | Obsah |
|---|---|
| Účel | Odpovědi na dotazy a reklamace, vyřízení žádostí subjektů údajů, řešení incidentů |
| Právní základ | Čl. 6 odst. 1 písm. b) a c); ochrana právních nároků čl. 6 odst. 1 písm. f) |
| Subjekty údajů | Uživatelé a zájemci, kteří napíšou |
| Kategorie údajů | E-mail odesílatele, obsah zprávy, případné přílohy. Zásady uživatelům říkají, aby neposílali přihlašovací údaje a syrová finanční data |
| Příjemci a zpracovatelé | Cloudflare Email Routing (zpracovatel) přeposílá na adresu provozovatele. **OVĚŘIT**, kdo schránku provozuje (konzumní účet Gmail by znamenal jiný režim než firemní DPA) |
| Třetí země | Cloudflare: DPF, SCC záloha. Poskytovatel schránky: **OVĚŘIT** |
| Lhůty výmazu | Běžná komunikace 1 rok od vyřízení; reklamace, odstoupení, stížnosti a žádosti podle GDPR 3 roky od vyřízení (shodně se zásadami, čl. 6). **Evidence žádostí o výmaz a námitek je ruční** (rozhodnuto 2026-12-19): štítek `Podpora-3roky` ve schránce podpory a stručná tabulka (datum, druh, výsledek, datum výmazu) bez smazaného e-mailu a otisku, 3 roky; postup a čtvrtletní úklid v `CHECK.md` 5.10 |
| Bezpečnostní opatření | TOM-9. Žádný nástroj pro podporu v aplikaci neexistuje |
| Zdroje | Bez tabulek ani kódu. Nastavení v Cloudflare (`deploy/cloudflare/`, `deploy/cloudrun.md`) |

### 2.10 Bezpečnostní logy a audit

| Položka | Obsah |
|---|---|
| Účel | Bezpečnost služby, odhalení a vyšetření incidentů, omezení zneužití, měření využití limitů plánů, provozní zdraví úloh |
| Právní základ | Čl. 6 odst. 1 písm. f); souvisí s povinností zabezpečení podle čl. 32 |
| Subjekty údajů | Uživatelé a návštěvníci |
| Kategorie údajů | Audit log (akce, aktér, cíl, omezená metadata; u přihlášení **celý User-Agent**; u objednávky souhlas s okamžitým zahájením; události zkušebního období a doporučení), relace (user agent, země), HMAC čítače omezení požadavků, čítače a rezervace využití, `job_runs`, `data_migration_runs`. Cloud Logging: korelační ID, trasa, stav, doba. **OVĚŘIT**, zda žádosti v logu Cloud Run nesou IP adresu klienta |
| Příjemci a zpracovatelé | Google Cloud Logging (zpracovatel), Cloudflare (zpracovatel), Neon |
| Třetí země | Logovací buckety `_Default` a `_Required` jsou v lokaci **global**, ne v EU (zásady uvádějí „EU – Belgie“). Záruka: DPF Google LLC. `[[ROZHODNOUT: regionální log bucket a přesměrování sinku, nebo vědomě přijmout a napsat do zásad]]` |
| Lhůty výmazu | Audit log: po dobu existence účtu, mizí s účtem. Nové záznamy přihlášení ukládají jen hrubý druh zařízení (např. „Chrome 131 / Windows“) a denní úloha po 90 dnech odstraní User-Agent i ze starších záznamů (`retention.purge_audit_user_agents`, migrace 0034). Cloud Logging `_Default` 30 dní, `_Required` 400 dní (jen auditní záznamy správy GCP). Relace 30 dní po neplatnosti. Čítače omezení minuty. Rezervace využití 90 dní. Neon PITR viz TOM-8; **na plánu Scale by okno bylo až 30 dní**, takže zásady „nejvýše 7 dní“ by neplatily |
| Bezpečnostní opatření | TOM-1, TOM-3, TOM-4, TOM-5, TOM-7 |
| Zdroje | Tabulky `audit_logs`, `auth_sessions`, `rate_limit_buckets`, `usage_counters`, `usage_reservations`, `job_runs`, `data_migration_runs`. Moduly `audit.py`, `rate_limit.py`, `data_retention.py`, `routers/auth.py`, `jobs.py` |

### 2.11 Analytika (PostHog) a chybové zprávy (Sentry)

| Položka | Obsah |
|---|---|
| Stav | **PostHog je v produkci vypnutý.** `VITE_POSTHOG_KEY` a `VITE_POSTHOG_HOST` zůstávají prázdné, `AnalyticsProvider` padá na prázdný adaptér. **Sentry na serveru je v produkci zapnutý** (`SENTRY_DSN` nastaven, zjištěno 2026-12-19; organizace v regionu EU `de.sentry.io`); Sentry ve frontendu (`VITE_SENTRY_DSN`) je vypnutý. Sentry: účel zabezpečení a řešení chyb, oprávněný zájem (čl. 6 odst. 1 písm. f), viz zásady čl. 3); filtr `_scrub_event` v `backend/error_monitoring.py` posílá z hlaviček jen Host, User-Agent, Accept, Content-Type a Content-Length a maže cookies, tělo požadavku, prostředí a IP; adresy požadavků mají jít bez identifikátoru portfolia (závisí na úloze T3.6) |
| Účel (po zapnutí) | Měření aktivace a trychtýře registrace |
| Právní základ | Souhlas (čl. 6 odst. 1 písm. a) a § 89 odst. 3 zák. 127/2005 Sb.); před souhlasem se SDK ani nenačte |
| Subjekty údajů | Návštěvníci a uživatelé, kteří souhlasí |
| Kategorie údajů | 12 událostí z pevného seznamu a jejich povolené vlastnosti, interní ID uživatele přes `identify()` (pseudonymní). Knihovna navíc automaticky přidává `$current_url`, `$referrer`, `$browser_language`; **IP** podle nastavení projektu (**OVĚŘIT**, kód `ip:false` nenastavuje) |
| Příjemci a zpracovatelé | PostHog Inc. (PostHog Cloud EU, Frankfurt), zpracovatel. DPA se musí vygenerovat a podepsat v `app.posthog.com/legal` **před** zapnutím. Sentry: Functional Software, Inc., zpracovatel; DPA Sentry je součástí jeho podmínek (**OVĚŘIT** přijetí v nastavení organizace) |
| Třetí země | PostHog Inc. je v DPF aktivní, SCC modul 2 v DPA. Sentry.io v DPF aktivní |
| Lhůty výmazu | Události 1 rok (nastavení projektu). **Profil osoby zůstává, dokud se nesmaže**; zásady slib „až 1 rok“ pro profil už neobsahují a doba uchování je v nich `[[OVĚŘIT]]` (ověří úloha T3.5). Cookie souhlasu s analytikou ukládá rozhodnutí, verzi textu a čas, 180 dní (závisí na úloze T3.5). Backend PostHog nevolá a při smazání účtu nic nemaže |
| Bezpečnostní opatření | Seznam povolených událostí vynucuje `sanitizeEvent()` v `eventContract.js`; session replay, ankety a exception-autocapture jsou vypnuté |
| Zdroje | `frontend/src/analytics/` (`eventContract.js`, `analyticsClient.js`, `AnalyticsProvider.jsx`), `backend/error_monitoring.py`, `frontend/src/errorMonitoring.js`; runbook `docs/operations/posthog-activation-analytics.md` |

**Podmínky před zapnutím (rozhodnutí vlastníka 2026-12-06: analytiku chce zapnout později,
dnes je vypnutá).** Musí být splněny právě tyto tři:

1. podepsaná DPA s PostHogem;
2. implementované smazání osoby v PostHogu při smazání účtu (PostHog API,
   `delete_events=true`, přesný endpoint **OVĚŘIT**);
3. znovu provedené DPIA screening ([dpia-screening.md](dpia-screening.md)).

### 2.12 Dotazy na tržní data

| Položka | Obsah |
|---|---|
| Účel | Získat ceny, kurzy, fundamenty a údaje o společnostech pro výpočty a přehledy |
| Právní základ | Čl. 6 odst. 1 písm. b) (nutné k poskytování služby). Posílají se věcná data, ne údaje o uživateli |
| Subjekty údajů | Uživatelé jen nepřímo (seznam držených titulů je údaj o majetku, pokud by šel spojit s osobou) |
| Kategorie údajů | Tickery, ISIN a burza, rozsahy dat, IP adresa výstupu Cloud Run. Žádný identifikátor uživatele ani přihlašovací údaje se neposílají (**OVĚŘIT** na úrovni HTTP hlaviček a User-Agentu) |
| Příjemci | Yahoo (yfinance, neoficiální, bez smlouvy), Alpha Vantage, OpenFIGI (Bloomberg), Shibui Finance MCP (SQL dotazy s tickery), SEC EDGAR. Všichni jsou samostatní správci nebo poskytovatelé dat. Polymarket viz 2.3 |
| Třetí země | USA. Bez smluv o zpracování, protože osobní údaje uživatelů nejdou. Komerční práva k datům pro cloud zůstávají nevyřešena (spuštění blokuje workstream tržních dat) |
| Lhůty výmazu | Paměťová cache v instanci s TTL, nic trvalého se neukládá |
| Bezpečnostní opatření | TOM-5 (v logu bez obsahu portfolia) |
| Zdroje | Moduly `market_data.py`, `fx.py`, `alphavantage_client.py`, `shibui_client.py`, `edgar_client.py`, `importers/openfigi.py`, `routers/market.py`. Hub [[Market data]] |

V zásadách chybí Alpha Vantage, OpenFIGI a Shibui. Financial Modeling Prep se v kódu
nepoužívá.

### 2.13 Korporátní akce brokerů

| Položka | Obsah |
|---|---|
| Účel | Zaznamenat korporátní akce označené poskytovatelem (dnes jen Trading 212 `STOCK_SPLIT`) a jednorázově upravit počty a ceny v ledgeru, aby historie sedala |
| Právní základ | Čl. 6 odst. 1 písm. b) |
| Subjekty údajů | Uživatelé s připojeným Trading 212 nebo importem |
| Kategorie údajů | Broker, klíčovaný otisk účtu, ID instrumentu u poskytovatele, ticker, druh akce, poměr, datum účinnosti, způsob reprezentace; u aplikace ID transakce a počet a cena před a po. Samotná akce je věcný údaj, osobním údajem se stává vazbou na účet a transakce uživatele |
| Příjemci a zpracovatelé | Neon a Cloud Run. Zdrojem je API Trading 212 (samostatný správce, zvolený uživatelem) |
| Třetí země | Viz 2.2 a 2.3 |
| Lhůty výmazu | Kaskádou s portfoliem a workspace. Zvláštní věkový purge nemá a nepotřebuje ho (data patří k historii portfolia). Součástí JSON exportu |
| Bezpečnostní opatření | TOM-1, TOM-6, TOM-7 |
| Zdroje | Tabulky `broker_corporate_actions`, `broker_corporate_action_applications`. Moduly `broker_reconciliation.py`, `t212_sync.py`, `import_undo.py`. Hub [[Broker importers and sync]] |

V inventáři tyto tabulky zatím nejsou.

---

## 3. Mezery oproti inventáři

Tabulky nebo sloupce, které kód má a inventář je neuvádí, a které je třeba do inventáře
doplnit (inventář je mimo rozsah tohoto dokumentu):

- `beta_invites`, `referral_codes`, `referrals`, `referral_rewards`,
  `broker_corporate_actions`, `broker_corporate_action_applications`;
- `billing_customers.notice_email`, `notice_lang`, `subscriptions.past_due_notified_at`
  (migrace `0032_billing_notice_state`);
- příjemci Alpha Vantage, OpenFIGI a Polymarket (adresa peněženky);
- druhy e-mailů `new_sign_in`, `withdrawal_confirmed`, `payment_failed`.

## 4. Zpracovatelé a předávání mimo EHP (souhrn pro čl. 30 odst. 1 písm. d), e)

Vychází z [ověření zpracovatelů](2026-12-06-legal-review/overeni/04-zpracovatele.md),
seznam DPF byl procházen 2026-12-06.

| Dodavatel | Role | Region | Záruka pro přenos | Doklad DPA |
|---|---|---|---|---|
| Google Cloud (Run, Logging, KMS, Secret Manager, Scheduler, Tasks) | zpracovatel | Run `europe-west1`; logy **global**; tajemství **automatic**; KMS `europe-west3` | DPF Google LLC do 13. 9. 2027, záložně SCC | **OVĚŘIT** datum přijetí pro oba projekty (`portfyl-prod-f6shqb`, `portfyl-cloud-fstxby`) |
| Firebase Authentication | zpracovatel | **jen USA** | DPF, záložně SCC | **OVĚŘIT** v konzoli |
| Neon (Databricks, Inc. a Neon, LLC) | zpracovatel | AWS Frankfurt `aws-eu-central-1` (ověřil provozovatel 2026-12-06) | DPF do 10. 8. 2027, SCC v DPA (**OVĚŘIT**) | **OVĚŘIT**, stáhnout z `neon.com/dpa` |
| Cloudflare, Inc. | zpracovatel pro DNS, CDN, TLS a ochranu; Turnstile zvlášť (možná samostatný správce, **OVĚŘIT**) | globálně | DPF do 15. 9. 2027, SCC záloha | **OVĚŘIT**, DPA je součástí smlouvy |
| Brevo SAS | zpracovatel | OVH Francie, GCP Belgie; podzpracovatelé USA, Indie | SCC a DPF (Brevo, Inc.) | DPA je Příloha 3 podmínek, uložit verzi |
| Stripe, LLC a Sold through Link, LLC | zpracovatel i samostatný správce | USA, irské entity | DPF (Stripe, LLC), DTA/SCC; **Link, LLC mimo seznam DPF** | automaticky přes Stripe Services Agreement, **OVĚŘIT** akceptaci |
| PostHog Inc. | zpracovatel (zatím nepoužívá se) | Frankfurt | DPF, SCC modul 2 | **nutno podepsat před zapnutím** |

DPF je platný, ale napadený: Obecný soud žalobu Latombe (T-553/23) zamítl 3. 9. 2025,
odvolání C-703/25 P (podáno 31. 10. 2025) není rozhodnuté. Proto se u každého dodavatele
počítá i se SCC jako zálohou. V repozitáři dnes **není žádný doklad o uzavřených DPA ani
SCC**; zásady přesto tvrdí, že smlouvy existují.

## 5. Revize záznamu

- Následná revize: před veřejným spuštěním, před zapnutím PostHogu, před zapnutím plateb
  a doporučovacího programu a při každé změně modelu dat nebo dodavatele. Jinak nejméně
  jednou ročně.
- Vlastník revize: `[[DOPLNIT: provozovatel]]`.
- Související: [dpia-screening.md](dpia-screening.md),
  [trial-fingerprint-balancing-test.md](trial-fingerprint-balancing-test.md).

## Related

- Architecture: [[Portfyl]] · [[Account deletion and data lifecycle]] · [[Tenancy and RLS]] · [[Secrets and security]] · [[Auth and sessions]] · [[Billing and Stripe]] · [[Free trial]] · [[Referrals]] · [[Emails]] · [[Market data]] · [[Broker importers and sync]]
- Docs: [[compliance/data-processing-inventory]] · [[compliance/dpia-screening]] · [[compliance/trial-fingerprint-balancing-test]] · [[compliance/private-test-retention-policy]] · [[legal/zasady-ochrany-osobnich-udaju-cs]]
