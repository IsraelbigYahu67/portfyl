# Právní dokumenty Portfyl – otevřené body a poznámky pro právníka

Stav k 2026-12-06. Návrhy v této složce jsou **pracovní verze 0.1** a nesmí se
zveřejnit, dokud nejsou vyřešeny body označené **BLOKUJE** a texty
nezkontroluje český advokát (viz brána ve
[../compliance/private-test-legal-status.md](../compliance/private-test-legal-status.md)).

## Dokumenty

| Dokument | Česky | Anglicky |
|---|---|---|
| Obchodní podmínky a podmínky užívání (vč. upozornění „není investiční poradenství“, reklamací, odstoupení a vzorového formuláře) | [podminky-uzivani-cs.md](podminky-uzivani-cs.md) | [terms-of-service-en.md](terms-of-service-en.md) |
| Zásady ochrany osobních údajů a cookies (vč. seznamu zpracovatelů) | [zasady-ochrany-osobnich-udaju-cs.md](zasady-ochrany-osobnich-udaju-cs.md) | [privacy-policy-en.md](privacy-policy-en.md) |

Otázky níže přepsané do 10 samostatných dotazů pro právní rešerši v DirectCase.ai
(2026-12-19): [directcase-dotazy.md](directcase-dotazy.md).

Technická kontrola zásad proti kódu a GDPR/ZEK (2026-11-06), včetně rozporů,
které je nutné opravit před zveřejněním:
[../compliance/2026-11-06-privacy-notice-review.md](../compliance/2026-11-06-privacy-notice-review.md).

## Výsledky DirectCase.ai (2026-12-19)

DirectCase.ai odpověděl na všech 10 dotazů z [directcase-dotazy.md](directcase-dotazy.md).
Nástroj čerpá jen z českých a unijních předpisů a judikatury (SDEU, NS), **není to
stanovisko advokáta** a u řady bodů sám píše „k ověření“. Odpovědi (soubory
`odpoved-1.txt` až `odpoved-10.txt`) má provozovatel uložené mimo repozitář, ve složce
Portfyl-DirectCase. Claude je 2026-12-19 porovnal s kódem a návrhy textů; čl. 11a
směrnice 2011/83 (tlačítko pro odstoupení) ověřil v konsolidovaném znění v
[eu-law/](eu-law/). Provedení: plán
[2026-12-19-portfyl-soulad-directcase.md](../superpowers/plans/2026-12-19-portfyl-soulad-directcase.md).

**Celkově:** konstrukce „prodává Portfyl, Link je platební partner a merchant of record“
obstojí. SaaS je digitální služba, ne digitální obsah (C-234/25 Sky Österreich).
Tlačítko „Objednat s povinností platby“ a dvoukrokové odstoupení odpovídají § 1826a
odst. 2 OZ a čl. 11a směrnice. Následuje 38 závěrů, které vyžadují změnu.

**Platby a odstoupení (blokuje zapnutí plateb)**

1. Před objednávkou (§ 1820, 1811 OZ, čl. 6 odst. 1 směrnice): na ceníku uvést
   totožnost, adresu, e-mail a **telefon**, větu, že cena není přizpůsobena
   automatizovaně, a požadavky na prohlížeč (funkčnost, kompatibilita).
2. Potvrzení smlouvy na trvalém nosiči (§ 1824a odst. 1 OZ): podmínky jako
   **PDF příloha**, ne jen odkaz (riziko prodloužení lhůty o rok, § 1829 odst. 4 OZ,
   NS 33 Cdo 1217/2020); telefon; vzorová věta „Můžete rovněž uplatnit své právo
   odstoupit od smlouvy online na […]“.
3. Důkazní břemeno nese provozovatel (§ 1837 OZ, C-249/21 Fuhrmann-2): záznam o přijetí
   podmínek, potvrzení 18+, odstoupení a vrácení peněz musí přežít smazání účtu.
   Uchovat 3 roky u platících (promlčení), 1 rok u neplatících; čl. 17 odst. 3 písm. e)
   GDPR.
4. Odstoupení přes podporu Link musí Portfyl zachytit (webhook `charge.refunded`) a
   potvrdit zákazníkovi; Stripe se zeptat, jak rychle ho předá.
5. Upgrade tarifu = nová smlouva s vlastní 14denní lhůtou od objednání upgradu; vrací
   se jen platba za vyšší tarif (§ 1834 OZ poměrně, C-641/19). Kód to dnes nedělá.
6. Souhlas s okamžitým zahájením (§ 1824a, 1837 písm. l) OZ): ukládat i cenu a tarif,
   e-mail nikdy s „-“ místo času; doplnit „ještě před uplynutím lhůty pro odstoupení“.
7. Čl. 6.1 a 6.3 podmínek zjednodušit podle navrženého znění.
8. Neúspěšná platba: e-mail při přechodu na Free, v čl. 5.5 vysvětlit 14denní odklad.
9. Tlačítko pro odstoupení nechat zobrazené o 2–3 dny déle (lhůta podle země zákazníka).
10. § 1830a OZ (tlačítko) platí od 1. 1. 2027; platby zapnout až potom a ceník
    porovnat s novým zněním § 1820.
11. Bez omezení zemí se služba nabízí i do Spojeného království a USA (britský zástupce
    podle UK GDPR, místní spotřebitelské právo). Doporučení: placené tarify jen EU/EHP
    (čl. 6 odst. 2 Řím I).

**Jazyky**

12. Podmínky jen česky a anglicky při aplikaci v 9 jazycích: **významné riziko**
    (srozumitelnost, čl. 5 směrnice 93/13; jazykové požadavky států podle čl. 6 odst. 7
    směrnice 2011/83).
    Varianta (a) placení a registrace jen cs/en, nebo (b) překlad do 9 jazyků.

**Investiční údaje (MAR, nařízení 2016/958)**

13. Karta hodnocení analytiků, cílové ceny a zvýraznění potenciálu se nejspíš považují
    za šíření investičních doporučení (čl. 3 odst. 1 bod 35, čl. 20 MAR). Věta „nejde o
    investiční doporučení“ to nevylučuje; je třeba zdroj, datum, střety zájmů
    (čl. 8, 9 nařízení 2016/958) a licence k datům. Doporučeno skrýt v cloudu.
14. „Férová cena“ se v aplikaci nezobrazuje (v dotazu omylem uvedeno opak, opraví se).
    Oprava 2026-12-19: tvrzení, že aplikace zobrazuje „férovou cenu“ z 5letého průměru
    P/E, je nepravdivé. Server ji počítá (ze současného P/E a mediánu sektoru, viz
    `backend/routers/market.py`, `_build_valuation`), frontend ji nezobrazuje a v cloudu ji
    server přestane posílat (úloha T4.2); nápověda PEG „may be undervalued“ se zmírní.

**Zkušební období a otisky**

15. „10 dní Pro zdarma“ bez podmínky je klamavé opomenutí (§ 5a zák. 634/1992):
    uvádět „1× na osobu, bez karty“ i na srovnávacích stránkách a v čl. 4.3.
16. Odmítnutí zkušebního období je automatizované rozhodnutí (čl. 22 GDPR, C-634/21
    SCHUFA): v hlášce cesta k lidskému přezkumu, v zásadách popis místo „nepoužíváme“.
17. Limit 3 registrací z IP za 30 dní je přísný (sdílené sítě): zvýšit na 5.
18. Nedokončená registrace: 30 dní je dlouho, stačí 14; úklid skutečně zapnout.
19. Zásady čl. 6 a 7: lhůty otisků běží od vzniku; u otisku brokera je k výmazu
    potřeba číslo účtu; žádosti evidovat.
20. Test vyváženosti: doplnit náklad jednoho zkušebního období, smazat zastaralou poznámku.

**Doporučovací program**

21. Odměna až po uplynutí 14denní lhůty pozvaného (ne s pozdějším odebráním).
22. Doporučovatel musí přiznat odměnu (§ 5 a 5a zák. 634/1992): povinnost v čl. 4a.6, upozornění u tlačítka, možnost nahlásit.
23. Tiché odmítnutí ne: neutrálně oznámit „nesplnilo podmínky“ a umožnit lidský přezkum.
24. Vlastní test vyváženosti; bez IP otisku; zrušit `referral_codes.email_fingerprint`.
25. Čl. 4a.8: měnit program jen podle čl. 16 (30 dní předem), vzniklé nároky splnit.
26. Odměnu nepodávat jako slevu „−100 %“, ale jako bonus.

**Cookies a dodavatelé**

27. Skript Google až po kliknutí (§ 89 odst. 3 ZEK, C-40/17 Fashion ID): ne při najetí
    myší a ne v dialogu smazání účtu u uživatelů s heslem.
28. Souhlas s analytikou ukládat s verzí a časem (čl. 7 odst. 1 GDPR, C-673/17 Planet49).
    Lišta jinak vyhovuje.
29. Nepravdy v zásadách: neexistující klíč `portfyl_getting_started`, PostHog „až 1 rok“
    (nic nemaže), Stripe události „nemažeme“ (kód maže po 180 dnech, stačí 90); záznamy
    o činnostech chybně o načtení skriptu Google.
30. Cloudflare: jedna jasná role (zpracovatel), Turnstile popsat zvlášť.
31. Předání do USA: u každého dodavatele konkrétní titul místo „pokud je certifikován“;
    doplnit Sold through Link, LLC; T-553/23 Latombe potvrdil DPF, odvolání C-703/25 P
    běží, proto SCC jako záloha.
32. Sentry: odstranit `portfolio_id` z adres (pseudonymní údaj, C-413/23 P).
33. Polymarket: až bude rozhraní, výslovný souhlas s předáním adresy peněženky.

**Doby uchování a podmínky**

34. Beta pozvánky 30 dní, po spuštění veřejné registrace smazat všechny.
35. Daňové doklady 10 let (§ 35 zák. o DPH); podpora 1 rok, reklamace, odstoupení a
    žádosti GDPR 3 roky; logy do EU.
36. Strop odpovědnosti vůči firmám: doporučeno 250 EUR, pod 100 EUR riziko neplatnosti
    (§ 2898 OZ); vůči spotřebitelům bez stropu (správně).
37. DSA čl. 11 a 12: v čl. 17.1 výslovně jednotné kontaktní místo a jazyky.
38. Licence: odkaz na zrušený § 46 AZ nahradit, doplnit ochranu databáze; čl. 5.4 a
    13.2 zúžit důvody; Data Act zdokumentovat, že se nepoužije; při zveřejnění zvýšit verze.

**Pro advokáta zůstává:** ověřit body 2 (PDF vs. odkaz), 5 (upgrade jako nová smlouva),
11 (UK/USA), 12 (jazyky), 13 (MAR), 22 (přiznání odměny), 36 (výše stropu) a podepsat
texty (CHECK.md 5.3).

## Rozhodnutí provozovatele (2026-12-08): plná náhrada do 14 dnů

Rozhodl provozovatel (vlastník) 2026-12-08 a **nahrazuje** rozhodnutí o variantě A
(poměrná část) ze dne 2026-12-07: při odstoupení od smlouvy nebo smazání účtu s
placeným tarifem **do 14 dnů od první placené objednávky** Portfyl vrací
**100 % zaplacené ceny**, nic nezadržuje, bez ohledu na verzi souhlasu u
objednávky. Po 14 dnech se nic nemění: smazání pracovního prostoru ihned zruší
předplatné, zbytek zaplaceného období se nevrací (s výjimkami čl. 8.3a písm. c)).
Okno, tolerance 15 minut a pořadí vrácení, zrušení a výmazu se nemění. Verze
souhlasu v pokladně je `2026-12-08` a slibuje plné vrácení. Text podmínek (čl. 6.1,
6.3, 8.3a, 15.1), zásad a kód jsou upraveny. Otázky pro právníka k poměrné části
(otázka 34) jsou touto změnou překonané; přibyla otázka 38 (slučitelnost plné
náhrady se zněním souhlasu s okamžitým zahájením).

## Rozhodnutí provozovatele (2026-12-06)

Odpovědi provozovatele na otevřené body; texty jsou podle nich upraveny.

- **Kontakt:** jen e-mail **support@portfyl.com**; telefonní číslo provozovatel
  nemá a řádek byl z podmínek (CS i EN) vypuštěn. Poučení o odstoupení i
  vzorový formulář používají e-mail. **Přehodnoceno 2026-12-07:** čl. 6 odst. 1
  písm. c) směrnice 2011/83 (ve znění 2019/2161) žádá telefonní číslo **i** e-mail;
  rozsudek C-649/17 Amazon se týkal staršího znění. Telefon je třeba doplnit
  (plán `2026-12-07-portfyl-legal-update-2`, A1).
- **DPH:** provozovatel **je plátcem DPH**; podmínky (čl. 1) to uvádějí. DIČ se
  v podmínkách neuvádí (u fyzické osoby se odvozuje od rodného čísla a pro
  spotřebitele ho zákon v podmínkách nevyžaduje). Daňové otázky viz bod 2 a
  otázka 33.
- **Otisky proti zneužití zkušebního období** (e-mail a účet u brokera,
  historie transakcí): uchování **90 dní** (dříve 12 měsíců); otisk IP adresy
  zůstává 30 dní.
- **Pozvánky do uzavřené bety:** e-mailová adresa se smaže **90 dní** po vypršení
  nebo zrušení pozvánky; přijatá pozvánka zůstává, dokud má člověk účet (bez ní se
  během bety nepřihlásí), a smaže se **ihned** při smazání účtu.
- **Neon:** databáze běží v AWS Europe Central 1 (Frankfurt), `aws-eu-central-1`;
  region ověřil provozovatel v konzoli 2026-12-06.
- **Neověřené účty Firebase:** automatické odstranění po 30 dnech je
  implementováno v denní úloze; nejdřív běží asi týden ve zkušebním režimu
  (dry run), pak se zapne. Text zásad zůstává „odstraníme automaticky po 30
  dnech“; v provozu se ověří po zapnutí (značka v zásadách zůstává).
- **PostHog:** analytika zůstává vypnutá; provozovatel ji chce později zapnout.
  Před zapnutím musí být (1) podepsána DPA, (2) implementováno smazání osoby v
  PostHogu při smazání účtu a (3) znovu provedeno DPIA screening. Text zásad o
  PostHogu se nemění.
- **DPA u dodavatelů:** provozovatel se domnívá, že byly přijaty, ale není si
  jistý; značky OVĚŘIT zůstávají.

## Rozhodnutí provozovatele (2026-10-18)

- Provozovatel a správce: **Jakub Zoubek**, OSVČ, místo podnikání
  Brusinková 1983, 252 28 Černošice.
- Kontakt pro podporu, ochranu osobních údajů a bezpečnost:
  **support@portfyl.com**.
- Služba je jen pro osoby **18+**.
- Placené tarify **jen měsíčně** (změna 2026-10-28): Investor **5,99 €**,
  Pro **9,99 €** měsíčně vč. DPH; roční tarify zatím nejsou. **Zkušební
  období 10 dní**.
- Platby přes **Stripe Managed Payments** (Stripe/Link jako *Merchant of
  Record*) – rozhodnuto 2026-10-28, viz bod 2.
- Data po zrušení účtu smazat **co nejdříve**.
- Dokumenty v **češtině i angličtině**.

## Změny 2026-11-22 (porovnání s konkurencí, výhradně podle práva EU/ČR)

Texty se srovnávaly s dokumenty konkurenční služby, ale přebíralo se jen to,
co vyžaduje nebo opravňuje právo EU (přednostně) a ČR. Ustanovení
v americkém stylu (zákaz refundací, zkrácené promlčení, cizí soud, marketing
bez souhlasu) se nepřebírala.

- **Podmínky:**
  - 3.1 „alespoň 18 let“ (dříve „starší 18 let“). Hranice 18+ je smluvní
    podmínka provozovatele, zákon ji nevyžaduje.
  - 3.6–3.7 pracovní prostor je osobní a sdílení se nenabízí (v kódu je jen
    role owner).
  - 5.5 neúspěšná platba.
  - 6 přepsán podle směrnice 2011/83/EU (čl. 9, 14 odst. 3, 16 písm. a)).
  - 8.2 přesný rozsah exportu; 8.3 a 15.1 nevratné okamžité smazání.
  - 9 pověření a odvolání API klíče.
  - 10 zakázané užití a výjimka pro sdílení vlastních výsledků.
  - Nové čl. 11 (duševní vlastnictví a licence) a 12 (zpětná vazba).
  - 13.1 dostupnost bez dotčení práv z vad.
  - 14 strop odpovědnosti jen vůči podnikatelům.
  - 17.4 salvátorská klauzule.
  - Původní čl. 11–15 jsou nyní 13–17.
- **Zásady:**
  - Brevo jako zpracovatel transakčních e-mailů.
  - Co předáváme Stripe.
  - Oddíl Děti.
  - Konkrétní doby uložení, zálohy „nejvýše 7 dní“.
  - Stížnost i u dozorového úřadu jiného členského státu (čl. 77 GDPR).
  - Záznam o přijetí podmínek.
- **Nové:** stránka Zabezpečení (`security-cs.md` / `security-en.md`, `/security`)
  a `/.well-known/security.txt`. Kontakt pro bezpečnost je support@portfyl.com.
- **Nové otevřené značky** k posouzení:
  - `[[OVĚŘIT]]` u § 1837 a § 1832 OZ (čl. 6) a u licenčních ustanovení
    (čl. 11, § 2358 a násl. OZ);
  - `[[PRÁVNÍK: výše stropu]]` (čl. 14);
  - `[[OVĚŘIT]]` / `[[DOPLNIT]]` u Brevo (smluvní strana, DPA, předání mimo
    EHP, doba uchování);
  - `[[PRÁVNÍK]]` u právního základu záznamu o přijetí podmínek.

## Změny 2026-11-24 (odstoupení od smlouvy, smazání s předplatným, ochrana osobních údajů)

Pozadí: rozhodnutí provozovatele z 2026-11-24 a dvě předběžné AI kontroly
(spotřebitelské právo; ochrana osobních údajů). Nejsou to právní posudky;
články předpisů byly čteny jen v kopiích (EUR-Lex a zakonyprolidi.cz nebyly
dostupné). **Všechno níže je k ověření právníkem.**

**Proč:**

- **SDEU C-234/25 Sky Österreich (9. 7. 2026, tisková zpráva 97/26):** dynamická
  služba, která se přizpůsobuje uživateli, nemůže o právo na odstoupení přijít
  tím, že spotřebitel souhlasí s okamžitým zahájením; při odstoupení dluží jen
  „přiměřenou náhradu“, zásadně podle doby užívání. Dosavadní text „zahájením
  ztratím právo na odstoupení“ byl proto nesprávný a musí zmizet všude (podmínky,
  zaškrtávací pole v pokladně, FAQ). Plný rozsudek nebyl čten.
- **Politika provozovatele:** do 14 dnů od **první placené objednávky** (ne od
  registrace, ne od zkušebního období) se vrací **100 %** zaplacené ceny, bez
  výpočtu a sporů (nad zákonné minimum, které by dovolovalo poměrnou část).
  Po 14 dnech se při dobrovolném ukončení zbývající období nevrací.
- **Smazání pracovního prostoru s předplatným** předplatné ihned ukončí: do 14
  dnů jde o odstoupení a plnou refundaci, později se zbytek období nevrací
  (zákazník to výslovně potvrdí v okně; může místo toho předplatné nejprve
  zrušit a smazat až po konci období). Práva z vadného plnění (směrnice 2019/770)
  zůstávají.
- **Stripe/Link** je prodejce (Merchant of Record). Refund může provést i Link
  (do 60 dnů; po 48 hodinách bez odpovědi provozovatele). Vlastní refund přes
  API je v dokumentaci Stripe popsán, **zrušení předplatného přes
  `DELETE /v1/subscriptions` v Managed Payments v dokumentaci potvrzeno není** a
  musí se vyzkoušet v testovacím režimu před spuštěním plateb (viz
  [../operations/withdrawal-refund.md](../operations/withdrawal-refund.md)).
- **Platby jsou v produkci dál vypnuté** (`PORTFYL_BILLING_ENABLED` není
  nastaveno); nic z toho není nasazeno.

**Podmínky (CS i EN, čísla článků beze změny):**

- Hlavička: „Poslední aktualizace textu 24. 11. 2026“, verze 0.2. (Kód:
  `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION` = `2026-11-24`.)
- Čl. 1: kdo je smluvní strana a vůči komu se uplatňuje odstoupení; značky
  pro DIČ a telefon.
- Čl. 2.3 a 2.4: informativní povaha dat bez vyloučení práv z vad; nová
  informace o funkčnosti a slučitelnosti (§ 1820 odst. 1 písm. r), s) OZ).
- Čl. 3.1 a 15.2: vrácení nevyčerpané části při zrušení účtu nezletilého nebo
  při zrušení bez podstatného porušení.
- Čl. 5.1, 5.3: sjednocení, kdo je prodejce a kdo vrací; zrušení nevrací zaplacené
  období. Čl. 5.4: konkrétní důvody změny ceny, 30 dní předem, právo zrušit
  do 30 dnů od oznámení nebo změny (později z nich).
- **Čl. 6 přepsán:** 14 dnů od první placené objednávky; způsob (jakékoli
  jednoznačné prohlášení, e-mail, smazání pracovního prostoru do 14 dnů,
  vzorový formulář); plná refundace jako politika nad zákonné minimum; kdo
  vrací; po 14 dnech bez refundace. Odstraněna všechna tvrzení, že zahájení
  služby právo ukončuje, i věta o zániku při úplném poskytnutí.
- **Vzorový formulář a poučení:** ověřeno z textu nařízení vlády č. 29/2023 Sb.
  ve znění č. 66/2026 Sb. (účinné od 19. 6. 2026; ruší dřívější č. 363/2013 Sb.).
  Znění poučení a formuláře je převzato, upraveno jen o plnou refundaci. Anglický
  překlad není oficiální (vychází z přílohy I(B) směrnice 2011/83/EU).
  Doplněk pro tlačítko (pokyn č. 4 českého NV; v příloze I A směrnice 2011/83 je to
  bod 3, české číslování ověřit) se vkládá jen tehdy, je-li provozovatel
  povinen tlačítko nabízet; zatím vynecháno (viz „Co musí doplnit provozovatel“).
  **Pozn. 2026-12-07:** tlačítko nabízet povinen je (čl. 11a směrnice 2011/83), proto
  se doplněk má vložit.
- Čl. 7.3: vrácení ceny i za dobu po ukončení (čl. 16 odst. 1 směrnice 2019/770);
  čl. 7.4: spotřebitel se může obrátit na soud, i v místě svého bydliště
  (nařízení č. 1215/2012).
- **Čl. 8.3 a 15.1:** nové znění podle rozhodnutí (včetně návrhu věty od
  předběžné kontroly); již neplatí, že lze smazat jen prostor se zrušeným
  předplatným.
- Čl. 9.3, 14.2: povaha dat jako informace, ne vyloučení práv z vad.
- Čl. 13.2 a 16: oprávněné důvody změny, 30 dní, právo ukončit bez sankce do 30
  dnů od oznámení nebo změny (čl. 19 směrnice 2019/770).

**Zásady (CS i EN):**

- Hlavička jako u podmínek; doplněna jen ověřitelná fakta (region Neon,
  údaje o předplatném); neověřené zůstává jako značka (viz seznam níže).
- Nedokončená registrace: čekající záznam o přijetí podmínek a neověřený účet
  se odstraní nejpozději po 30 dnech (kód: `purge_stale_pending`, denní úloha
  `account_deletion_cleanup`).
- Co o předplatném skutečně uchováváme (`billing_customers`, `subscriptions`:
  smažou se s prostorem) a co ne (doklady má Stripe/Link jako samostatný správce;
  `stripe_events` zůstávají, lhůta čeká na rozhodnutí).
- Smazání účtu: seznam výjimek z okamžitého výmazu (otisky proti zneužití
  zkušebního období, `stripe_events`, Stripe/Link, Brevo, PostHog až 1 rok,
  podpora 1 rok, logy 30 dní) a vyřízení námitky/výmazu otisku.
- Google jako příjemce a samostatný správce při přihlášení; popis skriptu
  Google byl v této verzi (2026-12-06) zastaralý, od 2026-12-07 viz níže
  (načte se až po najetí, zaměření, stisku nebo dotyku tlačítka Google).
- Nový podklad: [../compliance/trial-fingerprint-balancing-test.md](../compliance/trial-fingerprint-balancing-test.md)
  (test vyváženosti; zkrácení z 12 měsíců na **90 dní** rozhodnuto 2026-12-06).
- `data-processing-inventory.md`: číslo schématu exportu 9 (dříve 8).

## Změny 2026-11-29 (doporučovací program, návrh za vypínačem)

Pozadí: rozhodnutí vlastníka D1 k doporučovacímu programu (plán růstových
kanálů, G5). Program je ve vývoji za vypínačem `PORTFYL_REFERRALS_ENABLED`
(výchozí vypnuto) a nezapíná se dřív než platby (`PORTFYL_BILLING_ENABLED=1`)
a než ho projdete vy a bezpečnostní revize. **Nic z toho není revidováno
právníkem ani nasazeno.**

- **Podmínky (CS i EN):** nový čl. **4a** Doporučovací program (4a.1 až 4a.8),
  vložený za čl. 4, aby se nezměnilo číslování ostatních článků. Značky
  `[[PRÁVNÍK]]`, `[[ROZHODNOUT]]` a `[[DOPLNIT]]` v něm označují nerozhodnuté
  body.
- **Zásady (CS i EN):** nová kategorie údajů „Doporučovací program“ (čl. 2),
  dva nové účely (čl. 3: provoz programu, kontrola zneužití), věta o
  automatickém tichém odmítnutí doporučení (čl. 3), řádek o době uchování
  (čl. 6, doplní se) a rozšíření práva vznést námitku (čl. 7).
- Hlavička (datum a verze) i `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION`
  se **nezměnily**; zvýšení verze (a oznámení změny podle čl. 16) je
  rozhodnutí před zveřejněním, ne součást tohoto návrhu. Veřejné stránky
  `/terms` a `/privacy` čtou tyto soubory přímo, takže nový článek se na nich
  zobrazí jako nerevidovaný návrh se značkami „čeká na doplnění“.
- Co je rozhodnuto (D1): pozvaný dostane běžné zkušební období; odměna
  doporučovatele je 1 měsíc Pro po první zaplacené faktuře pozvaného, jako
  přístupové právo (ne Stripe kupón); limit 12 odměněných doporučení na
  doporučovatele za rok; doporučovatel vidí jen počty. Co **není** rozhodnuto:
  Stripe kredit pro platícího doporučovatele (viz bod 11 d), vrácení odměny
  při vrácení první platby, jak se program mění a ukončuje, doba uchování
  záznamů.

## Změny 2026-12-07 (posouzení podle práva k 12/2026 a návrhy znění)

Podklad: `docs/compliance/2026-12-07-posouzeni/2026-12-07-posouzeni-pravnich-dokumentu.md`
a `docs/compliance/2026-12-07-posouzeni/2026-12-07-navrhy-zneni-podminek.md`
(rozbor a zdroje). Texty zapracovány do CS i EN verze podmínek, zásad a stránky
Zabezpečení (verze 0.3).

- **Podmínky, nový čl. 8.3a** shrnuje do jednoho místa, co se děje při smazání
  účtu nebo zrušení uprostřed zaplaceného období: do 14 dnů celá cena (varianta
  B; 2026-12-07 nakrátko nahrazena variantou A, od 2026-12-08 je celá cena
  znovu platným pravidlem), po 14 dnech zbytek období nevrací, výjimky (vada, změna
  služby nebo ceny, zrušení účtu ze strany Portfylu), výmaz údajů není
  podmíněn platbou. Čl. 6.5, 8.3 a 15.1 na něj jen odkazují.
- **Čl. 8.6 (Data Act, kapitola VI):** export dat bez poplatků, po ukončení
  jinak než smazáním 30 dnů na stažení. Čl. 15.2: export i při blokaci účtu.
- **Čl. 10.3 a 15.2 (DSA čl. 14, 16, 17):** oznamování protiprávního obsahu,
  odůvodnění blokace.
- **Čl. 5.6 (§ 1824a OZ):** potvrzení smlouvy e-mailem.
- **Čl. 6.2:** trvalé znění o tlačítku podle § 1830a OZ (zákon č. 159/2026 Sb.,
  český termín 1. 1. 2027; směrnice 2011/83 čl. 11a povinnost obsahuje už nyní,
  viz oddíl B), umístění označeno k ověření.
- **Čl. 7.1 (aktualizace, důkazní břemeno), 7.4 (dozor, kodex), 9.3 (zpoždění
  dat jako vlastnost služby; samo o sobě nestačí, odchylka od objektivních
  požadavků vyžaduje výslovné a samostatné přijetí, čl. 8 odst. 5 směrnice
  2019/770), 2.3 (hodnocení analytiků), 16 (výčet důvodů změn).**
- **Zásady:** text o skriptu Google opraven podle kódu (načte se až po najetí,
  zaměření nebo kliknutí na tlačítko).
- Čl. 1: pole pro telefon (rozhodnutí vlastníka).

## Změny 2026-12-06 (oprava po právní revizi: prodávající, odstoupení, zásady)

Pozadí: [../compliance/2026-12-06-legal-review/](../compliance/2026-12-06-legal-review/)
(revize a ověřovací zprávy 01 až 05). Texty zůstávají **nerevidovanými
návrhy**; hlavička (datum a verze) i `LEGAL_TERMS_VERSION` /
`LEGAL_PRIVACY_VERSION` se **nezměnily**.

- **Podmínky (CS i EN), čl. 5:** prodávajícím je **provozovatel**. „Sold
  through Link, LLC“ je jen *merchant of record* a platební partner (vybírá
  platbu, řeší daň, vystavuje doklady o platbě); podle podmínek Stripe Managed
  Payments (§ 2.1(a), § 10) není prodávajícím. Za službu, vady i odstoupení
  odpovídá provozovatel; odstoupení lze poslat provozovateli i přes podporu
  Link. Automatické obnovení je řečeno výslovně (měsíčně, do zrušení, účinek ke
  konci období).
- **Podmínky, čl. 6 (odstoupení):** lhůta 14 dnů končí koncem 14. dne po
  objednávce (Europe/Prague) a při víkendu či svátku se posouvá na nejbližší
  pracovní den; souhlas s okamžitým zahájením právo u měsíčního předplatného
  neodstraňuje a Portfyl vrací celou cenu. Tlačítko „Odstoupit od smlouvy“,
  formulář, tlačítko „Potvrdit odstoupení od smlouvy“ a potvrzení
  e-mailem s obsahem, datem a časem (§ 1830a OZ, zák. č. 159/2026 Sb.; 1. 1. 2027
  je jen český termín, směrnice čl. 11a to vyžaduje už nyní).
  Věta „jen jednou“ je pryč; nový čl. 6.6 (změna tarifu, nová objednávka po
  ukončení).
- **Podmínky, čl. 4:** zkušební období 10 dní Pro bez karty, jedno na osobu;
  srozumitelně uvedeno, kdy se nepřizná (jednorázové e-mailové domény, stejná
  schránka v kanonickém tvaru, více než 3 zkušební období z jedné sítě za 30
  dnů, shoda účtu u brokera či historie) s odkazem na zásady. Aplikace
  nesděluje, která kontrola zasáhla.
- **Zásady (CS i EN):** Firebase Authentication zpracovává údaje **jen v USA**
  (DPF + SCC); „Neon, LLC (společnost skupiny Databricks)“; noví příjemci s
  účelem a údaji (Brevo: e-mail o novém přihlášení; Polymarket: adresa
  peněženky; Alpha Vantage, OpenFIGI, Shibui: tickery a ISIN); „pseudonymizovaný“
  místo „anonymizovaný“ (SDEU C-413/23 P); provozní záznamy 30 dní u Googlu v
  regionu k rozhodnutí; úložiště tajných hodnot (Secret Manager) region k
  rozhodnutí; neověřené účty Firebase se mají automaticky odstraňovat po 30
  dnech (po nasazení úklidu ověřit); pozvánky do uzavřené bety s dobou uchování
  k rozhodnutí.
- **Neměněno záměrně:** řádky o zálohách, o záznamu o výmazu a odrážku o
  dokladech u platebního partnera mění jiná větev (`fix/erasure-t4`); soubory
  `security-*.md` také ne.

## Otevřené body

### 1. Vyřešeno – AI asistent odstraněn

Hostovaný AI asistent (DeepSeek, Čína) byl 2026-10-18 z aplikace úplně
odstraněn, včetně uložených klíčů v databázi (migrace `0024_remove_ai_assistant`).
Podmínky ani zásady proto AI nezmiňují. Pokud se AI v budoucnu vrátí, je nutné
nejdřív vybrat poskytovatele se smlouvou o zpracování (DPA) a zpracováním v EU
nebo v rámci Data Privacy Framework a dokumenty doplnit.

### 2. Vyřešeno – Stripe Managed Payments (Merchant of Record)

Provozovatel zvolil **Stripe Managed Payments**. **Oprava 2026-12-06:**
dřívější verze tohoto bodu a podmínek tvrdila, že prodávajícím je Stripe/Link.
To neplatí: podle podmínek Stripe Managed Payments (§ 2.1(a), § 10) je
prodávajícím **provozovatel (Portfyl)** a společnost **Sold through Link,
LLC** je *merchant of record* a platební partner, který vybírá platbu, řeší
daň a vystavuje doklady o platbě (zákazník vidí „Sold through Link“, na
výpisu `LINK.COM* PORTFYL`). Stripe podle své dokumentace:

- odvádí DPH ve všech státech, vystavuje doklady a posílá potvrzení;
- vyřizuje platební podporu, spory (chargebacky) a správu předplatného na
  webu link.com;
- uplatňuje zákonné lhůty pro odstoupení („regional cooling off periods“);
- smí v odůvodněných případech vrátit platbu **do 60 dnů**; pokud provozovatel
  na dotaz Stripe neodpoví do **48 hodin**, může refundovat bez jeho souhlasu.

Poplatek: 1,5 % (EEA karta) + 3,5 % za Managed Payments + 6,50 Kč za platbu.

Podmínky (čl. 5 a 6) a zásady (část 4) jsou na tuto variantu přepsané.
**K doplnění:** sídlo společnosti Sold through Link, LLC – uvádějí ho
podmínky pro kupující na platební stránce.

Zdroje: [How Managed Payments works](https://docs.stripe.com/payments/managed-payments/how-it-works),
[Managed Payments eligibility](https://docs.stripe.com/payments/managed-payments/eligibility).

**Daňová stránka (opraveno 2026-12-06, otázka pro daňového poradce):**
dřívější věta „provozovatel neprodává spotřebitelům, ale platformě Stripe“
neodpovídá podmínkám Stripe Managed Payments, podle nichž je prodávajícím
provozovatel a Link je merchant of record. Jak se prodej spotřebitelům a
plnění platebního partnera promítne do DPH (místo plnění, režim OSS, souhrnné
hlášení, započítání do obratu pro plátcovství, identifikovaná osoba kvůli
přijímaným zahraničním službám) je **otevřená otázka pro daňového poradce**;
žádné z dřívějších tvrzení se nepovažuje za ověřené.

**Doplnění 2026-12-06:** provozovatel **je plátcem DPH**. Otevřená otázka pro
daňového poradce (otázka 33): jak se plátcovství provozovatele snoubí s tím, že
prodej spotřebiteli zpracovává Link jako merchant of record, tedy kdo vykazuje
DPH z prodeje spotřebitelům a co Portfyl fakturuje společnosti Link (například
zda a jak se fakturuje plnění vůči Link, v jakém režimu a s jakým výkazem).

### 3. Odstoupení od smlouvy a vracení peněz

**Stav k 2026-11-24** (nahrazuje dřívější návrh s poměrnou náhradou): čl. 6
podmínek dává spotřebiteli 14 dnů od první placené objednávky (čl. 9 směrnice
2011/83/EU, § 1829 OZ) a **vrací celou zaplacenou cenu** jako politiku
provozovatele nad zákonné minimum (zákon by dovoloval poměrnou část za dobu
užívání, čl. 14 odst. 3 směrnice, § 1834 OZ). Zahájení služby právo
na odstoupení neukončuje. Text zaškrtávacího pole v pokladně (`Pricing.jsx`,
`ConnectStep.jsx`) a `CHECKOUT_CONSENT_VERSION` mění samostatná změna kódu
(2026-11-24); v pokladně má být výslovný souhlas s okamžitým zahájením a odkaz na
podmínky odstoupení. Doplněno:

- **Stav 2026-12-06:** čl. 6 už nepoužívá formulaci „jen jednou“; 14denní
  lhůta končí koncem 14. dne po objednávce (Europe/Prague) a při víkendu či
  svátku se posouvá na nejbližší pracovní den (posun je právně nejistý, viz
  otázka 24). Nová objednávka po ukončení předplatného je nová smlouva s novou
  lhůtou; u změny tarifu je to otevřené (otázka 25).
- Měsíční obnovení novou lhůtu nezakládá. Podle rozsudku SDEU C-565/22 (Sofatutor, 5. 10. 2023) to platí
  i po bezplatném zkušebním období, je-li spotřebitel předem jasně informován
  o ceně a o tom, že po zkušebním období začne platit
  ([shrnutí](https://pravniprostor.cz/clanky/obcanske-pravo/dobra-zprava-pro-podnikatele-spatna-pro-spotrebitele-v-pripade-online-predplatnych-bezi-jen-jedna-lhuta-pro-odstoupeni-od-smlouvy)).
- Bez řádného poučení se lhůta prodlužuje až o 12 měsíců.
- Slib 60denních refundací Stripe zůstává z čl. 6.4 vypuštěn (politika třetí
  strany); čl. 6.4 uvádí jen, že vrácení provede provozovatel přes Platebního
  partnera, případně přímo on.

**K ověření:** viz otázky 1 až 6 v oddíle „Otázky pro právníka“ níže.

### 4. Zkušební období bez karty

Návrh předpokládá, že 10denní zkušební období **nevyžaduje kartu** a po
skončení se účet přepne na Free (bez automatického stržení peněz). Pokud by
zkušební období vyžadovalo kartu a automaticky přecházelo v předplatné, je
nutné přepsat čl. 4.3 a před prvním stržením uživatele upozornit.

Od 2026-11-19 je zkušebním tarifem **Pro**. Podmínky (čl. 4.3, 4.5, 4.6)
popisují i to, že zkušební období lze nepřiznat nebo předčasně ukončit, pokud
stejná schránka, síť, účet u brokera nebo historie transakcí už zkušební období
měly. Technické řešení a otevřené otázky jsou v bodě 10.

### 5. Rychlost smazání dat


Od 2026-11-18 kód maže účet **okamžitě** (rozhodl provozovatel): po novém
přihlášení, napsání názvu pracovního prostoru a upozornění s 10sekundovým
časovačem. Odvolání není možné; žádná ochranná lhůta neexistuje (dříve 30 dní).
Pouze žádosti naplánované před touto změnou dokončuje denní úloha. Zálohy
databáze (Neon PITR) dnes drží 6 hodin; pro veřejný provoz plán počítá
s nejméně 7 dny, a právě tuto dobu musí zásady uvádět jako dobu, po kterou
smazaná data mohou zůstat v záloze.

### 6. Identifikační údaje provozovatele

IČO je **67772366** (doplněno 2026-10-18). Provozovatel **je plátcem DPH**
(doplněno 2026-12-06); DIČ se v podmínkách neuvádí. Ověřit také, že živnostenské oprávnění pokrývá
poskytování softwaru (volná živnost, obor „Poskytování software, poradenství
v oblasti informačních technologií…“).

### 7. Práva k tržním datům

Ceny a fundamentální údaje dnes pocházejí z Yahoo/yfinance, jehož podmínky
komerční použití nedovolují. Před placenou verzí je nutné vybrat licencovaného
poskytovatele dat a podle jeho licence upravit čl. 9.3 a 10 podmínek.

### 8. Úpravy aplikace před spuštěním (technické úkoly)

- ~~Registrace: zaškrtávací pole „Je mi 18 let a souhlasím s obchodními
  podmínkami“ + odkaz na zásady; uložit verzi a čas souhlasu.~~ Hotovo
  2026-11-22: tabulka `terms_acceptances` (migrace `0029`), verze v
  `backend/legal_acceptance.py`; přijetí zásad se ukládá jako „informace
  poskytnuta“, ne jako souhlas podle GDPR. Při každé změně textu podmínek nebo
  zásad zvýšit `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION`.
- Veřejné stránky `/terms`, `/privacy` a nově `/security` (CZ/EN) a odkazy
  v patičce webu i aplikace; `/.well-known/security.txt` (RFC 9116, platnost
  do 2027-10-22 – před vypršením obnovit).
- Pokladna (Stripe Checkout s Managed Payments): výslovná žádost o okamžité
  zahájení služby (k bodu 3); URL obchodních podmínek a zásad nastavit ve
  Stripe (Settings → Public details / Checkout), aby se na platební stránce
  zobrazovaly.
- Ve Stripe Dashboardu udržovat aktuální e-mail podpory (support@portfyl.com)
  a odpovídat na dotazy Stripe do 48 hodin (k bodu 2).
- Případná změna lhůty pro smazání účtu (k bodu 5).

### 9. K ověření právníkem

- Akt o digitálních službách (DSA): rozsah povinností pro malý podnik, který
  ukládá data zadaná uživatelem (kontaktní místo je v čl. 17.1).
- Omezení odpovědnosti (čl. 14): strop nyní jen vůči podnikatelům, vůči
  spotřebiteli odpovědnost podle zákona (§ 1814 a § 2898 OZ, směrnice 93/13/EHS
  příloha bod 1 písm. b)); ověřit výši stropu.
- Rovnocennost české a anglické verze (čl. 17.3).
- Zda smí PostHog odesílat bezcookiové souhrnné události bez souhlasu.
- Ověření DPA, certifikací DPF a regionů u Google Cloud, Firebase, Neon,
  Cloudflare, PostHog a Sentry (a zda je Sentry v produkci zapnutý).
- Lhůta uchování údajů o předplatném podle daňových předpisů.
- Změny zásad z 2026-11-14 (česká i anglická verze): nová kategorie „požadavky
  na brokery“ (název brokera zadaný uživatelem, propojený s účtem, smazaný
  spolu s účtem) v čl. 2 a 6 a nové klíče úložiště `portfyl_intended_broker`,
  `portfyl_preferences_confirmed` a `portfyl_getting_started:<workspaceId>`
  v čl. 8. Vyžadují kontrolu právníkem, zejména zda je lze uvádět mezi
  nezbytným úložištěm bez souhlasu.
- Pověřenec pro ochranu osobních údajů: potvrdit, že není povinný.
- Změny z 2026-11-19 (česká i anglická verze): zkušební období Pro, klíčované
  otisky proti jeho zneužití (čl. 2, 3, 6, 7 zásad), kontrola Cloudflare
  Turnstile při vytvoření účtu (čl. 4 a 8 zásad, čl. 3.5 podmínek) a čl. 4.3,
  4.5, 4.6 podmínek. Otázky jsou v bodě 10.

### 10. Ochrana zkušební doby (HMAC otisky, Turnstile)

Co kód dělá (podklad: [../compliance/data-processing-inventory.md](../compliance/data-processing-inventory.md)):
nové pracovní prostory dostanou 10 dní tarifu Pro bez karty. Aby šlo zkušební
období využít jen jednou na osobu, ukládáme jen klíčované otisky (HMAC-SHA256),
nikdy surový e-mail, IP adresu ani číslo účtu u brokera: kanonický e-mail
(90 dní, zůstává i po smazání účtu), IP adresu (30 dní), čísla účtů u
brokerů a identifikátory 5 nejstarších transakcí (90 dní). Při shodě se
zkušební období nepřizná, nebo se předčasně ukončí; účet zůstává na Free. Při
vytvoření nového účtu navíc běží kontrola Cloudflare Turnstile.

Otevřené otázky:

1. Test vyváženosti pro oprávněný zájem (čl. 6 odst. 1 písm. f) GDPR) u
   záznamů proti zneužití zkušebního období.
2. Jsou klíčované otisky (HMAC) osobními údaji, a jak se uchování otisku e-mailu
   a účtu u brokera po smazání účtu snáší s právem na výmaz (čl. 17 GDPR)?
3. Čl. 22 GDPR: je automatizované nepřiznání nebo ukončení zkušebního období
   rozhodnutím s významnými účinky?
4. Transparentnost: zkontrolovat znění v aplikaci. Banner a stránka Ceník
   používají tyto čtyři anglické věty (a jejich překlady do 8 jazyků):
   „This account starts on the Free plan, because a free trial was already used
   for this e-mail address or network.“; „Your Pro trial ended early, because
   this broker account already had a free trial in another Portfyl account. Your
   data stays; anything over the Free limits is read-only.“; „Your Pro trial
   ended early, because the same transaction history already had a free trial in
   another Portfyl account. Your data stays; anything over the Free limits is
   read-only.“; „When the trial ends, the account moves to the Free plan unless
   you subscribe. Nothing is charged automatically.“
5. Spotřebitelské právo: tvrzení na úvodní stránce „každý nový účet dostane
   10 dní“ vs. nepřiznání zkušebního období (čl. 4.5 podmínek).
6. Role Cloudflare u Turnstile (zpracovatel, nebo samostatný správce), DPA, a
   zda kontrola zařízení spadá pod výjimku „nezbytně nutné“ podle ePrivacy.
7. Minimalizace údajů u otisků historie transakcí (5 nejstarších transakcí,
   shoda alespoň 3 z 5).

### 11. Doporučovací program (návrh 2026-11-29, za vypínačem)

Co kód (podle plánu G5 a rozhodnutí D1) dělá: každý uživatel má osobní
doporučovací odkaz `https://portfyl.com/?ref=<kód>` (náhodný kód, ne e-mail ani
ID). Pozvaný dostane **běžné** zkušební období; kód jen přiřadí doporučovatele.
Doporučovatel získá **1 měsíc Pro**, až pozvaný pracovní prostor poprvé
**zaplatí fakturu**; je to přístupové právo vedené u nás (ne kupón u Stripe).
Nejvýše 12 odměněných doporučení na doporučovatele za rok. Kontrola zneužití
znovu používá klíčované otisky ze zkušebního období; doporučení, které se s
doporučovatelem shoduje, se **tiše odmítne**. Doporučovatel vidí jen počty
(např. „2 přátelé se přidali, 1 odměna“), nikdy kdo; odmítnutá doporučení a
jejich důvody se nikdy nevracejí. Tři nové globální tabulky (`referral_codes`,
`referrals`, `referral_rewards`) nesou jen ID uživatelů, žádná data portfolia.
Podmínky: čl. 4a; zásady: čl. 2, 3, 6, 7.

Otevřené otázky:

a) **Odměna jako přístupové právo.** Je „1 měsíc Pro“ bez peněžní hodnoty,
   nepřevoditelný a nevyplatitelný, správně popsán v čl. 4a.4? Je to
   protiplnění, nebo bezplatná výhoda, a má to dopad na čl. 4.3 až 4.6
   (zkušební období a jeho zneužití) a na čl. 15.2 (zrušení účtu za zneužití)?
   Co s odměnou, když je první platba pozvaného vrácena (odstoupením podle
   čl. 6, reklamací nebo chargebackem)? (Značka `[[ROZHODNOUT]]` v čl. 4a.3.)
   Je limit 12 za rok přiměřený a má být „rok“ kalendářní, nebo klouzavý?
b) **Spotřebitelská ochrana a nekalé praktiky.** Je odměna za doporučení
   v souladu se zákonem o ochraně spotřebitele a se směrnicí 2005/29/ES
   (příloha I, nekalé praktiky, zejména „pyramidové“ systémy), když odměna
   plyne jen z platby pozvaného a je omezena limitem? Má doporučovací odkaz nebo
   karta v aplikaci nést označení reklamního sdělení nebo uvádět odměnu a její
   podmínky a kdo za označení odpovídá, když odkaz sdílí uživatel (čl. 4a.6
   zakazuje nepravdivé údaje a spam)? Jsou podmínky programu dost jasné a
   dostupné předem (čl. 4a)?
c) **Osobní údaje.** Doporučovací kód (náhodný, spojený s uživatelem), vazba
   dvou uživatelů (doporučovatel, pozvaný) a stav/odměna jsou osobní údaje;
   doporučovatel dostává jen počty bez identity. Právní základ: plnění smlouvy
   (provoz programu) a oprávněný zájem (kontrola zneužití, znovupoužití
   otisků ze zkušebního období). Je znovupoužití otisků pro nový účel slučitelné
   s původním účelem a potřebuje nový test vyváženosti
   ([../compliance/trial-fingerprint-balancing-test.md](../compliance/trial-fingerprint-balancing-test.md))?
   Čím se řídí doba uchování a smazání při smazání účtu doporučovatele nebo
   pozvaného (čl. 17 GDPR; záznam o vazbě odhaluje třetí osobě, že spolu
   jsou propojeni)? Je vyloučeno, aby doporučovatel z počtů zpětně poznal
   konkrétního pozvaného (malá čísla)? Zásady (čl. 2, 3, 6, 7) jsou
   nerevidovaný návrh.
d) **Stripe kredit pro platícího doporučovatele (otevřená otázka).** Doporučovatel,
   který už platí, nemá z přístupového práva Pro nic: platí dál. Vlastník by pro
   něj chtěl Stripe kredit, ale **dokumentace Stripe Managed Payments
   (ověřeno 2026-11-29) kredit ani zůstatek zákazníka, ani slevy na
   předplatném nepotvrzuje ani nevylučuje**. Nejdřív to musí ověřit test
   v sandboxu. V této vlně se odměna takového doporučovatele jen **eviduje**
   jako získaná a na Stripe se neaplikuje; vypínač
   `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED` (výchozí vypnuto) nemá
   implementaci. Otázky pro právníka a daňového poradce, než se to případně
   zapne: je Stripe/Link jako prodejce (Merchant of Record) oprávněn a ochoten
   uplatnit kredit; jak se kredit nebo sleva promítne do DPH, daňových dokladů
   a dobropisů, které vystavuje Stripe/Link a ne my; jaký je vztah k
   odstoupení (čl. 6.3, vrácení „celé zaplacené ceny“, když by část ceny
   pokryl kredit); musí se spotřebitel
   o kreditu informovat předem. Čl. 4a.4 proto o Stripe kreditu **nic neslibuje**.
e) **Tiché odmítnutí podezřelých doporučení.** Doporučení, které se shoduje s
   doporučovatelem v otiscích ze zkušebního období (e-mail, síť, účet u
   brokera, historie), se odmítne bez upozornění doporučovatele i pozvaného
   a bez odměny. Je to v souladu se spotřebitelským právem a s transparentností
   (čl. 12 a 13 GDPR; čl. 22 GDPR, jde-li o rozhodnutí s významným účinkem na
   nárok)? Má se doporučovatel o odmítnutí dozvědět, nebo stačí obecný zákaz
   zneužití v čl. 4a.6? Navazuje na otázku 7 (odepření zkušebního období).

## Otázky pro právníka (souhrn k 2026-11-24)

Číslování je pevné; **NOVÉ** = přibylo 2026-11-24. Starší otázky zůstávají v
bodech 3, 9 a 10 výše a nejsou zde opakovány.

1. **NOVÉ** Kdo je při Stripe Managed Payments „podnikatelem“ (provozovatel,
   nebo Link): komu se odstoupení doručuje, kdo musí dát předsmluvní
   informace a potvrzení na trvalém nosiči?
2. **NOVÉ** Je SaaS „službou“ (čl. 16 písm. a), poměrná platba), nebo
   „digitálním obsahem“ (čl. 16 písm. m))? Tisková zpráva k C-234/25 říká, že
   dynamické předplatné je služba; plný rozsudek nebyl čten.
3. **NOVÉ** Stačí zaškrtávací pole v aplikaci před přesměrováním na Stripe (čl. 8
   odst. 8 směrnice)?
4. **NOVÉ** Je smazání účtu odstoupením? Musí se po smazání uchovat záznam o
   odstoupení a platbě?
5. **NOVÉ** Je trvalé nevrácení zbytku období po 14. dni přiměřené vůči čl. 15.3
   a 16 podmínek (příloha 93/13/EHS bod 1 písm. d))? Je nutná alternativa
   „zrušit ke konci období“ (podmínky ji nabízejí v čl. 5.3 a 8.3)?
6. **NOVÉ** Stav tlačítka pro odstoupení (§ 1830a OZ, v ČR podle zdrojů od
   1. 1. 2027; směrnice od 19. 6. 2026): přímý účinek směrnice? Vložit do poučení
   doplněk z pokynu č. 4 nařízení č. 29/2023 Sb. ve znění č. 66/2026 Sb. (v příloze
   I A směrnice 2011/83 je to bod 3; české číslování ověřit)?
7. **NOVÉ** Je tvrzení „každý nový účet dostane 10 dní“ klamavé, když lze
   zkušební období nepřiznat (antiabuzivní ochrany)? (Navazuje na bod 10.5.)
8. **NOVÉ** Je klíčovaný HMAC otisk osobním údajem a je 90 dní po smazání
   přiměřených (čl. 6 odst. 1 písm. f), recitál 47)? Jak vyřídit námitku/výmaz
   jednoho otisku? Viz
   [../compliance/trial-fingerprint-balancing-test.md](../compliance/trial-fingerprint-balancing-test.md).
9. **NOVÉ** Má minimální důkaz o přijetí podmínek přežít smazání účtu
   (promlčecí lhůty, čl. 17 odst. 3 písm. e))?
10. **NOVÉ** Je Cloudflare Turnstile „nezbytně nutný“ (§ 89 odst. 3 zák.
    č. 127/2005 Sb.)? Je Cloudflare zpracovatel, nebo samostatný správce?
11. **NOVÉ** Je Portfyl poskytovatelem hostingové služby podle aktu o digitálních
    službách (čl. 11, 12, 16)?
12. **NOVÉ** Jaké záznamy o předplatném musí Portfyl vést, když je prodejcem
    Stripe/Link?
13. **NOVÉ** Skript Google pro přihlášení se od 2026-12-06 nenačítá při zobrazení
    stránky, ale až když uživatel na tlačítko Google najede, zaměří ho, stiskne
    nebo se ho dotkne (`GoogleSignInButton.jsx`, `handleIntent`; `firebase.js`,
    `prepareGoogleSignIn`). Google tedy obdrží IP až po tomto projevu zájmu.
    Je to jako služba, kterou si uživatel výslovně vyžádal, v pořádku podle § 89
    odst. 3 zákona č. 127/2005 Sb. a ePrivacy a je popis v zásadách (Google jako
    příjemce a samostatný správce) dostatečný? Doplňující fakt: skript se
    načte i při otevření okna „Smazat pracovní prostor“ u uživatele přihlášeného
    přes Google, aby šlo znovu ověřit totožnost (`DataPrivacySettings.jsx`);
    v zásadách to zatím výslovně není.
14. **NOVÉ** Je lhůta 30 dnů pro neukončenou registraci (čekající záznam o přijetí
    podmínek, neověřený účet) přiměřená?
15. **NOVÉ** Jak dlouho smí zůstat technické záznamy `stripe_events` (jen
    identifikátory Stripe) po smazání účtu?
16. **NOVÉ** Antiabuzivní kontrola odmítá jednorázové e-mailové domény; kód to
    nepíše do podmínek (čl. 4.5 uvádí schránku, síť, účet u brokera, historii).
    Doplnit?
17. **NOVÉ** Anglický překlad vzorového formuláře a poučení: stačí, když oficiální
    je jen český text (nařízení č. 29/2023 Sb.)?
18. **NOVÉ (2026-11-29)** Doporučovací program: je odměna „1 měsíc Pro“ jako
    přístupové právo bez peněžní hodnoty správně pojatá a co s ní při vrácení
    první platby pozvaného? (Bod 11 a.)
19. **NOVÉ (2026-11-29)** Je odměna za doporučení slučitelná se zákazem
    nekalých obchodních praktik a je nutné označit doporučovací odkaz jako
    reklamní sdělení? (Bod 11 b.)
20. **NOVÉ (2026-11-29)** Doporučovací kód a vazba doporučovatel–pozvaný jako
    osobní údaje: právní základ, znovupoužití otisků ze zkušebního období,
    doba uchování, smazání, počty bez identity. (Bod 11 c.)
21. **NOVÉ (2026-11-29)** Stripe kredit pro platícího doporučovatele u
    Managed Payments (Merchant of Record Stripe/Link): možnost, DPH a
    dobropisy; do vyjasnění se slíbit nesmí. (Bod 11 d.)
22. **NOVÉ (2026-11-29)** Tiché odmítnutí podezřelých doporučení bez
    upozornění: transparentnost a čl. 22 GDPR. (Bod 11 e.)

Doplnění 2026-12-06 (otázka 1 je tím z větší části zodpovězena podle podmínek
Stripe Managed Payments: podnikatelem je provozovatel, Link je merchant of
record; ověřit právníkem, zda to platí i vůči spotřebiteli):

23. **NOVÉ (2026-12-06)** Prodávající a merchant of record: stačí, že podmínky
    jmenují provozovatele jako prodávajícího a Sold through Link, LLC jako
    platebního partnera? Jak se to projeví v předsmluvních informacích, na
    dokladu o platbě (podle podmínek Stripe faktura „ve jménu prodávajícího“,
    § 4.1(b)) a u odpovědnosti za vady? A je v pořádku, že odstoupení lze poslat
    i podpoře Link a že ji Link předá provozovateli (předpoklad, neověřeno)?
24. **NOVÉ (2026-12-06)** Výpočet lhůty pro odstoupení: konec 14. dne po
    objednávce o 24:00 (Europe/Prague) a posun na nejbližší pracovní den při
    víkendu či svátku (§ 1829, § 605, § 607 OZ, nařízení č. 1182/71). Je posun
    ve prospěch spotřebitele správně, a smí být pro spotřebitele takto
    zjednodušen?
25. **NOVÉ (2026-12-06)** Zakládá změna tarifu (Investor na Pro a zpět) novou
    lhůtu pro odstoupení, nebo je to změna jedné smlouvy (C-565/22 Sofatutor
    nechává otevřené)? Nová objednávka po ukončení předplatného je podle textu
    nová smlouva s novou lhůtou.
26. **NOVÉ (2026-12-06)** Tlačítko pro odstoupení (§ 1830a OZ, zák. č. 159/2026
    Sb., český termín 1. 1. 2027; čl. 11a směrnice 2011/83 ho vyžaduje už nyní):
    musí být tlačítko „Odstoupit od smlouvy“, formulář a
    „Potvrdit odstoupení od smlouvy“ i v angličtině a ostatních jazycích
    aplikace, a stačí potvrzení e-mailem s obsahem, datem a časem? Aplikace
    má okno pro odstoupení, endpoint a potvrzovací e-mail, ale ne vše, co čl. 11a
    žádá (ověřeno v kódu 2026-12-07, viz oddíl B).
27. **NOVÉ (2026-12-06)** Automatické obnovení měsíčního předplatného: je
    sdělení v čl. 5 (měsíčně, do zrušení, účinek ke konci období) a na platební
    stránce dostatečné? Stripe podle § 3.2 vyžaduje, aby prodávající sdělil
    podmínky předplatného; stránka s ceníkem to musí ukázat před platbou
    (mimo tyto soubory).
28. **NOVÉ (2026-12-06)** Odepření zkušebního období: je výčet v čl. 4.5
    (jednorázové e-mailové domény, stejná schránka, 3 zkušební období z jedné
    sítě za 30 dnů, shoda účtu u brokera a historie) dostatečně srozumitelný a
    odkaz na zásady přiměřený? Aplikace záměrně neříká, která kontrola
    zasáhla. (Navazuje na otázky 7 a 16.)
29. **NOVÉ (2026-12-06)** Pseudonymizace otisků podle SDEU C-413/23 P: je
    klíčovaný HMAC otisk pro držitele klíče osobním údajem (zásady to nyní
    říkají) a má to dopad na dobu uchování a vyřízení námitky? (Navazuje na
    otázku 8.)
30. **NOVÉ (2026-12-06)** Firebase Authentication zpracovává údaje jen v USA:
    stačí DPF (Google LLC) se SCC jako záložním základem, a to i s ohledem na
    odvolání Latombe (C-703/25 P)? Dodavatel „Sold through Link, LLC“ na
    seznamu DPF není; Brevo Inc., Stripe LLC, PostHog, Cloudflare a Databricks
    ano (stav z ověření 2026-12-06).
31. **NOVÉ (2026-12-06)** Polymarket: zásady uvádějí adresu peněženky jako
    údaj předávaný mimo EHP na pokyn uživatele (použitím funkce). Je to
    dostatečný základ, když Polymarket není v DPF? Je veřejná adresa
    peněženky osobním údajem?
32. **NOVÉ (2026-12-06)** Pozvánky do uzavřené bety: provozovatel rozhodl,
    že se e-mailová adresa smaže 90 dní po přijetí, zrušení nebo vypršení
    pozvánky a ihned při smazání účtu. Je tato lhůta přiměřená a je legitimní
    zájem správným základem?
33. **NOVÉ (2026-12-06, daňový poradce)** Provozovatel je plátcem DPH a platby
    za předplatné zpracovává Stripe Managed Payments (Sold through Link, LLC je
    merchant of record). Jak se plátcovství provozovatele promítne do tohoto
    uspořádání: kdo vykazuje a odvádí DPH z prodeje spotřebitelům, co a v jakém
    režimu (OSS, místo plnění) Portfyl fakturuje společnosti Link a jak se tyto
    příjmy zahrnou do přiznání a obratu? Do vyjasnění se v textech nic dalšího
    o DPH netvrdí.

34. **NOVÉ (2026-12-07), PŘEKONÁNO rozhodnutím provozovatele z 2026-12-08**
    (plná náhrada 100 % do 14 dnů, viz oddíl „Rozhodnutí provozovatele
    (2026-12-08)“ nahoře; níže zůstává záznam původního rozboru varianty A a jeho
    otázky o jmenovateli poměrné části a o platnosti „zbytek se nevrací“ po 14
    dnech jsou už jen historické, pokud vlastník poměrnou část znovu nezavede).
    Původně: **Rozhodnuto: varianta A (poměrná část), vlastník
    2026-12-07** (plán `2026-12-07-portfyl-legal-update-2`, A5). Smazání účtu
    uprostřed zaplaceného období (čl. 8.3a). Do 14 dnů se dosud vrací celá
    cena (varianta B). **Varianta A (zrušena)**
    (zákonné minimum, § 1834 OZ a čl. 14 odst. 3 směrnice 2011/83): vrátit
    cenu sníženou o poměrnou část za dobu užívání. Opravený vzorec:
    zadrženo = zaplacená cena v centech × uplynulé sekundy / sekundy
    zaplaceného období, zaokrouhleno **dolů** na celý cent (ve prospěch
    spotřebitele); uplynulá doba se měří od zahájení placeného tarifu do
    okamžiku, kdy spotřebitel odstoupení **odeslal** (ne kdy ho zpracujeme).
    Příklad: 9,99 EUR (999 centů), období 30 dnů, odstoupení po 4,5 dne:
    999 × 388 800 s / 2 592 000 s = 149,85 → zadrženo 149 centů (1,49 EUR),
    vráceno 850 centů (8,50 EUR). Dřívější příklad „asi 1,67 EUR“ počítal
    5 celých dnů včetně dne objednávky a zaokrouhloval 166,5 nahoru (Python
    dává 166); nový vzorec dá i pro 5 plně uplynulých dnů 166 centů (1,66 EUR).
    **Otevřená otázka pro advokáta:** je jmenovatelem „celkového rozsahu
    smlouvy“ (čl. 14 odst. 3) u předplatného na dobu neurčitou zaplacené
    měsíční období? Zdá se rozumné, ale není potvrzeno (C-234/25).
    Varianta A
    vyžaduje (a) změnu textu zaškrtávacího políčka na ceníku (`cs.js`, "I want
    my subscription to start immediately…"), (b) změnu čl. 6.3 a 8.3a písm. a),
    (c) výpočet vrácené částky v backendu (`billing.py`, `account_deletion.py`),
    (d) zobrazení částky v okně pro smazání. Po 14 dnech je ujednání „zbytek
    se nevrací“ v zásadě platné (§ 1813 OZ, směrnice 93/13), pokud je jasné a
    spotřebitel má alternativu (zrušit a smazat až po skončení období); sám
    „souhlas“ nepřiměřené ujednání nezachrání. Konkurence po lhůtě nevrací
    nikdo (getquin, Sharesight, Snowball), getquin si ve lhůtě účtuje poměrnou
    náhradu, iDoklad vrací celou poslední platbu do 30 dnů.
35. **NOVÉ (2026-12-07)** Spadá Portfyl pod kapitolu VI Data Actu (změna
    poskytovatele)? Čl. 8.6 je napsán preventivně. Pokud ano, platí od
    12. 1. 2027 zákaz poplatků za přechod a smlouva má obsahovat pravidla
    přechodu (čl. 25 Data Actu).
36. **NOVÉ (2026-12-07)** Potvrzení smlouvy (§ 1824a OZ, čl. 8 odst. 7 směrnice
    2011/83): stačí účtenka Stripe, nebo musí Portfyl poslat vlastní e-mail
    (čl. 5.6)?
37. **NOVÉ (2026-12-07)** Hodnocení analytiků (Strong Buy/Buy/Sell) a cílové
    ceny: je zobrazení s uvedením zdroje a data dostatečné s ohledem na čl. 20
    MAR a nařízení 2016/958, nebo je skrýt v cloud edici?
38. **NOVÉ (2026-12-08)** Je plné vrácení ceny do 14 dnů i po plném nebo
    částečném užívání placeného tarifu (rozhodnutí provozovatele 2026-12-08,
    politika nad zákonné minimum) slučitelné se zněním souhlasu s okamžitým
    zahájením služby v pokladně a v čl. 6.1 podmínek (§ 1824a odst. 3 OZ,
    čl. 8 odst. 8 směrnice 2011/83)? Zejména: nemění slib plné náhrady
    povahu souhlasu, nebo ho dokonce činí zbytečným, a může být plná náhrada
    po využití služby pro někoho zneužitelná způsobem, který by měl vliv na
    právní posouzení (např. opakované objednávky a odstoupení, viz
    `docs/operations/withdrawal-refund.md`, „Known, accepted risk“)?
39. **NOVÉ (2026-12-19)** Vlastník plánuje veřejné spuštění pro EU, Spojené
    království a USA. Co je nutné doplnit pro spotřebitele ve Spojeném
    království (UK GDPR a případný zástupce, Consumer Contracts Regulations,
    nová pravidla pro předplatné) a v USA (zákony států o automatickém
    obnovování a o ochraně soukromí, rozhodné právo a soudy v čl. 17)?
    Nespadá hodnocení analytiků nebo výpočet férové ceny pod regulaci
    investičního poradenství (FCA, SEC)? Dá se spustit nejdřív jen EU a ostatní
    země přidat později?
40. **NOVÉ (2026-12-19), upraveno po DirectCase** Odměna za doporučení vzniká až po
    uplynutí 14denní lhůty pro odstoupení pozvaného zákazníka, pokud neodstoupil ani mu
    nebyla vrácena cena; vzniklá odměna se později neodebírá (čl. 4a.3; odpověď 6, bod
    6.1). Platícímu doporučovateli se odpouští příští měsíc (čl. 4a.4), odměna je bonus,
    ne sleva. Závisí na úloze T4.3 (kód). Zůstává otevřené pro právníka: je text
    srozumitelný a přiměřený a neovlivní vrácení ceny po lhůtě (např. pro vadu podle
    čl. 7) již vzniklou odměnu? Navazuje na otázky 18, 19 a 21.

## Co musí doplnit provozovatel

Jediný kontrolní seznam. Zástupné značky `[[...]]` v textech se na webu
zobrazují jako „čeká na doplnění“; počítadlo na stránce `/terms` a `/privacy`
ukazuje, kolik jich zbývá. Text se nesmí zveřejnit, dokud nejsou vyřešeny
body označené BLOKUJE a texty nezkontroluje právník.

### A. Zástupné značky v textech

| Soubor (CS / EN) | Článek | Co je potřeba |
|---|---|---|
| podmínky, zásady | hlavička | datum účinnosti (zveřejnění); po zveřejnění zvýšit verzi na „1.0“ a upravit hlavičku |
| podmínky | 1 | ~~plátcovství DPH a telefon~~ **vyřešeno 2026-12-06** (plátce DPH, DIČ se neuvádí, telefon není) |
| podmínky | 3.5 | právník: zda kontrola Turnstile nevyžaduje souhlas |
| podmínky | 4.1 | adresa stránky s ceníkem po jejím zveřejnění |
| podmínky | 4.3 | rozhodnutí: zkušební období zůstává bez karty (jinak přepsat) |
| podmínky | 4.5 | právník: antiabuzivní odepření zkušebního období |
| podmínky, zásady | 5.1; zásady 4 | sídlo společnosti Sold through Link, LLC (z podmínek pro kupující na platební stránce); název už je doplněn (**BLOKUJE**) |
| podmínky | 6.2 | ověřit, že tlačítko pro odstoupení a potvrzovací e-mail odpovídají textu (umístění, štítek „Zde odstoupit od smlouvy“, dostupnost po celou lhůtu; viz oddíl B); platí už podle směrnice, ne až od českého termínu 1. 1. 2027 |
| podmínky | 6.6 | právník: zakládá změna tarifu novou lhůtu pro odstoupení (otázka 25) |
| zásady | 4 | rozhodnout region pro provozní záznamy (Cloud Logging) a pro Secret Manager (dnes globální umístění, dvě značky v řádku Google) |
| zásady | 4 | právník: základ předání adresy peněženky Polymarketu mimo EHP (otázka 31) |
| zásady | 6 | po zapnutí úklidu (po týdnu ve zkušebním režimu) ověřit v provozu automatické odstranění neověřených účtů Firebase po 30 dnech |
| podmínky | 4a | právník: celý nový čl. 4a (doporučovací program); rozhodnout: odměna při vrácení první platby (4a.3), kalendářní nebo klouzavý rok limitu (4a.5, doplní W3-a1), jak se program mění a ukončuje (4a.8); body 11 a–e |
| podmínky | 6 | právník: otázky (a)–(e); ověřit znění poučení a formuláře a § 1832 OZ |
| podmínky | 11 | právník: ustanovení o licenci (§ 2358 a násl. OZ) a § 66 autorského zákona |
| podmínky | 14.3, 14.4 | právník: výše stropu odpovědnosti pro podnikatele a strop pro spotřebitele |
| podmínky | 17.3 | právník: rovnocennost jazykových verzí |
| zásady | 1 | právník: že není nutný pověřenec |
| zásady | 3 | právník: právní základ záznamu o přijetí podmínek; test vyváženosti u otisků |
| zásady | 4 | ~~Neon: region~~ **vyřešeno 2026-12-06** (AWS `eu-central-1`, ověřil provozovatel) |
| zásady | 4 | Cloudflare: zpracovatel, nebo samostatný správce; DPA |
| zásady | 4 | Brevo: název a sídlo smluvní strany, umístění zpracování, DPA, předání mimo EHP (**BLOKUJE**) |
| zásady | 5 | DPA a certifikace DPF u každého dodavatele (Google, Cloudflare, Neon, PostHog, Brevo, Stripe/Link) |
| zásady | 6 | doba uchování záznamů o doručení u Brevo |
| zásady | 6 | právník: výmaz podle čl. 17 vs. uchování otisku po smazání (doba uchování 90 dní, rozhodnuto 2026-12-06) |
| zásady | 6 | doba uchování `stripe_events` (kód dnes nemaže); rozhodnutí provozovatele |
| zásady | 6 | lhůta pro naše účetní a daňové záznamy a co vedeme mimo aplikaci (daňový poradce) |
| zásady | 2, 3 | právník: doporučovací program (kategorie údajů, dva účely, právní základy, automatické tiché odmítnutí; bod 11 c, e); doplnit podle zprávy W3-a1, zda se ukládají nové otisky |
| zásady | 6 | doba uchování záznamů doporučovacího programu a chování při smazání účtu doporučovatele i pozvaného (doplní se podle W3-a1 a rozhodnutí o RLS) |
| zásady | 7 | právník: postup vyřízení námitky/výmazu otisku |
| zásady | 8 | ověřit podle zprávy W3-a2, zda se doporučovací kód z odkazu do registrace ukládá v prohlížeči (název klíče a doba), a případně doplnit do tabulky úložiště |
| zásady | 8 | právník: skript Google až po najetí, zaměření nebo kliknutí na tlačítko (otázka 13); Turnstile jako „nezbytně nutný“ |

### B. Další otevřené položky (mimo značky)

- **Tlačítko pro odstoupení (čl. 11a směrnice 2011/83/EU, § 1830a OZ).**
  1. 1. 2027 je jen **český termín transpozice** (zákon č. 159/2026 Sb.); povinnost
  obsahuje už samotná směrnice, takže se nedá čekat do 1. 1. 2027. **Platby
  (`PORTFYL_BILLING_ENABLED`) se nesmí zapnout, dokud tlačítko, potvrzení smlouvy
  a informace na ceníku nefungují** (plán `2026-12-07-portfyl-legal-update-2`, B6).
  Texty ho od 2026-12-06 slibují (tlačítko „Odstoupit od smlouvy“, formulář,
  „Potvrdit odstoupení od smlouvy“, potvrzení e-mailem s obsahem, datem a časem).
  **Stav v kódu (ověřeno 2026-12-07):** aplikace je **částečně hotová**. Existují
  okno `WithdrawDialog.jsx` (předvyplněné jméno, smlouva a e-mail, tlačítko
  „Potvrdit odstoupení od smlouvy“), vstupní tlačítko „Odstoupit od smlouvy“ na
  stránce Plány (`Pricing.jsx`, blok `withdrawalOpen`), endpoint `POST /billing/withdraw`
  (`backend/routers/billing.py` ř. 527–650) a potvrzovací e-mail
  `withdrawal_confirmed` s tarifem, datem objednávky a datem a časem přijetí
  (`backend/emails/catalog.py` ř. 164–184). **Chybí:** štítek „Zde odstoupit od
  smlouvy“ (dnes „Odstoupit od smlouvy“); umístění, které čl. 6.2 slibuje
  („Nastavení → Předplatné“, ve skutečnosti stránka Plány); dostupnost po celou
  lhůtu i po ukončení předplatného (tlačítko se zobrazí jen při živém předplatném);
  informace o tlačítku a o tom, kde je, na ceníku před objednávkou; potvrzení
  smlouvy (čl. 5.6) s odkazem na tlačítko; čas **odeslání** místo času přijetí
  u serveru. Také ceník musí před platbou ukázat automatické obnovení a podmínky
  (mimo tyto soubory).
- **Identifikace provozovatele v patičce webu.** Dnes je v patičce jen e-mail;
  jméno, IČO a adresa jsou jen v podmínkách. Změna UI později.
- **Označení tlačítka závazné objednávky** na platební stránce Stripe
  (§ 1826a odst. 2 OZ: musí jasně říkat, že objednávka zavazuje k platbě): zkontrolovat
  skutečný text mimo repozitář (tlačítko „Upgrade to {plan}“ v aplikaci vede na
  Stripe).
- **Stripe v testovacím režimu před spuštěním plateb:** zrušení předplatného přes
  API v Managed Payments, plný refund včetně daně, chování při opakování
  (podrobně v [../operations/withdrawal-refund.md](../operations/withdrawal-refund.md),
  píše jiná část práce).
- **Sentry (zjištěno 2026-12-19):** v produkci je nastaven `SENTRY_DSN`, takže
  zachytávání chyb serveru běží (organizace v regionu EU, `de.sentry.io`). Zásady
  ochrany osobních údajů Sentry (Functional Software, Inc.) mezi dodavateli
  neuvádějí a záznamy o činnostech zpracování (oddíl 2.11) tvrdí, že je vypnutý.
  Doplnit do zásad (čl. 4 a 5) a do záznamů, uzavřít DPA se Sentry; právní posouzení
  je v dotazu 8 v [directcase-dotazy.md](directcase-dotazy.md).
  **Doplněno týž den:** zásady CS i EN (čl. 4, 5, 6) a záznamy o činnostech (2.11).
  Filtr chyb nově posílá z hlaviček požadavku jen Host, User-Agent, Accept,
  Content-Type a Content-Length; dřív mohl odejít `CF-Connecting-IP` (IP
  uživatele) a `X-CSRF-Token`. Zbývá ověřit DPA a dobu uchování podle tarifu Sentry.
- **PostHog:** dnes je analytika v produkci vypnutá. Před zapnutím musí být
  podepsána DPA, implementováno smazání osoby v PostHogu při smazání účtu
  (dnes může profil zůstat až 1 rok) a znovu provedeno DPIA screening.
- **Skript Google pro přihlášení** se načítá až po najetí, zaměření, stisku nebo
  dotyku tlačítka Google (ne při zobrazení stránky; ověřeno v kódu 2026-12-07:
  `GoogleSignInButton.jsx` ř. 154–158, `firebase.js` `prepareGoogleSignIn`),
  takže okno Google po kliknutí není zablokováno a IP se Googlu neodešle před
  projevem zájmu. Zásady v0.3 to tak popisují (čl. 4 a 8). Držet popis v souladu
  s kódem a rozhodnout, zda zásady zmíní i načtení při smazání pracovního
  prostoru u uživatele přihlášeného přes Google (otázka 13). Komentář v
  `firebase.js` („calls this on mount“) je zastaralý.
- **Uchování otisků proti zneužití zkušební doby** je 90 dní (rozhodnuto
  2026-12-06; viz test vyváženosti).
- **Stránka `/.well-known/security.txt`:** po nasazení ověřit, že se podává
  jako `text/plain`; obnovit před 2027-10-22.
- **Úklid nedokončených registrací:** po nasazení ověřit, že denní úloha
  `account_deletion_cleanup` maže čekající záznamy po 30 dnech (a že se
  odstraňují i neověřené účty ve Firebase, pokud to zásady slibují).
- **Zálohy:** doba uchování smazaných dat v záloze (7 dní) musí odpovídat
  skutečné konfiguraci Neon (dnes 6 hodin).
- **Veřejné zveřejnění:** `[[...]]` značky pryč, právník, nová verze
  `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION`.

## Related

- Architecture: [[Portfyl]] · [[Secrets and security]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]] · [[legal/privacy-policy-en]]
