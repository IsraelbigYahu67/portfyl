---
plan_format: 1
title: "Portfyl: co musí udělat majitel (krok za krokem, mobil a PC)"
project: portfyl
status: in-progress
created: 2026-12-14
approved: 2026-12-17
updated: 2026-12-19
phases:
  - name: "M Rozhodnutí na mobilu (M1-M10)"
    status: in-progress
  - name: "M Testy na telefonu (M11-M16)"
    status: todo
  - name: "A PC: Google Cloud, Neon, Sentry, provoz (A1-A8)"
    status: in-progress
  - name: "B PC: Stripe, GitHub, Brevo, účty, právo, soubory (B1-B12)"
    status: in-progress
needs_user:
  - "SPĚCHÁ, do 2026-12-26: povýšit účet Google Cloud na placený (A1)."
  - "Schválit srovnávací stránky s konkurencí (M2). Napsat dvěma testerům, ať si v Nastavení znovu zapnou automatickou synchronizaci Trading 212 (M7)."
  - "Testy na telefonu: e-maily (M11), aplikace a PWA (M12), stránky o datech (M13), e-mail o smazání účtu (M14)."
  - "Stripe: oprávnění testovacího klíče (CHECK.md 1.2) a snímek účtenky (B2)."
  - "Soubory: skutečný export z Trading 212 (B4) a z dalších brokerů (B5)."
  - "Účty: Seznam sitemapa (B3), odpověď podpoře Breva a placený tarif (B7), seznam beta pozvánek (B8), zkouška změny hesla a e-mailu (B9)."
  - "Právník a telefonní číslo (B11), nově i spuštění pro Spojené království a USA; teprve potom PostHog (B10)."
  - "Mimo Portfyl: větev fix/review-batch v Plan Manageru (M10), notifikace projektu dashboard (M16)."
---
# Portfyl: co musí udělat majitel (krok za krokem)

Vytvořeno 2026-12-14 z kontrolních seznamů (`CHECK.md`), plánů (`plans needs-user`) a
read-only kontroly produkce. Je to jeden společný návod pro věci, které Claude nemůže
udělat sám (účty, konzole, rozhodnutí, ověření na reálném zařízení). Postup u každé
položky má tvar **Proč / Postup / Má vyjít / Stav**, jako `CHECK.md`. Do **Stav** zapiš
datum, kdo to ověřil a skutečný výsledek; hotové položky nemaž.

**Kategorie:** vyžaduje tebe. Majitel podle plánu pracuje od 2026-12-17, proto je `in-progress`.

## Jak s plánem pracovat

- **Rozhodnutí (část M, M1 až M10):** napiš Claudovi větu, kterou uvádí návod v dané položce.
- **Testy a kroky v konzolích:** udělej postup, napiš výsledek do **Stav** nebo ho pošli Claudovi.
  Tajné hodnoty (klíče, hesla, tokeny) nikdy neposílej do chatu; návody říkají, kam patří.
- **Pořadí podle naléhavosti:** 1) A1 (termín 2026-12-26), 2) M14 (2026-12-17), 3) B1 a A2
  (platby a monitoring), 4) rozhodnutí M1 až M10, 5) zbytek.
- **Souvislost s `CHECK.md`:** každá položka uvádí číslo odpovídající položky. Výsledek zapiš
  na obě místa, nebo řekni Claudovi, ať to udělá.

## Co ukázala kontrola před psaním návodu (2026-12-14)

- Cloud Run `min-instances` je už 0, nic vracet netřeba (A1). Rozpočet 600 CZK s prahy 50/90/100 % existuje.
- V Monitoringu chybí přesně dvě policies: „Portfyl billing sync quarantined“ a „Stripe webhook rejected“ (A2).
  Druhá by hned hlásila, dokud produkce odpovídá na sandbox webhook 503 (CHECK.md 6.5).
- Cloud Scheduler job `portfyl-billing-reconcile` existuje a běží (A3).
- Zálohy mimo Neon neexistují, v projektu není žádný bucket ani job na `pg_dump` (A4).
- `SENTRY_DSN` na službě není, chyby backendu nikdo nevidí (A5).
- Sandbox Stripe klíč už má všech 8 oprávnění; ostrý klíč zatím neexistuje (B1).
- `main` v GitHubu nemá branch protection (B6). Lokální `main` je před `origin/main`, nic se nepushovalo.
- Roční karta byla smazána 2026-12-11, takže rozhodnutí D2 z plánu růstu už neplatí (M9).
- Chybí soubor `backend/tests/fixtures/brokers/README.md`, který plán broker-integrations předpokládá (B4, B5).

Kde návody uvádějí „UI se může lišit“, jsou kroky z oficiální dokumentace, ne z živé
obrazovky; nesedí-li tlačítko, napiš Claudovi, co vidíš.

---

## Část M: Na mobilu (rozhodnutí odpovědí v chatu a testy na telefonu)

**Úvod (5 řádků).**
1. Položky M1 až M10 jsou **rozhodnutí**: nic neklikáš, jen napíšeš Claudovi v chatu jednu větu (je u každé), a Claude zbytek udělá na PC.
2. Položky M11 až M16 jsou **testy na telefonu**: projdeš kroky, zapíšeš výsledek do řádku **Stav** (datum, co vyšlo) a pošleš Claudovi do chatu, ať to přepíše do CHECK.md a plánů.
3. Na každé položce je první řádek „Kde“: kde se to dělá (mobil, PC, nebo obojí). Co na mobilu nejde, je tam napsané a odkazuje na PC.
4. Odpověď Claudovi stačí napsat vlastními slovy, třeba „M3: ukonči oba“; věty v textu jsou jen vzor. Do chatu nikdy nevkládej odkazy z e-mailů (reset hesla nese použitelný kód).
5. Soubory z repa na mobilu snadno neotevřeš (část je jen na tvém PC, ne na GitHubu). Když chceš nějaký text přečíst, napiš „vypiš mi sem M<n>“ a Claude ti ho vloží do chatu.

Stav ověřen v repu a na živém webu k **2026-12-14**.

---

## Rozhodnutí (odpovědí v chatu)

### M1. O5: kdo se podepíše pod obsah a zda bude jméno na stránce „O nás“

**Kde:** jen odpověď v chatu (mobil stačí).

- **Co se rozhoduje:** (a) zda bude pod články (metodika výpočtů, návody, srovnání) uvedený autor, (b) zda stránka „O nás“ ukáže tvoje jméno. Dokud to nerozhodneš, stránka „O nás“ se nezveřejní (draft `docs/seo/content-drafts/o-nas.md`, stav `draft-needs-owner-review`) a plán získávání odkazů (S14) nemá co odeslat, protože redaktoři a katalogy se zeptají „kdo to je“. Zdroje: `docs/superpowers/plans/2026-11-09-portfyl-seo.md` (otázka O5), `docs/seo/2026-12-14-earned-links-plan.md` (část „Co musí být hotovo před prvním odesláním“, bod 1), CHECK.md 9.15.
- **Co už je jisté:** v obchodních podmínkách je provozovatel (OSVČ, plátce DPH) už uvedený s IČO (`docs/legal/podminky-uzivani-cs.md`). Úplně anonymní tedy Portfyl není a být nemůže (prodávající musí být pro zákazníka identifikovatelný). Otázka je jen, jestli to jméno bude i na „O nás“ a u článků.
- **Možnosti:**
  - **A. Podepisuješ se jako zakladatel.** Na „O nás“ jméno, role „zakladatel a provozovatel“ a 2 až 3 věty tvými slovy, proč Portfyl vznikl. Pod články „Autor: <jméno>“. Žádný vymyšlený titul ani „odborný recenzent“, který neexistuje.
  - **B. Jen značka „Portfyl“.** „O nás“ bez osobního jména (provozovatel je jen v podmínkách), články bez autora.
  - **C. Jako A a později přidat externího odborného recenzenta** (až bude někdo, koho lze doložit).
- **MOJE DOPORUČENÍ: A.** Důvod: texty o výnosech a investicích Google bere jako citlivé téma a hodnotí, kdo je píše; pitche na redakce a katalogy bez jména nejdou odeslat; provozovatel je v podmínkách stejně veřejný, takže B nic nechrání. Neuvádět fotku, rodinu ani bydliště; stačí jméno a role.
- **Co se stane po volbě:**
  - **A:** Claude doplní „O nás“ (provozovatel z podmínek, tvoje jméno, příběh), zaregistruje stránku do `frontend/src/seo/pages/index.js`, přidá podpis autora k článkům, doplní sekci 6 ve `docs/operations/press-fact-sheet.md` a zapíše rozhodnutí do plánu SEO a CHECK.md 9.15. Pak se odemkne první odesílání z plánu odkazů (jen cíle označené „GO NOW“; ostatní čekají na veřejnou registraci).
  - **B:** „O nás“ se zveřejní bez jména, články bez autora; pitche z plánu odkazů zůstanou slabší, a rozhodnutí D4 u růstových kanálů (M9) bude „ne“.
- **Doplň k odpovědi (krátce):** rok vzniku a 2 až 3 věty „proč Portfyl vznikl“; zda smíme napsat „Na Portfylu nejsou reklamy“ (v kódu žádná není, ale slib jsi nikde výslovně nedal; jinak zkrátíme na „vaše data neprodáváme“); zda uvést ceny přímo na „O nás“ (doporučení: ne, jen odkaz na ceník); odkazy na profily (LinkedIn, X, GitHub), pokud existují, jinak žádné. Telefon sem nepatří (řeší ho CHECK.md 5.1).
- **Věta pro Claude:** „O5: varianta A. Podepisuji obsah jako zakladatel pod svým jménem a jméno na ‚O nás‘ ano, foto ne. Rok vzniku …, příběh: …. Reklamy: slib ‚žádné reklamy‘ ano/ne. Ceny na ‚O nás‘ ne.“
- **Stav:** 2026-12-19, majitel: jméno a role zakladatele pod články i na „O nás“, bez fotky. Rok (2026) a příběh dodané, stránka `/o-nas/` je v kódu a čeká na nasazení. HOTOVO.

### M2. Srovnávací stránky S12: co odškrtnout a co říct Claudovi

**Kde:** čtení a odpověď v chatu; kontrola několika webů v prohlížeči telefonu je možná. Samotný checklist je jen na větvi, která není na GitHubu, takže ho nech Claudem vložit do chatu.

- **Co se rozhoduje:** zda a kdy sloučit větev `worktree-agent-a37255e6e5c70b00e` (commit `7c89e0b`, o 1 commit před `main`) se čtyřmi stránkami „Portfyl vs Snowball / Sharesight / Parqet“ a „Alternativy ke Snowball Analytics“. Stránky jmenují konkurenty a tvrdí o nich fakta (ceny, funkce). Cesta k přečtení: `git show 7c89e0b:docs/seo/content-drafts/comparison-review-checklist.md`. CHECK.md 9.14.
- **Jak je checklist postavený:** oddíl 1 = co se změnilo od 30. 11.; oddíl 2 = tabulky tvrzení o konkurentech (sloupce OK / Tvrzení / Stránka / Oficiální URL / Jistota); oddíl 3 = tvrzení o Portfylu (ověřeno proti kódu); oddíl 4 = 8 rozhodnutí. Je tam kolem 100 řádků, to na mobilu nikdo poctivě neprojde.
- **Jak vybrat, co odškrtnout (praktický postup):**
  1. **Neověřuj sám** řádky s jistotou „vysoká“ a celý oddíl 3 (Claude je četl dvakrát z oficiálních stránek, resp. ověřil v kódu). Odškrtnutí je tvoje souhlasné „beru Claudovo ověření“.
  2. **Ověř sám jen ceny**, protože u nich chyba bolí nejvíc: otevři v telefonu `https://snowball-analytics.com/pricing`, `https://www.sharesight.com/eu/pricing/` a `https://parqet.com/en/pricing` a porovnej s řádky v checklistu (Snowball roční 79,99 / 149,99 / 249,99 USD; Sharesight Starter 7 / Standard 17 / Premium 23 EUR při roční platbě; Parqet Plus 11,99 a Investor 29,99 EUR měsíčně). Vše ostatní je „střední“ a stojí na formulaci „nenašli jsme“ nebo „podle seznamu změn z <datum>“, což je pravdivé tvrzení o tom, co jsme viděli.
  3. **Řádky s nízkou jistotou** (rozpory Parqet Autosync IBKR a DEGIRO, Parqet export CSV z roku 2022) nech v textu popsané jako rozpor s daty; neodškrtávej je jako „potvrzeno“, jen „vím, že tak stojí v textu“.
  4. Potvrď jednu věc, kterou ví jen ty: **„Portfyl nemá nativní aplikaci v App Store ani Google Play.“** (Dá se přidat na plochu jako web, viz M12.)
- **Rozhodnutí z oddílu 4 a moje doporučení:**
  1. Právní přečtení (srovnávací reklama): **ano, před nasazením** nechat přečíst právníkem; text je věcný, datovaný a se zdroji, ale já nejsem právník.
  2. Ceny po zapnutí plateb: až po `PORTFYL_BILLING_ENABLED=1`, Claude přepíše věty „platby nejsou zapnuté“.
  3. Zkušební doba 10 dní: v produkci je zkouška **vypnutá** (`PORTFYL_TRIAL_DAYS=0`, poznámka z 2026-11-19 v `deploy/cloudrun.md`), proto zůstává v textu „plánovaně“. Ponechat.
  4. Věta „importy IBKR, DEGIRO, XTB jsou novější, zkontrolujte náhled“: **ponechat** (pravdivá, dokud nemáme skutečné exporty).
  5. Hledanost: „portfyl vs X“ dnes nikdo nehledá. Zveřejnit až s daty ze Search Console (CHECK.md 9.9).
  6. getquin samostatně: ne. 7. Aktualizace čtvrtletně, nejbližší 2027-02-28. 8. České nástroje (Veverio aj.): ne, nemáme ověřená data.
- **MOJE DOPORUČENÍ pro celek: dnes nesloučit.** Důvod: každé nasazení bere `main`, takže sloučení = zveřejnění při příštím nasazení (poslední byla 12. 12., 13. 12. a 14. 12.); údaje jsou „k 14. 12. 2026“ a rychle stárnou; ještě nemáš právní přečtení ani data o hledanosti; veřejná registrace není otevřená. Odškrtni teď ceny a rozhodnutí, sloučení nech na dobu, kdy budou 1 až 2 týdny do veřejného spuštění, a před sloučením Claude údaje znovu přečte.
- **Co se stane po volbě:** „nesluč“ = větev zůstane, CHECK.md 9.14 dostane tvoje odškrtnuté řádky a poznámku „čeká na právníka a spuštění“. „Sluč“ = Claude větev sloučí do `main`, spustí testy a buildy, aktualizuje data a `lastmod` a nasadí při nejbližším nasazení.
- **Věta pro Claude:** „S12: ceny jsem zkontroloval a sedí [nebo: nesedí tyto: …], nativní aplikaci v obchodech Portfyl nemá. Zatím nesluč, počkej na právníka a Search Console.“ (nebo: „Sluč větev, právník to četl.“)
- **Stav:**

### M3. Dva plány market-data-cache: ukončit, nebo obnovit

**Kde:** jen odpověď v chatu.

- **Co se rozhoduje:** `docs/superpowers/plans/2026-11-09-portfyl-market-data-cache.md` (stav `draft`, 971 řádků, nahrazený novějším) a `docs/superpowers/plans/2026-11-12-portfyl-market-data-cache.md` (stav `draft`, nahoře označený „ZASTARALÉ (2026-11-25): nic z tohoto plánu není implementováno“). Oba plány si pořád žádají tvoji odpověď v přehledu plánů.
- **Ověřený stav:** složka `backend/market_store/` neexistuje, nic z plánu není v kódu. Plán počítá s číslováním migrací, které neplatí (dnešní hlava je `0036_w10_notifications_feedback`; `0037`, `0038` a `0039` jsou už rezervované jinde). Cena dat dnes jde z yfinance a při výpadku se ukáže poslední známá cena (commit `50bd1d3`), takže nejnaléhavější bolest (nula místo ceny) je vyřešená bez cache. Samotný návrh (spec) zůstane v `docs/superpowers/specs/2026-11-08-portfyl-market-data-cache-design.md` a jeho revize.
- **Možnosti:**
  - **A. Ukončit oba** (`abandoned`). Soubory zůstanou v gitu a v docs jako historie.
  - **B. Obnovit novější plán z 12. 11.** Claude přečísluje migraci, znovu ověří předpoklady proti dnešnímu kódu a zahájí práci.
- **MOJE DOPORUČENÍ: A.** Důvod: plán je napsaný pro stav z 12. 11. a před rozhodnutím o dodavateli dat (Twelve Data a komerční práva k datům čekají, viz master plán) by se musel přepsat stejně. Až se rozhodneš o dodavateli, napíše se nový plán na čerstvém kódu a se spec jako vstupem. Obnovení dává smysl jen když v nejbližších týdnech kupuješ placená data nebo ti yfinance dělá skutečné potíže.
- **Co se stane po volbě:** A: Claude nastaví oběma plánům `status: abandoned`, odstraní jejich položky z „čeká na tebe“ a spustí `plans check`. B: Claude otevře 12. 11. plán jako `approved`, 9. 11. označí `superseded`.
- **Věta pro Claude:** „Ukonči plány market-data-cache (oba).“ (nebo: „Obnov plán market-data-cache z 12. 11., ten z 9. 11. označ jako superseded.“)
- **Stav:** 2026-12-17, majitel: oba plány odložené, dokud nebudou předplacená tržní data (commit `db7171d0`). Zůstávají jako `draft`, nic po tobě nechtějí.

### M4. Master plán saas-monetization a revenue-launch-closing-plan: aktuální, nebo historie

**Kde:** jen odpověď v chatu.

- **Co se rozhoduje:** `docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md` (1111 řádků, stav `in-progress`, popisuje svět před Stripe Managed Payments; platební části jsou označené „superseded“) a `docs/superpowers/plans/2026-09-11-portfyl-revenue-launch-closing-plan.md` (stav `in-progress`, položky 2.1 až 2.5 stojí většinou nezaškrtnuté). Čeká se na tvoji odpověď, zda jsou ještě živé.
- **Možnosti:**
  - **A. Ponechat jako aktuální** a nechat Claudea jednou projít, co je opravdu hotové (zaškrtnout) a co ne (přepsat do přesných položek „čeká na tebe“).
  - **B. Označit jako historii** (`done` nebo `superseded`), s tím že živé úkoly jinde nahradí CHECK.md.
- **MOJE DOPORUČENÍ: A, ale s jednorázovým úklidem.** Důvod: oba plány drží skutečně otevřené brány spuštění, které by v B zmizely z přehledu: identita provozovatele a veřejné „O nás“ (2.1; podmínky už provozovatele uvádějí, takže je to z velké části hotové a stačí to jen zaškrtnout), komerční licence k tržním datům (2.2), zapnutí plateb a otevření přístupu (2.5), soukromá beta a bezpečnostní revize (fáze 4). Claude to jen nepřehledné odškrtne podle dnešního stavu (Stripe Managed Payments, právní texty z 6. a 7. 12., CHECK.md). `CLAUDE.md` navíc master plán pořád odkazuje jako povinné čtení před prací na auth, tenantech a platbách.
- **Co se stane po volbě:** A: Claude oba plány projde, zaškrtne hotové, doplní `updated`, přepíše „čeká na tebe“ na konkrétní zbývající věci a spustí `plans check`. B: oba se uzavřou; jejich otevřené položky Claude přenese do CHECK.md, aby se neztratily.
- **Věta pro Claude:** „Master plán saas-monetization i revenue-launch-closing-plan nech jako aktuální, projdi je a odškrtni, co je hotové.“ (nebo: „Oba ber jako historii, otevřené věci přenes do CHECK.md.“)
- **Stav:** 2026-12-17, majitel: varianta A, oba plány zůstávají aktuální a jsou projité (commit `ad0913d6`).

### M5. Session security D1 až D3: potvrdit schválení

**Kde:** jen odpověď v chatu. Volitelný test na dvou zařízeních je níže.

- **Co se rozhoduje:** plán `docs/superpowers/plans/2026-12-01-portfyl-session-security.md` má v textu stále „DRAFT, awaiting owner approval“, i když je celý nasazený (revize `portfyl-00035-drt` z 2026-12-04). Navržená pravidla: **D1** session vyprší po **14 dnech bez aktivity** (absolutní limit 30 dní zůstává); **D2** u session se ukládá **jen dvoupísmenný kód země**, žádná IP adresa; **D3** e-mail „Nové přihlášení“ přijde, když se nová session neshoduje v zemi, prohlížeči a systému s žádnou dřívější (první přihlášení nic neposílá). Tvoje schválení zaznamenané v paměti projektu z 2026-12-03 existuje, jen není zapsané v plánu.
- **Možnosti:** potvrdit D1 až D3 tak, jak běží; nebo některé změnit (např. idle limit 7 nebo 30 dní; země se stejně ukládá jen jako kód).
- **MOJE DOPORUČENÍ: potvrdit beze změn.** Důvod: běží už 10 dní, jde o běžné nastavení, kód země není osobní údaj o poloze v pravém smyslu a stránka „Zdroje dat a soukromí“ už říká „po 14 dnech nečinnosti“, takže změna by znamenala měnit i text.
- **Co se stane po volbě:** Claude v plánu přepíše „DRAFT“ na schváleno (D1 až D3), odstraní první bod z „čeká na tebe“, spustí `plans check`. Zbývající body plánu: Cloudflare IP Geolocation (viz M15) a ruční kontrola na dvou zařízeních.
- **Volitelný test na dvou zařízeních (mobil a PC, 5 minut):** (1) přihlas se do `https://app.portfyl.com` na PC a na telefonu; (2) na telefonu otevři Nastavení a najdi kartu **Přihlášená zařízení**: máš vidět dva řádky, jeden se štítkem „Toto zařízení“, u každého prohlížeč, systém a zemi (CZ); (3) na PC klikni u řádku telefonu na „Odhlásit“; (4) na telefonu obnov stránku. **Má vyjít:** telefon je po obnovení odhlášený; ve schránce máš mezitím e-mail „Nové přihlášení k účtu Portfyl“, pokud je to nová kombinace země a zařízení.
- **Věta pro Claude:** „Session security D1 až D3 schvaluji tak, jak běží.“
- **Stav:** 2026-12-17, majitel: D1 až D3 schválené beze změn (commit `fb37b0c3`). Zbývá volitelný test odhlášení na dvou zařízeních.

### M6. Stripe: pozastavení plateb (`pause_collection`), CHECK.md 8.2

**Kde:** jen odpověď v chatu.

- **Co se rozhoduje:** ve Stripe Dashboardu existuje „Pause payment collection“. Při něm předplatné zůstane ve stavu `active` (Stripe nepošle `customer.subscription.paused`) a Portfyl na to nijak nereaguje, takže pozastavený zákazník by dál měl placený tarif bez placení. Test na Stripe sandboxu 2026-12-13 to potvrdil (CHECK.md 8.2). Obnovení a částečný refund bez zrušení fungují správně.
- **Co je důležité:** v Customer Portalu (to, co vidí zákazník) je pozastavení **nezapnuté** (`deploy/cloudrun.md`, bod 3 u Stripe), takže pozastavit může jen ty ručně v Dashboardu.
- **Možnosti:**
  - **A. Přijmout.** Pozastavení z Dashboardu je výjimka provozovatele; Portfyl ho neřeší a tarif se nemění. CHECK.md 8.2 se přepíše (očekávaný výsledek: „placený tarif zůstává“).
  - **B. Doplnit obsluhu.** Claude přidá do `backend/billing_sync.py` čtení `pause_collection`; musíš říct, jak se to má projevit (např. tarif Free po dobu pozastavení).
- **MOJE DOPORUČENÍ: A.** Důvod: zákazníkům to nikdo nenabízí a ty to děláš jen ty; pro zákazníka, který chce přestat platit, existuje zrušení a pro vrácení peněz odstoupení. B je práce navíc pro situaci, která nenastane. Pravidlo si zapiš: „Nepozastavuji platby ve Stripe; kdo chce skončit, ruším předplatné.“ Kdyby ses to někdy chystal nabídnout zákazníkům, vrátí se to jako B.
- **Co se stane po volbě:** A: Claude přepíše očekávaný výsledek u 8.2, položku zaškrtne a doplní do `deploy/cloudrun.md` větu o tom, že pozastavení je jen manuální výjimka. B: nová úloha s testy a opakování kroků 8.2 v sandboxu.
- **Věta pro Claude:** „CHECK 8.2: přijímám, že pozastavení plateb ve Stripe je jen moje výjimka a tarif se nemění. Přepiš položku.“ (nebo: „Doplň obsluhu pause_collection; po dobu pozastavení má být tarif Free.“)
- **Stav:** 2026-12-17, majitel: varianta A přijata (pozastavení je jen výjimka provozovatele, tarif se nemění). CHECK.md 8.2 přepsán a odškrtnut, poznámka v `deploy/cloudrun.md`.

### M7. Staré hlášky „Instance …“ v `broker_connections.last_error` (CHECK.md 12.3)

**Kde:** jen odpověď v chatu. Samotný zápis do produkční databáze dělá Claude až na tvůj výslovný souhlas.

- **Co se rozhoduje:** 2026-12-13 dotaz v produkci ukázal **2 připojení brokera** s uloženou chybou „Instance … has been deleted“ (stará chyba, oprava ji už nevyvolá, ale starý text nepřepíše). Karta Trading 212 ho ukazuje v červeném „Připojení vyžaduje pozornost“, dokud uživatel znovu nezapne automatickou synchronizaci nebo se synchronizace nepovede.
- **Možnosti:**
  - **A. Nechat být.** Hláška zmizí sama, jakmile uživatel zapne „Automatická synchronizace“ nebo proběhne úspěšný sync (u tebe se to takhle vyčistilo 2026-12-12).
  - **B. Jednorázově vynulovat** u těch 2 řádků `last_error` (a spolu s ním i počítadlo selhání a příznak „vyžaduje pozornost“; samotné vynulování textu by nechalo červenou kartu bez textu). Zápis do produkce.
- **MOJE DOPORUČENÍ: A, po jedné kontrole.** Důvod: jde o 2 řádky, nikdo jiný text nevidí než majitel daného účtu, a zásah do produkčních dat nemá smysl pro kosmetiku. Kontrola: ať Claude (jen čtením) zjistí, čí ty 2 řádky jsou. Jsou-li to tvoje testovací účty, nech je být. Jsou-li to skuteční testeři a pořád se jim ukazuje chyba, rozhodni se pro B nebo jim napiš, ať autosync zapnou znovu.
- **Co se stane po volbě:** A: Claude zapíše do CHECK.md 12.3 „rozhodnuto: nechat vyčistit uživatelům, <datum>“ a položku zaškrtne. B: Claude po tvém výslovném „ano“ provede jednorázový UPDATE na těch 2 řádcích a zapíše to.
- **Věta pro Claude:** „CHECK 12.3: zjisti jen čtením, čí jsou ty 2 řádky; pokud moje testovací, nech je být (varianta A) a zapiš rozhodnutí.“ (nebo: „Vynuluj last_error u těch 2 řádků, souhlasím.“)
- **Stav:** 2026-12-19, Claude (produkce, read-only): hlášky patří dvěma testerům, ne majiteli. Majitel: smazat. HOTOVO, smazáno u obou (`CHECK.md` 12.3). Automatickou synchronizaci si musí testeři zapnout znovu sami.

### M8. Pohotovostní zástup a doby reakce (provozní incidenty)

**Kde:** jen odpověď v chatu.

- **Co se rozhoduje:** v `docs/operations/incident-postmortem-template.md`, oddíl „On-call“, je (1) **zástup „TBD by founder“**: dnes při vážné poruše mimo tvoji dostupnost nikdo nic nedělá, a text to otevřeně označuje za známou mezeru; (2) tabulka **navržených dob reakce, které nejsou schválené**. Roadmapa W3 (`docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md`) na to čeká.
- **Navržená tabulka:** SEV-1 (únik dat mezi uživateli, odhalené klíče, úplný výpadek): převzít do 30 minut kdykoli, první zásah do 30 minut, zprávy každé 2 hodiny, rozbor do 5 pracovních dnů. SEV-2: do 4 hodin (v noci, jen pokud zazněl alarm), týž pracovní den. SEV-3: příští pracovní den.
- **Možnosti pro zástup:** (a) **jmenovat osobu** (musí mít přístup do produkce, což je samo o sobě bezpečnostní rozhodnutí); (b) **nikdo, vědomě přijaté riziko** zapsané do dokumentu, s tím že před veřejným spuštěním se to změní; (c) **zástup bez přístupu**: člověk, který jen dostane upozornění, zavolá ti a umí poslat uživatelům vzorový e-mail.
- **MOJE DOPORUČENÍ:** zástup **(b) teď, (c) před veřejným spuštěním**; doby reakce **schválit v zjednodušené, splnitelné podobě**. Důvod: dokud je to uzavřená beta, žádná osoba navíc nemá smysl, ale 72hodinová lhůta GDPR běží, i když spíš, takže po spuštění někdo musí být k zastižení. Slib „30 minut v noci“ sám nesplníš. Navrhuji SEV-1: převzít do 2 hodin mezi 7:00 a 23:00 a do rána v noci (upozornění ti musí zvonit na mobilu), SEV-2 do následujícího dne, SEV-3 do 3 pracovních dnů. Kdybys chtěl původní čísla, jen napiš „schvaluji tabulku beze změn“.
- **Co se stane po volbě:** Claude přepíše oddíl „On-call“ (zástup, schválené časy, „schváleno <datum>“), zkontroluje, že upozornění z `deploy/monitoring-policies.json` jdou na tvůj telefon, a odstraní tento bod z „čeká na tebe“ u W3. Zástup a čísla `UNVERIFIED` v `docs/operations/free-tier-limits.md` jsou v roadmapě vedle sebe; to druhé je jiná položka a v této části se neřeší.
- **Věta pro Claude:** „Zástup: zatím nikdo (přijaté riziko do veřejného spuštění). Doby reakce schvaluji v téhle podobě: SEV-1 do 2 hodin v době 7 až 23, v noci do rána; SEV-2 do dalšího dne; SEV-3 do 3 pracovních dnů.“
- **Stav:** 2026-12-19, majitel: zástup zatím žádný; vážné poruchy do 2 hodin mezi 8:00 a 21:00, střední do dalšího dne, malé do 3 pracovních dnů. Plán: naplánovaná úloha Claude, která bude číst Sentry a zkoušet aplikaci (nastavená, denně v 7:30: https://claude.ai/code/routines/trig_014Jmd9jufoddvFdwYt7jSAC).

### M9. Růstové kanály D2 až D6

**Kde:** jen odpověď v chatu.

- **Co se rozhoduje:** pět zbývajících rozhodnutí z `docs/superpowers/plans/2026-11-28-portfyl-growth-channels.md`, oddíl 8. Doporučení plánu i moje:
  - **D2 (roční karta „Můj rok v Portfylu“):** **už neplatí**. Kartu jsi nechtěl a 2026-12-11 byla smazána (commit `8f07c92`). Doporučení: uzavřít D2 jako „zrušeno“ a nikdy ji nevracet bez tvého zadání.
  - **D3 (videa a veřejné snímky obrazovky):** používat vymyšlené nebo rozmazané ceny, dokud nebudou práva k tržním datům pro veřejné zobrazení. **Doporučení: ano.** (Práva k datům jsou otevřená položka master plánu.)
  - **D4 (budovat veřejně pod vlastním jménem):** je to stejné rozhodnutí jako O5, viz **M1**. Odpověz stejně.
  - **D5 (cesty nápovědy):** `/napoveda/`, `/en/help/`, `/de/hilfe/`. Dnes žije jen česká `https://portfyl.com/napoveda/` (200); `/en/help/` a `/de/hilfe/` vrací 404, takže anglický a německý obsah teprve vznikne. **Doporučení: potvrdit cesty.**
  - **D6 (kalkulačky nejdřív česky):** de facto splněno, česká `/kalkulacky/` i anglická `/en/calculators/` jsou živé (200). **Doporučení: potvrdit; další jazyky podle dat ze Search Console.**
- **Co se stane po volbě:** Claude zapíše rozhodnutí do plánu, uzavře D2 jako zrušené, odstraní bod „D3 až D6“ z „čeká na tebe“. Ostatní body (D1 odměna pro stávajícího platícího doporučitele, komunity G6, G7, G8, W3-b) zůstávají samostatně otevřené.
- **Věta pro Claude:** „Growth D2 zrušeno (karta smazaná). D3 ano, vymyšlené nebo rozmazané ceny. D4 stejně jako O5. D5 potvrzuji cesty. D6 potvrzuji, česky první.“
- **Stav:** 2026-12-19, majitel: vymyšlené ceny ano, kalkulačky nejdřív česky ano, propagace jen pod značkou Portfyl, bez jména majitele.

### M10. Plan Manager: sloučit větev `fix/review-batch` do `main`

**Kde:** jen odpověď v chatu (jiný repozitář, `C:\Users\tomzo\claude\plan-manager`; sloučení udělá Claude na PC).

- **Co se rozhoduje:** plán `plan-manager/2026-12-06-opravy-po-revizi` má všechny fáze hotové (jedna vědomě přeskočená) a čeká jen na tvoje rozhodnutí sloučit větev `fix/review-batch` do `main`. Aplikace i příkazová řádka (CLI) už z té větve běží (jsou z ní nainstalované).
- **Ověřený stav:** větev je o několik desítek commitů před `main` (41 souborů), `main` nemá nic, co by ve větvi chybělo, pracovní strom je čistý a zkušební sloučení nehlásí žádný konflikt. Sloučení je tedy jen „posunutí“ (fast-forward). Přehled plánů nyní ukazuje varování „všechny fáze hotové, ale status plánu není done“.
- **Možnosti:** (A) sloučit; (B) nechat větev, jak je.
- **MOJE DOPORUČENÍ: A.** Důvod: nainstalovaná aplikace běží z kódu, který není na `main`, takže při příští nové instalaci z `main` bys přišel o opravy. Riziko je nulové (bez konfliktů a bez změn na `main`).
- **Co se stane po volbě:** A: Claude větev sloučí, spustí testy (`cargo test` a kontrolu plánů), nastaví stav plánu na `done`, odebere položku z „čeká na tebe“ a spustí `plans check`. Větev neodstraní, dokud to neřekneš.
- **Věta pro Claude:** „Plan Manager: sloučit fix/review-batch do main.“
- **Stav:**

---

## Testy na telefonu

### M11. E-maily z Portfylu v telefonu (CHECK / `deploy/cloudrun.md`, „Portfyl e-mails“)

**Kde:** hlavně mobil, **ale příprava testovacích účtů pro Outlook a Seznam je na PC** (Claude + ty), a kontrola hlaviček je pohodlná jen na PC. Zdroje: otevřené body v `docs/superpowers/plans/2026-11-17-portfyl-own-emails-session-handoff.md` (bod 5) a „First real send: checklist“ v `deploy/cloudrun.md`.

- **Proč:** layout e-mailu (tlačítko, tmavý režim) se může v každém klientovi chovat jinak. Navíc Brevo přepisuje odkazy přes `sendibt2.com` a odkaz nese údaje za znakem `#`; zatím se ověřilo jen v Chromu na PC. Pokud poštovní klient nebo přepsaný odkaz ten `#` zahodí, uživatel uvidí „Tento odkaz nefungoval“.
- **Příprava (jednou, PC):**
  1. Potřebuješ **testovací účet Portfylu pro každou schránku**: Gmail (už máš, testovací účet s aliasem „+1“), Outlook a Seznam. Reset hesla se pošle jen na adresu, ke které existuje účet; na neznámou nepřijde nic. Pro Outlook a Seznam je tedy nejdřív třeba beta pozvánka: napiš Claudovi „Pozvi tyto dvě adresy jako beta testery: <outlook adresa>, <seznam adresa>“ (skript `deploy/manage-beta-tester.ps1`; Cloudflare Access krok může chtít tvůj token nebo ruční přidání adresy v Cloudflare Zero Trust, viz `docs/operations/private-beta-access.md`). Pak se na telefonu na `https://app.portfyl.com/register` zaregistruj (a tím projdeš i ověřovací e-mail).
  2. **Použij jen testovací účty.** Reset hesla změní heslo, přijde i e-mail „Heslo k účtu Portfyl bylo změněno“. Limit: 3 e-maily za 15 minut na adresu.
  3. Když přípravu teď nechceš dělat, otestuj jen Gmail (část A) a Outlook a Seznam odlož.
- **Postup:**
  - **A. Gmail v telefonu (aplikace Gmail):**
    1. V prohlížeči telefonu otevři `https://app.portfyl.com/forgot-password` (první otevření chce přihlášení přes Cloudflare Access), zadej adresu testovacího účtu, odešli.
    2. Do minuty hledej e-mail **„Obnovení hesla k Portfylu“** od `Portfyl <noreply@mail.portfyl.com>`. Zkontroluj i Spam a Promo.
    3. Podívej se na vzhled: tlačítko „Nastavit nové heslo“ je celé vidět, text se nezalamuje do stran, věta „Odkaz platí 1 hodinu“ je přítomná. Zapni v telefonu tmavý režim a otevři e-mail znovu (čitelné?). Vypni načítání obrázků (Gmail, Nastavení, Obrázky) a znovu se podívej, jestli je e-mail čitelný.
    4. Klepni na tlačítko. Má se otevřít stránka „Zvolte nové heslo“ (ne „Tento odkaz nefungoval“). Heslo nastav, má se objevit „Heslo změněno“.
  - **B. Outlook (aplikace) a Seznam (aplikace Seznam Email):** totéž jako A (kroky 1 až 4), jen na schránce s odpovídajícím testovacím účtem. U každého klienta si zapiš: kde e-mail přistál (doručené, nevyžádané), zda se tlačítko otevře do správné stránky a zda odkaz „přežil“ (otevřel se stránka s polem pro heslo).
  - **C. Odkaz po 61 minutách:** vyžádej si další reset, e-mail **neotvírej**, počkej 61 minut (budík v telefonu), pak klepni na tlačítko. Očekává se, že odkaz **už nefunguje** (stránka „Tento odkaz nefungoval“ nebo „vypršel“). Pokud se ještě otevře pole pro nové heslo, platí, že věta „Odkaz platí 1 hodinu“ je nepravdivá, a Claude ji musí vyhodit ve všech 9 jazycích.
  - **D. Odpověď na `support@portfyl.com` z jiné schránky:** `support@portfyl.com` není schránka, jen přeposílání přes Cloudflare Email Routing do tvého Gmailu. V jiné schránce než Gmail (např. Seznam nebo Outlook v telefonu) otevři libovolný e-mail z Portfylu, klepni na „Odpovědět“ (adresa příjemce bude `support@portfyl.com`), napiš „test“ a odešli. **Nepouštěj odpověď z Gmailu na stejný Gmail**, Gmail takovou zprávu sloučí a bude to vypadat, že nepřišla.
  - **E. Hlavička `List-Unsubscribe`:** v mobilní aplikaci Gmail zkus u e-mailu tři tečky, „Zobrazit původní“. Podle hlášení uživatelů a Googlu to v aplikaci často chybí. Jestli nenajdeš, otevři Gmail v prohlížeči telefonu a zapni „Verze pro počítač“ (nebo to dělej na PC): e-mail, tři tečky, „Zobrazit původní“. V hlavičkách hledej `List-Unsubscribe`, a u SPF, DKIM, DMARC má být `PASS`. Je to pro transakční e-maily informativní, protože odhlášení se tu nevyžaduje; důležité je mít to zapsané (u marketingových e-mailů, položka 10.10, je hlavička povinná).
- **Má vyjít:**
  - A, B: e-mail dorazí do hlavní složky do minuty, vypadá správně ve světlém i tmavém režimu, tlačítko otevře stránku „Zvolte nové heslo“ a heslo jde změnit. Pokud některý klient odkaz rozbije (stránka „Tento odkaz nefungoval“), zapiš který; Claude pak vrátí odkaz s kódem z `#` zpět do parametru (commit „fix(emails): one-time code in the link's fragment“).
  - C: odkaz po 61 minutách nefunguje.
  - D: odpověď dorazí do tvého Gmailu (jako od odesílatele z jiné schránky), nejspíš do 5 minut, případně ve Spamu.
  - E: zapsané „List-Unsubscribe: ano/ne“ a „SPF, DKIM, DMARC: pass“.
- **Do chatu neposílej odkazy z e-mailů ani kódy.** Napiš jen výsledek, např. „Gmail OK; Outlook OK; Seznam: odkaz se otevřel, ale ‚Tento odkaz nefungoval‘; po 61 min nefunguje; odpověď dorazila; List-Unsubscribe ne.“
- **Stav:**

### M12. Přihlášená aplikace na šířce 375 px a PWA (CHECK.md 13.1 až 13.3)

**Kde:** mobil (skutečný telefon je nejlepší test). 13.4 (měření v PostHogu) a 13.5 (čtečka obrazovky) jsou v CHECK.md také, ale 13.4 je na PC v PostHogu.

- **Proč:** veřejné stránky se na 375 px ověřily, **přihlášená aplikace** ne. Ikona, barva lišty a číselná klávesnice se dají poznat jen na zařízení. Offline stránka se musí ukázat místo chyby prohlížeče.
- **Postup:**
  - **13.1 Přihlášená aplikace:**
    1. Otevři `https://app.portfyl.com`, přihlaš se.
    2. Projdi **Přehled (Dashboard), Transakce, Cash a Nastavení**. Na každé stránce: (a) přejeď prstem do strany, stránka se nemá hýbat doprava ani doleva; (b) nic se nepřekrývá; (c) všechna tlačítka se dají trefit prstem a texty se dají přečíst.
    3. Otevři dialogy: přidání transakce, přidání položky v Cash, mazání nebo úprava, nastavení brokera. Tabulky mají mít vlastní posun do strany uvnitř tabulky, ne přetékat přes celou stránku.
    4. Volitelně: Nastavení, karta „Připojení“ u Trading 212 a klepnutí na „Synchronizovat“ (CHECK.md 12.2: kolečko „Synchronizujeme s Trading 212…“, potom zelená fajfka „Historie importována“; nic se nepřekrývá).
  - **13.2 Ikona, lišta, klávesnice:**
    1. **Android (Chrome):** menu se třemi tečkami, „Přidat na plochu“ (nebo „Nainstalovat aplikaci“). **iPhone (Safari):** tlačítko Sdílet, „Přidat na plochu“.
    2. Na ploše je ikona Portfylu (ne šedý čtvereček s písmenem). Otevři ji; aplikace se má otevřít v celé obrazovce bez adresního řádku. (Může chtít přihlášení znovu; zapiš to, ale není to chyba ikony.)
    3. Barva horní lišty prohlížeče nebo systému je krémová (v manifestu `#F3E8DA`).
    4. V **Cash** klepni do pole **Částka**: má naskočit číselná klávesnice s desetinnou čárkou nebo tečkou.
  - **13.3 Offline stránka:**
    1. Otevři `https://app.portfyl.com` online a nech ho 10 sekund načíst (tím se nainstaluje malý pomocník `sw.js`). Funguje jen v ostré (produkční) verzi cloud edice, což `app.portfyl.com` je.
    2. Zapni **režim letadlo**, v prohlížeči stránku **znovu načti** (potáhni dolů, nebo zadej adresu do nového panelu).
    3. Vypni letadlo, obnov stránku.
- **Má vyjít:**
  - 13.1: nic nepřetéká do strany, nic se nepřekrývá, vše jde zmáčknout a přečíst.
  - 13.2: na ploše ikona Portfylu, lišta v barvě motivu, u částky číselná klávesnice.
  - 13.3: offline se ukáže stránka **„Jste offline“** (podle jazyka telefonu česky nebo „You're offline“); po zapnutí sítě se načte normální aplikace a nezůstane stará verze.
  - Co nevyšlo, popiš slovy a pošli screenshot; Claude to opraví (podle `DESIGN.md`).
- **Stav:**

### M13. Vzhled trust stránek a odkaz v patičce (CHECK.md 9.12)

**Kde:** mobil pro čtení a vzhled. Dvě věci z 9.12 jsou **na PC**: kontrola Neon PITR (Neon konzole, retence nejvýše 7 dní) a chování při výpadku zdroje dat (to jde jen z Cloud Run a lokální simulací; udělá Claude). Nasazeno 2026-12-14 (revize `portfyl-00046-2xw`); obě stránky vrací 200 a jsou v sitemap.

- **Proč:** stránka „Zdroje dat a soukromí“ tvrdí konkrétní čísla (uchování záznamů, záloh, tokenů). Musí odpovídat skutečnosti, jinak je to příslib, který nedodržíš.
- **Postup:**
  1. V prohlížeči telefonu otevři `https://portfyl.com/zdroje-dat-a-soukromi/` (česky) a `https://portfyl.com/en/data-sources-and-privacy/` (anglicky).
  2. Projdi celou stránku shora dolů. Má mít 6 oddílů: „Tržní data: ceny, kurzy, dividendy“, „Data od vašeho brokera“, „Jak data chráníme“, „Co s vašimi daty neděláme“, „Export a smazání dat“, „Kontakt“. Zkontroluj, že se nic nepřetéká do strany a odkazy (`obchodní podmínky`, `support@portfyl.com`) jdou klepnout.
  3. **Přečti čísla a zeptej se sám sebe, jestli jsou pravdivá:**
     - při výpadku zdroje dat se ukáže **poslední známá cena a čas stažení, nejvýše 24 hodin**, potom cena chybí;
     - podklady ke kontrole importu se mažou **14 dní** po synchronizaci, starší nejpozději po **90 dnech**;
     - relace vyprší po **30 dnech, nebo po 14 dnech nečinnosti** (to sedí s M5);
     - provozní záznamy se uchovávají **30 dní** (v Google Cloudu ověřeno: bucket `_Default` 30 dní);
     - po smazání účtu data zmizí ze záloh databáze **nejpozději do 7 dní** (to musí odpovídat nastavení Neon PITR, viz PC níže);
     - otisky e-mailu a údajů o brokeru (proti opakované zkušební době) **90 dní**, otisk IP **30 dní**;
     - věta „Neposíláme je žádnému AI asistentovi. Portfyl AI asistenta neobsahuje.“
  4. Otevři `https://portfyl.com/privacy`, `https://portfyl.com/terms` a `https://portfyl.com/security`. U každé se podívej na úplný začátek: **nesmí tam být označení „NÁVRH – NEZVEŘEJŇOVAT“**, protože trust stránka na ně odkazuje jako na závazné znění.
  5. Na úvodní stránce `https://portfyl.com/` sjeď **dolů do patičky** a najdi odkaz **„Zdroje dat a soukromí“**; na `https://portfyl.com/en/` odkaz **„Data sources and privacy“**. Klepni a ověř, že vede na správnou stránku.
- **Má vyjít:** všechna čísla odpovídají skutečnosti; obě verze (CZ a EN) se čtou dobře na telefonu; `/privacy`, `/terms`, `/security` bez označení návrhu; odkaz v patičce funguje v obou jazycích. Když některé číslo neplatí, **neschvaluj**, napiš Claudovi které, a ten stránku opraví (nebo nastaví skutečnost, např. kratší retenci).
- **Zbývá na PC (CHECK.md 9.12, kroky 2 a 5):** Neon, PITR (okno obnovy) nejvýše 7 dní; chování při výpadku zdroje dat (poslední cena, ne nula).
- **Stav:**

### M14. E-mail `account_deleted` u testovacího účtu (2026-12-17)

**Kde:** mobil (stačí zkontrolovat schránku). Nic klikat nemusíš.

- **Proč:** e-mail „Váš účet Portfyl byl smazán“ nikdy nebyl odeslán naostro (plán `2026-11-17-portfyl-own-emails-session-handoff.md`, bod 6). Testovací účet (adresa s aliasem „+1“ v Gmailu) je naplánovaný ke smazání na **2026-12-17**; smaže ho denní úklidový job (`portfyl-account-deletion-cleanup`, běží ráno).
- **Postup:**
  1. **Do 17. 12. se k účtu nepřihlašuj a neklikej na „Zachovat účet“** z dřívějšího e-mailu „Váš účet Portfyl bude smazán“ (to by smazání zrušilo).
  2. **17. 12. večer a 18. 12. ráno** otevři v telefonu Gmail testovacího účtu a hledej e-mail s předmětem **„Váš účet Portfyl byl smazán“** od `Portfyl <noreply@mail.portfyl.com>` (včetně Spamu). Pravděpodobně přijde až 18. 12. brzy ráno: smazání má nastat 30 dní po žádosti a job běží jednou denně ráno.
  3. Zkontroluj: přišel **jen jeden** e-mail, **nemá tlačítko**, jmenuje smazanou adresu, a je ve stejném jazyce, v jakém byla smazání zadaná (žádost o smazání jsi zadal po nasazení wave 2, takže by měla být česky; pro dřívější žádosti by e-mail šel anglicky).
  4. Pak zkus se k účtu přihlásit na `https://app.portfyl.com`: nemá jít (účet už neexistuje).
- **Má vyjít:** jeden e-mail „Váš účet Portfyl byl smazán“, bez tlačítka, správná adresa a jazyk; přihlášení už nejde.
- **Pokud nepřijde:** do 19. 12. se nic nedělá; pak napiš Claudovi „account_deleted nepřišel“, ten přečte logy úklidu (jen čtení). Zkracovat lhůtu v produkci neradím (zásah do dat); alternativou je test na zakázkovém účtu s kratší lhůtou, ale jen s tvým výslovným souhlasem.
- **Poznámka:** od 2026-11-18 se nově žádané smazání účtu provádí **okamžitě** (nečeká se 30 dní); tento testovací účet je poslední, který se řeší starým pravidlem.
- **Stav:** 2026-12-19, Claude (logy, jen čtení): server účet smazal 2026-12-18 v 03:17 UTC (`purged=1`) a e-mail odeslal (`kind=account_deleted lang=cs outcome=sent`, Brevo 201). Zbývá jen podívat se do schránky, jak vypadá.

### M15. Cloudflare IP Geolocation (země u zařízení a u e-mailu „Nové přihlášení“)

**Kde:** **nastavení v Cloudflare je spíš na PC**; zjistit, zda už funguje, jde na mobilu. Podle paměti projektu jsi **2026-12-03 potvrdil, že je zapnuté** (stále ale figuruje v „čeká na tebe“ plánu `2026-12-01-portfyl-session-security.md`). Takže nejdřív ověř, jestli to už funguje.

- **Proč:** Portfyl ukládá u každé session jen kód země z hlavičky `CF-IPCountry`. Hlavičku Cloudflare posílá, jen když je zapnutá „IP Geolocation“ pro zónu `portfyl.com`. Bez ní se země neukazuje a e-mail o novém přihlášení porovnává jen prohlížeč a systém. Žádná proměnná ani nasazení netřeba (`deploy/cloudrun.md`, oddíl „Cloudflare IP Geolocation“).
- **Postup (ověření na mobilu, 2 minuty):**
  1. Přihlas se na telefonu do `https://app.portfyl.com` (nová session).
  2. Nastavení, karta **„Přihlášená zařízení“**. U řádku se štítkem „Toto zařízení“ se podívej, co stojí u země.
  3. Pokud je tam kód nebo název země (Česko), **je zapnuto, hotovo**.
  4. Pokud tam stojí **„Neznámé místo“**, geolokace nepřichází. Pak zapnout na PC: Cloudflare dashboard, zóna `portfyl.com`, **Network, IP Geolocation, zapnout** (podle dokumentace Cloudflare je dnes doporučená cesta též Rules, Managed Transforms, „Add visitor location headers“; pokud přepínač v Network nenajdeš, použij to). Pak se přihlas znovu a zopakuj kroky 1 až 3.
- **Zda to jde na mobilu:** dashboard Cloudflare se v prohlížeči telefonu otevře, ale nastavení je nepohodlné; použij „Verze pro počítač“ nebo to dělej na PC. Na tom nezáleží, protože zapnutí je jednorázové a je to jeden přepínač. Tohle neumím odtud ověřit, protože k tvému Cloudflare účtu nemám přístup (zde jen čtu repo).
- **Má vyjít:** u přihlášeného zařízení je vidět země (CZ).
- **Věta pro Claude, když to vyjde:** „M15: IP Geolocation funguje, země se ukazuje.“ Claude odstraní bod z „čeká na tebe“ u session security.
- **Stav:** 2026-12-17, majitel a Claude: přepínač v Cloudflare je zapnutý, ale země se přes Worker k aplikaci nedostala. Pokračuje v `CHECK.md` 11.2.

### M16. Dashboard (projekt „dashboard“): pětibodová kontrola notifikací M7 na reálném telefonu

**Kde:** **Android telefon** (aplikace cílí jen na Android). Příprava bodu 5 je na PC. Jde o jiný projekt než Portfyl: `C:\Users\tomzo\claude\dashboard`, plán `docs/superpowers/plans/2026-08-21-m7-notifications.md`, Task 8; README toho projektu říká „neověřeno naostro“.

- **Proč:** notifikace se plánují čistě v telefonu (žádný server), takže jediný důkaz, že dorazí při zhasnutém displeji, po restartu atd., je skutečný telefon. Kód a testy (89 z 89) prošly, ale nikdy se to nezkoušelo naostro.
- **Ověřený stav:** tag `v0.7.0` i podepsané APK existují na GitHubu: `https://github.com/IsraelbigYahu67/dashboard/releases/tag/v0.7.0`, soubor `app-release-signed.apk` (5,1 MB). GitHub k 2026-12-14 hlásí **0 stažení**, takže APK jsi pravděpodobně na telefon nikdy nedal. Od tagu přibyly jen dva commity s dokumentací, takže APK odpovídá dnešnímu kódu.
- **Příprava (jednou):**
  1. V telefonu otevři odkaz na vydání v0.7.0 a stáhni `app-release-signed.apk`. Android se zeptá, jestli povolit instalaci z neznámých zdrojů pro tvůj prohlížeč: povol (jen pro tuto instalaci). APK je podepsané stejným klíčem jako dřívější verze, takže se nainstaluje jako aktualizace.
  2. Spusť aplikaci, přihlas se Googlem. Při dotazu **povol oznámení**. Pak v nastavení Androidu: Aplikace, Dashboard, Oznámení: zapnuto; Baterie: nejlépe „Bez omezení“ (kvůli úspornému režimu Doze; plán počítá s odchylkou ±5 minut a to je v pořádku).
  3. **Ověř, že je v databázi migrace 0015** (nastavení notifikací): v aplikaci Nastavení, sekce **Notifikace**, změň přepínač (např. „Večerní check-in“), zavři aplikaci a otevři znovu. Když se hodnota vrátila nebo se objevila chyba, migrace v produkční Supabase chybí; napiš Claudovi „Aplikuj migraci 0015 na produkční Supabase“ (zápis do databáze, jen s tvým souhlasem).
- **Testy (v Nastavení, sekce Notifikace; čas je Europe/Prague). Pozor: aplikaci mezi testy zavírej přejetím z přehledu posledních aplikací, NE přes „Vynutit zastavení“. Vynucené zastavení naplánované notifikace v Androidu zruší a test by selhal omylem. Plán v dokumentu říká „force-stop“; já doporučuji místo toho „přejet pryč“.**
  1. **Ranní souhrn při zhasnutém displeji:** zapni „Notifikace zapnuté“ a „Ranní souhrn“; „Čas ranního souhrnu“ nastav na **dnešní čas + 3 minuty** (mimo tiché hodiny, výchozí jsou 22:00 až 07:00, takže test dělej přes den). Aplikaci přejeď pryč, telefon zamkni, počkej.
     **Má vyjít:** v nastaveném čase (±5 min) se na zhasnutém telefonu objeví notifikace „Dnešní souhrn: Co tě dnes čeká?“.
  2. **Po restartu telefonu se přeplánuje:** „Čas večerního check-inu“ nastav na **teď + 7 minut**; aplikaci přejeď pryč; **telefon restartuj a aplikaci neotvírej**.
     **Má vyjít:** notifikace „Večerní check-in: Stihls všechno, co jsi chtěl?“ přijde v čase (kanál je tichý, bez zvuku; hledej ji v oznámeních). Pokud nepřijde, otevři aplikaci a zapiš, zda se po otevření plán obnovil (to je záchranná síť přes přeplánování po otevření; v tom případě bod 2 splněn není).
  3. **Tiché hodiny:** „Tiché hodiny“ nastav od **teď minus 1 min** do **teď + 10 min** (např. 14:00 až 14:10) a „Čas ranního souhrnu“ na uprostřed (14:03).
     **Má vyjít:** notifikace nepřijde ve 14:03, ale **po konci tichých hodin** (kolem 14:11, aplikace přičítá 1 minutu).
  4. **Dovolená:** „Dovolená do“ nastav na **dnešek** (nebo zítřek), „Čas večerního check-inu“ na teď + 3 minuty.
     **Má vyjít:** žádná večerní ani ranní notifikace nepřijde. Potom „Dovolená do“ smaž (prázdné pole).
  5. **Deadline:** **z aplikace to nejde, nelze v ní nastavit hodinový termín úkolu** (umí jen den, `due_date`); notifikace se plánují z `due_at`. Příprava na PC (nebo v prohlížeči): v Supabase otevři tabulku `tasks`, vlož řádek se `status = todo`, `title`, **`due_at` = teď + 20 minut** (se zónou, např. `2026-12-14 18:40+01`) a `user_id` = tvoje UID z Authentication, Users. V Nastavení nastav „Upozornit na deadline“ na **15 min předem**. Aplikaci otevři a přejeď pryč.
     **Má vyjít:** za asi 5 minut (termín minus 15 minut) přijde notifikace „Deadline: <název úkolu>“. (Plán v textu říká „5 minut dopředu a 4 minuty čekání“, což nesedí s nabídkou v Nastavení; nejmenší nenulová hodnota je 15 minut, proto termín +20 min.) Úkol po testu smaž.
- **Po testech vrať:** ranní souhrn 07:30, večerní 20:30, tiché hodiny 22:00 až 07:00, dovolená prázdná.
- **Má vyjít celkově:** všech pět bodů prošlo (nebo víš, který ne a jak se choval).
- **Co napsat Claudovi:** výsledky po bodech a datum, např. „M7: 1 ano, 2 ano, 3 ano, 4 ano, 5 ano, 2026-12-15, Android 15, Samsung.“ Claude doplní do README projektu dashboard místo `[DOPLNIT DATUM]`, zaškrtne Task 8 a zavře plán. Pokud něco neprošlo, Claude to opraví a vydá nový tag (spustí build APK).
- **Stav:**

---

**Vzorová hromadná odpověď Claudovi** (stačí zkopírovat a upravit): „M1: A, …; M2: ceny sedí, zatím nesluč; M3: ukonči oba; M4: nech aktuální a projdi; M5: potvrzuji; M6: přijímám; M7: nejdřív zjisti čí jsou; M8: zástup nikdo teď, časy takto …; M9: D2 zrušeno, D3 ano, D4 jako O5, D5 ano, D6 ano; M10: sluč.“

---

## Část A: Kroky na PC v cloudových konzolách a provozu

Stav k 2026-12-14. Příkazy spouštěj v PowerShellu na svém PC. Kde je napsáno „konzole“, jde o prohlížeč.

**Úvod (pořadí podle naléhavosti)**

1. **A1 (termín 2026-12-26):** povýšit Google Cloud účet na placený. Jinak se po konci zkušební doby zastaví produkce.
2. **A2 a A3 (před zapnutím plateb):** A3 už je v pořádku (job existuje), zbývá jen pohled na `/health`. A2: dvě chybějící alert policies, ale „Stripe webhook rejected“ nejdřív vyřeš s CHECK.md 6.5, jinak bude hned křičet.
3. **A5, A4, A7:** Sentry (dnes bez hlášení chyb), Neon (zapsat ověření retence a deletion protection), hlavičky (rychlá kontrola, dnes vše sedí kromě části, která jde ověřit jen po přihlášení).
4. **A6:** projít čísla UNVERIFIED, nehoří.
5. **A8:** jak nasadit příště (nic se teď nenasazuje, produkce běží na revizi `portfyl-00046-2xw`).

Pravidla pro všechny příkazy: nejdřív v každém novém okně PowerShellu `$env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"` (konfigurace přihlášená jako `support@portfyl.com`, projekt `portfyl-prod-f6shqb`, region `europe-west1`). Nikdy nepoužívej `gcloud config configurations activate`, mohlo by to přepnout i jiné okno.

---

### A1. Povýšit Google Cloud účet na placený (do 2026-12-26)

- **Proč:** Produkce (`portfyl.com`, `app.portfyl.com`) běží v projektu `portfyl-prod-f6shqb`, který platí zkušební kredit (6436 CZK, platí do **2027-01-10**). Podle dokumentace Googlu zkušební účet po uplynutí 90 dnů nebo po vyčerpání kreditu zastaví zdroje a data se po 30denní lhůtě trvale smažou. Povýšení před koncem nechá všechno běžet bez přerušení a **nevyužitý kredit zůstane** (musí se spotřebovat do původního 90denního okna). Termín 2026-12-26 je záměrná rezerva 15 dní (plán `2026-10-11-portfyl-gcp-trial-migration.md`, „Day-75 checklist“).
- **Postup:**
  1. **Zkontroluj, jak to vypadá teď (jen čtení).** V PowerShellu:
     ```powershell
     $env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"
     gcloud billing projects describe portfyl-prod-f6shqb
     gcloud billing budgets list --billing-account=01FE9A-51DB4B-1D4009
     ```
     První příkaz musí ukázat `billingEnabled: true` a `billingAccounts/01FE9A-51DB4B-1D4009`. Druhý musí ukázat rozpočet „Portfyl prod gross spend alert“ (600 CZK, prahy 50 / 90 / 100 %). Ověřeno 2026-12-14: obojí sedí.
  2. **Zjisti zbývající kredit.** Konzole `https://console.cloud.google.com/billing`, přihlášen jako `support@portfyl.com`, vyber účet „My Billing Account“, vlevo **Credits** (nebo **Overview**). Opiš zbývající částku a datum vypršení (očekáváno 2027-01-10).
  3. **Zjisti, jestli už nemáš `min-instances` zvýšené.** Příkaz:
     ```powershell
     gcloud run services describe portfyl --region=europe-west1 --project=portfyl-prod-f6shqb --format="value(spec.template.metadata.annotations['autoscaling.knative.dev/minScale'])"
     ```
     Prázdný výstup znamená 0, tedy nic vracet nemusíš. **Ověřeno 2026-12-14: služba `portfyl` (revize `portfyl-00046-2xw`) nemá žádné `minScale`, je tedy na 0.** Jen kdyby příkaz vypsal číslo větší než 0, vrať to (viz krok 8).
  4. **Přihlas se do konzole jako `support@portfyl.com`** (Billing Account Administrator tohoto účtu) a otevři `https://console.cloud.google.com/welcome`.
  5. V horní liště stránky Welcome klikni na **Activate** (v dokumentaci: „In the toolbar of the Welcome page, click Activate“). Když tlačítko není vidět, nejsi Billing Account Administrator, nebo už účet není zkušební. Zkontroluj to v Billing, Overview.
  6. V potvrzovacím okně klikni znovu na **Activate**. Může se chtít doplnit nebo potvrdit platební karta (možná 3D Secure). Dělej to sám, kartu za tebe nikdo nezadává.
  7. **Po povýšení zkontroluj:**
     ```powershell
     gcloud billing accounts describe 01FE9A-51DB4B-1D4009
     gcloud billing budgets list --billing-account=01FE9A-51DB4B-1D4009
     curl.exe -s -o NUL -w "%{http_code}`n" https://portfyl.com/livez
     ```
     První příkaz musí ukázat `open: true`. Rozpočet musí zůstat (600 CZK, 3 prahy). `/livez` musí vrátit `200`. V konzoli Billing, Credits musí zbývat tentýž kredit jako před povýšením.
  8. **Jen pokud krok 3 ukázal číslo > 0**, vrať minimum na nulu (nová revize, bez dopadu na data):
     ```powershell
     gcloud run services update portfyl --region=europe-west1 --project=portfyl-prod-f6shqb --min-instances=0
     ```
  9. **Starý projekt a jeho fakturační účet (`portfyl-cloud-fstxby`):** tam zůstává Firebase Auth a šifrovací klíč KMS, takže jeho fakturační účet `01951C-ABDF80-E73236` musí zůstat otevřený a s funkční kartou. Čtení z `support@portfyl.com` nejde (nemá oprávnění). Přihlas se tedy do konzole jako `tom.zoubek@gmail.com`, Billing, a ověř, že účet je aktivní a že existuje rozpočet kolem 5 USD (plán uvádí „budget alert ~5 USD“ jako ještě otevřený).
- **Poznámky k rozpočtu (`deploy/cloudrun.md`, oddíl 8 „Cost guards“):** rozpočet počítá hrubé výdaje bez kreditů (`EXCLUDE_ALL_CREDITS`). E-mail „50 % z 600 CZK“ tedy neznamená, že platíš, dokud kredit pokrývá útratu. Po 2027-01-10 už platí karta; plán odhaduje jednociferné USD měsíčně (neověřený odhad, ověř z prvního reportu po povýšení). E-maily chodí správcům fakturačního účtu (pravidlo `notificationsRule` je prázdné, tedy výchozí chování).
- **Má vyjít:** účet už není „Free Trial“, služba i Scheduler jedou dál, kredit i rozpočet jsou zachované, `min-instances` je 0.
- **UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14** (https://docs.cloud.google.com/free/docs/free-cloud-features, část „Upgrade to a Paid billing account“).
- **Stav:**

---

### A2. Vytvořit 2 chybějící alert policies (CHECK.md 7.5)

- **Proč:** Policy hlídají zaseknuté předplatné („billing sync quarantined“) a odmítnutý Stripe webhook („Stripe webhook rejected“). Bez nich bys o rozbitých platbách nevěděl. Podle roadmapy je nutné je mít před `PORTFYL_BILLING_ENABLED=1`.
- **Zjištěný stav (read-only, 2026-12-14):** v projektu existuje 6 policies: „Portfyl repeated HTTP server errors“, „Portfyl consistency check mismatch“, „Portfyl unavailable or dependency degraded“, „Portfyl scheduler execution error“, „T212 history import blocked“, „Portfyl consistency check failed“. **Chybí:** „Portfyl billing sync quarantined“ a „Stripe webhook rejected“. Kanál „Portfyl operator e-mail“ existuje a je zapnutý (`projects/portfyl-prod-f6shqb/notificationChannels/6042296660533205808`).
- **Pozor před druhou policy:** „Stripe webhook rejected“ se spustí na každou odpověď 4xx/5xx na `/api/billing/webhook`. Dokud je billing vypnutý, produkce na webhook odpovídá 503 (CHECK.md 6.5), takže by policy hned po vytvoření začala posílat e-maily (nejvýš jeden za 5 minut). Nejdřív rozhodni a proveď CHECK.md 6.5 (vypnout sandbox endpoint ve Stripe do spuštění plateb) a policy „Stripe webhook rejected“ vytvoř až potom, nejpozději před zapnutím plateb. Policy „billing sync quarantined“ můžeš vytvořit hned.
- **Postup:** (spouštěj z kořene repozitáře `C:\Users\tomzo\claude\ptf\portfyl`)
  1. Zjisti jméno kanálu a ověř, co ještě chybí:
     ```powershell
     $env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"
     $P = "portfyl-prod-f6shqb"
     $channel = gcloud alpha monitoring channels list --project=$P --filter='displayName="Portfyl operator e-mail"' --format="value(name)"
     $channel
     gcloud alpha monitoring policies list --project=$P --format="table(displayName,enabled)"
     ```
     `$channel` musí vypsat `projects/portfyl-prod-f6shqb/notificationChannels/…`. Jestli příkaz `gcloud alpha` hlásí chybějící komponentu, odsouhlas její doinstalování (CHECK.md 7.5 uvádí, že se to jednou dělalo).
  2. Vytvoř jednu policy (jméno měň podle toho, kterou zakládáš). Skript z `deploy/monitoring-policies.json` vybere policy podle jména, dosadí kanál místo `__NOTIFICATION_CHANNEL__` a uloží ji do dočasného souboru bez BOM:
     ```powershell
     $name = "Portfyl billing sync quarantined"     # pak "Stripe webhook rejected"
     $all = Get-Content -Raw -Encoding UTF8 deploy\monitoring-policies.json | ConvertFrom-Json
     $p = @($all | Where-Object { $_.displayName -eq $name })
     if ($p.Count -ne 1) { throw "policy '$name' nenalezena právě jednou" }
     $p[0].notificationChannels = @($channel)
     $f = Join-Path $env:TEMP "policy-one.json"
     [System.IO.File]::WriteAllText($f, ($p[0] | ConvertTo-Json -Depth 20), (New-Object System.Text.UTF8Encoding($false)))
     gcloud alpha monitoring policies create --policy-from-file=$f --project=$P
     Remove-Item $f
     ```
     Příkaz vypíše `Created alert policy [projects/…/alertPolicies/…]`. Skript jsem nespouštěl (nic jsem v produkci nezakládal); čtení JSON jsem ověřil, soubor obsahuje 8 policies a obě hledaná jména přesně jednou.
  3. Zopakuj krok 2 pro druhou policy (až po CHECK.md 6.5, viz výše).
  4. Alternativa v konzoli: Monitoring, Alerting, Create policy, vpravo nahoře tři tečky, **Edit as JSON** (nebo přes „Create policy from JSON“), vlož obsah jedné policy a kanál nastav ručně ve složce Notifications. Skript je jednodušší a nechybuje.
  5. Ověř:
     ```powershell
     gcloud alpha monitoring policies list --project=$P --format="table(displayName,enabled)"
     ```
- **Má vyjít:** seznam má 8 policies (6 stávajících plus obě nové), všechny `enabled: True`, každá s kanálem „Portfyl operator e-mail“. V konzoli, Monitoring, Alerting, Policies, jsou obě vidět.
- **Poznámky:** zápis `\S+` v extraktoru štítků Monitoring odmítal; v souboru je už opraveno na `[^ ]+`, nic neupravuj. Test doručení e-mailu je zvlášť (e-mail z kanálu musí přijít do schránky; to jde jen otestovat v konzoli tlačítkem „Send test notification“ u kanálu v Alerting, Edit notification channels).
- **Stav:** 2026-12-17, majitel: policy „Portfyl billing sync quarantined“ vytvořena, seznam má 7 policies, všechny `enabled True`. Druhá policy „Stripe webhook rejected“ čeká na CHECK.md 6.5 (nejpozději před zapnutím plateb). Test e-mailu z kanálu zatím neproveden.

---

### A3. Ověřit Cloud Scheduler job `portfyl-billing-reconcile`

- **Proč:** Bez tohoto jobu by `/health` hlásil `billing_reconcile` jako `missing` a celkově `degraded`. Job denně sladí předplatná se Stripe.
- **Zjištěný stav (read-only, 2026-12-14): job existuje a funguje.** `portfyl-billing-reconcile`, `43 4 * * *` (UTC), `ENABLED`, poslední pokus 2026-12-14 04:43 UTC, cíl `https://portfyl-812512242326.europe-west1.run.app/internal/jobs/billing_reconcile`. V logu Cloud Run tři poslední běhy `POST /internal/jobs/billing_reconcile` vrátily 200 (2026-12-12, 13, 14, vždy 04:43). Scheduler celkem má 9 jobů, všechny ENABLED. Vytvářet nic nemusíš.
- **Postup (jen ověření, `/health` je za Cloudflare Access):**
  1. Příkaz pro znovuověření stavu:
     ```powershell
     $env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"
     gcloud scheduler jobs describe portfyl-billing-reconcile --location=europe-west1 --project=portfyl-prod-f6shqb --format="yaml(state,schedule,lastAttemptTime,httpTarget.uri)"
     gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="portfyl" AND httpRequest.requestUrl:"/internal/jobs/billing_reconcile"' --project=portfyl-prod-f6shqb --limit=3 --freshness=3d --format="table(timestamp,httpRequest.status)"
     ```
  2. Otevři v prohlížeči `https://app.portfyl.com/health`. Cloudflare Access tě požádá o přihlášení (stejné jako při práci s aplikací). Anonymně (curl) vrací `/health` jen 302 na přihlášení, proto to nejde ověřit příkazem.
  3. V JSONu najdi `checks.scheduler.jobs.billing_reconcile`.
- **Kdyby job chyběl (nyní nechybí), vytvoř ho (oddíl 9 v `deploy/cloudrun.md`):**
  ```powershell
  gcloud scheduler jobs create http portfyl-billing-reconcile --project=portfyl-prod-f6shqb --location=europe-west1 --schedule="43 4 * * *" --uri="https://portfyl-812512242326.europe-west1.run.app/internal/jobs/billing_reconcile" --http-method=POST --oidc-service-account-email="portfyl-scheduler@portfyl-prod-f6shqb.iam.gserviceaccount.com" --oidc-token-audience="https://portfyl-812512242326.europe-west1.run.app" --max-retry-attempts=3 --min-backoff=30s --max-backoff=300s
  gcloud scheduler jobs run portfyl-billing-reconcile --location=europe-west1 --project=portfyl-prod-f6shqb
  ```
- **Má vyjít:** `"status": "ok"` nahoře, `checks.scheduler.status` je `ok`, `billing_reconcile` má `status: ok` a `last_success_at` z posledních 26 hodin (limit v kódu `_JOB_MAX_AGES`). Žádný job nesmí být `missing` ani `stale`.
- **Stav:** 2026-12-17, majitel (`/health` v prohlížeči) a Claude (gcloud, read-only): OK. Nahoře `status: ok`, `scheduler.status: ok`, `billing_reconcile` `ok`, `last_success_at` 2026-12-17T04:43:02Z; žádný job není `missing` ani `stale`. Scheduler job ENABLED, 15. až 17. 12. vždy 200. Providers: `stripe: disabled` (billing vypnutý, správně), `brevo` zatím `unknown` (žádný e-mail od posledního startu instance).

---

### A4. Neon: deletion protection, zálohy mimo Neon, PITR okno, retence ≤ 7 dní

- **Proč:** Zásady ochrany osobních údajů (čl. 6), podmínky i dialog mazání účtu slibují, že smazaná data zmizí ze záloh nejpozději do 7 dnů. Zároveň nesmí jedna chyba nebo omylem kliknutý „Delete project“ smazat databázi.
- **Zjištěný stav (2026-12-14):**
  - PITR okno: runbook (`docs/operations/neon-backup-restore.md`) uvádí 6 hodin, potvrzeno majitelem 2026-12-06. Podle dokumentace Neonu je u Free plánu okno pevně 6 hodin, u Launch max. 7 dní (výchozí 1 den), u Scale max. 30 dní (výchozí 1 den). 6 hodin splňuje „≤ 7 dní“. Aktuální hodnotu v konzoli jsem neviděl.
  - Deletion protection: dokumentace Neonu (ověřeno z dokumentace ke dni 2026-12-14) **žádnou ochranu proti smazání celého projektu nepopisuje**. Nejbližší prvky: ochrana větve („Protect branch“, Settings, General) a to, že smazaný projekt jde obnovit do 7 dnů. Takže dnes není co „zapnout“, jen to ověř a zapiš.
  - Zálohy mimo Neon: **neexistují.** V projektu nejsou žádné buckety kromě Cloud Build logů a běží jen Cloud Run Joby `portfyl-beta-admin`, `portfyl-migrate`, `portfyl-money-numeric`. Plán (roadmapa, položky 38 až 40) s denním `pg_dump` do GCS bucketu s retencí nejvýše 7 dní **není postavený**. Není tedy co v konzoli nastavit, jde o rozhodnutí, viz krok 6.
  - Lokální `.env`: v kořeni repozitáře je `.env` a jeden řádek v něm obsahuje `neon.tech`. Roadmapa (položka 38) chce produkční URL z lokálního `.env` úplně odstranit.
- **Postup:**
  1. Otevři `https://console.neon.tech`, vyber projekt Portfyl.
  2. Vlevo **Settings**, záložka **Postgres**, sekce **History window**: opiš hodnotu (očekáváno 6 hodin). Neměň ji, jen ji přečti. Kdybys někdy přešel na placený plán, nastav ji ručně na nejvýš 7 dní a ulož tlačítkem **Save**, platí pro všechny větve.
  3. Settings, záložka **General**: zkontroluj, jestli je produkční větev (`main`) označená jako **Protected**. Pokud ne a volba existuje v tvém plánu, zapni ji. Poznamenej si, že celý projekt chránit nejde.
  4. Billing / Usage: opiš název plánu (Free, Launch, Scale) a datum začátku nového období (to zároveň odpoví na „kdy se resetuje kvóta“ z A6).
  5. V PowerShellu v kořeni repozitáře zkontroluj `.env`, aniž by se vypsala hodnota:
     ```powershell
     Select-String -Path .env -Pattern 'neon.tech' | ForEach-Object { "řádek $($_.LineNumber): klíč = $(($_.Line -split '=')[0])" }
     ```
     Jestli je to produkční připojovací řetězec (poznáš podle jména databáze v konzoli Neon), smaž ten řádek ze souboru `.env` (soubor se necommituje, jde jen o tvůj PC). Lokální vývoj má mít jen lokální PostgreSQL.
  6. **Rozhodnutí o zálohách mimo Neon (nutí tě rozhodnout roadmapa, položka 40):** buď přijmeš, že jediná záloha je Neon PITR 6 h (pak to řekni Claudovi a v roadmapě se položka uzavře jako „nahrazeno“), nebo požádej Claudea, ať postaví denní `pg_dump` do bucketu s retencí ≤ 7 dní (včetně kopie `erasure_records`, viz roadmapa 39 a plán `2026-12-06-portfyl-erasure-backups.md`).
- **Má vyjít:** History window ≤ 7 dní (dnes 6 h), plán a datum resetu opsané, produkční větev chráněná (pokud nabídka existuje), v `.env` žádná produkční URL, a zapsané rozhodnutí o zálohách mimo Neon.
- **UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14** (https://neon.com/docs/postgres/backup-restore/history-window, https://neon.com/docs/manage/projects).
- **Do Stav zapiš:** datum, plán Neonu, hodnotu History window, zda je větev `main` protected, zda mimo Neon existuje záloha, a že `.env` neobsahuje produkční URL. Zároveň odškrtni retenci v CHECK.md 9.12 (krok 2).
- **Stav:** 2026-12-17, majitel a Claude: HOTOVO. Plán Neonu Free; History window 6 hodin (≤ 7 dní splněno); větev `main` není Protected a volba je šedá (Protected branches jsou až od plánu Launch), celý projekt chránit nejde; reset kvóty Neon nepíše, přehled projektů ukazuje „Usage since Dec 1, 2026“, reset tedy zřejmě 1. 1. 2027 (odvozeno). Lokální `.env` neobsahuje `neon.tech`. Záloha mimo Neon neexistuje; rozhodnutí majitele: pro betu stačí Neon PITR 6 h, kopie mimo Neon (denní `pg_dump`, retence ≤ 7 dní) před veřejným spuštěním, vedeno jako CHECK.md 7.11. Poznámka: odkaz „CHECK.md 9.12 (krok 2)“ výše je zastaralý, 9.12 je dnes SEO stránka.

---

### A5. Sentry: založit projekt a nastavit `SENTRY_DSN` na Cloud Run (CHECK.md 6.4)

- **Proč:** Bez `SENTRY_DSN` je hlášení chyb backendu vypnuté (`backend/error_monitoring.py` je bez něj no-op). Neošetřené výjimky v produkci pak nikdo neuvidí. Ověřeno 2026-12-14 (read-only): služba `portfyl` proměnnou `SENTRY_DSN` nemá.
- **Jak backend DSN čte:** pouze z proměnné prostředí `SENTRY_DSN` při startu (`configure_sentry(environment="cloud")` v `backend/main.py`). Prostředí je tedy `cloud`, Sentry nedostává těla požadavků ani osobní údaje (`send_default_pii=False`, `max_request_body_size="never"`) a texty chyb se čistí přes `redact()`. DSN není heslo (jen označuje, kam posílat), ale runbook doporučuje raději tajný obsah v Secret Manageru, tak to uděláme tak. Služba už jiná tajemství bere ze Secret Manageru (např. `portfyl-brevo-api-key`), běží pod účtem `portfyl-runtime@portfyl-prod-f6shqb.iam.gserviceaccount.com`.
- **Postup:**
  1. Na `https://sentry.io` se přihlas (nebo založ účet) a vytvoř projekt: **Projects, Create Project**, platforma **FastAPI** (nebo Python), název např. `portfyl-backend`.
  2. Zkopíruj DSN: **Settings, Projects, portfyl-backend, Client Keys (DSN)**. Vypadá jako `https://…@…ingest.sentry.io/…`. Nikam ho nevkládej do chatu ani do souboru v repozitáři.
  3. Ulož DSN do Secret Manageru v konzoli (CLI na Windows poškozuje konce řádků, plán GCP migrace to u tajemství výslovně zakazuje): `https://console.cloud.google.com/security/secret-manager?project=portfyl-prod-f6shqb`, **Create secret**, Name `portfyl-sentry-dsn`, Secret value: vlož DSN (jedna řádka, bez mezer), ostatní nech výchozí, **Create secret**.
  4. Dej běhovému účtu právo číst tajemství:
     ```powershell
     $env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"
     gcloud secrets add-iam-policy-binding portfyl-sentry-dsn --project=portfyl-prod-f6shqb --member="serviceAccount:portfyl-runtime@portfyl-prod-f6shqb.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
     ```
  5. Nastav službě, aby proměnnou brala z tajemství (nové nasazení revize bez změny kódu a bez migrace; ostatní proměnné zůstanou, protože se používá `--update-secrets`, ne `--set-secrets`):
     ```powershell
     gcloud run services update portfyl --region=europe-west1 --project=portfyl-prod-f6shqb --update-secrets=SENTRY_DSN=portfyl-sentry-dsn:latest
     ```
  6. Ověř, že se proměnná přidala (výpis neukáže hodnotu, jen název tajemství) a že revize naběhla:
     ```powershell
     gcloud run services describe portfyl --region=europe-west1 --project=portfyl-prod-f6shqb --format="value(status.latestReadyRevisionName)"
     curl.exe -s -o NUL -w "%{http_code}`n" https://portfyl.com/livez
     ```
     `/livez` musí dát `200`. Prohlédni v konzoli Cloud Run, Revisions, nová revize, Logs, že nejsou chyby při startu.
  7. **Zkušební událost.**
     - a) Ověření samotného DSN z PC (z `backend\` s aktivním venv, kde je `sentry_sdk`; DSN se vloží až na výzvu a nikde se nevypíše):
       ```powershell
       $env:SENTRY_DSN = Read-Host "Vlož DSN"
       python -c "import os,sentry_sdk; sentry_sdk.init(dsn=os.environ['SENTRY_DSN'], environment='cloud-test'); sentry_sdk.capture_message('Portfyl Sentry test'); sentry_sdk.flush(5)"
       Remove-Item Env:SENTRY_DSN
       ```
       V projektu Sentry, **Issues**, se do minuty objeví „Portfyl Sentry test“ s prostředím `cloud-test`.
     - b) Důkaz z produkce: aplikace nemá žádnou ladicí adresu, která by schválně vrátila 500 (v kódu jsem žádnou nenašel), takže zkušební chybu na živé službě bez změny kódu vyvolat neumím. Důkaz z produkce tedy přijde s první skutečnou neošetřenou výjimkou nebo chybou na úrovni ERROR (SDK ji pošle automaticky). Chceš-li důkaz hned, požádej Claudea o malou zabezpečenou testovací adresu pro správce, nebo ho nech přidat „Sentry test event“ do operátorského panelu.
- **Má vyjít:** v Sentry se objeví událost s prostředím `cloud`, bez těl požadavků a bez osobních údajů; do té doby aspoň test 7a prošel a `/livez` je 200.
- **Poznámka:** frontendové hlášení chyb je samostatné (`VITE_SENTRY_DSN` se zapéká do buildu, runtime proměnná na Cloud Run nepomůže, `deploy/cloudrun.md`). Zatím ho nezapínej.
- **UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14** (https://docs.sentry.io/platforms/python/integrations/fastapi/; cestu „Client Keys“ jsem v dokumentaci nepotvrdil, jde o zavedený postup Sentry).
- **Stav:** 2026-12-17, majitel a Claude: nastaveno. Projekt `portfyl-backend` v Sentry (EU, jen Error monitoring), tajemství `portfyl-sentry-dsn`, služba `portfyl` revize `portfyl-00048-ckr` bere `SENTRY_DSN` z tajemství, `/livez` 200. Zkušební událost (`cloud-test`) Sentry přijal. V Issues se zobrazila (potvrzeno). Zbývá jen důkaz s prostředím `cloud` z ostré služby při první skutečné chybě (CHECK.md 6.4).

---

### A6. Projít čísla UNVERIFIED v `docs/operations/free-tier-limits.md`

- **Proč:** Dokument pro každou službu uvádí limit zdarma, ale několik čísel není ověřených. Chceš vědět, kdy služba dojde, dřív než přestane fungovat.
- **Postup:** otevři každou konzoli, opiš číslo a datum, a pak řekni Claudovi, ať změní buňku v tabulce z UNVERIFIED na „vendor console (datum)“. Kde se které číslo zjistí:
  1. **Brevo, denní limit 300 e-mailů a měsíční strop:** `https://app.brevo.com`, vpravo nahoře jméno účtu, **Plans** (nebo Subscription): tvůj plán a limity. Skutečné využití: Transactional, Logs / Statistics. Zapiš i to, jaký HTTP kód Brevo vrací po vyčerpání (v konzoli to nebývá, hledej v dokumentaci Brevo nebo to přiznej jako neznámé).
  2. **Firebase Authentication, MAU a plán:** `https://console.firebase.google.com`, projekt `portfyl-cloud-fstxby`, vlevo nahoře ozubené kolo, **Usage and billing**: plán Spark, nebo Blaze. Authentication, Settings (nebo Usage): jestli je projekt povýšený na Identity Platform. V Google Cloud, projekt `portfyl-cloud-fstxby`, **Identity Platform**, jsou vidět limity MAU (bezplatná hladina). Podmínkou: přihlášení jako `tom.zoubek@gmail.com` nebo `support@portfyl.com` (obě mají Owner).
  3. **Sentry, období resetu a zda je produkční DSN nastavené:** po A5 platí, že DSN nastavené je. Reset a limity: Sentry, **Settings, Subscription** a **Stats**. Frontend `VITE_SENTRY_DSN`: v produkčním balíčku otevři `https://portfyl.com`, DevTools (F12), záložka Network, filtr `sentry`; žádný požadavek na `ingest.sentry.io` znamená, že frontend DSN nemá. (Čtení hlavního JS balíčku z 2026-12-14 žádný odkaz na `ingest.sentry.io` neukázalo; lazy části jsem neprohlížel.)
  4. **PostHog, zda živý balíček klíč nemá:** DevTools, Network, filtr `posthog`. Bez požadavků na `eu.i.posthog.com` je klíč stále zadržen (očekáváno, `deploy/cloudrun.md`). Hlavní JS balíček z 2026-12-14 odkaz na `eu.i.posthog.com` neobsahuje (lazy části jsem neprohlížel). Využití: PostHog, Billing / Usage.
  5. **Neon, strop úložiště a den resetu výpočtu:** konzole Neon, Billing / Usage (viz A4, krok 4): úložiště vedle limitu (dokumentace: 1 GB na projekt na Free) a datum začátku dalšího období. Dokumenty se rozcházejí v datu starého výpadku (2026-10-19 nebo 2026-10-27), to je jen historická nejasnost a nemusíš ji řešit.
  6. **Cloud Run a zbývající kredit:** Google Cloud, Billing, **Credits** (zbývající částka a konec 2027-01-10) a **Reports** (spotřeba). Bezplatná hladina Cloud Run: `https://cloud.google.com/run/pricing`, oddíl Free tier (stránka dokumentu uvádí odhad 2 M požadavků, 180 000 vCPU-s, 360 000 GiB-s měsíčně; ověř tam).
  7. **Cloudflare Turnstile, limity:** Cloudflare dashboard, **Turnstile**, vlastní widget, a dokumentace `https://developers.cloudflare.com/turnstile/` (stránka o plánech/limitech). Opiš limit počtu widgetů a ověření na Free plánu.
- **Má vyjít:** u každé služby je v dokumentu konkrétní číslo, datum a odkud je. Mazání řádků „Things I could not verify“ udělá Claude podle tvých čísel.
- **Stav:** 2026-12-17, majitel a Claude: HOTOVO, zapsáno do `docs/operations/free-tier-limits.md`. Brevo: Free, 300 e-mailů za den, měsíční strop v konzoli není, 14 e-mailů za 10. 11. až 17. 12. Firebase: Blaze, 5 uživatelů, bez Identity Platform, napojený na starý fakturační účet `01951C-ABDF80-E73236` (Active, 1 Kč za 30 dní). Sentry: Developer, 5 000 chyb měsíčně, období od 17. dne, Business trial do 31. 12. Frontend bez Sentry i PostHog požadavků. Neon: Free, History window 6 h, období od 1. dne. Google Cloud: kredit 6 313,64 Kč, končí kolem 10. 1. 2027. Turnstile: widget „Portfyl sign-up“, Managed, 1 hostname, limity Free plánu v konzoli nejsou (zůstávají UNVERIFIED). Nezjištěno: HTTP kód Brevo po vyčerpání limitu, bezplatná hladina Cloud Run.

---

### A7. Hlavičky po nasazení a zákaz `/docs`, `/openapi.json` (CHECK.md, roadmapa W1)

- **Proč:** Veřejný web musí posílat bezpečnostní hlavičky (HSTS, X-Frame-Options, Permissions-Policy) a cloud nesmí vystavit dokumentaci API, která popisuje všechny cesty.
- **Postup:**
  1. Hlavičky úvodní stránky:
     ```powershell
     curl.exe -sI https://portfyl.com/ | Select-String -Pattern "HTTP/|strict-transport|x-frame|permissions-policy|x-content-type|referrer-policy|content-security"
     ```
  2. Zkouška, že `/docs` a `/openapi.json` nejsou anonymně dostupné:
     ```powershell
     foreach ($p in "/docs","/redoc","/openapi.json","/neexistuje-xyz") { "$p -> " + (curl.exe -s -o NUL -w "%{http_code}" "https://portfyl.com$p") }
     ```
  3. **Důkaz, že cloud dokumentaci opravdu nemá (po přihlášení):** apex `portfyl.com` a `app.portfyl.com` jsou na těchto cestách za Cloudflare Access, anonymně dostaneš `302` na přihlášení, a to ještě o aplikaci nic neříká. V prohlížeči se přihlas přes Access (otevři `https://app.portfyl.com/`), pak v DevTools Console spusť:
     ```javascript
     for (const p of ["/docs","/redoc","/openapi.json"]) { const r = await fetch(p); console.log(p, r.status, r.headers.get("content-type")) }
     ```
- **Očekávaný výstup a stav, který jsem naměřil 2026-12-14:**
  - Krok 1: `HTTP/1.1 200 OK`, `Strict-Transport-Security: max-age=31536000; includeSubDomains` (je tam, posílá ho backend, ne Cloudflare), `x-frame-options: DENY`, `permissions-policy: camera=(), microphone=(), geolocation=(), usb=()`, `x-content-type-options: nosniff`, `referrer-policy: strict-origin-when-cross-origin`, `content-security-policy: …` (s `frame-ancestors 'none'`). **Vše sedí.** (CHECK.md 9.3 z 2026-12-11 říkalo „HSTS zatím vypnuté“ jen u nastavení v Cloudflare; dnes ji posílá aplikace sama a Cloudflare ji nepřidává.)
  - Krok 2: `/docs -> 302`, `/redoc -> 302`, `/openapi.json -> 302` (přesměrování na `portfyl.cloudflareaccess.com`, tedy anonymně nedostupné, to je správně), `/neexistuje-xyz -> 404`. `/livez -> 200`, `/health` a `/api/*` jdou na 302.
  - Krok 3 (**já jsem ho nemohl provést, vyžaduje přihlášení**): v kódu je u cloudu `docs_url=None, redoc_url=None, openapi_url=None` (`backend/main.py`), takže všechny tři cesty mají po přihlášení vrátit `404` s `content-type: text/html` (aplikace vrací svůj „stránka nenalezena“), **ne** `200` s JSON schématem ani Swagger UI. Kdyby některá cesta vrátila `200` a `application/json`, je to chyba, řekni to Claudovi.
- **Má vyjít:** všechny čtyři hlavičky z kroku 1 na místě, anonymně `302`/`404` (ne `200`), po přihlášení `404` HTML u `/docs`, `/redoc`, `/openapi.json`.
- **Stav:** 2026-12-17, Claude (anonymní curl i přihlášená relace majitele v Chrome, jen čtení): HOTOVO. Krok 1: `HTTP/1.1 200`, HSTS `max-age=31536000; includeSubDomains`, CSP, `permissions-policy`, `referrer-policy`, `x-content-type-options: nosniff`, `x-frame-options: DENY` na místě. Krok 2 anonymně: `/docs`, `/redoc`, `/openapi.json` 302 (Cloudflare Access), `/neexistuje-xyz` 404, `/livez` 200. Krok 3 po přihlášení na `app.portfyl.com`: `/docs`, `/redoc`, `/openapi.json` vrací 404 `text/html`, ne JSON schéma ani Swagger.

---

### A8. Jak nasadit příště (jen odkaz, teď se nic nenasazuje)

- **Proč:** Produkce běží na revizi `portfyl-00046-2xw` (main `cf2f501`), migrace i služba jsou nasazené. Až se bude nasazovat znovu, postup je v `deploy/cloudrun.md`, oddíl **„Routine redeploy (current production layout)“**.
- **Postup (stručně, podrobnosti jsou v tom oddíle, kopíruj z něj):**
  1. V každém novém okně PowerShellu nejdřív `$env:CLOUDSDK_ACTIVE_CONFIG_NAME = "newgcp"` (proměnná jen pro toto okno). Nikdy `gcloud config configurations activate`.
  2. Postup je: build z čistého `git archive` větve `main` (Cloud Build, build args z `frontend/.env.local`), **potom migrační Job** (`deploy\run-migrations.ps1`, musí skončit kódem 0), **teprve potom** `gcloud run deploy portfyl --image <digest>`. Nikdy neměň pořadí, migrace jde před službou.
  3. **Skript `deploy\run-migrations.ps1` nikdy nespouštěj s přesměrováním `*>&1`.** gcloud píše průběh na chybový výstup a PowerShell ho pak bere jako chybu, takže migrační skript spadne, i když migrace dopadla dobře.
  4. Po nasazení: zkontroluj přihlášením na `app.portfyl.com` a v logu nové revize v Cloud Run. Anonymní `curl` na `run.app` URL vrací 403 bez edge tokenu a na `app.portfyl.com` 302, to není chyba.
  5. Po každé změně v `backend\alembic\versions\` musí `EXPECTED_ALEMBIC_HEAD` v `backend\database.py` odpovídat poslední revizi (jinak start služby selže).
- **Má vyjít:** build i migrace skončí bez chyby, nová revize je Ready, `/livez` 200, přihlášení funguje.
- **Poznámka:** příkaz s `*>&1` zapsán podle tvého pokynu; v repozitáři tuhle výslovnou poznámku nenajdeš, doplň ji do oddílu „Routine redeploy“ (řekni Claudovi).
- **Stav:**

---

## Část B: věci, které děláš na PC (Stripe, GitHub, Cloudflare, Search Console, soubory)

Stav ověřen v repu a (jen čtením) v GitHubu a Google Cloudu ke dni 2026-12-14. Čísla B1 až B12 odpovídají pořadí, v jakém jsi je zadal; tady je pořadí podle naléhavosti:

1. **B1, B2, B11** blokují zapnutí plateb a veřejnou registraci (Stripe klíč, snímek účtenky, identita provozovatele a právník). Na právníka se čeká nejdéle, proto B11 začni hned.
2. **B6 a B3** jsou krátké (10 až 60 minut) a nic nestojí: branch protection na GitHubu a registrace do vyhledávačů (indexace trvá dny, tak ať běží).
3. **B7 a B8** udělej před veřejnou registrací: Brevo placený tarif a kontrola, že beta pozvánky sedí s Cloudflare Access.
4. **B4, B5, B9** jsou ověření se skutečnými soubory a účty (Trading 212, ostatní brokeři, změna hesla a e-mailu).
5. **B10 a B12** můžou počkat: PostHog je v produkci schválně vypnutý a screenshoty pro landing čekají na rozhodnutí o tržních datech.

Obecná pravidla pro všechny položky: žádný klíč, heslo ani token nikdy nepiš do chatu s Claudem ani do souboru v repu; kde se píše „vlož do“, myslí se Secret Manager nebo okno s heslem. Kde UI jen předpokládám z dokumentace, je to u kroku napsáno.

---

### B1. Stripe restricted klíč: oprávnění (CHECK.md 1.2)

- **Proč:** bez oprávnění **Refunds Write** nefunguje odstoupení od smlouvy ani smazání účtu ve lhůtě 14 dnů (aplikace vrátí chybu 503 `subscription_refund_failed`). Aktuální stav (ověřeno 2026-12-13 a znovu 2026-12-14): **sandbox klíč** `portfyl-stripe-secret-key-sandbox` už má všech 8 oprávnění a refundy v sandboxu fungují. **Ostrý klíč zatím neexistuje**: v Secret Manageru projektu `portfyl-prod-f6shqb` jsou jen `portfyl-stripe-secret-key-sandbox` a `portfyl-stripe-webhook-secret-sandbox`, tajné klíče `portfyl-stripe-secret-key` a `portfyl-stripe-webhook-secret` (jména z `deploy/cloudrun.md`, oddíl Stripe Managed Payments) se ještě nezaložily. Produkční služba dnes používá jako `STRIPE_SECRET_KEY` právě sandbox klíč; platby jsou vypnuté (`PORTFYL_BILLING_ENABLED=0`).
- **Upozornění:** v `deploy/cloudrun.md` (krok 1 oddílu o Stripe) je seznam oprávnění neúplný (chybí Subscriptions Write, Invoices Read, Invoice payments Read, Refunds Write). Platí seznam z CHECK.md 1.2 níže. Claudovi můžeš říct, ať `cloudrun.md` opraví.
- **Postup (ostrý klíč):**
  1. Otevři https://dashboard.stripe.com a přihlas se do účtu Portfyl. Vlevo nahoře ověř, že jsi v **ostrém režimu** (ne Sandbox „Portfyl sandbox“). UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14: klíče jsou pod **Developers → API keys** (v novějším rozhraní „Workbench“ → záložka **API keys**).
  2. Klikni **Create restricted key** (Vytvořit omezený klíč). Název: `portfyl-backend-live`. Když tě Stripe zeptá, k čemu klíč slouží, vyber „Building your own integration“ (nebo „Jiné“).
  3. Nastav oprávnění přesně takto, všechno ostatní nech na **None**:
     - Customers: **Write**
     - Checkout Sessions: **Write**
     - Customer portal: **Write**
     - Subscriptions: **Write**
     - Subscription schedules: **Write**
     - Invoices: **Read**
     - Invoice payments: **Read**
     - Refunds: **Write**
     (Stripe vyžaduje mít Prices a Products aspoň Read, pokud je kód čte; `deploy/cloudrun.md` je uvádí u klíče. Pokud po prvním pokusu hlásí 403 u `prices` nebo `products`, přidej Read a napiš to Claudovi.)
  4. Klikni **Create key**. Klíč (`rk_live_…`) se ukáže **jen jednou**. Nekopíruj ho do chatu, poznámek ani e-mailu.
  5. Otevři PowerShell a ulož ho přímo do Secret Manageru (příkazy jsou z `deploy/cloudrun.md`; `--configuration=newgcp` je pojmenovaná konfigurace gcloud pro produkční projekt):
     ```powershell
     gcloud secrets create portfyl-stripe-secret-key --replication-policy=automatic --configuration=newgcp --project=portfyl-prod-f6shqb
     gcloud secrets versions add portfyl-stripe-secret-key --data-file=- --configuration=newgcp --project=portfyl-prod-f6shqb
     ```
     U druhého příkazu vlož klíč (pravé tlačítko myši), stiskni Enter, potom **Ctrl+Z** a znovu Enter. Potom vymaž schránku: `Set-Clipboard $null`.
  6. Služba `portfyl-runtime` musí klíč číst: `gcloud secrets add-iam-policy-binding portfyl-stripe-secret-key --member="serviceAccount:portfyl-runtime@portfyl-prod-f6shqb.iam.gserviceaccount.com" --role="roles/secretmanager.secretAccessor" --configuration=newgcp --project=portfyl-prod-f6shqb`
  7. **Zkouška čtením** (klíč se nikam nevypisuje; PowerShell):
     ```powershell
     $k = gcloud secrets versions access latest --secret=portfyl-stripe-secret-key --configuration=newgcp --project=portfyl-prod-f6shqb
     foreach ($p in "customers","checkout/sessions","subscriptions","subscription_schedules","invoices","invoice_payments","refunds") {
       "$p " + (curl.exe -s -o NUL -w "%{http_code}" -u "${k}:" "https://api.stripe.com/v1/$p?limit=1")
     }
     Remove-Variable k
     ```
  8. Zápisová oprávnění (hlavně Refunds Write) se čtením neověří. Ověří je až opakování položek v CHECK.md. Tajný klíč webhooku (`portfyl-stripe-webhook-secret`) a přepnutí služby na ostré klíče řeší CHECK.md 6.3, ne tahle položka.
  9. **Napiš Claudovi tuhle větu:** `Ostrý klíč má oprávnění a je v Secret Manageru jako portfyl-stripe-secret-key. Zopakuj 3.1, 3.2, 3.5 až 3.8 a 8.4.` (Opakování běží v sandboxu; ostrý klíč se do produkce přepne až při zapnutí plateb, CHECK.md 6.3, a to jen s tvým schválením.)
- **Má vyjít:** v kroku 7 všech sedm řádků končí `200` (ne `403`). Stránku **Developers → API keys** ukazuje klíč `portfyl-backend-live` s 8 oprávněními.
- **Stav:** 2026-12-17, majitel a Claude: ostrý klíč `portfyl-backend-live` vytvořen (ostrý režim je aktivní, účet ověřen), uložen do Secret Manageru jako `portfyl-stripe-secret-key` (konzolí), `portfyl-runtime` má čtení, zkouška čtením prošla (200, žádné 403). Zápis (Refunds Write) se ověří až při přepnutí na ostrý klíč (CHECK.md 1.2 a 6.3). Přibyla položka CHECK.md 1.3 (Customer Portal v ostrém režimu). Seznam oprávnění v `deploy/cloudrun.md` opraven.

---

### B2. Stripe checkout v test režimu: snímek účtenky a text tlačítka (plán legal-update-2: A4, B16; CHECK.md 2.2 a 2.5)

- **Proč:** (a) tlačítko, kterým zákazník platí, musí jasně říkat, že objednávka zavazuje k platbě (čl. 8 odst. 2 směrnice 2011/83); checkout je od Stripe/Link, ne náš kód. (b) Potvrzení smlouvy (e-mail A4) a účtenka od Link nesmí být v rozporu; právník se ptá, co účtenka obsahuje.
- **Stav v repu:** text tlačítka je **hotový** (CHECK.md 2.2 odškrtnuté 2026-12-13): v sandboxu zní „Zaplatit a předplatit“, snímky jsou v `docs/compliance/2026-12-13-stripe-test/2-2-checkout-top.jpg` a `2-2-checkout-button.jpg`. **Chybí** snímek účtenky (CHECK.md 2.5) a ověření tlačítka v **ostrém** checkoutu při první skutečné objednávce.
- **Postup:**
  1. Na PC spusť lokální cloud edici proti Stripe sandboxu podle CHECK.md 1.1 (Docker Desktop, migrovaná lokální PostgreSQL, backend s `PORTFYL_EDITION=cloud` a `PORTFYL_BILLING_ENABLED=1`, `stripe listen`, frontend `npx vite --mode edition-cloud`). Je to na půl hodiny; můžeš také říct Claudovi „připrav lokální cloud edici pro Stripe test“ a on to nastaví.
  2. Na http://localhost:5173 se přihlas testovacím účtem, otevři **Tarify**, zaškrtni políčko „Chci, aby předplatné začalo ihned po zaplacení…“ a klikni na „Objednat s povinností platby“.
  3. V checkoutu zaplať testovací kartou `4242 4242 4242 4242`, libovolné datum v budoucnu (např. 12/30), libovolné CVC (123), libovolné PSČ. Link v sandboxu: kód pro ověření `000000`. (Další testovací karty: https://docs.stripe.com/testing.)
  4. **Snímek tlačítka:** ještě před kliknutím na „Zaplatit“ udělej snímek celé stránky checkoutu (Windows: Win+Shift+S, oblast, nebo v prohlížeči Ctrl+Shift+P → „Capture full size screenshot“). Zapiš **přesný** text tlačítka v češtině i v angličtině (přepni jazyk prohlížeče nebo checkoutu).
  5. **Účtenka:** po platbě otevři Stripe Dashboard v sandboxu → **Payments** → klikni na platbu → u platby najdi odkaz **View receipt** (nebo „Send receipt“, pak ji pošli sobě; v test režimu Stripe účtenky samo zpravidla neposílá). UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14. U Managed Payments může být účtenka od Link v e-mailu, který přijde zákazníkovi; zkontroluj schránku použitou při platbě.
  6. Snímky ulož do `docs/compliance/2026-12-13-stripe-test/` (nebo nové složky `docs/compliance/<datum>-stripe-test/`) pod názvy `2-5-uctenka-<datum>.png` a `2-2-tlacitko-<datum>.png`.
  7. Na účtence musí být vidět: **prodávající** (název subjektu Link / Stripe), **celková částka včetně DPH** (5,99 EUR u Investora), **rozpis DPH**, datum, název služby, měsíční obnovování a jak se zruší. Zakryj své osobní údaje (e-mail, poslední čtyři číslice karty, adresu), než snímek někomu ukážeš.
  8. Do CHECK.md (řádek **Stav** u 2.5) zapiš, co účtenka obsahuje (nebo řekni Claudovi, ať to zapíše).
  9. Až se poprvé zaplatí **ostrou** kartou (CHECK.md 6.3), udělej totéž v ostrém režimu a zkontroluj, že text tlačítka zůstal závazný („Subscribe“ / „Zaplatit a předplatit“, ne „Pokračovat“).
- **Má vyjít:** tlačítko jasně říká, že objednávka zavazuje k platbě; účtenka ukazuje prodávajícího, částku včetně DPH a není v rozporu s potvrzovacím e-mailem. Snímky jsou v `docs/compliance/`.
- **Co napsat Claudovi:** `Snímky účtenky a tlačítka jsou v docs/compliance/<složka>. Zapiš je do CHECK.md 2.5 a do plánu legal-update-2 (needs_user).`
- **Stav:**

---

### B3. Registrace do Google Search Console, Bing Webmaster Tools a Seznam Webmasteru (CHECK.md 9.9 až 9.11)

- **Proč:** bez registrace nevíš, co vyhledávače indexují a na jaké dotazy se web zobrazuje.
- **Postup:** nepíšu znovu, návod je hotový a krok za krokem v souboru **`docs/operations/2026-12-14-seo-registrace-vyhledavacu.md`** (soubor existuje). Pořadí: S1.1 Google (doménová vlastnost, TXT záznam v Cloudflare, sitemap `https://portfyl.com/sitemap.xml`), S1.2 Bing (import z Google Search Console), S1.3 Seznam (ověřovací značka už je na webu, jen dokončit a odeslat sitemapu), S1.4 IndexNow (zatím nezapínat). Podrobné „Proč / Má vyjít“ jsou v `CHECK.md` 9.9, 9.10 a 9.11. Registruj jen `portfyl.com`, **nikdy** `app.portfyl.com`.
- **Má vyjít:** viz CHECK.md 9.9 až 9.11 (Google: sitemap ve stavu Úspěch, kolem 38 až 40 adres; Bing: web ověřený, sitemap přijatá; Seznam: ověřený, sitemap odeslaná).
- **Co napsat Claudovi (jedna věta):** `Search Console, Bing a Seznam jsou hotové, výsledky jsem zapsal do docs/operations/2026-12-XX-seo-registrace-hotovo.md; odškrtni CHECK.md 9.9 až 9.11 a v plánu SEO uzavři úkol S1.`
- **Stav:** 2026-12-17, majitel a Claude: Google a Bing hotové (`CHECK.md` 9.9, 9.10). Seznam je ověřený, zbývá zkontrolovat odeslanou sitemapu (9.11).

---

### B4. Návod na export z Trading 212 se skutečným souborem (CHECK.md 9.13)

- **Proč:** kroky v návodu `docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212.md` jsou z oficiální nápovědy, ne z účtu. Ověřovací tabulka `docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212-overeni.md` má 22 tvrzení o Trading 212, která kód nepotvrdí (například název tlačítka „Export history“ a hodnoty ve sloupci Action jako „Stop limit buy“, které parser nezná).
- **Co potřebuješ:** vlastní účet Trading 212 typu **Invest nebo ISA** (ne CFD) s aspoň jedním nákupem, prodejem, dividendou a vkladem.
- **Postup (zkrácený ověřovací seznam, plný je v souboru `…-overeni.md`):**
  1. V aplikaci Trading 212: menu (☰) → **History** → tlačítko exportu. Pořiď **snímek každého kroku** (tlačítko, dialog, výběr období, zaškrtávátka). Zapiš přesné názvy tlačítek česky i anglicky.
  2. Opiš názvy všech zaškrtávátek typů dat (orders, transactions, dividends, případně úroky) a zapni všechny.
  3. Zkus období delší než 12 měsíců; opiš případnou hlášku o limitu a udělej snímek. Pokud limit je, stáhni víc exportů po sobě jdoucích období.
  4. Stáhni soubor `.csv` a zapiš, jak a jak rychle se doručil (stažení hned, oznámení, seznam exportů).
  5. Ulož soubor **mimo repo** (např. `C:\Users\tomzo\Documents\portfyl-exporty\t212\export.csv`). V PowerShellu zjisti hlavičku a hodnoty ve sloupci Action (nic se nikam neodesílá):
     ```powershell
     $f = "C:\Users\tomzo\Documents\portfyl-exporty\t212\export.csv"
     Get-Content $f -TotalCount 1
     Import-Csv $f | Select-Object -ExpandProperty Action | Sort-Object -Unique
     ```
     Porovnej hlavičku se seznamem sloupců v `…-overeni.md` (kontrolní seznam, bod 5). Povinné jsou Action, Time (nebo Time (UTC)), Ticker, No. of shares, Price / share. Otevři soubor také v Poznámkovém bloku a zkontroluj čárky jako oddělovač a tečku jako desetinný oddělovač (bod 6).
  6. U jednoho nákupu, prodeje a dividendy ručně zkontroluj, jak sedí Total (v měně účtu? po srážkové dani? čas ve Time v UTC?). Odpovědi (a) až (g) jsou v bodě 8 souboru `…-overeni.md`.
  7. **Anonymizace, než soubor kdo uvidí** (viz B5, obecný postup): v Poznámkovém bloku projdi sloupce **Notes**, **Merchant name** a **Merchant category** (údaje z platebních karet) a smaž nebo přepiš je. Jména firem a tickery, množství a částky nech: jsou potřeba pro testy a nejsou to identifikační údaje. V tomto exportu číslo účtu být nemá; hledej přesto `Ctrl+F` vlastní jméno, e-mail a číslo účtu.
  8. Nahraj **původní** (neanonymizovaný) soubor jen do svého testovacího portfolia v Portfylu: **Import** → přetáhni soubor → **Náhled importu**. Nic nepotvrzuj. Udělej snímek náhledu. Pak případně potvrď do testovacího portfolia, porovnej počet kusů a hotovost s aplikací Trading 212 a import vrať tlačítkem **Vrátit poslední import**.
  9. Pošli Claudovi **jen anonymizovanou kopii** (cestu k souboru; ne obsah do chatu): `Tady je anonymizovaný export z Trading 212: <cesta>. Výsledky ověřovacího seznamu: <odpovědi na body 1 až 8>. Oprav návod, BrokerGuides.jsx a nápovědu Import CSV a návod zaregistruj.`
  10. Snímky ulož do `docs/seo/content-drafts/screenshots-t212/` (složka zatím neexistuje, vytvoř ji; do gitu se nic neukládá, dokud neřekneš).
- **Má vyjít:** každé tvrzení v tabulce ověření je „potvrzeno“; neověřená věta „History, Export history“ se opraví i v `frontend/src/components/import/BrokerGuides.jsx` a v nápovědném článku.
- **Stav:**

---

### B5. Reálné exporty IBKR (Flex XML), Degiro, XTB, eToro a ruční end-to-end test (plán broker-integrations: Task 0 a Task 12, krok 5)

- **Proč:** parsery Degiro, XTB a eToro vznikly z odhadu; opravy podle reálných souborů přišly jen částečně (commit 10bb108). Plán má dvě otevřené položky: **Task 0** (stáhnout a anonymizovat skutečné exporty, uložit je jako vzorky a zapsat odpovědi na otázky) a **Task 12, krok 5** (ruční test v prohlížeči). Schwab a Fidelity se už netestují (odstraněné 2026-11-15).
- **Kam ukládat:** vzorky patří do `backend/tests/fixtures/brokers/<broker>/` (složky `ibkr` a `degiro` už existují se syntetickými soubory; `xtb` a `etoro` založ). Soubor `backend/tests/fixtures/brokers/README.md` plán předpokládá, ale **zatím neexistuje**; sem se zapisují odpovědi na otázky z Task 0 kroku 3. Originály drž **mimo repo** (např. `C:\Users\tomzo\Documents\portfyl-exporty\<broker>\`). Do repa jde jen anonymizovaná kopie, a to až po tvém souhlasu.
- **Jak anonymizovat (postup z plánu, Task 0 krok 2):** čísla účtů nahradit `U0000000` nebo `XXXX`, jména smazat, **částky nechat** (jsou potřeba pro testy). Pak v repu zkontroluj, že tam není nic osobního: `git diff --stat` a prohlédni každý nový soubor. Konkrétně:
  - **IBKR Flex XML:** v textovém editoru (VS Code) udělej hromadné nahrazení: `accountId="…"` → `accountId="U0000000"`, `acctAlias="…"` → `acctAlias=""`, a v prvku `AccountInformation` smaž jméno, adresu a e-mail (hledej `name=`, `street`, `city`, `postalCode`, `email`). Nahrazuj všude stejně, aby parser dál sedí.
  - **Degiro (dva soubory, Transactions.csv a Account.csv):** hledej IBAN (`CZ…`, `NL…`), jméno a e-mail a přepiš je; sloupec s ID objednávky (Order ID) nech. Zkus **český i anglický** jazyk rozhraní, plán chce oba vzorky.
  - **XTB (soubor .xlsx z xStation 5):** otevři v Excelu, přepiš číslo účtu a jméno (bývá v záhlaví listu), ulož jako **.xlsx** (ne jako CSV). Zapiš názvy listů a sloupců, měnu účtu, jak vypadá komentář u nákupu a částečný prodej.
  - **eToro:** nejde o soubor. Aplikace čte API (klíč Read pro prostředí Real v **Settings → Trading → API Key Management**). **Klíč nikdy nedávej do chatu ani do souboru**; vkládá se jen v Portfylu do **Nastavení → Připojení**. Navíc potřebuje Portfyl vlastní „app key“ eToro (`PORTFYL_ETORO_APP_KEY`). **V produkci tajný klíč `portfyl-etoro-app-key` neexistuje** (ověřeno čtením seznamu secretů), takže eToro synchronizace je zatím nenastavená; test je možný až po získání app key od eToro (plán Task 0, otázka 2: e-mail partner týmu eToro). Neumím ověřit, kde přesně se o app key žádá.
- **Ruční end-to-end test (Task 12, krok 5), na lokálním Portfylu:**
  1. Docker Desktop, lokální PostgreSQL migrovaná na head (`cd backend` → `alembic upgrade head`), pak `start.bat` v kořeni repa; otevři http://localhost:5173 a přihlas se testovacím Firebase účtem.
  2. Pro **každého brokera založ nové prázdné portfolio** (IBKR, Degiro, XTB, popř. eToro).
  3. **Import** → nahraj soubor → **Náhled importu**. Zkontroluj čtyři čísla (Aktuálně, Přidáno, Odstraněno, Po importu) a první řádky; potvrď.
  4. **Dashboard** ukazuje pozice **s cenami** (tickery se našly na Yahoo). Pokud je u některé pozice cena prázdná nebo 0, zapiš ticker a ISIN.
  5. **Dividends** ukazuje **čisté** dividendy (po srážkové dani, jeden řádek na dividendu).
  6. **Druhý import stejného souboru** musí v náhledu ukázat **Přidáno: 0** (žádné duplicity). U Degira nahraj postupně oba soubory (Transactions a Account).
  7. **Vrátit poslední import** (undo, do 24 hodin) vrátí portfolio do stavu před importem.
  8. Chybu nebo podezřelé číslo opiš přesně (text hlášky, řádek souboru); soubor neposílej.
- **Má vyjít:** u každého brokera platí kroky 3 až 7. Vzorky jsou v `backend/tests/fixtures/brokers/<broker>/`, odpovědi v `README.md` téže složky.
- **Co napsat Claudovi:** `Anonymizované exporty jsou ve backend/tests/fixtures/brokers/<broker> (necommituj, nejdřív je zkontroluj). Výsledky testu: <broker: OK / chyba + text>. Napiš backend/tests/fixtures/brokers/README.md a odškrtni Task 0 a Task 12 krok 5.`
- **Stav:**

---

### B6. GitHub: povinné kontroly v branch protection (plán security-quick-wins, needs_user)

- **Proč:** workflow `Security` (`.github/workflows/security.yml`) kontroluje zranitelné závislosti a uniklá tajemství. Dokud nejsou kontroly **povinné**, můžeš omylem sloučit nebo pushnout změnu, u které selhaly. Zjištěno čtením (`gh api`): repo `IsraelbigYahu67/portfyl` je veřejné, větev `main` **nemá žádnou ochranu** (odpověď 404 „Branch not protected“) a repo nemá žádný ruleset (prázdný seznam).
- **Přesné názvy kontrol (jak se zobrazí na GitHubu, ověřeno z posledního běhu na `main`):**
  - ze `security.yml` (to jsou ty tři z plánu): `pip-audit`, `npm-audit`, `gitleaks`
  - z `ci.yml` (volitelně): `Backend (lock is current)`, `Backend (fast suite, Python 3.12)`, `Backend (fast suite, Python 3.14)`, `Backend (PostgreSQL/RLS integration suite, Python 3.12)`, `Backend (PostgreSQL/RLS integration suite, Python 3.14)`, `Frontend (local)`, `Frontend (cloud)`, `Architecture notes are current`
  - **nepřidávej** `Duplicate code report (not a gate)`
- **Postup** (UI se může lišit, ověřeno z dokumentace GitHubu ke dni 2026-12-14):
  1. Otevři https://github.com/IsraelbigYahu67/portfyl/settings/branches (repo → **Settings** → **Branches**).
  2. Klikni **Add branch protection rule** (nebo **Add classic branch protection rule**). Do **Branch name pattern** napiš `main`.
  3. Zaškrtni **Require status checks to pass before merging**. Do vyhledávacího pole pod ním postupně napiš `pip-audit`, `npm-audit`, `gitleaks` a každou vyber ze seznamu. Kontrola se v nabídce objeví, jen když běžela v posledním týdnu; `Security` běží při každém pushi a každé pondělí, takže tam budou.
  4. Volitelně zaškrtni **Require branches to be up to date before merging** (pozor, vynutí rebase před každým sloučením).
  5. **Důležité rozhodnutí:** teď Claude a ty pushujete **přímo do `main`**. Když nechceš tenhle postup rozbít, **nezaškrtávej** „Do not allow bypassing the above settings“ ani „Include administrators“; jako správce repa pak můžeš dál pushovat přímo (GitHub ti ukáže upozornění „bypassed rule violations“) a ochrana platí hlavně pro slučování přes pull request. Když to zaškrtneš, každá změna musí jít přes pull request a čekat na zelené kontroly; to je bezpečnější, ale změní to způsob práce (řekni to Claudovi předem).
  6. Klikni **Create** (dole).
  7. Zkontroluj: Settings → Branches ukazuje pravidlo `main` se třemi kontrolami. Nebo: `gh api repos/IsraelbigYahu67/portfyl/branches/main/protection --jq ".required_status_checks.contexts"` (pouze čtení).
- **Má vyjít:** příkaz z kroku 7 vypíše `["pip-audit","npm-audit","gitleaks"]` (nebo víc, pokud jsi přidal kontroly z CI) místo chyby 404.
- **Co napsat Claudovi:** `Branch protection je zapnutá (pip-audit, npm-audit, gitleaks). Odstraň položku z needs_user v plánu security-quick-wins.`
- **Stav:** 2026-12-19, Claude (`gh api`, jen čtení): HOTOVO. Na `main` jsou povinné `pip-audit`, `npm-audit` a `gitleaks`. Pravidlo neplatí pro správce (`enforce_admins` je vypnuté), takže přímý push majitele ho může obejít.

---

### B7. Brevo: vypnutí sledování kliků a placený tarif před veřejnou registrací (plán own-emails-session-handoff, `deploy/cloudrun.md` oddíl „Portfyl e-mails“)

- **Proč:** (a) Brevo v transakčních e-mailech přepisuje odkazy přes sledovací doménu `sendibt2.com` (zjištěno 2026-11-17). Odkaz na ověření e-mailu a reset hesla tak vede přes cizí server a část e-mailových klientů ho může zablokovat nebo ztratit část adresy za `#`; ověřeno je to jen v Chrome na PC, ne v Gmailu na telefonu, Outlooku ani Seznamu. Podle dokumentace a fóra Breva (prošlo se 2026-12-17) přepínač ani parametr API pro transakční e-maily není; zaměstnanec Breva na fóru v říjnu 2024 uvedl, že vypnutí je jen na žádost a jen pro Enterprise. (b) Bezplatný tarif Brevo má limit **300 e-mailů denně** včetně transakčních (nad limit čeká až 1 000 e-mailů ve frontě, další se nedoručí; nápověda Breva, 2026-12-17), sdílený s e-maily z Firebase. Před veřejnou registrací to nestačí.
- **Postup:**
  1. Přihlas se do Brevo (https://app.brevo.com) účtem, který vlastní odesílací doménu `mail.portfyl.com`.
  2. Nejdřív zkus samoobslužnou variantu (jen anonymizace sledování, odkazy se ale přepisují dál): **Settings** → **Automation** → **Transactional** → **Tracking** (nápověda Brevo: Settings > Automations > Transactional emails > Tracking). UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14. Podle poznámek v repu se **uložení tohoto nastavení nikdy nepotvrdilo**: zkontroluj, že tam hodnoty zůstaly.
  3. Kontakt na podporu: tiket založ přímo z účtu Brevo (**Help**, ikona otazníku → podpora; tarif Free má e-mailovou podporu). Z `support@portfyl.com` nic posílat nemusíš, Brevo tě pozná podle účtu; nastavení odesílání z téhle adresy je `CHECK.md` 11.3.
  4. Pošli tuhle zprávu (anglicky, zkopíruj; přepsaná 2026-12-17, ptá se jen na to, co dokumentace Breva jasně neříká):
     ```
     Subject: Link rewriting in password reset e-mails (transactional API)

     Hello,

     I send only account e-mails (e-mail verification and password reset) through
     POST /v3/smtp/email from noreply@mail.portfyl.com, on the Free plan. The links
     are rewritten to sendibt2.com. They contain one-time codes after a "#", so I
     need them delivered unchanged.

     I have read your help center, API reference and community forum. I understand
     that anonymous tracking is available to everyone, and that removeTrackingPixel
     and the List-Help header are Enterprise only. I could not find a clear answer
     to these questions:

     1. A 2024 community post says click tracking can be disabled on request for
        Enterprise customers only. Is that still the case, or can you disable it
        for an account that sends only security e-mails, on Free or on a paid plan
        such as Starter?
     2. If I enable per-contact pixel tracking consent and send
        "contactPixelTrackingConsent": false, are the links still rewritten? The
        help center says clicks are not tracked, while the API reference says they
        are anonymised. Is this setting available on the Free and Starter plans?
     3. If a recipient uses the List-Unsubscribe button on a password reset e-mail,
        will later password reset e-mails to that address be blocked? If so, how
        can I prevent that without an Enterprise plan?

     Account e-mail: support@portfyl.com
     Sender domain: mail.portfyl.com

     Thank you.
     ```
  5. Samostatně přejdi na placený tarif před otevřením veřejné registrace: **Settings** → **Plans** (nebo **Upgrade**), denní limit ruší už **Starter**, pro tento účet od 9 USD měsíčně (ceník v účtu, 2026-12-17). Pozor: první stupeň má 5 000 e-mailů **měsíčně**, tedy méně než Free při plném využití (300 denně je asi 9 000 měsíčně); 10 000 e-mailů stojí 17 USD. **Kartu zadáváš sám**; platby za služby nikdo za tebe nedělá.
  6. Po vyřízení pošli test: zaregistruj testovací účet a v surovém e-mailu (Gmail → ⋮ → **Zobrazit originál**) zkontroluj, že odkaz v tlačítku začíná `https://app.portfyl.com/…`, ne `sendibt2.com`.
  7. Do Brevo → **Security** nech **vypnuté** „block unknown IP addresses“ (Cloud Run nemá pevnou odchozí IP).
- **Má vyjít:** v surovém e-mailu míří odkaz přímo na `app.portfyl.com/auth/action#…` (ne přes Brevo); účet je na placeném tarifu bez limitu 300 e-mailů denně.
- **Co napsat Claudovi:** `Brevo: odpověď podpory je <shrnutí>; tarif <název>. Dokonči zbývající body ověřovacího seznamu e-mailů (Outlook, Seznam, Gmail v telefonu) a uprav runbook v cloudrun.md.` Neposílej API klíč.
- **Stav:** 2026-12-17: tiket odeslán a téhož dne zodpovězen (odpověď napsal AI agent Breva, shrnutí v `CHECK.md` 11.4 a `deploy/cloudrun.md`, oddíl „Brevo support answer“). Závěry: (1) vypnutí sledování kliků podpora zváží i pro Free, chce od tebe potvrzení; (2) `contactPixelTrackingConsent: false` se týká jen otevíracího pixelu, odkazy se přepisují dál, takže se `transport.py` nemění; (3) `List-Unsubscribe` nejde vypnout, odhlášení blokuje další e-maily, odblokuje se v Settings > Transactional emails > Blocked or Unsubscribed contacts. ZBÝVÁ: **tvoje rozhodnutí, jestli odpovědět** (koncept níže), placený tarif, test odkazu. Stejné věci sleduje `CHECK.md` 11.4.
- **Koncept odpovědi podpoře Breva** (pošli jen když chceš, aby podpora vypnula sledování kliků; odpovídáš v téže konverzaci/e-mailem, Claude to za tebe poslat nemůže). Zkontroluj tři body, hlavně třetí: vzdáváš se statistik, automatizací a segmentů podle kliků.
  ```
  Hello,

  Thank you for the detailed answer. Please review disabling click tracking
  for my account.

  - Scope: transactional e-mails only (e-mail verification and password reset,
    sent through POST /v3/smtp/email from noreply@mail.portfyl.com). I send no
    campaigns. Open tracking can stay as it is.
  - Example: the button in the verification e-mail should open
    https://app.portfyl.com/auth/action#<one-time code>. Brevo rewrites it to a
    sendibt2.com address. In Chrome on a PC the page opens correctly, but I
    have not been able to confirm that the part after "#" survives the redirect
    in other mail clients, and I do not want a one-time security link to go
    through a third-party redirect.
  - I confirm that I accept the loss of click statistics, and of automations
    and segments based on clicks, for this account.

  Thank you.
  ```

---

### B8. Beta pozvánky versus Cloudflare Access (`deploy/manage-beta-tester.ps1 -Action list -CheckCloudflare`)

- **Proč:** přístup do beta aplikace hlídají **dva** seznamy: databázová tabulka `beta_invites` a politika Cloudflare Access „Portfyl private beta testers“. Pozvánka `+1` byla zapsaná jen do databáze (skript tehdy neměl přístup do Cloudflare), takže seznamy se mohly rozejít. Kdo je jen v jednom z nich, se buď nepřihlásí, nebo se přihlásí a nemá mít.
- **Co skript dělá (přečteno):** (1) přes gcloud nasadí a spustí jednorázový Cloud Run Job `portfyl-beta-admin`, který vypíše pozvánky (řádky `e-mail <tab> stav <tab> platnost`) do **logu jobu**; (2) přes Cloudflare API načte e-maily z politiky a vypíše je. **Pozor:** i akce `list` tedy **přenasadí definici Cloud Run jobu `portfyl-beta-admin`** na aktuální obraz služby a job spustí. Nemění data (list jen čte), ale je to zásah do produkčního projektu; je to ale dokumentovaný postup.
- **Co potřebuje:**
  - gcloud nainstalovaný v `%LOCALAPPDATA%\Google\Cloud SDK` a přihlášený v konfiguraci **`newgcp`** (projekt `portfyl-prod-f6shqb`). Zkouška: `gcloud run services describe portfyl --configuration=newgcp --project=portfyl-prod-f6shqb --region=europe-west1 --format="value(status.url)"`.
  - dvě proměnné prostředí: `CLOUDFLARE_ACCOUNT_ID` a `CLOUDFLARE_API_TOKEN`. Pro samotné čtení stačí token s oprávněním **Account → Access: Apps and Policies → Read** (dokumentace repa uvádí Edit token, který potřebuješ jen při zvaní a rušení testerů; čtecí je bezpečnější). Token vytvoř v Cloudflare: ikona profilu → **My Profile** → **API Tokens** → **Create Token** → **Create Custom Token**. ID účtu najdeš v Cloudflare na úvodní stránce účtu (tři tečky u názvu účtu → **Copy account ID**). UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14. Token nikam nepiš do repa.
- **Postup:**
  1. PowerShell v kořeni repa `C:\Users\tomzo\claude\ptf\portfyl`.
  2. Nastav proměnné jen pro toto okno (token vlož ručně, nikam ho nekopíruj):
     ```powershell
     $env:CLOUDFLARE_ACCOUNT_ID = "<id účtu>"
     $env:CLOUDFLARE_API_TOKEN = "<čtecí token>"
     ```
  3. Spusť (bez `-WhatIf` je to jen čtení politiky):
     ```powershell
     .\deploy\manage-beta-tester.ps1 -Action list -CheckCloudflare
     ```
  4. Na konci skript vypíše seznam e-mailů z Cloudflare Access (`Cloudflare Access 'Portfyl private beta testers' currently includes:`). Řádky `beta_invites` skript sám nevypíše: najdeš je v logu jobu. Otevři Google Cloud Console → **Cloud Run** → **Jobs** → `portfyl-beta-admin` → poslední spuštění → **Logs** (nebo odkaz „Logs“, který gcloud při spuštění vypsal; formát výstupu `--wait` jsem neověřoval).
  5. Porovnej oba seznamy po e-mailech (malá písmena). Vyhodnocení:
     - e-mail je v databázi se stavem `invited` nebo `accepted` a **je** v Cloudflare: v pořádku;
     - e-mail je v databázi, ale **není** v Cloudflare: tester se nedostane přes Cloudflare Access (úvodní přihlášení). Doplň ho: `.\deploy\manage-beta-tester.ps1 -Action invite -Email <e-mail>` s Edit tokenem (přidá ho do obou seznamů, `-WhatIf` ukáže změnu předem);
     - e-mail je v Cloudflare, ale **není** v databázi (nebo má stav `revoked` či vypršel): má dveře otevřené, ale aplikace ho nevpustí; odeber ho (`-Action revoke`) nebo ho znovu pozvi;
     - politika nesmí obsahovat pravidlo **Everyone**, přihlášení přes poskytovatele ani celou e-mailovou doménu (viz `docs/operations/private-beta-access.md`). Pokud takové pravidlo vidíš (skript vypisuje jen přesné e-maily, takže tohle zkontroluj v Cloudflare Zero Trust → **Access** → **Policies**), řekni to Claudovi.
  6. Po skončení: `Remove-Item Env:CLOUDFLARE_API_TOKEN`.
- **Má vyjít:** oba seznamy obsahují stejné e-maily (mimo ty, kdo je v databázi `revoked` nebo prošlý).
- **Co napsat Claudovi:** `Beta seznamy: rozdíly jsou <e-mail(y) nebo žádné>. Oprav poznámky v runbooku (Brevo přepisuje odkazy; PORTFYL_APP_URL pro Stripe je app.portfyl.com).`
- **Stav:**

---

### B9. Firebase testovací účet: změna hesla a e-mailu (plán W7 account-ui, needs_user; roadmapa W7)

- **Proč:** kód je hotový a otestovaný testy, ale se skutečným Firebase se nezkoušel. Musí se ukázat, že po změně hesla i e-mailu se dá znovu přihlásit a že odkaz `verifyAndChangeEmail` vede na stránku Portfylu `/auth/action`, ne na obecnou stránku Firebase.
- **Co potřebuješ:** testovací účet na produkci (cloud edice je za Cloudflare Access, takže e-mail musí být na beta seznamu, viz B8), **druhou e-mailovou schránku**, ke které máš přístup (nový e-mail), a doporučuji dvě okna prohlížeče. Akční URL ve Firebase už je nastavená na `https://app.portfyl.com/auth/action` (`deploy/cloudrun.md`, oddíl o akční adrese); v kroku 7 se to potvrdí.
- **Postup:**
  1. Přihlas se do aplikace (https://app.portfyl.com) testovacím účtem heslem (ne přes Google: Google účty nemají heslo ani e-mail spravovaný v Portfylu, formulář je skryje). Druhý prohlížeč nebo anonymní okno: přihlas se stejným účtem, aby šlo vidět odhlášení druhého zařízení.
  2. Otevři **Nastavení** → sekce **Zabezpečení** (adresa `https://app.portfyl.com/settings?section=security`).
  3. **Změna hesla** (karta „Změnit heslo“): vyplň „Současné heslo“, „Nové heslo“, „Potvrzení nového hesla“, klikni **Změnit heslo**. Má vyjít hláška „Heslo bylo změněno. Ostatní zařízení byla odhlášena.“ Aplikace v prvním okně zůstane přihlášená.
  4. V druhém okně obnov stránku: musí tě odhlásit na přihlášení. Přihlas se **novým** heslem (musí fungovat) a starým heslem se přihlásit nedá. Na e-mail účtu má přijít oznámení o změně hesla.
  5. **Změna e-mailu** (karta „Změnit přihlašovací e-mail“): zadej nový e-mail a současné heslo, potvrď. Má vyjít hláška „Poslali jsme potvrzovací odkaz na …. Přihlašovací e-mail zůstane …, dokud odkaz neotevřete.“
  6. Do nové schránky přijde zpráva s potvrzovacím odkazem; stará schránka dostane upozornění s odkazem pro vrácení změny. **Před kliknutím** najeď na odkaz a zapiš, kam míří adresa: musí začínat `https://app.portfyl.com/auth/action` (ne `…firebaseapp.com/__/auth/action`).
  7. Klikni na odkaz v nové schránce. Má se otevřít stránka Portfylu „Přihlašovací e-mail změněn“ (v prohlížeči se adresa po načtení zkrátí na `/auth/action`).
  8. Odhlas se a přihlas se **novým e-mailem** a novým heslem. Má vyjít přihlášení s tím samým pracovním prostorem a daty. Starý e-mail už přihlásit nejde.
  9. Volitelně: u odkazu pro vrácení změny (ve zprávě na starou schránku) ověř, že vede také na `/auth/action` a vrací původní e-mail.
  10. Po testu vrať e-mail zpět (nebo účet nech, ale zapiš, který to je). Pokud se pozvánka v `beta_invites` váže ke starému e-mailu, nový se na Cloudflare Access může nevpustit (B8): zapiš, jestli se to stalo.
- **Má vyjít:** změna hesla i e-mailu končí funkčním přihlášením; oba odkazy míří na `app.portfyl.com/auth/action`; ostatní zařízení se po změně hesla odhlásí.
- **Co napsat Claudovi:** `Změna hesla a e-mailu na Firebase testovacím účtu: <OK / co selhalo, přesná hláška>. Odkaz verifyAndChangeEmail míří na <adresa>. Uzavři needs_user v plánu W7 a roadmapě.`
- **Stav:**

---

### B10. PostHog: ověřit v živém debuggeru, že chodí jen schválené události bez extra vlastností (plán activation-analytics, `docs/operations/posthog-activation-analytics.md`)

- **Proč:** kód pouští ven jen události ze schématu (`frontend/src/analytics/eventContract.js`); tohle ověření ukáže na skutečném prohlížeči, že žádná událost nenese e-mail, ID portfolia ani nic jiného navíc.
- **Důležité (stav v repu):** v produkci je PostHog **schválně vypnutý**. Sestavení bez `VITE_POSTHOG_KEY` a `VITE_POSTHOG_HOST=https://eu.i.posthog.com` posílá **nic**; `deploy/cloudrun.md` říká, ať obě proměnné zůstanou mimo `frontend/.env.local`, a `poznamky-pro-pravnika.md` uvádí podmínky zapnutí: podepsaná DPA s PostHogem, smazání osoby v PostHogu při smazání účtu a nové DPIA screening. **Do produkce klíč nedávej.** Ověření se dělá lokálně nebo na jednorázovém sestavení.
- **Pozor na schéma:** runbook mluví o 13 událostech, ale kód jich dnes má 17: přibyly `calculator_used`, `share_card_created`, `referral_link_copied` a `web_vital` (vlastnosti `metric`, `value`, `rating`, `page`). Platí seznam v kódu (viz tabulka níže); runbook je v tomhle zastaralý.
- **Postup:**
  1. Potřebuješ PostHog projekt v **EU Cloudu** (https://eu.posthog.com), založený podle oddílu 1 runbooku, **bez platební karty**, s vypnutým session replay, surveys a autocapture. Veřejný klíč projektu (začíná `phc_`) najdeš v **Project settings → Project API key**; je veřejný, ale i tak ho nepiš do chatu.
  2. Lokální sestavení pro skutečný PostHog (vývojový `npm run dev` používá jen paměťový adaptér a nic neodesílá, takže nestačí). V PowerShellu ve složce `frontend`:
     ```powershell
     $env:VITE_POSTHOG_KEY = "<phc_… klíč>"
     $env:VITE_POSTHOG_HOST = "https://eu.i.posthog.com"
     npx vite build --mode edition-cloud
     npx vite preview --mode edition-cloud
     ```
     (Příkaz `npm run build:cloud` navíc zastaví kontrola `check-legal-ready`, pokud je zapnutá veřejná registrace; proto přímo `vite build`. Pokud ti `vite preview` neběží s přihlášením, řekni Claudovi, ať připraví jednorázové sestavení: backend je nutný jen pro přihlášenou část.) Otevři adresu, kterou preview vypíše (obvykle http://localhost:4173).
  3. V PostHogu otevři **Activity** → **Live events** (UI se může lišit, ověřeno z dokumentace ke dni 2026-12-14; jinak **Data management → Events**).
  4. **Odmítnutí:** v čistém anonymním okně klikni v liště souhlasu na **Odmítnout**, projdi úvodní stránku a mini dema. V DevTools (F12) → **Network** filtruj `posthog`: nesmí odejít **žádný** požadavek na `eu.i.posthog.com` a v **Application** → Local storage / Cookies nesmí být klíč `ph_…`.
  5. **Nerozhodnuto (banner nechán):** totéž, žádné požadavky.
  6. **Přijetí:** nové anonymní okno, **Přijmout**, projdi: úvodní stránku (`landing_viewed`), použij každé ze 5 mini dem (`landing_minidemo_used`), klikni na registrační tlačítko (`signup_cta_clicked`), otevři `/register` (`signup_started`), případně kalkulačky a ceník. Po chvíli (dávky se odesílají se zpožděním) se události objeví v **Live events**.
  7. U **každé** události klikni na detail a porovnej vlastnosti s tabulkou níže. Smí se objevit jen: vlastnosti z tabulky plus technické vlastnosti PostHogu (začínají `$`, např. `$lib`, `$browser`, `$current_url`). **Nesmí** se objevit: e-mail, jméno, UID z Firebase, ID pracovního prostoru nebo portfolia, částky, názvy pozic, texty poznámek, celý řetězec URL s citlivými parametry.
  8. Přihlášená část (potřebuje backend a účet): přihlas se, projdi onboarding a import; `identify` smí poslat jen neprůhledné ID uživatele Portfylu (číslo), nikdy e-mail. Po odhlášení musí další událost nést nové anonymní ID.
  9. Zablokuj `eu.i.posthog.com` (DevTools → Network → pravé tlačítko na požadavek → **Block request domain**) a ověř, že aplikace funguje beze změny.
  10. Po testu: `Remove-Item Env:VITE_POSTHOG_KEY, Env:VITE_POSTHOG_HOST`, v PostHogu projekt klidně nech (nic neplatíš) a výsledek zapiš do `docs/operations/activation-analytics-browser-check.md` (nebo to nech na Claudovi).
- **Povolené události a jejich vlastnosti (z `frontend/src/analytics/eventContract.js`):**

  | Událost | Povolené vlastnosti |
  |---|---|
  | `landing_viewed` | `language`, `referrer_class`, `utm_source`, `utm_medium`, `utm_campaign` |
  | `landing_minidemo_used` | `minidemo`, `language` |
  | `signup_cta_clicked`, `signup_started` | `source_surface`, `language` |
  | `signup_completed` | `source_surface`, `auth_method` |
  | `portfolio_created` | `creation_path` |
  | `portfolio_data_imported`, `dashboard_first_value_rendered`, `user_activation_reached` | `source_type` |
  | `onboarding_step_viewed` | `step` |
  | `onboarding_broker_picked` | `broker_key` |
  | `broker_check_used` | `result`, `language` |
  | `broker_request_sent`, `referral_link_copied` | žádné |
  | `calculator_used` | `calculator`, `language` |
  | `share_card_created` | `kind`, `with_amounts` |
  | `web_vital` | `metric`, `value`, `rating`, `page` |

- **Má vyjít:** žádná událost mimo tabulku, žádná vlastnost navíc, po odmítnutí a bez volby nula požadavků na PostHog.
- **Co napsat Claudovi:** `PostHog debugger: <OK / seznam událostí nebo vlastností navíc>. Aktualizuj runbook (seznam událostí) a browser-check.`
- **Stav:**

---

### B11. Identita provozovatele a právník (plán legal-update-2, needs_user; CHECK.md 5.1 až 5.4)

- **Proč:** dokud jsou v textech podmínek a zásad značky `[[…]]` a hlavička „NÁVRH – NEZVEŘEJŇOVAT“, nedá se otevřít veřejná registrace ani zapnout platby (`npm run check:legal` selže, CHECK.md 5.2: 112 problémů). Identifikace podnikatele na webu je povinná (§ 435 občanského zákoníku; § 1820 odst. 1 písm. b) a c) OZ: totožnost, sídlo, telefon a e-mail).
- **Co v textech už je** (podmínky CS, čl. 1): jméno OSVČ, místo podnikání, IČO, e-mail `support@portfyl.com` a věta, že provozovatel je plátcem DPH; DIČ se **neuvádí** (rozhodnutí z 2026-12-06). Neopakuji tady osobní údaje, jsou v `docs/legal/podminky-uzivani-cs.md`.
- **Co sehnat nebo rozhodnout (ty):**

  | Co | Kde je značka (hledej `Ctrl+F` `[[`) | Poznámka |
  |---|---|---|
  | **Telefonní číslo** | `docs/legal/podminky-uzivani-cs.md` ř. 20 (čl. 1); stejné místo v `terms-of-service-en.md` (čl. 1, čl. 6.2 a vzorový formulář o odstoupení) | Směrnice 2011/83 čl. 6 odst. 1 písm. c) žádá telefon **i** e-mail; hlasová schránka nemusí stačit (rozhodnutí vlastníka 2026-12-07: doplníme později, do té doby se platby nezapínají). Rozhodni: skutečné číslo, nebo ať právník potvrdí jiný účinný kontakt (viz CHECK.md 5.1 a 5.6 bod d) |
  | **DIČ a stav plátce DPH** | `poznamky-pro-pravnika.md` bod 6 | Text říká „je plátcem DPH“; ověř, že to odpovídá skutečnosti (potvrzení od finančního úřadu / datová schránka), a rozhodni, zda DIČ na web patří (zeptej se právníka nebo účetní) |
  | **Datum zveřejnění (účinnost)** | `podminky-uzivani-cs.md` ř. 7 a analogicky zásady (ř. 8) a EN verze | doplní se při zveřejnění |
  | **Adresa ceníku v podmínkách** | `podminky-uzivani-cs.md` ř. 108 | po zveřejnění ceníku (CHECK.md 9.7) |
  | **Sídlo a kontakt subjektu Link / Sold through Link, LLC** | `podminky-uzivani-cs.md` ř. 225, `zasady-ochrany-osobnich-udaju-cs.md` ř. 119 | z podmínek pro kupující na platební stránce Stripe/Link; označeno **BLOKUJE** |
  | **Brevo: smluvní strana a sídlo, DPA, doba uchování záznamů o doručení** | `zasady-…-cs.md` ř. 113, 179, 197 | z faktur a účtu Brevo; DPA podepisuješ v účtu Brevo |
  | **Kalendářní rok, nebo posledních 12 měsíců** (limit doporučení) | `podminky-uzivani-cs.md` ř. 194 | rozhodni nebo nech na právníkovi |
  | **Doba uchování záznamů doporučovacího programu** | `zasady-…-cs.md` ř. 204 | rozhodnutí, nebo podle zprávy W3-a1 |
  | **Pět rozporů mezi texty a aplikací** (čl. 13.2, 2.3, 6.6, telefon, 8.6) | CHECK.md 5.6, podklad `docs/compliance/2026-12-07-posouzeni/2026-12-13-stav-A-B.md` | k každému napiš „upravit text přes právníka“, nebo „upravit aplikaci“ |
  | **Identifikace v zápatí webu** | `frontend/src/components/landing/LandingFooter.jsx` | zápatí má jen e-mail; jméno, IČO a adresa jsou jen v podmínkách (změna UI zadá Claude) |
  | **Stránka „O nás“**: jméno autora a recenzenta obsahu | `docs/seo/content-drafts/o-nas.md` (značky `[DOPLNIT …]`) | rozhodnutí O5 z plánu SEO; jen fakta, která doložíš |

  Rychlý soupis všech značek: `Get-ChildItem docs\legal\*.md | Select-String -Pattern "\[\["` (PowerShell v kořeni repa). Anglické soubory používají značky `[[TODO`, `[[LAWYER`, `[[VERIFY`, `[[DECIDE`; české `[[DOPLNIT`, `[[PRÁVNÍK`, `[[OVĚŘIT`, `[[ROZHODNOUT`. Značky `[[PRÁVNÍK…]]` a `[[OVĚŘIT…]]` nevyplňuješ ty, ty řeší advokát.
- **Co poslat právníkovi (balíček):**
  1. `docs/legal/podminky-uzivani-cs.md` a `terms-of-service-en.md`
  2. `docs/legal/zasady-ochrany-osobnich-udaju-cs.md` a `privacy-policy-en.md`
  3. `docs/legal/poznamky-pro-pravnika.md`: hlavně oddíl „Otázky pro právníka“ (zejména **otázka 38**: je plné vrácení ceny do 14 dnů i po využití služby, rozhodnutí vlastníka 2026-12-08, slučitelné se zněním souhlasu s okamžitým zahájením; dále otázky 34 až 37 a otázka, zda stačí v potvrzovacím e-mailu hlavní obsah podmínek + odkaz, nebo je nutné přiložit PDF/plný text) a oddíl „Co musí doplnit provozovatel“ (tabulka A)
  4. `docs/compliance/2026-12-07-posouzeni/` (posouzení a návrhy znění) a `docs/compliance/2026-12-13-stripe-test/` (snímky z B2), až budou
  5. Odpovědi k otevřeným rozhodnutím z plánu: hodnocení analytiků (zdroj a datum, nebo skrýt v cloudu), nová lhůta 14 dnů při přechodu na vyšší tarif (B13; návrh: ano), dotaz na Link (§ 3.3 Service Terms: posuzování žádostí o vrácení po 14 dnech, 60 dní)
  6. Neodesílej data zákazníků ani klíče; stačí texty. Ke každému souboru připoj datum a verzi (0.3).
- **Pořadí:**
  1. Telefon, DIČ/plátcovství, Link a Brevo údaje (rozhodnutí a čísla; dny).
  2. Řekni Claudovi: `Doplň do textů tyto údaje: <seznam>` a Claude je zapracuje a spustí `npm run check:legal` (ukáže, co ještě chybí).
  3. Pošli balíček právníkovi (CHECK.md 5.3). Zapracuj změny.
  4. Rozhodnutí k 5 rozporům (5.6) a překlady (5.5, rodilý mluvčí).
  5. Až když je hotovo: zvedni `LEGAL_TERMS_VERSION` v `backend/legal_acceptance.py` (CHECK.md 5.4; dnes `2026-11-24`), odstraň hlavičku „NÁVRH“, spusť `$env:VITE_PUBLIC_SIGNUP="true"; npm run check:legal` ve složce `frontend` (CHECK.md 5.2, má skončit bez chyby). Platby se zapínají až potom.
- **Má vyjít:** `npm run check:legal` skončí bez chyby, advokát texty písemně schválil (nebo poslal seznam změn, který je zapracovaný) a telefon funguje (zavolej a ověř).
- **Co napsat Claudovi:** `Doplň do právních textů: telefon <…>, DIČ/plátce <…>, Link <…>, Brevo <…>; rozhodnutí k 5.6: <a až e>. Pak spusť check:legal.`
- **Stav:**

---

### B12. Nové screenshoty produktu pro landing (plán landing-redesign-free-trial, Task 5, oddíl „Screenshot list“)

- **Proč:** landing dnes ukazuje jediný obrázek (`performance-live-20260911.webp`), ostatních deset je prázdných (`frontend/src/components/landing/landingImages.js`). Obrázky z roku 2026-09 se 2026-12-06 odstranily, protože ukazovaly **skutečné tickery s živými cenami** (práva k tržním datům nejsou vyřešená). Plán proto sám počítá s tím, že se obrázky vezmou z neživého zdroje.
- **Rozhodnutí před focením (důležité):** komentář v `landingImages.js` říká „nová sada musí pocházet ze syntetického demo portfolia, nikdy z živých kotací“. Demo portfolio v aplikaci (`POST /portfolios/demo`, 3 pozice) ale také používá skutečné tickery s živými cenami, a `sample_portfolio.csv` z plánu taky. Před focením řekni Claudovi: `Chci screenshoty na landing, jak zajistíme, aby na nich nebyly živé ceny?` (varianty: zakrýt sloupce s cenou, použít vymyšlené tickery, nebo počkat na licencovaná data). Bez toho je riziko, že obrázky budou muset zmizet znovu.
- **Příprava (jednou):**
  1. Nový testovací účet (ne tvůj osobní e-mail, v obrázcích je vidět nabídka účtu). Lokálně: Docker + `start.bat`, http://localhost:5173.
  2. Portfolio se vytvoří podle rozhodnutí výše. Plán říká: importuj `sample_portfolio.csv` z kořene repa do portfolia **„Main portfolio“** (ne demo se 3 pozicemi).
  3. **Tarify** → přepni testovací plán na **Pro**, aby byly vidět všechny widgety. (Přepínač „test plans“ je dostupný, dokud jsou platby vypnuté.)
  4. **Nastavení → Předvolby**: vzhled **Clay**, jazyk **English**, měna **EUR**.
  5. Chrome → F12 → ikona zařízení (Ctrl+Shift+M) → **Responsive** → zadej rozměr podle tabulky, **DPR 2** (u telefonu **3**). Snímek: Ctrl+Shift+P → napiš „Capture screenshot“ (ne „full size“) → Enter. Bez kurzoru a bez rámu prohlížeče.
  6. Počkej, až se grafy dokreslí. Nic nemá být pod kurzorem, žádný tooltip, žádná chyba ani načítání, banner demo dat zavřený.
  7. Ulož jako PNG do `frontend/public/landing/raw/` (složka zatím **neexistuje**, vytvoř ji) pod uvedeným názvem.
- **Snímky:**

  | # | Soubor | Rozměr | Stránka a stav | Co musí být vidět |
  |---|---|---|---|---|
  | 1 | `hero.png` | 1440×900 | Dashboard, začátek stránky, období **All**, benchmark **S&P 500** zapnutý | postranní panel, čistá hodnota se ziskem, graf výkonnosti s benchmarkem |
  | 2 | `allocation.png` | 1440×900 | Allocation, pohled na pozice | koláč a prvních 8 až 10 řádků pozic s váhou a hodnotou |
  | 3 | `sectors.png` | 1440×900 | Allocation, rozdělení podle sektorů (vedle měna nebo země, pokud se vejdou) | aspoň dva grafy rozdělení |
  | 4 | `dividends.png` | 1440×900 | Dividends | měsíční sloupce za letošní rok a roční součet |
  | 5 | `stock.png` | 1440×900 | Detail akcie **JNJ**, začátek stránky | název, cena, klíčová čísla (P/E, EPS, dividendový výnos), graf ceny |
  | 6 | `valuation.png` | 1440×900 | Stejná akcie, Valuation History, otevřený graf **P/E**, rozsah **5Y** | graf P/E s průměrnou čarou a dlaždice pod ním |
  | 7 | `analytics.png` | 1440×900 | Analytics, výkonnost proti benchmarkům | portfolio proti dvěma indexům a přepínač období |
  | 8 | `import-preview.png` | 1440×900 | Import, po výběru CSV, **před** potvrzením; `sample_portfolio.csv` nahraj podruhé, aby byly vidět duplicity | tabulka náhledu, značky duplicit, tlačítko potvrzení |
  | 9 | `onboarding-brokers.png` | 1440×900 | Nastavení → Předvolby → zopakovat onboarding (`/onboarding/preview`), krok s brokery | nabídka brokerů |
  | 10 | `phone-dashboard.png` | 390×844, DPR 3 | Dashboard na telefonu, začátek | horní lišta, čistá hodnota, první widget, spodní lišta |
  | 11 | `phone-allocation.png` | 390×844, DPR 3 | Allocation na telefonu | koláč a karty pozic |

  Volitelně (jen když vypadají dobře): `transactions.png` (seznam transakcí, 1440×900) a `watchlist.png` (6 až 8 symbolů). Ceník ani FAQ nefoť, jsou textem.
- **Kam je dát a co dál:** soubory zůstanou v `frontend/public/landing/raw/` (do gitu se nepřidávají, dokud neřekneš). Claude je převede na WebP (kvalita 82, plná a poloviční šířka), doplní `landingImages.js` skutečnými rozměry, vytvoří sociální obrázky `frontend/public/og/portfyl-{cs,en,de}.jpg` (1200×630) z `hero.png` a smaže složku `raw/`.
- **Má vyjít:** 11 PNG v `raw/` s rozměry z tabulky (ověř vlastnostmi souboru), bez kurzoru, tooltipů, chyb a osobních údajů; vzhled Clay, angličtina, EUR.
- **Co napsat Claudovi:** `Screenshoty jsou v frontend/public/landing/raw (11 souborů, bez živých cen nebo podle rozhodnutí: <…>). Proveď Task 5 z plánu landing-redesign.`
- **Stav:** 2026-12-19, majitel: screenshoty se fotit nebudou, zůstávají živé ukázky s vymyšlenými daty.

---

## Related

- Architecture: [[Deploy and operations]] · [[Billing and Stripe]] · [[Secrets and security]]
- Docs: [[superpowers/plans/2026-11-09-portfyl-seo]] · [[operations/2026-12-14-seo-registrace-vyhledavacu]] · `CHECK.md`
