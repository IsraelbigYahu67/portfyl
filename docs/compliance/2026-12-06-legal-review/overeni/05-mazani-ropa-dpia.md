# 05 – Mazání dat, ROPA, DPIA, balancing test (verifikace pro právní review Portfyl)

Stav k 2026-12-06. Read-only: do repozitáře jsem nezapisoval. Nejde o právní poradenství.
Značení: POTVRZENO / VYVRÁCENO / NEJISTÉ. Cesty jsou relativní k `C:\Users\tomzo\claude\ptf\portfyl`.
Čísla řádků v review zprávách se posunula (např. `auth.py:534` je nyní `:566`), uvádím aktuální.

---

## STEP 1 – Co zůstane po smazání účtu (kód)

Mazací cesta: `backend/account_deletion.py` `delete_workspace_now` (:537) → `_erase_workspace` (:497).
`db.delete(workspace)` :520; `identity_admin.delete_user(user.firebase_uid)` :528 (jen když jde o poslední workspace uživatele);
`delete(TermsAcceptance)` :531; `db.delete(user)` :532. V souboru není žádné volání PostHogu, Stripe `delete customer`
ani ošetření `BetaInvite`. Docstring říká, že se nezapisuje audit řádek, protože by se smazal s uživatelem.
Postgres FK jsou `ON DELETE CASCADE` (`backend/models.py`, např. `audit_logs` též `alembic/versions/0009_audit_log.py:34-35`).

| Data | Kde | Smazáno při smazání účtu? | Jinak retence | Co tvrdí docs/legal | Shoda? |
|---|---|---|---|---|---|
| Workspace, portfolia, transakce, importy | PostgreSQL (Neon) | ANO (`db.delete(workspace)`, cascade) | po dobu účtu | "smazání okamžité" (`security-cs.md:39-41`, zásady L186-211) | ANO |
| User, členství, sessions (`auth_sessions`) | PostgreSQL | ANO (cascade; `models.py`) | sessions 30 dní po expiraci (`data_retention.py:21`) | zásady L165 | ANO |
| Audit log (`audit_logs`) vč. celého User-Agentu | PostgreSQL | ANO (cascade na `actor_user_id`/`workspace_id`) | po dobu účtu, bez limitu; `data_retention.py` audit vylučuje | zásady L173 "po dobu účtu, smaže se s ním" | ANO, ale UA se ukládá celý (`routers/auth.py:566`), viz D-9 |
| `terms_acceptances` (ověřený user) | PostgreSQL | ANO (`account_deletion.py:531`) | – | – | ANO |
| `terms_acceptances` pending (user_id NULL) | PostgreSQL | n/a | 30 dní, `legal_acceptance.py:41,137` (maže jen řádek) | zásady L166 | ANO (přiznáno) |
| Firebase identita ověřeného účtu | Firebase Auth | ANO při posledním workspace (`:528`, `firebase_identity.delete_user` :163) | – | zásady | ANO |
| Firebase účet NEověřený e-mail (nikdy nevznikl Portfyl user) | Firebase Auth | NE – nikdy se nemaže | neomezeně; v backendu není `list_users` ani úklid | zásady L166 "zatím nemažeme" | ANO jako přiznání, ale mezera (D-7/D-9) |
| `trial_identities` (HMAC e-mailu) | PostgreSQL, globální | NE | 365 dní (`trials.py:57`), purge `trials.py:357,365`, job `jobs.py:1305-1317` | zásady L175 "12 měsíců" | ANO |
| `trial_ip_marks` (HMAC IP) | PostgreSQL, globální | NE | 30 dní (`trials.py:59`) | zásady L176 | ANO |
| `trial_broker_marks` | PostgreSQL | workspace_id SET NULL, řádek zůstává | 365 dní (`trials.py:58`) | zásady L175 | ANO |
| `referral_codes` (vč. `email_fingerprint`) | PostgreSQL | ANO (cascade na `user_id`) | `email_fingerprint` nemá věkový purge | zásady L178 `[[DOPLNIT]]` | NEJISTÉ/neúplné |
| `referrals` | PostgreSQL | `referred_user_id` SET NULL (řádek zůstává), `referrer_user_id` cascade | `ip_fingerprint` nulován po 30 dnech (`referrals.py:511`) | L178 `[[DOPLNIT]]` | neúplné |
| `billing_customers`, `subscriptions` (lokálně) | PostgreSQL | ANO (cascade) | – | zásady L180 | ANO |
| Stripe Customer objekt (e-mail + workspace UUID) | Stripe účet Portfyl | NE – v kódu neexistuje `delete_customer`; `stripe_client.py:144-150` ho vytváří s `email` + `metadata.portfyl_workspace_id` | Stripe | zásady L182 mluví jen o dokladech u partnera | NESEDÍ (nezmíněno) |
| `stripe_events` (`stripe_event_id`, typ, `object_id`=subscription id, `last_error`, časy) | PostgreSQL, bez FK | NE | žádný purge job (`routers/billing.py:418-420` jen zapisuje) | zásady L181 "nemažeme, lhůta doplnit" | ANO (přiznáno), ale lhůta chybí (D-08) |
| `beta_invites` (bez FK) | PostgreSQL | NE (`beta_access.py`, `manage_beta.py`: jen invite/revoke/list) | žádná | nezmíněno | NESEDÍ (D-02) |
| PostHog profil a události | PostHog EU | NE – žádné backendové volání; frontend `reset()` jen čistí prohlížeč | profil "do smazání"; události dle nastavení | zásady L184,208 "až 1 rok" | NESEDÍ (D1, D-5) |
| Brevo logy transakčních e-mailů | Brevo | NE (jen `POST /v3/smtp/email`, `emails/transport.py:24`) | výchozí neomezeně, pokud není nastaveno pravidlo (NEJISTÉ, viz STEP 2) | zásady (Brevo uvedeno jako přeživší) | částečně |
| Cloud Logging | GCP | NE | `_Default` 30 dní, `_Required` 400 dní (`docs/operations/operational-verification-2026-09-09.md:45-47`) | zásady L164 "30 dní" | ANO pro `_Default` |
| Neon PITR/zálohy | Neon | NE | 6 h dnes (`history_retention_seconds=21600`) | zásady L163, `security-cs.md`, `terms-of-service-en.md:357` "nejvýše 7 dní" | ANO ("nejvýše"), viz STEP 2 |

Nálezy navíc: (a) Stripe Customer přežívá a není ve výčtu přeživších údajů; (b) `beta_invites` přežívá a brání nebo mění re-registraci;
(c) `referrals` řádky přežijí smazání pozvaného; (d) `referral_codes.email_fingerprint` nemá věkový purge;
(e) zásady L33 / EN `privacy-policy-en.md:35` nazývají otisk čísla účtu u brokera "anonymizovaný", ale jde o klíčovaný HMAC (D-05).

Další zjištění k PostHogu: v produkci není zapnutý (`Dockerfile:35-42` nechává `VITE_POSTHOG_KEY/HOST` prázdné,
`AnalyticsProvider.jsx:15-19` padá na no-op, `deploy/cloudrun.md:298`). Současná expozice je tedy nulová, ale mazací cesta
musí existovat před zapnutím. Frontend: `analyticsClient.js` `person_profiles: "identified_only"`, `persistence: "localStorage+cookie"`,
bez `ip:false`; `AuthProvider.jsx:170,308` `identify(String(user.id))`, `:251,285,307` `reset()`.
posthog-js 1.434.2 automaticky přidává `$current_url`, `$referrer`, `$browser_language`.

---

## STEP 2 – Primární zdroje

**PostHog** (https://posthog.com/docs/privacy/data-storage.md, https://posthog.com/docs/privacy/gdpr-compliance.md)
- Person profily: "Until you delete them. Events retention doesn't apply to them." Tedy věta zásad "až 1 rok" pro profil neplatí; retenci mají jen události.
- Čištění událostí běží měsíčně, události tak mohou přežít retenci až o ~2 měsíce.
- Smazání osoby: UI (Persons → Delete person) nebo API `DELETE` na UUID osoby s `delete_events=true` (a `delete_recordings=true`). Mazání událostí je dávkové a pomalejší; hromadné mazání vrací 202.
- Smazaná data zůstávají v zálohách do jejich expirace (události cca 2 týdny, aplikační data cca 12 měsíců).
- EU Cloud: "IP data capture is automatically disabled by default for all new projects". Skutečné nastavení projektu Portfyl: NEJISTÉ (ověřit v konzoli).
- NEJISTÉ: přesná cesta `DELETE /api/projects/<id>/persons/<uuid>?delete_events=true`, scope `person:write` a dohledání osoby podle `distinct_id` pocházejí ze shrnutí vyhledávání; stránka API reference vrátila 404. Ověřit v aktuální API referenci před implementací.

**Firebase Admin SDK** (https://firebase.google.com/docs/auth/admin/manage-users)
- `list_users` vrací až 1000 záznamů na stránku, má page token a `iterate_all()`; `delete_users` je hromadné s počtem úspěchů/selhání (limit v dokumentaci neuveden; komunitní zdroj uvádí 1000 uid a 1 volání/s: NEJISTÉ).
- `emailVerified` a `creationTime` stránka výslovně nevypisuje, ale nainstalované SDK je potvrzuje: `UserRecord.email_verified` (`_user_mgt.py:195`), `user_metadata.creation_timestamp` (`_user_mgt.py:50-66,228`).
- Oficiální dokument o automatickém mazání neověřených účtů jsem nenašel; důkaz absence je jen z fór: NEJISTÉ.

**Neon** (https://neon.com/docs/introduction/plans)
- PITR okno: Free do 6 h (1 GB historie), Launch do 7 dní, Scale do 30 dní; výchozí 6 h Free, 1 den placené.
- Tvrzení "nejvýše 7 dní" platí pro Free a Launch; na plánu Scale by bez ruční hranice neplatilo. Existence snapshotů mimo PITR: NEJISTÉ.
- Lokální stav: 6 h (`docs/operations/operational-verification-2026-09-09.md:45-47`); `private-test-retention-policy.md` požaduje pro veřejnou betu aspoň 7 dní obnovitelnosti, pokud to plán umožní; `poznamky-pro-pravnika.md:269,563` totéž řeší.

**Cloud Logging** (https://docs.cloud.google.com/logging/quotas): `_Default` 30 dní (konfigurovatelné 1-3650 dní), `_Required` 400 dní, nekonfigurovatelné. Shoda se zásadami L164 pro `_Default`; `_Required` obsahuje audit logy správy GCP, ne aplikační data.

**Brevo** (stránka help.brevo.com/4415743225746 vrátila 403, opírám se o shrnutí vyhledávání, střední jistota: NEJISTÉ): logy transakčních e-mailů a náhledy se drží ve výchozím nastavení neomezeně; pravidlo retence 1 měsíc až 5 let jde nastavit v Settings → Transactional → Retention rules; smazání trvá do ~72 h. Portfyl musí pravidlo nastavit, aby odpovídalo zásadám.

**Stripe Managed Payments** (https://docs.stripe.com/payments/managed-payments/how-it-works)
- Link je merchant of record; Stripe posílá účtenky a faktury, řeší daně, refundy, spory a podporu.
- Na žádost zákazníka o smazání Stripe zruší předplatné a smaže data v objektech "(including objects in your Stripe account)".
- `DELETE /v1/customers/{id}` (https://docs.stripe.com/api/customers/delete) je trvalé, zruší aktivní předplatná a odstraní karty; smazaní zákazníci zůstávají dohledatelní pro historii, co přesně zůstane: NEJISTÉ. Zda je volání povolené pro zákazníky Managed Payments: NEJISTÉ.

**Stripe webhooky** (https://docs.stripe.com/webhooks): v live režimu Stripe opakuje doručení až 3 dny s exponenciálním back-offem; ruční resend z Dashboardu 15 dní, přes CLI 30 dní; doporučují logovat ID zpracovaných událostí kvůli duplicitám. Důsledek pro `stripe_events` (které slouží i jako idempotence): minimální užitečná retence je > 30 dní; 90 dní od `processed_at` je s rezervou rozumné.

**Zákonná retence v CZ**
- Zákon 563/1991 Sb. §31(2): účetní závěrka a výroční zpráva 10 let; účetní doklady, knihy, odpisové plány, inventurní soupisy, účtový rozvrh a přehledy 5 let; záznamy dokládající účetní metodu (§33) 5 let (https://businesscenter.podnikatel.cz/pravo/zakony/ucto/f1397060/). §32: déle, pokud slouží řízení, reklamaci nebo nezaplacené pohledávce.
- Zákon 235/2004 Sb. §35: daňové doklady 10 let od konce zdaňovacího období plnění, u vystavitele, a u plátce nebo identifikované osoby se sídlem v ČR i u přijatých plnění (https://businesscenter.podnikatel.cz/pravo/zakony/dph/f4984644/).
- Použití na Portfyl: vlastní účetnictví Portfyl (výplaty a poplatky od Stripe, vlastní tržby) spadá pod §31 (5/10 let). §35 jen pokud je Portfyl plátce DPH nebo vystavuje daňové doklady; plátcovství není známé (`poznamky-pro-pravnika.md` §6): NEJISTÉ. Spotřebitelské doklady vystavuje Link jako merchant of record, jde o jejich záznamy. Nic z toho neodůvodňuje držet `stripe_events` (bez částek, jen event/subscription ID) déle než provozně nutné.

---

## STEP 3 – ROPA, DPIA, balancing test, C-413/23 P

### 3.1 `docs/compliance/data-processing-inventory.md` vs čl. 30 odst. 1 GDPR
Zdroj: https://gdpr-info.eu/art-30-gdpr/ (pole a–g; odst. 5 výjimka <250 zaměstnanců neplatí pro nenahodilé nebo rizikové zpracování; právní základ ROPA povinně nevyžaduje).

| Pole čl. 30(1) | Stav v inventáři |
|---|---|
| (a) správce + kontakt | částečně (Jakub Zoubek, IČO 67772366, support@portfyl.com) |
| (b) účely | chybí (žádný sloupec účelů) |
| (c) kategorie subjektů a údajů | kategorie údajů ano, kategorie subjektů chybí |
| (d) příjemci | ano (tabulka externích služeb) |
| (e) třetí země a záruky | chybí ("not verified" u Brevo/Stripe) |
| (f) lhůty výmazu | částečně (`stripe_events` bez jobu, logy a audit "operator decision") |
| (g) bezpečnostní opatření | jen obecné vymezení systému |

Chybějící tabulky: `beta_invites`, `referral_codes` / `referrals` / `referral_rewards`, `broker_corporate_actions` (grep).
Závěr: inventář je technický soupis dat, ne záznam podle čl. 30. Je to D-01.

### 3.2 DPIA
Žádný dokument DPIA ani screeningu v `docs/compliance` není; jediné zmínky jsou "DPIA ❌" v `docs/research/2026-12-03-portfyl-audit-vibe-gaps.md:206` a `docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md:150`.

- **Seznam ÚOOÚ** (anglická verze zveřejněná EDPB, https://edpb.europa.eu/sites/default/files/decisions/cz_dpia_list_354_cz_authority.pdf; letáček ÚOOÚ 04-2023-dpia-4web.pdf): 10 charakteristik s barvami červená/žlutá/zelená. DPIA je povinná při 2 a více červených, nebo 1 červené a alespoň 5 žlutých. "Data of highly personal nature" (výslovně finanční údaje: majetek, dluhy) = červená skupina "Critical data". Rozsah: velký (červená) od 10 001 subjektů (nebo >1 ‰ populace), střední (žlutá) 5 001-10 000, malý (zelená) do 5 000.
  Moje čtení: dnes 1 červená (finanční data) + zhruba 3-4 žluté (omezený vliv subjektu na zpracování, tj. trial fingerprinty přežívající smazání; propojení s jinými zpracováními / data z jiných zdrojů, tj. importy od brokerů; napojení na specifikované zpracovatele; případně nové řešení). Dnes tedy pravidlo seznamu ÚOOÚ nenaplněno, při 10 001+ subjektech vzniká druhá červená a DPIA je povinná. Vyžaduje potvrzení právníkem.
- **WP248 rev.01** (https://ec.europa.eu/newsroom/article29/redirection/document/47711): devět kritérií; "in most cases" zpracování splňující dvě kritéria vyžaduje DPIA. Kritérium 4 jmenuje finanční data; 5 velký rozsah (počet subjektů, objem, doba, geografie); 6 párování nebo kombinace datasetů nad rozumná očekávání. Portfyl pravděpodobně splňuje 4 (finanční a brokerská data), 6 (trial guard kombinuje e-mail/IP/broker/historii; broker importy), po veřejném spuštění 5, případně 9 (odepření služby/trialu).
- **Závěr:** dnes pro malou uzavřenou betu DPIA striktně nutná není, ale má vzniknout dokumentovaný screening (čl. 5(2), 24). Plná DPIA je nutná před veřejným spuštěním, před zapnutím referral programu a rozšířením trial kontrol, nejpozději při 10 001+ subjektech. Souhlasí s `03-compliance` §5. Není to právní poradenství.

### 3.3 EDPB Guidelines 1/2024 (verze 2.0, přijata 10. 11. 2026) vs `trial-fingerprint-balancing-test.md`
Zdroj: https://www.edpb.europa.eu/system/files/2026-11/edpb_guidelines_202401_legitimateinterest_v2_en.pdf (v1.0 z 8. 10. 2024).
Tři kumulativní podmínky: (1) legitimní zájem (zákonný, jasně formulovaný, přítomný a skutečný, ne hypotetický); (2) nezbytnost (nelze rozumně dosáhnout stejně účinně méně invazivními prostředky; čtěte s minimalizací čl. 5(1)(c); body 25-27); (3) vážení (zájmy subjektů nepřevažují). Posouzení se má udělat a zdokumentovat před zpracováním. Body 100-104 (prevence podvodů): zpracování musí být "strictly necessary", správce má být konkrétní, jaký podvod a jaká data, a na retenci se vztahuje čl. 5(1)(e).

Test má stav "provisional" a vznikl 2026-11-24, po kódu z 2026-11-19.

| Krok | Pokrytí v testu | Slabiny |
|---|---|---|
| 1 Zájem | tence (§1 "real, lawful and specific") | bez důkazů o zneužívání; existující/plánovaná aktivita, takže hypotetičnost není fatální, ale chybí konkrétní podvod |
| 2 Nezbytnost | částečně (§3 porovnává jen kartu, telefon a 30denní počet IP) | chybí alternativy: kratší retence, jen e-mail bez broker/historie fingerprintů, ověřený e-mail; otisky historie transakcí nemají samostatné zdůvodnění |
| 3 Vážení | pokryto na úrovni očekávání a dopadu | retence neurčena (§6: 365 vs 90 dní, doporučeno 90); tvrzení "not combined with other data" (§4) je v rozporu s opětovným použitím v referralech (README #8) a s kombinací e-mail/IP/broker marks; výmaz/námitka (§5) bez ověření identity (ruční přepočet hashe); chybí datum revize a vlastník |

Je to D-04.

### 3.4 CJEU C-413/23 P, EDPS v SRB, 4. 9. 2025, ECLI:EU:C:2025:645
Čteno z německé kopie (https://www.uni-bamberg.de/fileadmin/datenschutz/Gerichtsentscheidungen/EuGH-Urteil_vom_04.09.2025_-_Rechtssache_C-413-23_P.pdf).
- Výrok: rozsudek Tribunálu T-557/20 zrušen a věc vrácena.
- Body 72-75: pseudonymizace není součástí definice osobních údajů; záleží, zda opatření skutečně brání identifikaci.
- Bod 76: správce, který pseudonymizoval, obvykle drží dodatečné informace, takže pro něj údaje zůstávají osobní.
- Bod 77: pro příjemce mohou být údaje neosobní, jen pokud nemůže opatření zvrátit a nemůže re-identifikovat ani křížovým porovnáním.
- Body 106-114: pro informační povinnost se identifikovatelnost posuzuje v okamžiku sběru a z pohledu správce.
- Případ se týká nařízení 2018/1725; použití na GDPR je analogické.
- Důsledek: HMAC otisky jsou pro Portfyl (drží klíč a `users.email`) osobní údaje. Formulace "anonymizovaný otisk" (CS:33 / EN:35) a "z databáze nepoznáme, komu patří" (CS:241-242) jsou nepřesné nebo zavádějící; zásady samy na L201-203 přiznávají pseudonymizované osobní údaje. Je to D-05.

---

## STEP 4 – Verdikty a nejmenší oprava

| ID | Verdikt | Důkaz | Nejmenší oprava |
|---|---|---|---|
| **D1** | POTVRZENO (na úrovni kódu) | V kódu není žádné volání mazání v PostHogu (`account_deletion.py` bez PostHogu; backend nemá PostHog klienta; frontend `reset()` čistí jen prohlížeč). PostHog je ale v produkci vypnutý (`Dockerfile:35-42`), takže aktuální expozice je nulová. Profil trvá do smazání (PostHog docs). | Před zapnutím PostHogu: best-effort volání PostHog person delete s `delete_events=true` po smazání účtu (endpoint ověřit, NEJISTÉ), nebo jen textem "profil smažeme ručně do X dnů na žádost" a opravit "až 1 rok". |
| **F1** | POTVRZENO s upřesněním | `security-cs.md:39-41` a `security-en.md:45` říkají "smazání proběhne okamžitě… záloha nejvýše 7 dní". Text není zcela absolutní (zálohy zmíněny, odkaz na zásady), ale vynechává trial hashe, `stripe_events`, Stripe Customer, PostHog, Brevo logy a neověřené Firebase účty. | Přeformulovat: "obsah pracovního prostoru a účet smažeme ihned; ponecháme jen X (viz Zásady čl. 6)", CS i EN. |
| **D-5** | POTVRZENO | Zásady neuvádějí automaticky sbírané metadata PostHogu (`$current_url`, `$referrer`, `$browser_language`; IP podle nastavení projektu, NEJISTÉ) a neexistuje mechanismus výmazu; "1 rok" u profilu je chybně (profil trvá do smazání). | Doplnit větu o metadatech, ověřit v PostHog konzoli vypnutí IP, opravit "1 rok". |
| **D-7** | POTVRZENO | Firebase účet vzniká na klientu (`frontend/src/auth/firebase.js:75-76`), Portfyl user až po `email_verified` (`routers/auth.py:475`). Pending `terms_acceptances` se po 30 dnech maže (`legal_acceptance.py:137`), Firebase účet zůstává osiřelý; backend nemá `list_users` ani úklid. | Denní job: `list_users` → filtr `not email_verified` a `creation_timestamp` starší 30 dní, pojistka, že žádný Portfyl user nemá tohle uid → `delete_users`. Alternativně dokumentovaný ruční krok a stejný text v zásadách. |
| **D-8** | POTVRZENO věcně (365 dní, `trials.py:57-58`; test sám jmenuje 12 měsíců "weakest point" a doporučuje 90); právní dostatečnost NEJISTÉ (právník) | `trial-fingerprint-balancing-test.md` §4, §6. | Konstanty na 90 dní spolu s docs, zásadami CS/EN, testem a `LEGAL_PRIVACY_VERSION`; nebo písemně zdůvodnit 365. |
| **D-9** | POTVRZENO | Plný User-Agent v audit metadatech (`routers/auth.py:566`), session `user_agent` na :551; bez časového limitu (maže se jen s účtem; `data_retention.py` audit vylučuje). Shoduje se se zásadami L173, ale je to široká data minimalizace. | Ukládat `session_devices.device_family(UA)` místo raw řetězce a přidat 12měsíční purge pro `auth.session.created`; upravit zásady. |
| **D-01** | POTVRZENO | Inventář není ve formě čl. 30 (viz 3.1). | Přidat hlavičku a restrukturovat podle činností: účel, subjekty, příjemci, třetí země, lhůty, bezpečnost. |
| **D-02** | POTVRZENO | `beta_invites` není v inventáři, `_erase_workspace` ji nemaže, nemá retenci ani příkaz delete (`manage_beta.py`). | Přidat do inventáře a zásad; mazat invite při smazání účtu (rozhodnutí vlastníka, řádek zároveň brání re-registraci) nebo TTL; tabulku odstranit při veřejném spuštění. |
| **D-04** | POTVRZENO (částečné pokrytí) | Viz 3.3. | Doplnit důkazy, tabulku alternativ, rozhodnutí o retenci, samostatné zdůvodnění fingerprintů historie, datum revize a vlastníka. |
| **D-05** | POTVRZENO | C-413/23 P body 76 a 111-114; zásady CS:33, EN:35, CS:241-247. | "anonymizovaný" změnit na "pseudonymizovaný/klíčovaný", přepsat L241-242 pravdivě; definovat ověření identity pro námitku/výmaz a evidenci žádostí. |
| **D-07** | POTVRZENO | Žádný DPIA/screening dokument (viz 3.2). | Vytvořit `docs/compliance/dpia-screening-2026-12.md` (1-2 strany); plná DPIA před veřejným spuštěním. |
| **D-08** | POTVRZENO | `stripe_events` bez retention jobu (`routers/billing.py:418-420`, `data_retention.py` ji neřeší); `object_id` je ID předplatného (pseudonymní identifikátor). Zákonná účetní retence se na ni nevztahuje (nenese částky). | Purge např. 90-180 dní po `processed_at` (> 30 dní kvůli resendu ze Stripe CLI) do `purge_trial_records` nebo sousedního jobu; doplnit lhůtu do zásad L181. |
| **D-09** | POTVRZENO | Totéž jako D-7; zásady L166 poctivě říkají "zatím nemažeme". | Stejný job jako D-7. |

Doplňkové nálezy: Stripe Customer přežívá (opravit `DELETE /v1/customers/{id}` po zrušení předplatného; zbytek NEJISTÉ; do té doby dopsat do výčtu přeživších údajů); Brevo logy bez pravidla retence (nastavit); Neon PITR držet na ≤ 7 dnech (Scale 30 dní by zásady porušil); `referrals` řádky přežívají smazání pozvaného; `referral_codes.email_fingerprint` bez věkového purge.

Upozornění: tento dokument je technická a zdrojová verifikace, ne právní poradenství. Položky označené NEJISTÉ je třeba před právním závěrem ověřit.
