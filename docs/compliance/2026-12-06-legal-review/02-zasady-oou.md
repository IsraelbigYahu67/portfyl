# Balík 2/5: Zásady ochrany osobních údajů a cookies (CS + EN) – revize proti GDPR, ePrivacy a kódu

**Předmět:** `docs/legal/zasady-ochrany-osobnich-udaju-cs.md` (dále **CS**) a `docs/legal/privacy-policy-en.md` (dále **EN**), verze 0.2 (návrh) z 24. 11. 2026, poslední commit 2026-12-01 (`1064c69`).
**Datum revize:** 2026-12-06. **Stav repozitáře:** `main`, jen čtení, žádný soubor v repozitáři nebyl změněn.
**Kontext (jen čten, nehodnocen):** `poznamky-pro-pravnika.md`, `data-processing-inventory.md`, `CLAUDE.md`, `trial-fingerprint-balancing-test.md`, `deploy/cloudrun.md`.

> **Toto není právní porada.** Jde o technicko-právní předkontrolu, kterou provedl AI model. Výstup musí před zveřejněním zkontrolovat český advokát (případně pověřenec). Citace jsou označeny úrovní jistoty: `[settled]` = stabilní znění (GDPR), `[verify]` = ověřit u primárního zdroje, `[verify-pinpoint]` = přesný odstavec/bod nutně ověřit. Metodika: skill `privacy-legal:reg-gap-analysis` se spustil, ale konfigurační soubor pluginu (`~/.claude/plugins/config/claude-for-legal/privacy-legal/CLAUDE.md`) neexistuje, proto jsem nevedl "cold-start" rozhovor a použil jsem metodiku skillu ručně: rozsah, extrakce požadavků (čl. 13 GDPR, § 89 odst. 3 ZEK), porovnání s kódem, seznam mezer, priorizace.

---

## 1) Shrnutí a verdikt

**Verdikt: ZATÍM NEZVEŘEJNITELNÉ. Struktura a většina faktických tvrzení je kvalitní a odpovídá kódu, ale před zveřejněním je nutné vyřešit 2 KRITICKÉ a 9 DŮLEŽITÝCH nálezů, doplnit všechny zbývající značky `[[…]]` a nechat text projít advokátem.**

Zásady jsou nadprůměrně přesné: doby uložení u sessions, rezervací, notifikací, importních dat, pozvánek, otisků zkušebního období i 30denní úklid nedokončených registrací jsem proti kódu ověřil a **sedí**. Popis smazání účtu, Turnstile, Brevo, Stripe, souhlasu s analytikou i identity relací (jen země, ne IP) také odpovídá kódu. Text je dobře rozdělen podle čl. 13 GDPR, námitka podle čl. 21 odst. 4 je uvedena odděleně, věková hranice 15 let v ČR (§ 7 zákona č. 110/2019 Sb.) je vysvětlena správně a CS i EN verze si věcně odpovídají.

Co brání zveřejnění:

1. **Předání do třetích zemí a role dodavatelů nejsou dořešeny** a text to veřejně přiznává ("zatím ověřujeme") – čl. 13 odst. 1 písm. e), f), čl. 28, 44–46.
2. **Google skript se načte při pouhém zobrazení /login a /register** a text pro to neuvádí právní základ ani roli; hrozí společná odpovědnost podle rozsudku Fashion ID a použití čl. 5 odst. 3 ePrivacy.
3. Kód dělá víc, než text říká (nový e-mail "nové přihlášení" přes Brevo, Polymarket, referral otisky a localStorage kód, surový User-Agent v audit logu, další klíče localStorage, PostHog automaticky přijímá IP), a naopak **text slibuje smazání, které kód neprovádí** (zákaznický objekt ve Stripe, neověřené účty ve Firebase, `stripe_events`, zbytek referral záznamů, `beta_invites`).

Počty: **KRITICKÉ 2 · DŮLEŽITÉ 9 · DROBNÉ 13** (celkem 24 nálezů). Navíc 14 otázek pro advokáta/DPO (oddíl 5) a seznam nesouladů dokument × kód (oddíl 3).

---

## 2) Tabulka nálezů

Čísla řádků: CS a EN jsou téměř řádek po řádku shodné; kde se liší, uvádím obojí (CS / EN).

| ID | Závažnost | Soubor:řádek | Krátká citace | Právní základ | Stručně proč |
|---|---|---|---|---|---|
| **K-1** | KRITICKÉ | CS:105-110, 142-156 / EN:107-112, 142-156 | „zatím ověřujeme, zda a na základě jakých záruk mohou být údaje zpracovávány mimo EHP"; Firebase „EU/USA"; „na základě smlouvy o zpracování" | čl. 13 odst. 1 písm. e), f); čl. 28 odst. 3; čl. 44–46 GDPR `[settled]` | Předání a záruky nejsou určeny; text veřejně přiznává neověřenost, u Firebase je místo zpracování nespecifické. |
| **K-2** | KRITICKÉ | CS:124-132, 288-293 / EN:125-133, 288-293 | „Skript Google … se načte, jakmile se zobrazí stránka přihlášení … Google může obdržet vaši IP adresu … už před tím, než na tlačítko kliknete" | čl. 6 odst. 1, čl. 13 odst. 1 písm. c), čl. 26 GDPR `[settled]`; C-40/17 Fashion ID `[verify-pinpoint]`; § 89 odst. 3 ZEK / čl. 5 odst. 3 ePrivacy `[verify]` | Každý návštěvník přihlášení/registrace (i ten, kdo Google nepoužije) pošle IP a údaje prohlížeče Googlu z podnětu Portfylu; v tabulce účelů není právní základ a Google je veden jako "samostatný správce až po kliknutí". |
| **D-1** | DŮLEŽITÉ | CS:180-182, 186-195, 204 / EN:180-182, 186-195, 205 | „smažou se okamžitě spolu s pracovním prostorem"; „Doklady … my je neuchováváme" | čl. 17, čl. 5 odst. 1 písm. e), čl. 13 odst. 2 písm. a) | Kód nemaže Stripe Customer (e-mail + UUID pracovního prostoru) a `stripe_events` nemají retenci; text neříká celou pravdu. Blokuje zapnutí plateb. |
| **D-2** | DŮLEŽITÉ | CS:39, 77-78, 178, 237 / EN:41, 79-80, 178, 236-240 | „doba uchování … `[[DOPLNIT]]`"; „OVĚŘIT, zda se ukládají nové otisky" | čl. 13 odst. 1 písm. c), d), odst. 2 písm. a); čl. 6 odst. 4; § 89 odst. 3 ZEK | Kód ukládá další HMAC otisky (e-mail doporučovatele, IP doporučovatele i pozvaného), nechává záznam po smazání pozvaného a ukládá `portfyl_referral_code` do localStorage. Blokuje zapnutí `PORTFYL_REFERRALS_ENABLED`. |
| **D-3** | DŮLEŽITÉ | CS:74, 110 / EN:76, 112 | „ověření e-mailu, obnovení hesla, upozornění na změnu hesla a oznámení o smazání účtu" | čl. 13 odst. 1 písm. c), e); čl. 6 odst. 1 písm. f) | Kód odesílá přes Brevo i šestý druh e-mailu `new_sign_in` (zařízení, země, čas). Chybí v účelech, příjemcích i právním základu (nejde o plnění smlouvy, spíš o oprávněný zájem – bezpečnost). |
| **D-4** | DŮLEŽITÉ | CS:133-138 / EN:134-138; CS:33 / EN:35 | „Váš broker (např. Trading 212, Interactive Brokers, eToro)"; „Poskytovatelé tržních dat (např. Yahoo Finance, SEC EDGAR)" | čl. 13 odst. 1 písm. e) | Pro tarif Pro je v cloudu dostupný Polymarket: adresa peněženky uživatele se ukládá a posílá na `data-api.polymarket.com`. Chybí i Alpha Vantage, Shibui, OpenFIGI v seznamu příkladů (tam jen tickery). |
| **D-5** | DŮLEŽITÉ | CS:42, 184, 208, 272-286 / EN:44, 184, 209, 273-286 | „Nikdy nesbíráme e-mail, jméno …"; „profil v PostHogu může po smazání účtu zůstat až 1 rok" | čl. 7 odst. 3, čl. 17 odst. 1 písm. b), čl. 5 odst. 1 písm. a), e); EDPB 05/2020 (informovaný souhlas) `[verify]` | Text nezmiňuje, co PostHog přijímá automaticky (IP, URL, prohlížeč, OS, časové pásmo). Po odvolání souhlasu či smazání účtu žádný mechanismus výmazu v PostHogu neexistuje, 1 rok je jen limit plánu, ne záruka. |
| **D-6** | DŮLEŽITÉ | CS:261-270 / EN:262-271 | „Nezbytné nebo vámi vyžádané (bez souhlasu …)" | § 89 odst. 3 ZEK `[verify]`; čl. 5 odst. 3 směrnice 2002/58/ES `[settled]`; EDPB 2/2023 v2.0 `[verify]` | Tabulka je neúplná (min. 7 dalších klíčů), `portfyl_referral_code` se ukládá po prostém návštěvě odkazu a nelze ho označit za nezbytný pro službu, kterou si návštěvník vyžádal. |
| **D-7** | DŮLEŽITÉ | CS:166 / EN:166 | „Účet v … Firebase, který nebyl ověřen ani dokončen, zatím automaticky nemažeme" | čl. 5 odst. 1 písm. c), e) | Kód to potvrzuje: neověřené účty (e-mail + hash hesla) zůstávají neomezeně. Zásady by se nesměly zveřejnit s tímto stavem. |
| **D-8** | DŮLEŽITÉ | CS:38, 175, 199-203, 76 / EN:40, 175, 199-204, 78 | „12 měsíců; zůstávají i po smazání účtu" | čl. 6 odst. 1 písm. f), čl. 17 odst. 1 písm. c), čl. 21; EDPB 1/2024 `[verify]` | Vlastní test vyváženosti označuje 12 měsíců za "nejslabší místo"; 12 měsíců po smazání pro 10denní zkušební období je těžko obhajitelných. |
| **D-9** | DŮLEŽITÉ | CS:36-37, 173 / EN:38-39, 173 | „Bezpečnostní záznamy (audit log) – po dobu existence účtu" | čl. 5 odst. 1 písm. c), e) | Při každém přihlášení se do audit logu ukládá **celý User-Agent** (`routers/auth.py:534`), bez časového limitu. Popis v §2 mluví jen o "typu prohlížeče a OS". |
| D-10 | DROBNÉ | CS:33 / EN:35 | „anonymizovaný otisk čísla účtu" | recitál 26 GDPR | Klíčovaný HMAC je pseudonymizace (kód i test vyváženosti to jinde správně říkají). |
| D-11 | DROBNÉ | CS:162 / EN:162 | „po dobu existence účtu" | čl. 5 odst. 1 písm. e) | Neaktivní účty (Free tarif) nejsou nikdy mazány; chybí politika nečinnosti. |
| D-12 | DROBNÉ | CS:108, 41 / EN:110, 43 | „DNS, šifrované spojení (TLS), ochrana proti útokům" | čl. 13 odst. 1 písm. e) | Veškerý provoz (včetně API a obsahu portfolia) prochází Cloudflare Workerem; `support@portfyl.com` je Cloudflare Email Routing na vlastní schránku vlastníka; za beta fáze i Cloudflare Access. |
| D-13 | DROBNÉ | CS:38, 76 / EN:40, 78 | „rozpoznání, že stejná … síť … už zkušební období měly" | čl. 5 odst. 1 písm. a) | Kód povolí 3 zkušební období z jedné IP za 30 dní a odmítá jednorázové e-mailové domény; text popisuje jiné pravidlo. |
| D-14 | DROBNÉ | CS:300-301 / EN:301 | „Reklamní ani sledovací cookies třetích stran nepoužíváme." | čl. 5 odst. 1 písm. a) | Text sám o pár řádků výše uvádí Google a Cloudflare skripty třetích stran; formulace je příliš absolutní. |
| D-15 | DROBNÉ | CS:227-228 / EN:228-229 | „kdykoli v nastavení cookies" | čl. 7 odst. 3 | Neříká kde; v kódu je to patička úvodní stránky a Nastavení → Data a soukromí. |
| D-16 | DROBNÉ | CS:8-10 / EN:10-12; `legal_acceptance.py:22-23` | „Poslední aktualizace textu: 24. listopadu 2026" | čl. 5 odst. 2 (odpovědnost), čl. 12 odst. 1 | Text se po 24. 11. měnil (29. 11. referral, 1. 12. relace) a verze se nezvýšila; záznam o přijetí tak ukazuje starší verzi. |
| D-17 | DROBNÉ | CS:34, 37, 40 / EN:36, 39, 42 (§3) | – | čl. 13 odst. 1 písm. c) | V §3 chybí výslovný účel a základ pro "požadavky na brokery" (volný text) a pro seznam přihlášených zařízení + upozornění. |
| D-18 | DROBNÉ | CS:38 / EN:40 | „identifikátorů 5 nejstarších importovaných transakcí" | čl. 5 odst. 1 písm. c) | Minimalizace u historie transakcí je v poznámkách otevřená (bod 10.7); v zásadách chybí pravidlo "shoda ≥ 3 z 5". |
| D-19 | DROBNÉ | CS:164 / EN:164 | „Provozní záznamy (logy) – 30 dní" | čl. 13 odst. 2 písm. a) | Cloud Logging `_Required` bucket drží administrátorské auditní záznamy 400 dní (inventura). Ověřit, zda obsahují osobní údaje uživatelů. |
| D-20 | DROBNÉ | `ConsentBanner.jsx:36-41`, `index.css:89-98` | tlačítka „Odmítnout" vs. „Přijmout analytiku" | čl. 7 GDPR; EDPB 05/2020; EDPB 03/2022 (klamavé vzory) `[verify]` | Přijmout je plné primární tlačítko, Odmítnout šedé "ghost"; komentář v kódu tvrdí "equally prominent". Analytika je zatím vypnutá v produkci. |
| D-21 | DROBNÉ | CS:283-285 / EN:284-286 | „Nahrávání obrazovky je vypnuté" | čl. 5 odst. 1 písm. a) | Pravdivé v kódu (`disable_session_recording`); doporučuji doplnit, že totéž je nastaveno i v projektu PostHog (runbook §1.5), jinak jde o sliby závislé na konfiguraci mimo repozitář. |
| D-22 | DROBNÉ | CS:66-67 / EN:63-67 (Děti) | „Pokud zjistíme, že účet patří osobě mladší 18 let, účet smažeme." | čl. 8, čl. 5 odst. 1 písm. a) | Samoohlášení věku; souhlas s analytikou by u dítěte <15 let byl neplatný (§ 7 zák. 110/2019). Mitigováno bránou 18+, ale postup "zjistíme" není nikde definován. |

---

### Podrobnosti a navržené znění

#### K-1 Předání mimo EHP, role zpracovatelů a DPA (KRITICKÉ)

**Zjištění.**
- Oddíl 5 stanoví, že předání do USA se opírá o DPF "pokud je dodavatel certifikován, jinak o SCC", a hned dodává, že u Brevo, Platebního partnera a Googlu v roli samostatného správce "zatím ověřujeme". To je pro čl. 13 odst. 1 písm. f) GDPR nedostatečné: text musí **určit** mechanismus pro dané předání a způsob, jak získat kopii záruk (WP260 rev.01 `[verify]`). Zveřejnit text s větou "zatím ověřujeme" je navíc sám o sobě přiznání nedostatku.
- Oddíl 4 tvrdí, že dodavatelé zpracovávají údaje "na základě smlouvy o zpracování osobních údajů" (CS:100-101 / EN:101-103). Poznámky (bod 9, tabulka A) i inventura ale uvádějí, že DPA, certifikace DPF a regiony nejsou ověřeny (Google Cloud, Firebase, Neon, Cloudflare, PostHog, Brevo). Veřejné tvrzení, které provozovatel neumí doložit, je riziko z čl. 5 odst. 1 písm. a) a z čl. 28 odst. 3 `[settled]`.
- Firebase Authentication je v textu "EU/USA" (CS:106 / EN:108) a Google Cloud "EU – Belgie; podpora z USA". Podle `deploy/cloudrun.md` (ř. 5, 546-549) běží Cloud Run v projektu `portfyl-prod-f6shqb` (europe-west1), ale **Firebase Auth a KMS klíč zůstávají ve starém projektu `portfyl-cloud-fstxby`** (jiný projekt, region KMS neověřen). U Firebase Authentication není volba EU regionu jistá `[verify]`.
- Platnost DPF: Obecný soud zamítl žalobu Latombe (T-553/23) v září 2025, odvolání k SDEU je podle mých informací podáno `[verify-pinpoint]`. Text proto nemá spoléhat jen na DPF; záložní SCC (prováděcí rozhodnutí Komise (EU) 2021/914 `[settled]`) musí být skutečně sjednány.

**Navržené znění CS (nahrazuje čl. 5):**
> **5. Předávání mimo EHP.** Dodavatelé Google (Cloud, Firebase, přihlášení přes Google), Cloudflare, Neon a PostHog jsou společnosti z USA nebo mají v USA mateřskou společnost či subdodavatele. Předání se opírá o rozhodnutí Evropské komise o odpovídající ochraně (**EU–U.S. Data Privacy Framework**) u dodavatelů zapsaných v seznamu certifikovaných společností: `[[VYPLNIT po ověření na dataprivacyframework.gov k datu zveřejnění: Google LLC – ano/ne, Cloudflare, Inc. – ano/ne, Neon – ano/ne, PostHog Inc. – ano/ne]]`. U ostatních dodavatelů a jako záložní mechanismus pro případ, že by rozhodnutí o odpovídající ochraně přestalo platit, se předání opírá o **standardní smluvní doložky** podle prováděcího rozhodnutí Komise (EU) 2021/914, které jsou součástí smluv o zpracování. Brevo zpracovává údaje `[[v EU / subzpracovatelé v USA na základě SCC – doplnit podle DPA]]`. Platební partner (Stripe/Link) postupuje podle vlastních zásad a mechanismu; odkaz: `[[doplnit]]`. Kopii příslušných záruk (standardních smluvních doložek) vám na žádost poskytneme na support@portfyl.com.

**Navržené znění EN (replaces Section 5):**
> **5. Transfers outside the EEA.** Our suppliers Google (Cloud, Firebase, Google sign-in), Cloudflare, Neon and PostHog are US companies or have a US parent or sub-processors. Transfers rely on the European Commission's adequacy decision (**EU–U.S. Data Privacy Framework**) for suppliers on the list of certified companies: `[[FILL IN after checking dataprivacyframework.gov on the publication date: Google LLC – yes/no, Cloudflare, Inc. – yes/no, Neon – yes/no, PostHog Inc. – yes/no]]`. For other suppliers, and as a fallback should the adequacy decision cease to apply, transfers rely on the **Standard Contractual Clauses** under Commission Implementing Decision (EU) 2021/914, which form part of the data processing agreements. Brevo processes data `[[in the EU / with US sub-processors under SCCs – complete from the DPA]]`. The Payment Partner (Stripe/Link) follows its own policies and transfer mechanism; link: `[[add]]`. We will provide a copy of the relevant safeguards (the Standard Contractual Clauses) on request at support@portfyl.com.

Do tabulky v §4 u Firebase uveďte konkrétně `[[EU / USA – doplnit podle nastavení projektu a dokumentace Google]]` místo "EU/USA". Větu o DPA ponechte teprve poté, co existují podepsané/akceptované podmínky se všemi 6 dodavateli (u Brevo, Neon, PostHog, Cloudflare, Google ověřit akceptaci DPA v konzolích).

---

#### K-2 Google skript při pouhém zobrazení přihlášení (KRITICKÉ)

**Zjištění (kód).** `GoogleSignInButton.jsx:41` volá `prepareGoogleSignIn()` při mountu; ta načte `https://accounts.google.com/gsi/client` (`auth/firebase.js:190-238`). Skript se tedy načte všem, kdo otevřou `/login` nebo `/register` (u registrace je tlačítko Google dokonce neaktivní, dokud není zaškrtnuto potvrzení – `Register.jsx:225`). Text zásad to popisuje přesně (CS:124-132, 288-293), ale:

1. V §3 (účely a základy) **chybí řádek** pro toto zpracování: neuvádí se účel ani základ čl. 6 pro sdělení IP a údajů prohlížeče Googlu u lidí, kteří Google tlačítko nepoužijí.
2. Google je veden jako samostatný správce **až po kliknutí**. Rozsudek SDEU ve věci **C-40/17 Fashion ID** (29. 7. 2019) `[verify-pinpoint]` stanovil, že provozovatel webu, který vloží cizí prvek způsobující přenos osobních údajů do cizí společnosti, je s ní **společným správcem** pro sběr a předání (provozovatel potřebuje vlastní základ a musí informovat). Pro fázi "před kliknutím" je tedy realističtější popis společné odpovědnosti (čl. 26 GDPR) než "samostatný správce".
3. ePrivacy: EDPB Guidelines 2/2023 (v2.0, přijato 7. 10. 2024) `[verify]` rozšiřují čl. 5 odst. 3 i na případy, kdy web přiměje prohlížeč odeslat údaje (pixely, URL tracking). Zda GIS skript navíc ukládá/čte cookies nebo localStorage na `google.com`, je třeba **ověřit v DevTools (záložka Application/Network) na produkčním buildu** `[verify]`. Autoři zásad otázku správně označili značkou, ale bez rozhodnutí je text nezveřejnitelný.
4. Za nezbytné "pro službu, kterou si uživatel výslovně vyžádal" lze načtení těžko považovat u osoby, která Google nepoužije; je to zájem provozovatele (aby okno prohlížeč neblokoval).

**Doporučení (technické, nejčistší).** Načíst GIS až po výslovném kroku (první klik na "Pokračovat přes Google" skript načte a zobrazí tlačítko "Otevřít okno Google" nebo využije vlastního popupu otevřeného synchronně na kliknutí; alternativně načítat po `pointerenter`/`focus` na tlačítku, což ale stále posílá IP bez úmyslu). Pak lze z textu vypustit "už před kliknutím".

**Doporučení (pokud se chování zachová).** Doplnit do §3 řádek a upravit §4.

Navržený řádek §3, **CS:**
> | Zobrazení přihlašovací stránky s možností přihlášení přes Google: načtení skriptu Google, aby se okno Google neblokovalo | **oprávněný zájem** na funkčním a nezablokovaném přihlášení – čl. 6 odst. 1 písm. f). Námitku můžete vznést (čl. 7); zpracování lze také zcela vyloučit tak, že použijete přihlášení e-mailem a heslem a v prohlížeči blokujete skripty Google `[[PRÁVNÍK: test vyváženosti; společná odpovědnost podle čl. 26]]` |

**EN:**
> | Showing the sign-in page with Google sign-in: loading Google's script so the Google window is not blocked | **legitimate interest** in working, unblocked sign-in – Art. 6(1)(f). You can object (Section 7); you can also avoid it entirely by signing in with e-mail and password and blocking Google scripts in your browser `[[LAWYER: balancing test; joint responsibility under Art. 26]]` |

V §4 u Googlu změnit "samostatný správce" na: "Google a my odpovídáme **společně** za načtení skriptu a předání IP adresy a údajů prohlížeče při zobrazení stránky (podstatu ujednání vám poskytneme na požádání); za další zpracování po kliknutí odpovídá Google jako samostatný správce." (EN analogicky.)

---

#### D-1 Stripe zákaznický objekt a `stripe_events` (DŮLEŽITÉ, blokuje zapnutí plateb)

**Kód:** `stripe_client.create_customer` (`stripe_client.py:135`) zakládá ve Stripe zákazníka s e-mailem a UUID pracovního prostoru (`routers/billing.py:186, 198-201`). V `account_deletion.py` ani jinde **není** volání mazání Stripe zákazníka (`grep` bez nálezu); smazání ruší jen předplatné a vrací platby. Tabulka `stripe_events` nemá retenci (`jobs.py` ji nečistí; CS:181 to přiznává). Text v CS:180 slibuje, že údaje o předplatném u nás se "smažou okamžitě" (platí jen pro databázi), a CS:182 "Doklady … my je neuchováváme", ale ve Stripe zůstává zákaznický záznam vytvořený Portfylem.

**Doporučení:** (a) ověřit ve Stripe Managed Payments sandboxu, zda lze zákazníka smazat/anonymizovat při smazání účtu (`DELETE /v1/customers/{id}`), a případně doplnit do `delete_workspace_now`; (b) rozhodnout lhůtu pro `stripe_events` (např. 90 dní po `processed_at` – kandidát je již v inventuře); (c) upravit text.

**Navržené znění CS (doplnit do seznamu "Co po smazání zůstává"):**
> - **Záznam o vás u Platebního partnera (Stripe/Link)**: při zahájení platby jsme u něj vytvořili záznam zákazníka s vaším e-mailem. `[[Po ověření: „Při smazání účtu ho požádáme o výmaz; doklady a platební historii si ponechává jako samostatný správce podle svých zásad a právních předpisů."]]`
> - **Technické záznamy o oznámeních od Stripe** (identifikátor, typ a stav události; bez jména a e-mailu): `[[X]]` dní od zpracování, poté se mažou automaticky.

**EN:**
> - **Your record at the Payment Partner (Stripe/Link)**: when a payment starts we create a customer record there with your e-mail address. `[[After verification: "When you delete your account we ask it to erase the record; it keeps receipts and payment history as an independent controller under its policies and the law."]]`
> - **Technical records of notices from Stripe** (event identifier, type and status; no name or e-mail): `[[X]]` days after processing, then deleted automatically.

---

#### D-2 Doporučovací program (DŮLEŽITÉ, blokuje zapnutí programu)

**Co kód ukládá (a co zásady dosud neříkají)** – odpověď na značky "OVĚŘIT podle zprávy W3-a1":
- `referral_codes` (`models.py:409-433`, `referrals.py:150-198`): `code_hash` (HMAC kódu), **`email_fingerprint` (HMAC e-mailu doporučovatele, po celou dobu existence účtu)**, **`ip_fingerprint` + `ip_seen_at` (HMAC poslední IP doporučovatele, obnovuje se při každém otevření karty doporučení nejvýše 1× denně, smaže se 30 dní po `ip_seen_at`)**. Řádek se smaže s uživatelem (CASCADE).
- `referrals` (`models.py:436-483`): `referrer_user_id`, `referred_user_id`, `referred_workspace_id`, `status`, `reason` (`email_match`/`ip_match`), **`ip_fingerprint` pozvaného (HMAC IP při registraci, 30 dní)**, časy. Po smazání pozvaného se `referred_*` nastaví na NULL, **řádek zůstává** (aby se nedal obejít roční limit 12 odměn); smaže se až se smazáním doporučovatele. `referral_rewards` se maže s `referrals` (CASCADE).
- Úklid IP otisků: `referrals.purge_stale_fingerprints` (30 dní), spouští se z `billing_sync.py:320`. **Souvislost: pokud je `PORTFYL_BILLING_ENABLED` vypnuto a úloha billing_reconcile neběží, IP otisky se nemažou** `[verify]`.
- Prohlížeč: `portfyl_referral_code` v localStorage (`lib/referral.js:16-59`), platnost 30 dní (`REFERRAL_TTL_MS`), po registraci se maže; kód se navíc přidává do odkazu `/register` vedoucího na `app.portfyl.com` (`referral.js:84-98`).

**Doporučení k textu:** doplnit do CS:39/EN:41 výčet otisků a jejich doby; doplnit do §6 řádek o době uchování (viz níže); do §8 klíč `portfyl_referral_code`; do "Co po smazání zůstává" záznam o doporučení pozvaného; test vyváženosti pro nový účel (znovupoužití otisků, čl. 6 odst. 4 GDPR) `[settled]`.

**Navržený řádek §6 CS:**
> | Záznamy doporučovacího programu | Kód doporučovatele a jeho otisk e-mailu: po dobu existence účtu doporučovatele. Otisk IP (doporučovatele i pozvaného): 30 dní. Záznam o doporučení (stav, důvod odmítnutí, časy, odměna): po dobu existence účtu doporučovatele; po smazání účtu **pozvaného** se z něj odstraní propojení s jeho účtem, ale záznam zůstává doporučovateli (kvůli ročnímu limitu odměn), dokud doporučovatel nesmaže účet. |

**EN:**
> | Referral program records | Referrer's code and e-mail fingerprint: while the referrer's account exists. IP fingerprint (referrer's and invitee's): 30 days. Referral record (status, rejection reason, times, reward): while the referrer's account exists; when the **invitee's** account is deleted the link to that account is removed but the record stays with the referrer (to enforce the yearly reward limit) until the referrer deletes their account. |

Právní základ: u "odměny" vůči doporučovateli je smlouva (4a podmínek) vhodná; **vůči pozvanému** (který program nevyužívá) smlouva neplatí; vhodnější je oprávněný zájem s testem vyváženosti. Tichý odmítnutí (CS:93-95) nemá právní účinek, ale uložený `reason=email_match` je údaj o doporučovateli, který by byl součástí přístupu podle čl. 15 `[verify]`.

---

#### D-3 E-mail "nové přihlášení" (DŮLEŽITÉ)

**Kód:** `EmailKind.NEW_SIGN_IN` (`emails/catalog.py:34`), odesílá `sign_in_alerts.maybe_notify_new_sign_in` po každém vytvoření session (`routers/auth.py:550-553`), obsah: zařízení (z User-Agent), země, čas, odkazy na nastavení a reset hesla. Příjemce a obsah dostává Brevo. CS:74/EN:76 uvádějí jen čtyři druhy e-mailů a základ "plnění smlouvy"; CS:110/EN:112 stejně.

**Navržené znění CS (řádek §3):**
> | Zasílání upozornění na přihlášení z neznámého zařízení nebo země (porovnání s dosavadními relacemi vašeho účtu) | **oprávněný zájem** na ochraně vašeho účtu před zneužitím – čl. 6 odst. 1 písm. f) |

a do tabulky Brevo doplnit "upozornění na nové přihlášení (zařízení, země, čas)". **EN:** "Sending an alert about a sign-in from an unfamiliar device or country (compared with the earlier sessions of your account) – **legitimate interest** in protecting your account from misuse – Art. 6(1)(f)", and add "new sign-in alert (device, country, time)" to the Brevo row.

---

#### D-4 Polymarket a další příjemci (DŮLEŽITÉ)

**Kód:** `edition.py:58` (`polymarket` = `CLOUD_PRO`), `routers/polymarket.py:21, 72-107`: adresa peněženky (`0x…`) se při připojení **posílá** na `https://data-api.polymarket.com/positions` a ukládá do `broker_connections.api_key`; pozice se ukládají do `polymarket_positions`. Adresa blockchainové peněženky je pseudonymní osobní údaj (viz EDPB pokyny 02/2025 o blockchainu `[verify]`). V zásadách (CS:33, 133-138) není Polymarket zmíněn; "poskytovatelé tržních dat" uvádějí jen Yahoo a SEC, přitom kód volá i Alpha Vantage, Shibui Finance (MCP) a OpenFIGI (jen tickery/ISIN, bez identity uživatele).

**Navržené znění CS (doplnit do CS:133):**
> - **Váš broker nebo platforma** (např. Trading 212, Interactive Brokers, eToro, **Polymarket – u něj se používá adresa vaší peněženky**) – jen pokud ho sami připojíte; posíláme mu vaše API přihlášení, resp. adresu peněženky, a dostáváme od něj údaje o účtu či pozicích.

a do CS:137: "…(např. Yahoo Finance, SEC EDGAR, Alpha Vantage, Shibui Finance, OpenFIGI)". **EN analogicky.** Upřesnit i §2 řádek "Připojení k brokerům a službám" ("šifrované API klíče **nebo adresa peněženky**"; ověřit, zda se sloupec `api_key` pro Polymarket šifruje, `[verify]`).

---

#### D-5 PostHog – co přijímá automaticky a výmaz (DŮLEŽITÉ)

**Kód:** `analyticsClient.js:buildOptions` neomezuje IP (není `ip:false`), PostHog SDK ke každé události přidává URL stránky, referrer, prohlížeč, OS, zařízení, časové pásmo; `identify(user.id)` spojí události s interním UUID uživatele. Text tvrdí: "Měříme pouze předem určený seznam událostí … Nikdy nesbíráme e-mail, jméno, obsah portfolia…" (CS:280-283) – to platí pro **vlastní vlastnosti událostí** (`eventContract.js`), ne pro metadata, která PostHog přidává sám. Pro platný souhlas musí být uživatel informován, jaké údaje se zpracovávají (EDPB 05/2020 `[verify]`).

**Výmaz:** v backendu není žádné volání PostHog API (grep: jen CSP). Zásady přiznávají, že profil může zůstat až 1 rok po smazání účtu (CS:184, 208). Po **odvolání souhlasu** (čl. 7 odst. 3) nebo smazání účtu (čl. 17 odst. 1 písm. b) má správce data bez zbytečného odkladu vymazat; "až 1 rok" je jen retence plánu PostHog (inventura: "one-year retention"), ne ověřený výmaz.

**Doporučení:** (a) rozhodnout, zda při smazání účtu/odvolání souhlasu volat PostHog "delete person" API (nebo ručně), (b) případně nastavit `ip:false` / v projektu "discard client IP data" a to potom v textu uvést, (c) doplnit větu níže.

**Navržené znění CS (doplnit za CS:283):**
> PostHog k událostem automaticky přidává technické údaje: IP adresu (`[[OVĚŘIT: zda je v projektu zapnuto zahazování IP]]`), adresu stránky, odkazující stránku, typ prohlížeče, operační systém, zařízení a časové pásmo. Tyto údaje slouží jen k měření používání a nepoužíváme je k profilování mimo naše analytické přehledy.

**EN:**
> PostHog automatically adds technical data to events: the IP address (`[[VERIFY: whether IP discarding is enabled in the project]]`), page address, referring page, browser type, operating system, device and time zone. These serve only to measure usage and are not used for profiling outside our analytics dashboards.

---

#### D-6 Úložiště v prohlížeči: neúplná tabulka a klasifikace "nezbytné" (DŮLEŽITÉ)

**Chybějící klíče (ověřeno v `frontend/src`):**

| Klíč | Úložiště | Soubor | Poznámka |
|---|---|---|---|
| `portfyl_language` | localStorage | `i18n/languages.js:27` | jazyk aplikace (v tabulce je jen `portfyl_landing_language`) |
| `portfyl_referral_code` | localStorage | `lib/referral.js:16` | **nastaví se pouhou návštěvou `?ref=`**, 30 dní |
| `sb_bottom_nav_items` | localStorage | `lib/bottomNavPrefs.js:7` | preference |
| `sb_dismissed_alerts:<portfolio>` | localStorage | `lib/dismissedAlerts.js:11` | preference |
| `sb_dashboard_phone_open_v1` | localStorage | `components/DashboardGrid.jsx:27` | preference |
| `portfyl_onboarding_connect` | localStorage | `lib/onboardingConnect.js:10` | postup onboardingu |
| `portfyl_trial_notice:<workspaceId>` | localStorage | `lib/trial.js:60` | zavřené oznámení o zkušebním období |
| `portfyl_landing_suggestion_dismissed` | sessionStorage | `pages/Welcome.jsx:21` | session |
| `portfyl_stale_build_reload_at` | sessionStorage | `lib/staleBuild.js:5` | technické |
| `firebase-heartbeat-database` (IndexedDB) | IndexedDB | SDK `firebase/app` | `[verify]` v DevTools, zda se při použití `inMemoryPersistence` vůbec zakládá |

**Klasifikace.** Většina položek jsou uživatelské preference nastavené vlastní akcí uživatele (analogie "UI customisation" ve WP29 Opinion 04/2012 `[verify]`) a lze je držet bez souhlasu. **Výjimka je `portfyl_referral_code`:** ukládá se návštěvníkovi, který nic nevyžádal, a slouží zájmu doporučovatele (odměna), ne službě, kterou návštěvník požaduje. Autoři v komentáři (`referral.js:6-11`) mluví o "functionally necessary", ale pro § 89 odst. 3 ZEK (po novele zák. č. 374/2021 Sb. `[verify]`) a čl. 5 odst. 3 ePrivacy je výjimka pro "nezbytně nutné pro službu vyžádanou uživatelem" úzká. Doporučuji: ukládat kód až po souhlasu, nebo kód nepřenášet přes úložiště (jen v URL při registraci), nebo ho neukládat vůbec a doplnit do textu odůvodnění `[[PRÁVNÍK]]`.

**Navržené znění CS (doplnit řádek do tabulky "Nezbytné"):**
> | `portfyl_language` | localStorage | jazyk aplikace | dokud ho nesmažete |
> | `sb_bottom_nav_items`, `sb_dismissed_alerts:*`, `sb_dashboard_phone_open_v1` | localStorage | spodní navigace, skrytá upozornění, rozbalené části přehledu | dokud je nesmažete |
> | `portfyl_onboarding_connect`, `portfyl_trial_notice:<workspaceId>` | localStorage | postup úvodního připojení brokera, zavření oznámení o zkušebním období | dokud je nesmažete |
> | `portfyl_landing_suggestion_dismissed`, `portfyl_stale_build_reload_at` | sessionStorage | zavřený návrh na úvodní stránce, ochrana před smyčkou při obnově aplikace | do zavření karty |

**EN:** same rows with "language of the app", "bottom navigation, dismissed alerts, expanded dashboard sections", "progress of the first broker connection, dismissed trial notice", "dismissed suggestion on the landing page, protection against a reload loop after an update". Pro `portfyl_referral_code` do doby rozhodnutí řádek **nepřidávat do "Nezbytné"**.

---

#### D-7 Neověřené účty ve Firebase (DŮLEŽITÉ)

CS:166 / EN:166 přiznává `[[ROZHODNOUT]]`. Kód potvrzuje, že `legal_acceptance.purge_stale_pending` (`legal_acceptance.py:137-155`) maže jen řádek `terms_acceptances`, nikoli Firebase účet; hledání `list_users`/čištění neověřených účtů v backendu nic nenašlo. Zůstává tedy e-mail a hash hesla osoby, která registraci nedokončila, neomezeně dlouho. Zásady to nesmějí zveřejnit v tomto stavu (čl. 5 odst. 1 písm. e), a to ani při srovnání s tím, že text je upřímný).

**Řešení:** (a) naplánovaná úloha (Cloud Scheduler → `account_deletion_cleanup`) volá Firebase Admin `list_users` a maže `emailVerified=false` starší 30 dní; nebo (b) dočasně ručně a text uvést jako závazek ("nejpozději po 30 dnech ručně"). **Navržené znění CS:** "Účet ve Firebase, jehož e-mail nebyl do 30 dnů ověřen, odstraníme nejpozději 30. den po registraci." **EN:** "A Firebase account whose e-mail has not been verified within 30 days is removed no later than the 30th day after registration." (Sdělit až po implementaci.)

---

#### D-8 Otisky zkušebního období po smazání účtu: 12 měsíců (DŮLEŽITÉ)

Kód: `trials.py:61-62` (365 dní), `trials.purge_trial_records`. Text i inventura označují 12 měsíců za otevřené rozhodnutí; test vyváženosti říká: "the 12-month period is the weakest point" a doporučuje 90 dní. Soudní praxe SDEU a EDPB 1/2024 `[verify]` vyžadují přísnou nezbytnost: osoba, která účet smaže a požádá o výmaz, očekává, že z něj nezbude nic; zkušební období trvá 10 dní. Kromě toho otisk e-mailu přežije **výmaz podle čl. 17 odst. 1 písm. c)** i **námitku**, pokud správce neprokáže závažné oprávněné důvody (čl. 21 odst. 1).

**Doporučení:** zkrátit na 90 dní (změna konstant `IDENTITY_RETENTION`, `BROKER_MARK_RETENTION`, současně text v CS:175/EN:175 a CS:199/EN:199, test vyváženosti, `LEGAL_PRIVACY_VERSION`). Zdůvodnění v textu: "po tuto dobu se zkušební období znovu nepřizná" je pak snadněji obhajitelné. Dále: důsledek pro uživatele (platí Free) je správně popsán.

**Navržené znění CS (CS:175):** "Záznamy o zkušebním období: otisky e-mailu a údajů o brokerovi | **90 dní** od přiznání; zůstávají i po smazání účtu, aby stejná osoba nemohla zkušební období opakovat." (EN: "**90 days** from the grant; they stay after account deletion so the same person cannot repeat the trial.")

---

#### D-9 Audit log s plným User-Agentem bez limitu (DŮLEŽITÉ)

`routers/auth.py:529-535` zapisuje do `audit_logs.metadata` při každém přihlášení surový `User-Agent` (až stovky bajtů), a `audit_logs` nemají retenci kromě smazání účtu (`data_retention.py` je neřeší; `private-test-retention-policy` to uvádí jako "lifetime"). Text v CS:36-37 o druhu údajů v audit logu mlčí a v CS:173 uvádí "po dobu existence účtu". UA je spolu s časem a dalšími událostmi kvazi-identifikátor zařízení.

**Doporučení:** (a) ukládat do audit logu jen odvozenou rodinu prohlížeče a OS (`session_devices.device_family`) místo celého řetězce; (b) zavést retenci audit logu (např. 12 měsíců pro `auth.session.created`; delší jen u finančních/bezpečnostních událostí); (c) text.

**Navržené znění CS (§6, řádek):** "Bezpečnostní záznamy (audit log) | **12 měsíců** od události (u přihlášení); záznamy o platbách, souhlasu při platbě a změnách zabezpečení po dobu existence účtu; smažou se spolu s účtem." **EN:** "Security records (audit log) | **12 months** from the event (for sign-ins); records of payments, checkout consent and security changes while your account exists; deleted with it." (po zavedení v kódu)

---

#### Podrobnosti k DROBNÝM nálezům

- **D-10** CS:33/EN:35: nahradit "anonymizovaný otisk čísla účtu" za "klíčovaný (pseudonymizovaný) otisk čísla účtu, ze kterého nelze číslo zpětně zjistit bez klíče". Kód: `PORTFYL_ACCOUNT_FINGERPRINT_KEY`.
- **D-11** Neaktivní účty: doplnit politiku nečinnosti (např. oznámit a smazat účet bez přihlášení po 24 měsících) **nebo** výslovně uvést, že se neaktivní účty nemažou a proč (čl. 5 odst. 1 písm. e) `[settled]`; obchodní rozhodnutí.
- **D-12** Cloudflare: do CS:108/EN:110 dopsat "reverzní proxy (Cloudflare Workers), přes kterou prochází veškerý provoz, včetně obsahu požadavků; směrování e-mailů na adresu support@portfyl.com (Cloudflare Email Routing) do schránky provozovatele `[[doplnit poskytovatele schránky]]`; po dobu soukromé bety Cloudflare Access (cookie `CF_Authorization`)". Poskytovatel koncové schránky provozovatele (kam podpora přichází) je rovněž zpracovatel.
- **D-13** CS:38/76: doplnit "a nepřiznáme ho, pokud se z téže sítě zaregistrovaly již 3 účty za 30 dnů" a "u adres jednorázových e-mailových schránek"; kód `trials.py:5-13, 67-68`.
- **D-14** Nahradit CS:301 "Reklamní ani sledovací cookies třetích stran nepoužíváme" za "Nepoužíváme reklamní cookies ani nástroje pro sledování napříč weby; skripty Google (přihlášení) a Cloudflare (ochrana) jsou popsány výše."
- **D-15** Doplnit "…v patičce úvodní stránky (Nastavení analytiky) a v Nastavení → Data a soukromí."
- **D-16** Zvýšit `LEGAL_PRIVACY_VERSION` (`legal_acceptance.py:22-23`) a datum v hlavičce při každé věcné změně; dnes odpovídá 24. 11., kdežto obsah je z 1. 12.
- **D-17** Doplnit do §3 řádky: "Seznam vašich přihlášených zařízení (typ prohlížeče, OS, země) a možnost je odhlásit – oprávněný zájem na zabezpečení účtu (čl. 6 odst. 1 písm. f)"; "Požadavky na podporu dalšího brokera – plnění smlouvy / oprávněný zájem na rozvoji Služby; nezadávejte do pole osobní údaje".
- **D-18** Do textu o otiscích doplnit, že se z historie transakcí používá pět nejstarších ID transakcí a zkušební období se předčasně ukončí až při shodě alespoň tří (`trials.py:HISTORY_MATCHES_TO_END`).
- **D-19** Ověřit v konzoli Cloud Logging, co `_Required` (400 dní) obsahuje; pokud jen Admin Activity auditní záznamy GCP bez dat uživatelů, stačí poznámka v inventuře.
- **D-20** (mimo rozsah notice, ale ovlivňuje platnost souhlasu s analytikou) Dát obě tlačítka banneru stejnou vizuální váhu (shodná velikost, kontrast, výplň); `ConsentBanner.jsx:36-41` používá `btn-ghost` vs `btn-primary`. Čl. 4 odst. 11 a čl. 7 GDPR `[settled]`, EDPB 03/2022 `[verify]`.
- **D-21** Do runbooku přidat kontrolu nastavení projektu PostHog (už je tam, §1.5); do zásad není nutné nic měnit.
- **D-22** Vysvětlit postup u nezletilých: "Zjistíme-li to (např. vaším oznámením), účet smažeme do `[[X]]` dnů; analytiku nelze u osoby mladší 15 let platně schválit (§ 7 zákona č. 110/2019 Sb.)." `[verify]`

---

## 3) Nesoulad dokument × kód (samostatný seznam)

Legenda: ✗ rozpor / chybí v textu, ~ částečně, ✓ ověřeno, shoduje se.

| # | Tvrzení v zásadách | Zjištění v kódu | Stav |
|---|---|---|---|
| N-1 | CS:37 relace: "typ prohlížeče a OS (z textu user-agent)" | `auth_sessions.user_agent` ukládá celý řetězec (`models.py:214`, `routers/auth.py:519`); navíc plný UA v `audit_logs.metadata` (`routers/auth.py:534`) | ✗ |
| N-2 | CS:74, 110: čtyři druhy e-mailů přes Brevo | + `new_sign_in` (`emails/catalog.py:34`, `sign_in_alerts.py:104-111`); `account_deletion_scheduled` už se neposílá (`inventura`) | ✗ |
| N-3 | CS:39, 77-78: otisky "jako u zkušebního období" | Navíc `referral_codes.email_fingerprint`, `.ip_fingerprint`, `referrals.ip_fingerprint` (`referrals.py:166-176, 511-525`) | ✗ |
| N-4 | CS:178: retence referral – DOPLNIT | Z kódu: kód+otisk e-mailu do smazání doporučovatele; IP otisky 30 dní; záznam pozvaného zůstává (NULL propojení) dokud neodejde doporučovatel (`models.py:441-443`) | ✗ (doplnit) |
| N-5 | CS:261-270 tabulka úložiště | 9 dalších položek (viz D-6), `portfyl_referral_code` | ✗ |
| N-6 | CS:133 "Váš broker (např. T212, IBKR, eToro)" | + Polymarket (`routers/polymarket.py:21`, tarif Pro `edition.py:58`); adresa peněženky v `broker_connections.api_key` | ✗ |
| N-7 | CS:137 tržní data "Yahoo, SEC EDGAR" | + Alpha Vantage, Shibui (MCP), OpenFIGI (`grep` na hosty v `backend/`) | ~ |
| N-8 | CS:180 "údaje o předplatném u nás … smažou se okamžitě" a CS:182 "my je neuchováváme" | Stripe Customer (e-mail, UUID) založený Portfylem se nemaže (`stripe_client.py:135`, `billing.py:186`); `stripe_events` bez retence | ✗ |
| N-9 | CS:166 neověřené Firebase účty se nemažou | Souhlasí s kódem (nic je nemaže) – chybí náprava | ✗ (v souladu s textem, ale nezveřejnitelné) |
| N-10 | CS:173 audit log "po dobu existence účtu" | Souhlasí; navíc plný UA při každém přihlášení, žádná retence | ~ |
| N-11 | CS:272-286 PostHog "pouze se souhlasem, nic neodesíláme při odmítnutí" | Souhlasí: SDK se nenačte bez `accepted` (`analyticsClient.js:loadPostHogAdapter`, `AnalyticsProvider.jsx`) | ✓ |
| N-12 | CS:282 "Nikdy nesbíráme e-mail …" | Vlastní vlastnosti ano (`eventContract.js`); IP/URL/UA přidává PostHog automaticky, `ip:false` není nastaveno | ~ |
| N-13 | CS:184, 208 PostHog profil "až 1 rok" po smazání | V kódu žádné volání výmazu; 1 rok = limit plánu | ~ |
| N-14 | CS:124-132, 288-293 Google skript před kliknutím | Souhlasí (`GoogleSignInButton.jsx:41`, `auth/firebase.js:238-240`) | ✓ (věcně), ✗ (právní základ chybí) |
| N-15 | CS:295-299 Turnstile jen při vytvoření účtu | Souhlasí (`routers/auth.py:496-497`, `_needs_bot_check`; `turnstile.py`) | ✓ |
| N-16 | CS:163-171 retence relací 30/14/30 dnů, rezervace 90, outbox 90, dividendy 400, staging 14/90, pending akceptace 30, rate-limit hodinově | Souhlasí s konstantami v `auth.py:28-32`, `data_retention.py:20-27`, `legal_acceptance.py:30`, `jobs.py:1236-1277` (max 10 000 řádků/den/kategorie) | ✓ |
| N-17 | CS:175-177 otisky e-mailu/brokera 12 měsíců, IP 30 dní | `trials.py:61-63` (365/365/30) | ✓ |
| N-18 | CS:38 / 76 "nepřiznání zkušebního období … stejná síť" | Kód: 4. zkušební období z téže IP za 30 dní se nepřizná (`IP_TRIAL_LIMIT=3`), jednorázové e-mailové domény (`trials.py:5-13`) | ~ |
| N-19 | CS:186-195 popis smazání účtu | Souhlasí (`account_deletion.py:497-535`: workspace, user, Firebase, `terms_acceptances`, e-mail `account_deleted`) | ✓ |
| N-20 | Zásady nezmiňují `beta_invites` | Tabulka s e-mailem (`models.py:127-152`) se při smazání účtu nemaže; v cloud edici je pozvánka podmínkou registrace (`routers/auth.py:447-453`) | ✗ (pokud se bude zapínat veřejná registrace, tabulku/gate odstranit a zásady ponechat; do té doby doplnit) |
| N-21 | Hlavička: "Poslední aktualizace 24. 11. 2026" | Obsah změněn 29. 11. a 1. 12.; `LEGAL_PRIVACY_VERSION="2026-11-24"` (`legal_acceptance.py:23`) | ✗ |
| N-22 | CS:108 Cloudflare "DNS, TLS, ochrana, Turnstile" | Navíc Worker proxy pro veškerý provoz (`deploy/cloudrun.md:5-8`), Email Routing pro support (`deploy/cloudrun.md:876`), Access při bětě (`:547, 679-712`) | ~ |
| N-23 | CS:227 odvolání souhlasu "v nastavení cookies" | Existuje (`LandingFooter.jsx:14-16`, `DataPrivacySettings.jsx:295`), text nespecifikuje místo | ~ |
| N-24 | Zásady o Sentry mlčí | Kód umí Sentry (`errorMonitoring.js`, `backend/error_monitoring.py`); CSP už povoluje `*.ingest.sentry.io` (`security_headers.py:68`). V produkci vypnuto → v pořádku, ale **nezapínat** před aktualizací textu (inventura na to upozorňuje) | ✓ (stav), hlídat |

---

## 4) Co je v pořádku

- **Správce a kontakt** (čl. 13 odst. 1 písm. a)): jméno, IČO, adresa, kontaktní e-mail; prohlášení o nejmenování pověřence je výslovně označeno k ověření.
- **Právní základy** jsou přiřazeny ke každému účelu; u oprávněného zájmu je zdůvodnění, u zkušebního období odkaz na test vyváženosti a nabídka shrnutí (nad rámec čl. 13 – odpovídá WP260). Analytika správně na souhlasu (čl. 6 odst. 1 písm. a)); souhlas je v kódu **technicky vynucen** (žádný import PostHog SDK bez "accepted", `analyticsClient.js`), cookie `portfyl_analytics_consent` má 180 dní (`consent.js:36`, 15 552 000 s), odvolání souhlasu mazání PostHog klíčů provádí (`clearPostHogStorage`).
- **Právo vznést námitku** podle čl. 21 odst. 4 je uvedeno odděleně, tučně a srozumitelně; včetně postupu u otisků (přepočet HMAC z dodaného e-mailu – dobrá praxe, kterou čl. 11 odst. 2 GDPR `[settled]` podporuje).
- **Práva a lhůty** (čl. 12 odst. 3: 1 měsíc + prodloužení o 2 měsíce s předchozím oznámením; ověření totožnosti); stížnost u ÚOOÚ s adresou Pplk. Sochora 27, 170 00 Praha 7 a odkaz na čl. 77 GDPR; právo na přenositelnost přes JSON export.
- **Čl. 13 odst. 2 písm. e)** (zákonná/smluvní povinnost): jasně uvedeno, jaké údaje jsou nutné a které dobrovolné.
- **Čl. 22**: úvaha je správná (nepřiznání zkušebního období a tiché odmítnutí doporučení nemají právní ani obdobně významné účinky); označeno k ověření.
- **Děti**: správně vysvětleno, proč hranice 18 let nevychází z čl. 8 GDPR ani z § 7 zák. č. 110/2019 Sb. (v ČR 15 let); věk potvrzuje zaškrtávací pole, server ukládá verzi a čas (`legal_acceptance.py`).
- **Přesnost retencí** u všech položek, které kód implementuje (viz N-16, N-17, N-19).
- **Relace**: tvrzení "IP adresu s relací neukládáme" je pravdivé (jen `CF-IPCountry`, `routers/auth.py:521`).
- **Popis Brevo** (obsah e-mailu, sledovací doména, záloha přes Firebase SMTP) odpovídá kódu a runbooku.
- **Popis dat posílaných Stripe** (e-mail, UUID pracovního prostoru, tarif) odpovídá `billing.py:186-201`; číslo karty se k Portfylu nedostane.
- **Žádné reklamní/sledovací skripty třetích stran** ve frontendu jsem nenašel (YouTube je pouze odkaz bez iframe, `VideoLink.jsx`; žádné Google Fonts, Analytics, pixely).
- **CS a EN verze** jsou věcně shodné (přeskoušeno po sekcích); číslování a kotvy (`#8-cookies-a-uloziste-v-prohlizeci`, `#8-cookies-and-browser-storage`) odpovídají odkazům v `ConsentBanner.jsx`. Jediný drobný rozdíl: CS "místo podnikání" × EN "registered business address".
- **Upřímné značky** `[[OVĚŘIT]]`, `[[PRÁVNÍK]]` a stav "návrh" jsou dobrá praxe; zbývá je vyřešit, ne skrýt.

---

## 5) Otázky pro advokáta / DPO

1. **Společná odpovědnost s Googlem** (K-2): je při načtení GIS skriptu před kliknutím Portfyl společným správcem podle čl. 26 a C-40/17? Jaký právní základ (oprávněný zájem? souhlas?) a jak případně splnit informační povinnost? Stačí odložit načtení skriptu až na výslovný krok uživatele?
2. **ePrivacy / § 89 odst. 3 ZEK** (po novele č. 374/2021 Sb.): spadá načtení GIS, Turnstile (`challenges.cloudflare.com`) a Cloudflare `__cf_bm` pod výjimku "nezbytně nutné pro službu vyžádanou uživatelem"? A uložení `portfyl_referral_code` při návštěvě odkazu?
3. **Předání mimo EHP** (K-1): které z dodavatelů (Google LLC, Cloudflare, Neon/Databricks, PostHog Inc., Brevo, Stripe) jsou v DPF seznamu; mají podepsané DPA se SCC? Je vhodné uvádět DPF jako hlavní mechanismus s ohledem na odvolání proti rozsudku Latombe (T-553/23)?
4. **Role Cloudflare** (zpracovatel / samostatný správce) pro Turnstile, proxy Worker, Email Routing a Access; **role Stripe/Link** vůči zákaznickému objektu založenému Portfylem (kdo je správce?).
5. **Firebase Authentication:** region zpracování, DPA, a zda je text "EU/USA" dostatečný; lze Firebase účty bez ověření mazat automaticky?
6. **Otisky zkušebního období** (D-8): je 12 měsíců po smazání přiměřených (čl. 6 odst. 1 písm. f), recitál 47, EDPB 1/2024)? Je HMAC otisk u správce, který drží klíč, osobní údaj (ano podle mých informací; ale srov. C-413/23 P EDPS v SRB, 4. 9. 2025 `[verify]` – o příjemci bez klíče)? Platí čl. 17 odst. 3 písm. e) (právní nároky) pro důkaz o zneužití?
7. **Doporučovací program** (D-2): právní základ vůči pozvanému; slučitelnost znovupoužití otisků (čl. 6 odst. 4); nutnost nového testu vyváženosti; uchování záznamu pozvaného po jeho smazání kvůli ročnímu limitu odměn; čl. 15 – zda uložený důvod odmítnutí patří k údajům doporučovatele.
8. **Záznam o přijetí podmínek** jako oprávněný zájem (CS:73): nebo spíš čl. 6 odst. 1 písm. b)/c) ve spojení se směrnicí 2011/83/EU čl. 8 odst. 7? Má přežít smazání účtu kvůli promlčecím lhůtám (čl. 17 odst. 3 písm. e))?
9. **Audit log** (D-9): přiměřená délka a rozsah (UA), a zda jej lze mít jako "bezpečnostní oprávněný zájem" bez omezení.
10. **PostHog:** nutnost mazání při odvolání souhlasu / smazání účtu (čl. 17 odst. 1 písm. b)); lze se spokojit s retencí plánu 1 rok? Zahazovat IP?
11. **Polymarket adresa peněženky** (D-4): osobní údaj? Je nutné ji šifrovat a nabízet jen v cloudu pro Pro?
12. **Účetní/daňové záznamy** (CS:183): jakou lhůtu uvést (zákon č. 563/1991 Sb., zákon o DPH – obvykle 5, resp. 10 let `[verify-pinpoint]`) a jaké záznamy vedeme mimo aplikaci, když je prodejcem Stripe/Link?
13. **Pověřenec:** potvrdit, že čl. 37 GDPR nevzniká (ne veřejný orgán, nejde o rozsáhlé systematické monitorování ani rozsáhlé zvláštní kategorie) `[settled]`; zvážit, zda "systematické a rozsáhlé monitorování" nevyvolá otisky + audit u většího počtu uživatelů.
14. **Veřejné zveřejnění beta bránou:** jaký je plán pro `beta_invites` a Cloudflare Access při otevření registrace (zásady je dnes neřeší)? Potřebuje se DPIA (čl. 35) pro kombinaci finančních dat a otisků zkušebního období `[verify]`?

---

## Závěr a doporučené pořadí oprav

1. **Hned před zveřejněním:** K-1, K-2, D-3, D-4, D-6, D-7 (všechno úpravy textu a malé úpravy kódu), D-16, vyplnit zbývající `[[…]]`.
2. **Před zapnutím plateb:** D-1 (Stripe customer, `stripe_events`) + ověření DPA/DPF u Stripe/Link a Brevo.
3. **Před zapnutím referral programu:** D-2 + právní posouzení základu a testu vyváženosti.
4. **Před zapnutím analytiky (PostHog):** D-5, D-20 + zveřejnění textu.
5. **Rozhodnutí vlastníka:** D-8 (zkrátit na 90 dní), D-9 (retence audit logu), D-11 (neaktivní účty).

*Toto není právní porada. Citace byly vygenerovány AI modelem a nebyly ověřeny proti primárnímu zdroji. Před spoléháním na kterýkoli předpis, rozsudek či pokyn je zkontrolujte v právním informačním systému (Beck-online, ASPI, EUR-Lex, uoou.gov.cz, edpb.europa.eu) nebo u advokáta. Označení `[verify]` a `[verify-pinpoint]` nesou vyšší riziko chyby a je nutné je ověřit jako první.*

**Další krok (rozhodovací strom):** (a) vypracovat opravenou verzi CS+EN textu podle návrhů výše; (b) předat advokátovi seznam otázek z oddílu 5; (c) zadat implementační úkoly (mazání Stripe customera, Firebase úklid, retence audit logu, odložené načtení GIS); (d) sledovat změny (PostHog zapnutí, referral, platby) a spouštět tuto kontrolu znovu; (e) něco jiného.
