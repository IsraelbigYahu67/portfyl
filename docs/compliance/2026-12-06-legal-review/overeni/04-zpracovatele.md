# Ověření zpracovatelů a předávání dat – Portfyl (téma 9 a 13)

Datum ověření: 2026-12-06. Rozsah: repo `C:\Users\tomzo\claude\ptf\portfyl` (jen čtení) a primární zdroje dodavatelů.
**Nejde o právní poradenství.** Co nešlo ověřit v primárním zdroji, je označeno **NEJISTÉ**.
Seznam DPF jsem prošel živě (dataprivacyframework.gov, 2026-12-06), ne z paměti.

---

## 0. Shrnutí (co je důležité)

1. **K-1 a K-02 platí.** V repu není jediný důkaz o uzavřené DPA, SCC ani o DPF u žádného dodavatele. Jediný zásah na „data processing agreement“ je samotné tvrzení v `docs/legal/privacy-policy-en.md:103`. Zásady přitom (CS:99-101) tvrdí, že dodavatelé jedou „na základě smlouvy o zpracování“.
2. **Nové a horší než v revizi:** Firebase Authentication běží **jen z datacenter v USA**, nikoli „EU/USA“ (zdroj: https://firebase.google.com/support/privacy, sekce „US-only services“). Řádek v zásadách CS:106 / EN:108 je tedy věcně nepravdivý.
3. **Dobrá zpráva:** všech sedm amerických dodavatelů, které Portfyl reálně používá, je dnes na seznamu DPF jako **Active** (Google LLC, Cloudflare, Inc., Databricks, Inc. včetně Neon, LLC, PostHog Inc, Stripe, LLC, Brevo, Inc., a pro případ zapnutí Sentry.io). Věta „zatím ověřujeme“ se tak dá nahradit konkrétním mechanismem, pokud vlastník dodavatelům potvrdí DPA. Zbývají dvě díry: **Sold through Link, LLC** (Stripe Managed Payments) není na seznamu DPF pod tímto jménem a **Brevo** je francouzské SAS (DPF se na něj nevztahuje, řeší se u jeho podzpracovatelů).
4. **DPF je stále platné, ale napadené.** Obecný soud zamítl žalobu Latombe (T-553/23) dne 3. 9. 2025. Odvolání **C-703/25 P** podal Latombe 31. 10. 2025 a je **nevyřízené** (k dnešku jsem nenašel jednání, stanovisko generálního advokáta ani rozsudek).
5. **Skryté regiony mimo „EU“:** log bucket `_Default` a `_Required` je v lokaci **global** (`docs/operations/operational-verification-2026-09-09.md:46-47`), všechna tajemství v Secret Manageru jsou `--replication-policy=automatic` (`deploy/cloudrun.md:154-169, 344, 766, 1095, 1124, 1184, 1320`). Obojí znamená, že Google nezaručuje EU. Zásady říkají u Google Cloud „EU – Belgie“.
6. **Chybějící příjemci v zásadách** (viz oddíl 3): Alpha Vantage, OpenFIGI, Shibui Finance, Polymarket (peněženka), e-mail „nové přihlášení“, Cloudflare Worker jako proxa veškerého provozu, Firebase a KMS v jiném GCP projektu než Cloud Run.

---

## 1. Inventura z kódu (kdo dostává osobní údaje)

Role: Z = zpracovatel, SK = samostatný správce, SK/Z = obě role podle účelu. „server“ = odchozí volání z Cloud Run, „prohlížeč“ = z prohlížeče návštěvníka.

| # | Příjemce | Co dostane | Odkud | Role | Důkaz v repu |
|---|---|---|---|---|---|
| 1 | Google Cloud Run (`europe-west1`, Belgie) | veškerý provoz API, obsah portfolia v paměti, IP z hlaviček | server | Z | `deploy/cloudrun.md:5, 556, 779` |
| 2 | Google Cloud Logging | provozní logy (správce, route, status, correlation ID) | server | Z | `operational-verification-2026-09-09.md:46-47` (bucket **global**), `inventář:101` |
| 3 | Google Secret Manager | tajemství (DB URL, HMAC klíče, Brevo/Stripe klíče), ne osobní údaje uživatelů | server | Z | `deploy/cloudrun.md:154-169` (`automatic`) |
| 4 | Google Cloud KMS | šifrované API klíče brokerů a Discord URL (jen ciphertext), klíč `europe-west3` v **jiném projektu** `portfyl-cloud-fstxby` | server | Z | `backend/secrets_crypto.py:109-111`; `docs/superpowers/plans/2026-10-11-portfyl-gcp-trial-migration.md:133`; `deploy/cloudrun.md:561-562` |
| 5 | Google Cloud Scheduler a Cloud Tasks | URL úloh, ne osobní údaje; Tasks fronta pro backfill brokera | server | Z | `deploy/cloudrun.md:472-484, 540`; `backend/backfill_trigger.py:38` |
| 6 | Firebase Authentication (Google, **jen USA**) | e-mail, UID, hash hesla, jméno z Google účtu, ověření e-mailu | server (Admin SDK) i prohlížeč | Z | `backend/firebase_identity.py:9-11, 69-71`; `backend/emails/links.py:19`; CSP `security_headers.py:68` |
| 7 | Google Identity Services (`accounts.google.com`) | IP a údaje prohlížeče při načtení skriptu; po kliknutí účet Google | prohlížeč | SK (Google) | `frontend/src/auth/firebase.js:223`; CSP `security_headers.py:29-31, 71-73, 85` |
| 8 | Neon (Databricks) PostgreSQL, `aws-eu-central-1` | všechna trvalá data | server | Z | `docs/operations/operational-verification-2026-09-09.md:45`; `deploy/cloudrun.md:34-36, 86-87` |
| 9 | Cloudflare (DNS, TLS, Worker `portfyl-beta-proxy`, Access, Email Routing, IP Geolocation) | veškerý HTTP provoz včetně API a obsahu portfolia, IP, `CF-IPCountry`, e-maily na `support@` | prohlížeč i server | Z | `deploy/cloudflare/README.md:3-27`; `backend/rate_limit.py:103`; `backend/routers/auth.py:553`; `deploy/cloudrun.md:1345-1350` |
| 10 | Cloudflare Turnstile (`challenges.cloudflare.com`) | token + **IP klienta** (`remoteip`), z prohlížeče signály (IP, TLS otisk, User-Agent) | prohlížeč + server | SK/Z | `backend/turnstile.py:41, 110-112`; `frontend/src/auth/TurnstileWidget.jsx:3` |
| 11 | Brevo (api.brevo.com) | e-mail příjemce + celý text zprávy (ověření, reset hesla, změna hesla, smazání účtu, **nové přihlášení** se zařízením, zemí a časem) | server | Z | `backend/emails/transport.py:24-25`; `backend/emails/catalog.py:28-34`; `backend/routers/auth.py:586`; `backend/sign_in_alerts.py:59` |
| 12 | Stripe / Stripe Managed Payments | e-mail účtu (vytvoření zákazníka), UUID workspace, plán, ID ceny; karta jde přímo k Stripe | server + prohlížeč (Checkout) | SK/Z (viz 2.2) | `backend/stripe_client.py:22`; `backend/routers/billing.py:185-201, 224` |
| 13 | PostHog Cloud EU (`eu.i.posthog.com`) | pseudonymní události, interní ID uživatele, **a technicky IP, URL, prohlížeč** | prohlížeč, jen po souhlasu | Z | `frontend/src/analytics/AnalyticsProvider.jsx:11-19`; `analyticsClient.js:57-77`; CSP `security_headers.py:67`; **ve výrobě vypnuto** (inventář:212-222) |
| 14 | Sentry (`*.ingest.sentry.io`) | chybové zprávy | server i prohlížeč | Z | `backend/error_monitoring.py:16, 45`; `frontend/src/errorMonitoring.js:19-21`; **vypnuto** (inventář:5-11); CSP už host povoluje (`security_headers.py:68`) |
| 15 | Polymarket `data-api.polymarket.com` | **adresa peněženky** uživatele (jen u Pro, jen když ji uživatel připojí) | server | SK | `backend/routers/polymarket.py:21, 58, 69-70, 91, 183` |
| 16 | Alpha Vantage `www.alphavantage.co` | tickery + API klíč Portfylu, IP výstupu Cloud Run | server | SK (poskytovatel dat) | `backend/alphavantage_client.py:21` |
| 17 | OpenFIGI (Bloomberg) `api.openfigi.com` | ISIN/burza z importů | server | SK | `backend/importers/openfigi.py:16, 53` |
| 18 | Shibui Finance MCP `mcp.shibui.finance` | SQL dotazy s tickery | server | SK | `backend/shibui_client.py:30, 66` |
| 19 | Yahoo / yfinance | tickery, IP výstupu Cloud Run (neoficiální scraping, bez smlouvy) | server | SK | `backend/market_data.py:27, 88`; `backend/fx.py:12`; `backend/jobs.py:63` |
| 20 | SEC EDGAR | tickery / CIK | server | SK | `backend/edgar_client.py:29` |
| 21 | Trading 212, IBKR Flex, eToro | API klíč/token uživatele a data účtu (na pokyn uživatele) | server | SK (broker uživatele) | `backend/t212_sync.py:62-63`; `backend/routers/ibkr.py:32-36`; `backend/etoro_client.py:22` |
| 22 | Discord | obsah oznámení na webhook zvolený uživatelem | server | SK | `backend/discord_webhooks.py:28` |
| 23 | YouTube | jen odkaz, žádné vložené přehrávání | prohlížeč | – | `frontend/src/pages/content/VideoLink.jsx:36-38`; CSP `frame-src` YouTube neobsahuje |

**Financial Modeling Prep: v kódu ani konfiguraci není.** Hledal jsem `financialmodelingprep` a `FMP_API` v celém repu, 0 nálezů. Do zásad ho tedy dávat nemá co. (Ten název mi nejspíš zbyl ze seznamu očekávání; je to MCP nástroj v prostředí agenta, ne součást Portfylu.)
Google Fonts a podobné CDN: nejsou (`fonts.css` je lokální, CSP `font-src 'self' data:` a `img-src 'self' data: blob:`).

---

## 2. Ověření po dodavatelích (primární zdroje)

### 2.1 Stav DPF (živě z dataprivacyframework.gov, 2026-12-06)

| Název subjektu na seznamu | Stav EU-U.S. DPF | Poznámka | URL |
|---|---|---|---|
| **Google LLC** | Active; původní certifikace 22. 9. 2016, další do 13. 9. 2027; non-HR i HR | pokrývá i dceřiné firmy; Cloud privacy notice je v seznamu politik | https://www.dataprivacyframework.gov/participant/5780 |
| **Cloudflare, Inc.** | Active; od 9. 11. 2016, do 15. 9. 2027 | žádné další entity | https://www.dataprivacyframework.gov/participant/5666 |
| **Databricks, Inc.** + krytá entita **Neon, LLC** | Active; od 4. 9. 2018, do 10. 8. 2027; jen non-HR | zásady píší „Neon Inc.“, správný název je Neon, LLC / Databricks, Inc. | https://www.dataprivacyframework.gov/list (hledat „Databricks“, Full profile) |
| **PostHog Inc** | Active (EU, CH, UK) | | https://www.dataprivacyframework.gov/list (hledat „PostHog“) |
| **Stripe, LLC** | Active (EU, CH, UK), žádné krité entity | **ne „Stripe, Inc.“**; „Sold through Link, LLC“ pod tímto jménem **není** | https://www.dataprivacyframework.gov/list (hledat „Stripe“) |
| **Brevo, Inc.** (Austin, TX) | Active | je to US dcera; smluvní strana zákazníka v EU je Brevo SAS (Paříž), viz 2.4 | https://www.dataprivacyframework.gov/list (hledat „Brevo“) |
| Sentry.io (Functional Software) | Active | jen kdyby se zapnul Sentry | https://www.dataprivacyframework.gov/list |
| Discord, Inc. | **Active – Re-certification under Review** | ne dodavatel, jen cíl webhooku vybraný uživatelem | tamtéž |
| Bloomberg L.P. | Active (+4 krité entity) | OpenFIGI provozuje Bloomberg; **NEJISTÉ**, zda je OpenFIGI mezi kritými entitami | tamtéž |
| Yahoo, Inc | Active | zdroj dat bez smlouvy; DPF se nás netýká, posíláme jen tickery | tamtéž |
| Alpha Vantage, Polymarket, Interactive Brokers, eToro, Trading 212, Shibui, SEC | **na seznamu nejsou** | jde o samostatné správce / data bez osobních údajů (kromě peněženky); nepotřebují DPF, ale předání peněženky do USA řeší jen uživatelův pokyn, **NEJISTÉ** (otázka pro advokáta) | tamtéž |

Poznámka: seznam DPF je SPA; WebFetch vrací jen prázdnou kostru. Ověření proběhlo přes prohlížeč. Žádné ze tří stránek `participant/<id>` mimo Google a Cloudflare jsem nerozlišil přes ID, ostatní jsou z filtrovaného seznamu.

### 2.2 Platnost DPF – Latombe

- **T-553/23 Latombe v Komise**, Obecný soud (desátý senát, rozšířené složení), **rozsudek 3. 9. 2025, žaloba zamítnuta**, DPF zůstává platné. Zdroje: IAPP https://iapp.org/news/a/european-general-court-dismisses-latombe-challenge-upholds-eu-us-data-privacy-framework ; Hunton https://www.hunton.com/privacy-and-cybersecurity-law-blog/eus-general-court-confirms-adequacy-of-eu-u-s-data-privacy-framework
- **C-703/25 P** (odvolání podané **31. 10. 2025**, otištěno v Úředním věstníku 22. 12. 2025, C/2025/6610): https://eur-lex.europa.eu/eli/C/2025/6610/oj . Nevyřízeno. Důvody: výklad Schrems I a Quadrature du Net (plošný sběr dat bez předchozí autorizace). Shrnutí: WilmerHale https://www.wilmerhale.com/en/insights/blogs/wilmerhale-privacy-and-cybersecurity-law/20251201-european-court-of-justice-to-review-challenge-to-eu-us-data-privacy-framework
- **Intervence Microsoftu** na straně Komise (usnesení předsedy 4. 6. 2026): vidím jen sekundárně (Dalloz, soubor z curia.europa.eu, PDF nečitelné). **NEJISTÉ** v detailu, na závěru to nic nemění.
- Žádné jednání, stanovisko generálního advokáta ani rozsudek jsem k 6. 12. 2026 nenašel (hledání nelze brát jako důkaz, že neexistují; ověřit na curia.europa.eu, rejstřík C-703/25 P).
- Důsledek: DPF je dnes funkční základ, ale zásady nemají spoléhat jen na něj. Google, Cloudflare, Stripe, PostHog a Brevo mají ve svých DPA záložní SCC (viz 2.3 až 2.8), takže jejich zmínka v zásadách (čl. 46 GDPR jako záloha) je opodstatněná.

### 2.3 Google Cloud (Cloud Run, Logging, KMS, Secret Manager, Scheduler, Tasks)

- **DPA:** Cloud Data Processing Addendum je „incorporated into the Agreement“ a účinný od „the date on which Customer accepted, or the parties otherwise agreed to, this Addendum“ (§2.1). Z textu nevyplývá, zda je přijetí automatické, nebo klik v konzoli. **Owner musí v konzoli / ve smlouvě ověřit datum přijetí a uložit si ho.** https://cloud.google.com/terms/data-processing-addendum
- **Přenos:** Příloha 3 §4: pořadí „alternativní řešení“ (DPF) → jinak SCC. Google LLC je v DPF Active (viz 2.1).
- **Smluvní strana:** pro EMEA zpravidla Google Cloud EMEA Limited (Dublin), mimo FR, IT, PL (https://cloud.google.com/terms/google-entity, stránka se mi načetla jen přes vyhledávač, obsah ověřit; **NEJISTÉ**, který subjekt je ve fakturačním účtu vlastníka).
- **Region:** Cloud Run `europe-west1` (Belgie) potvrzeno v repu. **Ale** logy jsou v bucketu `global` a Secret Manager `automatic`. Google: `_Required` a `_Default` jsou ve výchozím stavu „global“, lokaci nelze změnit, řeší se novým regionálním bucketem a přesměrováním sinku (https://docs.cloud.google.com/logging/docs/regionalized-logs). U Secret Manageru „automatic“ znamená bez omezení lokality, regionální tajemství nebo `user-managed` dává volbu (https://docs.cloud.google.com/secret-manager/docs/choosing-replication).
- **Owner-only:** přijmout/archivovat DPA, rozhodnout o regionálním log bucketu (nový bucket + sink), případně `user-managed` replikaci pro nová tajemství.

### 2.4 Firebase Authentication

- **Region: pouze USA.** „The Firebase Authentication service is run only from US data centers.“ a „Firebase Authentication processes data exclusively in the United States.“ (stránka s datem „Last modified: November 16, 2026“). https://firebase.google.com/support/privacy . Volba EU regionu pro Authentication není.
- **DPA:** Firebase Data Processing and Security Terms; účinné od „accepted, or the parties otherwise agreed“ (§2.1); §10.2 a §10.6 uvádějí, že pro přenos do certifikovaného Google subjektu v USA platí DPF a SCC jen jako záloha. https://firebase.google.com/terms/data-processing-terms . Jak se smlouva uzavírá (klik v konzoli vs. automaticky) z textu nevyplývá, **NEJISTÉ**; vlastník ověří v konzoli Firebase (projekt `portfyl-cloud-fstxby`).
- **Pozor:** Firebase Auth i KMS klíč zůstávají ve starém projektu `portfyl-cloud-fstxby`, zatímco aplikace běží v `portfyl-prod-f6shqb` (`deploy/cloudrun.md:561-562`). DPA a fakturační účet musí pokrývat **oba** projekty (a podle paměti vlastníka je nový projekt v trialu s kreditem do 2027-01-10, takže smlouvu je třeba mít i po jeho skončení). **NEJISTÉ.**
- Google Identity Services (skript při zobrazení /login): Google jako samostatný správce, Google LLC je v DPF Active.

### 2.5 Neon

- **Subjekt:** Platform Terms jsou „Product Specific Schedule“ mezi zákazníkem a **Databricks, Inc.** (mateřská firma Neon, LLC), fakturuje Neon, LLC za Databricks (https://neon.com/platform-terms, „Last Updated October 14, 2026“). V zásadách je „Neon Inc.“, to je nepřesný název.
- **DPA:** Schedule mění „Section 7 (Audits and Records) of the DPA“, tedy předpokládá platnou DPA. Terms podle sekundárního zdroje odkazují na `neon.com/dpa`, **ověřit v živém textu**; https://neon.com/blog/gdpr-compliance-and-neon uvádí, že DPA lze po registraci stáhnout a podepsat zvlášť. PDF Databricks DPA (`DPA_OfflineStandard_ENG_v3.0`) jsem nedokázal přečíst (nečitelná komprese), tedy **NEJISTÉ**, který modul SCC obsahuje a zda se uzavírá automaticky.
- **Přenos:** Databricks, Inc. + Neon, LLC v DPF Active (viz 2.1).
- **Region:** AWS Frankfurt `aws-eu-central-1` platí pro projekt ověřený 2026-09-09 (`operational-verification-2026-09-09.md:45`). Region projektu **nelze po vytvoření změnit** (https://neon.com/docs/introduction/regions). Po přesunu Cloud Run 2026-10-11 nemám důkaz, že se Neon projekt nezměnil. **NEJISTÉ**, owner potvrdí v konzoli Neonu (to zásady samy žádají: `[[OVĚŘIT]]` na CS:107).

### 2.6 Cloudflare

- **DPA:** Self-Serve Subscription Agreement říká, že u osobních údajů evropských subjektů je Cloudflare „data processor or sub-processor“ a nakládá s nimi dle Cloudflare Data Processing Addendum (https://www.cloudflare.com/terms/). DPA „forms part of the Main Agreement“, účinná od „date on which Customer signed or the parties otherwise agreed“ (https://www.cloudflare.com/cloudflare-customer-dpa/). Z textu nevyplývá, zda u self-serve plánu stačí smlouva (zřejmě ano), nebo je třeba podpis, **NEJISTÉ**.
- **Přenos:** SCC modul 2 a 3 (§6.2), UK dodatek, DPF (§6.4: přenosy pod DPF „shall not be a Restricted Transfer“, při zániku certifikace SCC). Smluvní strana: Cloudflare, Inc., San Francisco.
- **Turnstile:** Turnstile Privacy Addendum (aktualizace 18. 6. 2025): Cloudflare je **zpracovatel** signálů pro poskytování služby a **samostatný správce** signálů pro zlepšování detekce botů; signály: IP klienta, TLS otisk, User-Agent, sitekey a origin; retenci neuvádí. https://www.cloudflare.com/turnstile-privacy-policy/ . Zásady mají `[[PRÁVNÍK: zpracovatel, nebo samostatný správce]]` (CS:108): správná odpověď podle dokumentu je **obojí podle účelu**.
- **Region:** „globální síť“. Regionální služby / Data Localization Suite jsou placené (viz Brevo tabulka, odkaz na https://www.cloudflare.com/data-localization/); Portfyl je nemá, **NEJISTÉ**. Veškerý API provoz a obsah portfolia prochází Cloudflare Workerem (`deploy/cloudflare/README.md:3-27`), takže Cloudflare vidí i obsah odpovědí v tranzitu.

### 2.7 Stripe / Managed Payments

- **Smluvní subjekt Managed Payments:** „The Stripe Managed Payments Service is provided by Stripe’s Affiliate, **Sold through Link, LLC** („SMP“).“ „SMP is the merchant of record for Transactions using the Stripe Managed Payments Service.“ **a zároveň**: „User agrees that SMP is not the seller of record.“ (Stripe Managed Payments Terms, poslední změna 28. 9. 2026). https://stripe.com/en-cz/legal/ssa-service-terms (sekce Stripe Managed Payments, 1.1 a „Merchant of Record“). **Poznámka k tématu 2:** Stripe tu výslovně píše, že SMP **není** „seller of record“, takže tvrzení „prodejcem je Link/Stripe“ v čl. 5.1 podmínek je třeba prověřit s advokátem.
- **DPA:** Stripe DPA je „subject to and incorporated by reference into the Agreement“ (§1), tedy **uzavírá se automaticky přijetím Stripe Services Agreement**, žádný podpis. Managed Payments Terms §6.1: „User authorizes Stripe and its Affiliates to process Personal Data in accordance with applicable DP Law and the Data Processing Agreement“. Sekce 6.2: SMP smaže osobní údaje zákazníka na žádost v systémech Stripe (relevantní pro D-1 mazání zákazníka). https://stripe.com/legal/dpa
- **Role:** DPA §2: Stripe je zpracovatel u služeb pro uživatele (Portfyl), samostatný správce u vlastních účelů (podvody, AML, KYC, zlepšování); afiliáty mohou být společní správci. Zásady (CS:112-123) označují platebního partnera jen jako „samostatného správce“, což je zjednodušení. **NEJISTÉ** přesné rozdělení u Managed Payments, otázka pro advokáta.
- **Přenos:** DPA §6.1: přenos do **Stripe, LLC** (USA), pomocí „Data Transfers Addendum“ (DTA); definice zahrnují DPF, SCC moduly 1, 2 a 3, UK addendum. Stripe, LLC je v DPF Active (2.1). Entity „Sold through Link, LLC“ na seznamu DPF není pod tímto názvem, **NEJISTÉ**, jak je řešen přenos u této entity (DTA/SCC).
- **Evropský správce:** Stripe Privacy Center uvádí irské entity (Stripe Technology Europe, Limited; Stripe Technology Company, Limited) jako správce mimo Ameriku (https://stripe.com/legal/privacy-center). Který subjekt je správcem u konkrétní objednávky, **NEJISTÉ**, ověřit na checkout stránce.
- **Dostupnost pro ČR:** stránka eligibility nebyla načtena. **NEJISTÉ** (jde o produktové omezení, ne GDPR).

### 2.8 Brevo

- **Smluvní strana:** „Brevo, a simplified joint-stock company registered with the Paris Trade and Companies Register under number **498 019 298** with its registered office at **9-17, rue Salneuve 75017 Paris**“. https://www.brevo.com/legal/termsofuse/ . Tím se dá vyplnit `[[DOPLNIT: přesný název a sídlo]]` v CS:110 (po kontrole na fakturaci vlastníka).
- **DPA:** „Appendix 3: Data Processing Agreement (DPA)“ je **součástí Terms of Service** („is part of the Terms of Service between You and Us“), uzavírá se tedy přijetím podmínek při registraci; žádný podpis.
- **Region:** infrastruktura OVH (Francie) a Google Cloud Platform (**Belgie**); Brevo skupinové entity v Německu, Indii (SCC) a USA (Brevo Inc., DPF). Brevo může zpracovávat „outside the EEA“ přes SCC a „may rely on the EU-US DPF“; seznam podzpracovatelů je přímo v příloze. Součástí je i Cloudflare (CDN/WAF, USA/EU) a Zendesk (support). To odpovídá zásadám („OVĚŘIT: umístění zpracování“) a už teď se dá doplnit „EU (Francie, Belgie); podzpracovatelé v USA na základě DPF a SCC“.
- **Retence u Brevo** (zásady CS:172): v nalezených částech ToS nenalezeno, **NEJISTÉ**. Brevo přepisuje odkazy (`sendibt2.com`, viz `deploy/cloudrun.md`), proto je v zásadách správně zmíněno.

### 2.9 PostHog (zatím vypnuto)

- **DPA:** **nutno vygenerovat a podepsat**: `app.posthog.com/legal`, „self-serve“, PandaDoc, účinná okamžikem podpisu, na každém plánu včetně free. Náhled na https://posthog.com/dpa není závazný. Smluvní strana PostHog, Inc., SCC modul 2 (EU) a doložka o DPF.
- **Region:** „PostHog Cloud EU … hosted on servers based in Frankfurt“ (https://posthog.com/docs/privacy/data-storage). PostHog sám říká, že data EU Cloud nemá smysl vyvážet (https://posthog.com/docs/privacy/gdpr-compliance); výslovnou garanci „nikdy neopustí EU“ nenabízí, **NEJISTÉ**.
- **IP:** dokumentace: u Cloud EU je zachytávání IP u nových projektů vypnuto, lze nastavit na úrovni organizace i projektu. **Owner musí v nastavení projektu ověřit, že je vypnuto** (kód IP nezakazuje: `analyticsClient.js:57-77` nemá `ip: false`), a to přímo ovlivňuje opravu D-5.
- **Blokátor:** DPA musí být podepsána **před** zapnutím `VITE_POSTHOG_KEY` (inventář:212-216).

### 2.10 Ostatní příjemci (jen zjištění)

- **Polymarket**: wallet adresa jde do veřejného API; adresa je pseudonymní veřejný identifikátor blockchainu (`polymarket.py:91`: adresa je uložena v poli `api_key`, což stojí za zmínku při ověření šifrování, to je otázka z D-4 a kód to dnes naznačuje jako **neověřené**: nečetl jsem šifrování pro tento případ). Polymarket není v DPF.
- **Alpha Vantage, OpenFIGI, Shibui, Yahoo, SEC**: dostávají tickery / ISIN a IP Cloud Run, ne osobní údaje uživatelů (nepřímo se ale jedná o údaje o držbě, kdyby se z časování dal odvodit uživatel; **NEJISTÉ**, riziko nízké).
- **Brokeři a Discord**: samostatní správci zvolení uživatelem.

---

## 3. Porovnání se zásadami a inventářem

Zásady CS = `docs/legal/zasady-ochrany-osobnich-udaju-cs.md`, EN = `privacy-policy-en.md`, inventář = `docs/compliance/data-processing-inventory.md`.

### 3.1 Chybějící příjemci

| Chybí | Kde by měl být | Kód |
|---|---|---|
| **Polymarket** (adresa peněženky) | CS:133-135 (seznam brokerů/platforem), EN analogicky; inventář (externí služby ř. 106-117) také mlčí | `polymarket.py:21, 69-70` |
| **Alpha Vantage, OpenFIGI, Shibui Finance** | CS:137-138 uvádí jen „Yahoo Finance, SEC EDGAR“; inventář uvádí jen „Yahoo/yfinance, Shibui Finance, SEC EDGAR“, **chybí Alpha Vantage a OpenFIGI** | `alphavantage_client.py:21`; `openfigi.py:16` |
| **E-mail „nové přihlášení“ (D-3)** | CS:74 a CS:110 mají čtyři druhy e-mailů a základ „plnění smlouvy“; kód posílá šestý druh `new_sign_in` (zařízení, země, čas) po každém vytvoření relace, základ je oprávněný zájem | `emails/catalog.py:34`; `routers/auth.py:586`; `sign_in_alerts.py:59` |
| Cloudflare jako proxa (Worker) veškerého provozu, Access a Email Routing | CS:108 jen „DNS, TLS, ochrana proti útokům, Turnstile“ (D-12 tuto díru zná) | `deploy/cloudflare/README.md:3-27` |
| Google Cloud Tasks, Scheduler, Secret Manager, Logging jako konkrétní služby | CS:105 říká „hosting, šifrovací klíče, provozní záznamy, plánované úlohy“, ostatní lze považovat za pokryté | `backfill_trigger.py:38` |
| Sentry | záměrně chybí (vypnuto); **CSP už `*.ingest.sentry.io` povoluje** | `security_headers.py:68` |

### 3.2 Špatné role

| Tvrzení | Problém |
|---|---|
| CS:108 `[[PRÁVNÍK: zpracovatel, nebo samostatný správce]]` u Cloudflare | Podle vlastního Turnstile Privacy Addendum je to **zpracovatel i správce podle účelu** (2.6). Pro proxy, DNS, Worker, Email Routing je to zpracovatel. |
| CS:112-123 Stripe/Link jen jako „samostatný správce“ | Stripe DPA dává Stripe také roli zpracovatele u dat, která mu Portfyl předává (2.7); Managed Payments Terms §6.1 odkazují na DPA. Zjednodušeno. |
| CS:124-132 Google „samostatný správce“ při přihlášení | Pro Google Identity Services po kliknutí správně; při načtení skriptu před kliknutím je to otevřená otázka (téma 10), v zásadách chybí právní základ. |
| Tvrzení „zpracovatelé“ u všech řádků CS:99-101 | Google, Cloudflare, Neon, Brevo, Firebase, PostHog jsou skutečně zpracovatelé podle svých DPA, **ale smlouva není doložena** (viz 3.4). |

### 3.3 Špatné regiony

| Řádek | Tvrzení | Skutečnost | Zdroj |
|---|---|---|---|
| CS:106 / EN:108 | Firebase Auth „EU/USA“ | **jen USA** | https://firebase.google.com/support/privacy |
| CS:105 / EN:107 | Google Cloud „EU – Belgie; podpora z USA“ | Cloud Run ano; **Logging bucket global, Secret Manager `automatic`, KMS `europe-west3` (Frankfurt) a Firebase v jiném projektu** | `operational-verification-2026-09-09.md:46-47`; `deploy/cloudrun.md:154-169`; `2026-10-11-portfyl-gcp-trial-migration.md:133` |
| CS:107 / EN:109 | „Neon Inc.“, Frankfurt, `[[OVĚŘIT]]` | správný název Databricks, Inc. / Neon, LLC; region potvrzen jen 2026-09-09 | 2.5 |
| CS:108 | Cloudflare „globální síť“ | pravda; bez Data Localization Suite | 2.6 |
| CS:109 | PostHog EU – Frankfurt | odpovídá dokumentaci PostHogu (2.9); zatím nepoužíváno | |

### 3.4 Tvrzení o DPA, která z repa nelze doložit

- CS:99-101 / EN:101-103: „na základě smlouvy o zpracování osobních údajů“ pro **všechny** dodavatele. Žádný záznam o přijetí DPA (datum, verze, účet) v repu není (hledal jsem „Data Processing Addendum/Agreement/Terms“ v celém repu mimo architekturu a revizi, 1 nález = samotné tvrzení). `docs/legal/poznamky-pro-pravnika.md:195-196, 315, 523-525` i `docs/compliance/private-test-legal-status.md:128-129` ho samy označují jako neověřené.
- CS:144-151 / EN: „pokud je dodavatel certifikován, jinak SCC… Kopii SCC vám na žádost poskytneme“. Portfyl tedy slibuje poskytnout SCC, ale **nemá** je ve vlastních rukou. U Google, Cloudflare, Stripe, PostHog a Brevo jsou SCC součástí DPA (vlastník si musí uložit verzi/datum přijetí a PDF).
- CS:153-156 / EN: „zatím ověřujeme“ u Brevo, platebního partnera a Googlu. Po tomto ověření to jde nahradit konkrétním textem (viz 4.3).
- Inventář ř. 113: „Brevo … DPA, processing location and transfers outside the EEA are not verified (open item)“ už lze z veřejných zdrojů uzavřít (2.8), ale vlastník to musí potvrdit vůči svému účtu.

---

## 4. Verdikty

| ID | Tvrzení revize | Verdikt | Odůvodnění |
|---|---|---|---|
| **K-1** (zásady) | Předání mimo EHP, role zpracovatelů a DPA nejsou určeny; „zatím ověřujeme“; „na základě smlouvy“ nelze doložit; Firebase „EU/USA“ | **POTVRZENO** (a zhoršeno) | Text „zatím ověřujeme“ je v CS:153-156; DPA v repu nedoložena (3.4). Firebase Auth je **jen USA**, tedy tvrzení „EU/USA“ je nepravdivé. Odvolání proti Latombe skutečně běží (C-703/25 P). Drobná oprava revize: v K-1 píše „Obecný soud zamítl žalobu v září 2025“, správné datum je **3. 9. 2025**. |
| **K-02** (compliance) | Žádná evidence DPA/SCC/DPF u dodavatelů | **POTVRZENO** | v repu nulová evidence; mimo repo je evidence u vlastníka **NEJISTÉ**. Seznam DPF dokládá certifikaci šesti dodavatelů, ale ne uzavření DPA. |
| **D-3** | E-mail „nové přihlášení“ chybí v účelech, příjemcích a právním základu | **POTVRZENO** | `EmailKind.NEW_SIGN_IN` v `catalog.py:34`, volá se z `routers/auth.py:586`; CS:74 a CS:110 uvádějí čtyři druhy a „plnění smlouvy“. (Číslo řádku v revizi, 550-553, je zastaralé, dnes 586.) |
| **D-4** | Chybí Polymarket, Alpha Vantage, Shibui, OpenFIGI | **POTVRZENO** | všechna čtyři jsou v kódu (tabulka 1, ř. 15-18), v zásadách chybějí. Doplnit i do **inventáře** (chybí Alpha Vantage, OpenFIGI, Polymarket jako příjemce). Podotázka „šifruje se `api_key` u Polymarketu?“ zůstává **NEJISTÉ**: adresa se ukládá do pole `api_key` (`polymarket.py:91`), šifrování jsem nečetl. |
| **D-03** (compliance) | Polymarket/`beta_invites` chybí v inventáři | **POTVRZENO** (část Polymarket) | v inventáři jen jako tabulka `polymarket_positions`, ne jako příjemce (řádky 106-117). Část `beta_invites` jsem nekontroloval, mimo rozsah. |

Doplňující verdikty z tohoto ověření:

| Tvrzení | Verdikt |
|---|---|
| „DPF přežilo žalobu Latombe, ale odvolání C-703/25 P je podáno“ | **POTVRZENO** (3. 9. 2025 a 31. 10. 2025) |
| „Google, Cloudflare, Neon, PostHog, Stripe, Brevo jsou na seznamu DPF“ | **POTVRZENO** (Brevo jen Brevo, Inc.; Stripe jen Stripe, LLC; Neon přes Databricks, Inc. a Neon, LLC) |
| „Firebase region neznámý“ (review `[verify]`) | **VYVRÁCENO jako nejistota**: je **USA**, bez volby |
| Zásady: Google Cloud je „EU – Belgie“ | **ČÁSTEČNĚ VYVRÁCENO**: logy global, tajemství automatic |
| Zásady: Neon je „Neon Inc.“ | **VYVRÁCENO** (Neon, LLC / Databricks, Inc.) |
| Zásady: PostHog „zatím jen se souhlasem, EU Frankfurt“ | **POTVRZENO** (dokumentace PostHog), ale IP-capture a DPA nutno ověřit |
| Portfyl používá Financial Modeling Prep | **VYVRÁCENO** (v kódu není) |

---

## 5. Tabulka pro vlastníka (doplnit)

Sloupec „Kdo“: **V** = jen vlastník (účet, klik, podpis, volba regionu), **C** = může udělat Claude (text, kód).

| Dodavatel | Data | Role | Region (dnes) | DPA: jak se uzavírá | Základ pro přenos | Kdo / co udělat | Zdroj |
|---|---|---|---|---|---|---|---|
| Google Cloud (Run, Logging, KMS, Secret Mgr, Scheduler, Tasks) | provoz, logy, šifrované klíče | Z | Run `europe-west1`; **Logging global**; **Secrets automatic**; KMS `europe-west3` (starý projekt) | Cloud DPA, účinná datem přijetí (§2.1); automatické vs. klik **NEJISTÉ** | DPF (Google LLC Active do 13. 9. 2027) + SCC záloha (příloha 3 §4) | **V:** ověřit a uložit datum přijetí pro **oba** projekty; rozhodnout regionální log bucket a `user-managed` secrets. **C:** upravit text na „EU (Belgie), logy a tajemství viz …“ | https://cloud.google.com/terms/data-processing-addendum ; https://docs.cloud.google.com/logging/docs/regionalized-logs |
| Firebase Authentication | e-mail, UID, hash hesla, jméno z Google | Z | **jen USA** | Firebase Data Processing and Security Terms (§2.1), způsob přijetí **NEJISTÉ** | DPF (§10.6) + SCC záloha (§10.2) | **V:** ověřit přijetí v konzoli projektu `portfyl-cloud-fstxby`. **C:** v zásadách změnit „EU/USA“ na „USA“ | https://firebase.google.com/support/privacy ; https://firebase.google.com/terms/data-processing-terms |
| Google Identity Services | IP, prohlížeč před kliknutím; účet po kliknutí | SK | USA (Google LLC) | – (samostatný správce) | DPF Google LLC | **C:** doplnit právní základ a text (téma 10); skript se už načítá až po najetí | https://www.dataprivacyframework.gov/participant/5780 |
| Neon (Databricks) | veškerá trvalá data | Z | AWS Frankfurt (ověřeno 2026-09-09) | DPA odkazována z Platform Terms; zda automatická, **NEJISTÉ** | DPF Databricks, Inc. + Neon, LLC (do 10. 8. 2027) + SCC v DPA (**NEJISTÉ**) | **V:** potvrdit region v konzoli (nelze měnit), stáhnout a uložit DPA z `neon.com/dpa`. **C:** opravit název na Neon, LLC / Databricks, Inc. | https://neon.com/platform-terms ; https://neon.com/docs/introduction/regions |
| Cloudflare (DNS, Worker, Access, Email Routing, Turnstile) | veškerý HTTP provoz, IP, země, e-maily podpory | Z (Turnstile signály také SK) | globálně, bez DLS | DPA je součástí Self-Serve smlouvy; podpis **NEJISTÉ** | DPF Cloudflare, Inc. (do 15. 9. 2027), SCC modul 2/3 záloha (§6.2) | **V:** stáhnout DPA v6.4 a uložit; rozhodnout o regionálních službách (placené). **C:** role v zásadách upřesnit | https://www.cloudflare.com/cloudflare-customer-dpa/ ; https://www.cloudflare.com/turnstile-privacy-policy/ |
| Brevo SAS (Paříž) | e-mail, text zprávy | Z | EU: OVH Francie, GCP Belgie; podzpracovatelé USA/Indie/Německo | DPA je Appendix 3 ToS, automaticky | SCC + DPF (Brevo, Inc.) pro podzpracovatele | **V:** ověřit, s kým má účet smlouvu (SAS), uložit verzi DPA. **C:** doplnit název a sídlo, regiony, `new_sign_in` | https://www.brevo.com/legal/termsofuse/ |
| Stripe / Managed Payments (Sold through Link, LLC) | e-mail, workspace UUID, plán; karta jen u Stripe | SK + Z | USA (Stripe, LLC), irské entity pro EEA | DPA je začleněna do Stripe Services Agreement automaticky (§1); Managed Payments Terms §6.1 na ni odkazují | DTA: DPF/SCC modul 1-3 (DPA §6, §8); Stripe, LLC DPF Active; **Link, LLC mimo seznam DPF, NEJISTÉ** | **V:** v dashboardu ověřit akceptaci Managed Payments Terms (poslední změna 28. 9. 2026) a zkontrolovat, jakého správce checkout uvádí. **C:** upravit popis role | https://stripe.com/legal/dpa ; https://stripe.com/en-cz/legal/ssa-service-terms |
| PostHog Cloud EU (zatím vypnuto) | pseudonymní události, technicky IP/URL/UA | Z | Frankfurt | **musí se vygenerovat a podepsat** v `app.posthog.com/legal` (PandaDoc) | DPF PostHog Inc + SCC modul 2 | **V:** podepsat DPA, vypnout IP capture v projektu **před** zapnutím klíče. **C:** doplnit zásady | https://posthog.com/dpa |
| Sentry (vypnuto) | chybové zprávy | Z | NEJISTÉ | nutno uzavřít před zapnutím | DPF Sentry.io Active | **V:** nezapínat do aktualizace zásad (inventář:5-11) | https://www.dataprivacyframework.gov/list |
| Polymarket | adresa peněženky | SK | USA (NEJISTÉ) | – | uživatelův pokyn, **NEJISTÉ** | **C:** doplnit do zásad; **advokát:** vhodnost základu | `polymarket.py:21` |
| Alpha Vantage, OpenFIGI (Bloomberg), Shibui, Yahoo, SEC | tickery/ISIN, IP výstupu | SK | USA | – | bez osobních údajů uživatele, DPF u Bloomberg L.P. | **C:** doplnit názvy do seznamu příkladů | viz tabulka 1 |
| Brokeři (T212, IBKR, eToro), Discord | API přihlášení uživatele, obsah oznámení | SK | různě | – | na pokyn uživatele | **C:** beze změny | `t212_sync.py:62-63` ... |

### Co může udělat jen vlastník (konkrétně)

1. V konzoli Google Cloud a Firebase (oba projekty) zjistit a zapsat datum a verzi přijetí DPA a přiložit PDF do evidence (např. `docs/compliance/vendor-register.md`, kterou pak může založit Claude).
2. V Neon konzoli potvrdit region projektu a stáhnout DPA z `neon.com/dpa`.
3. Stáhnout aktuální Cloudflare DPA (v6.4) a Brevo DPA (Appendix 3) a uložit.
4. V Stripe dashboardu zkontrolovat, že jsou přijaty Managed Payments Terms, a poznamenat, jaký subjekt checkout uvádí jako prodejce a správce.
5. V PostHogu vygenerovat a podepsat DPA a vypnout IP capture, **než** se zapne `VITE_POSTHOG_KEY`.
6. Rozhodnout o regionálním log bucketu (nový bucket + přesměrování sinku `_Default`) a o `user-managed` replikaci tajemství; nebo to vědomě přijmout a v zásadách to napsat.
7. Rozhodnout, zda Firebase Auth a KMS přestěhovat z `portfyl-cloud-fstxby`, nebo ponechat; v každém případě mít smlouvu u obou projektů.

### Co může udělat Claude (po vašem schválení)

- opravit CS/EN: Firebase na „USA“, Neon na „Neon, LLC (Databricks, Inc.)“, doplnit Polymarket, Alpha Vantage, OpenFIGI, Shibui, `new_sign_in`, role Cloudflare/Stripe, název Brevo SAS;
- nahradit CS:153-156 větou o konkrétním mechanismu (DPF aktivní u všech uvedených, SCC jako záloha) **až po** kroku 1-5 výše;
- založit `docs/compliance/vendor-register.md` s touto tabulkou a datem ověření;
- doplnit inventář o chybějící příjemce.

---

## 6. Otázky pro advokáta (jen to, co zůstalo NEJISTÉ)

1. Je Stripe / Sold through Link, LLC pro Portfyl zpracovatel, samostatný správce, nebo společný správce u dat, která mu Portfyl předává? Jak sedí „SMP is not the seller of record“ s tvrzením podmínek, že prodejcem je Link/Stripe (téma 2)?
2. Stačí DPF jako hlavní základ vzhledem k C-703/25 P, nebo mají zásady jmenovat SCC jako primární? (Dodavatelé mají SCC v DPA.)
3. Lze dohodnout obsah zásad tak, že u Firebase Authentication uvedeme „zpracování výhradně v USA na základě DPF, záložně SCC“? Postačuje to pro čl. 13 odst. 1 písm. f)?
4. Předání adresy peněženky Polymarketu (USA, mimo DPF): stačí pokyn uživatele (čl. 49 odst. 1 písm. b))?
5. Je globální log bucket a „automatic“ replikace tajemství slučitelná s tvrzením „EU – Belgie“? Co se musí v zásadách napsat?

---

## Zdroje (všechny čteny 2026-12-06)

- DPF seznam a profily: https://www.dataprivacyframework.gov/list ; https://www.dataprivacyframework.gov/participant/5780 ; https://www.dataprivacyframework.gov/participant/5666
- Latombe: https://eur-lex.europa.eu/eli/C/2025/6610/oj ; https://iapp.org/news/a/european-general-court-dismisses-latombe-challenge-upholds-eu-us-data-privacy-framework ; https://www.wilmerhale.com/en/insights/blogs/wilmerhale-privacy-and-cybersecurity-law/20251201-european-court-of-justice-to-review-challenge-to-eu-us-data-privacy-framework
- Google: https://cloud.google.com/terms/data-processing-addendum ; https://firebase.google.com/terms/data-processing-terms ; https://firebase.google.com/support/privacy ; https://docs.cloud.google.com/logging/docs/regionalized-logs ; https://docs.cloud.google.com/secret-manager/docs/choosing-replication
- Neon: https://neon.com/platform-terms ; https://neon.com/docs/introduction/regions ; https://neon.com/blog/gdpr-compliance-and-neon
- Cloudflare: https://www.cloudflare.com/terms/ ; https://www.cloudflare.com/cloudflare-customer-dpa/ ; https://www.cloudflare.com/turnstile-privacy-policy/
- Stripe: https://stripe.com/legal/dpa ; https://stripe.com/en-cz/legal/ssa-service-terms (Stripe Managed Payments) ; https://stripe.com/legal/privacy-center
- Brevo: https://www.brevo.com/legal/termsofuse/
- PostHog: https://posthog.com/dpa ; https://posthog.com/docs/privacy/data-storage ; https://posthog.com/docs/privacy/gdpr-compliance
- Repo: viz čísla řádků u každého tvrzení výše.

Nesplněno / omezení: nečetl jsem plný text Databricks DPA (PDF nečitelný), Brevo retenci, přesnou smluvní entitu Google u fakturačního účtu vlastníka, ani to, zda je v Neon konzoli stále `aws-eu-central-1`. Stránka Stripe o dostupnosti Managed Payments pro ČR nebyla načtena.
