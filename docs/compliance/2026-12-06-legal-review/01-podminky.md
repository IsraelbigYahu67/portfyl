# Balíček 1/5: Obchodní podmínky a podmínky užívání (CS + EN) – právní revize

Revidované soubory (jen čtení, žádný soubor repozitáře nebyl změněn):

- `C:\Users\tomzo\claude\ptf\portfyl\docs\legal\podminky-uzivani-cs.md` (dále „CS“)
- `C:\Users\tomzo\claude\ptf\portfyl\docs\legal\terms-of-service-en.md` (dále „EN“)

Datum revize: 2026-12-06. Stav textu: verze 0.2 (návrh, s čl. 4a z 2026-11-29).

> **Toto není právní poradenství.** Jde o předběžnou technickou a právní kontrolu provedenou AI. Nenahrazuje posouzení
> českým advokátem. Právní předpisy byly čteny jen v kopiích na webu (agregátory zákonů, články, tiskové zprávy);
> konsolidované znění v e-Sbírce nebylo k dispozici. Tam, kde si nejsem jistý číslem paragrafu, je to výslovně uvedeno.
> Značky zdrojů: `[web – ověřit]` = z webového vyhledávání, `[model – ověřit]` = z paměti modelu, `[repo]` = z kódu nebo dokumentů projektu.

Metodika: použit rámec `commercial-legal:saas-msa-review` (automatické obnovení, změna ceny, export a ukončení, SLA,
změny služby, AI/ML práva), ale s měřítkem spotřebitelského B2C práva EU a ČR. Playbook týmu v konfiguraci neexistoval,
proto se hodnotilo podle zákona, ne podle interních pozic. Strana: poskytovatel SaaS (Provozovatel) vůči spotřebiteli.

---

## 1) Shrnutí

Text je na návrh obsahově nadprůměrně zralý: správně staví spotřebitelskou ochranu (14denní odstoupení s plným vrácením,
práva z vadného plnění podle digitálního práva, 30denní oznámení změn, odvolání API klíče, okamžité smazání s upozorněním)
a neodkazuje na zrušenou ODR platformu. Pro zveřejnění a zejména pro zapnutí plateb však **není způsobilý**. Dva problémy
jsou stěžejní: (1) **nejasné, kdo je vůči spotřebiteli prodávajícím** (čl. 1 říká „smlouva s Provozovatelem“, čl. 5.1 a
stránka Ceník říkají, že prodejcem je Link/Stripe), a (2) **chybí tlačítko pro odstoupení** (§ 1830a OZ, podle zdrojů účinné
od 1. 1. 2027, pokuta až 5 mil. Kč) i s tím související potvrzení odstoupení a poučení. Dále je tu řada středně závažných
rozporů mezi textem a kódem (výpočet lhůty pro odstoupení, popis ochrany zkušebního období), nedořešený čl. 4a a
nedodělané povinné údaje (DIČ, přesný subjekt Link, ceny, adresa ceníku). Česká a anglická verze jsou věcně shodné,
našel jsem jen dvě drobné odchylky ve významu.

Počty nálezů: **2 KRITICKÉ, 16 DŮLEŽITÉ, 9 DROBNÉ.**

---

## 2) Tabulka nálezů

Čísla řádků odpovídají verzi souborů ke dni revize. Formát odkazu: `CS řádek / EN řádek`.

| ID | Závažnost | Soubor:řádek | Téma | Právní základ |
|---|---|---|---|---|
| PU-01 | KRITICKÉ | CS 239–247 / EN 243–251; CS 276–289 | Chybí tlačítko pro odstoupení, potvrzení odstoupení s kopií a časem, informace o tlačítku | § 1830a OZ, § 1820 odst. 1 písm. i) OZ, čl. 11a směrnice 2011/83/EU (vložen 2023/2673) |
| PU-02 | KRITICKÉ | CS 29–32 vs. 189–198 / EN 30–33 vs. 192–198 | Rozpor: kdo je prodávající (Provozovatel vs. Link/Stripe jako Merchant of Record) | § 1820 odst. 1 písm. b), c) OZ; čl. 6 odst. 1 písm. b), c) směrnice 2011/83/EU; § 1812 odst. 2, § 1813 OZ |
| PU-03 | DŮLEŽITÉ | (mimo text) `Pricing.jsx` 334–346, 398–405; `billing.py` 161–231 | Tlačítko závazné objednávky a informace bezprostředně před objednávkou; následek neplatnost | § 1826a OZ, čl. 8 odst. 2 směrnice 2011/83/EU |
| PU-04 | DŮLEŽITÉ | CS 19, 21, 102, 191–195 / EN 20, 22, 105, 192–195 | Nedoplněné povinné údaje (DIČ, telefon/jiný kontakt, subjekt Link, URL ceníku, rejstřík) | § 1820 odst. 1 písm. b), c) OZ; čl. 5 směrnice 2000/31/ES; C-649/17 Amazon EU |
| PU-05 | DŮLEŽITÉ | CS 100–106 / EN 103–108 | Ceny a měna nejsou v podmínkách; chybí „bez minimální doby“ a obnovení | § 1820 odst. 1 písm. e), o), p) OZ; zák. 634/1992 § 12 |
| PU-06 | DŮLEŽITÉ | CS 231–237 / EN 235–241 vs. `billing_config.py` 37–56, `account_deletion.py` 214 | Lhůta pro odstoupení v kódu je 14×24 h od vzniku řádku předplatného, ne konec 14. dne | § 1829 odst. 1, § 605 OZ; čl. 9 směrnice 2011/83/EU |
| PU-07 | DŮLEŽITÉ | CS 233–237 / EN 238–241 | „Smlouvou se rozumí první objednávka“ – nejasné u opětovného předplatného, změny tarifu | § 1829 OZ; C-565/22 Sofatutor; § 1812 odst. 2 OZ |
| PU-08 | DŮLEŽITÉ | (mimo text) + CS 249–260 / EN 253–264 | Potvrzení na trvalém nosiči (smlouva, poučení, souhlas se zahájením); kdo ho odesílá | čl. 8 odst. 7 směrnice 2011/83/EU; § 1824a, § 1828 odst. 3, 4 OZ |
| PU-09 | DŮLEŽITÉ | CS 47–54, 372–376, 459–463 / EN 49–56, 382–386, 472–476 | Informativní „povaha dat“ není platná odchylka od objektivního souladu | čl. 8 odst. 5 směrnice 2019/770; § 2389a a násl. OZ (přesné § neověřeno) |
| PU-10 | DŮLEŽITÉ | CS 304–307 / EN 310–314 | Opravné prostředky u vad užší než zákon; chybí povinnost aktualizací | čl. 14, 8 odst. 2, 22 směrnice 2019/770 |
| PU-11 | DŮLEŽITÉ | CS 490–498 / EN 504–513 | Po ukončení ze strany Provozovatele chybí právo získat obsah zpět | čl. 16 odst. 4 směrnice 2019/770 |
| PU-12 | DŮLEŽITÉ | CS 490–494, 509–513 / EN 504–508, 523–527 | Blokace účtu: chybí odůvodnění a cesta k opravě; DSA čl. 14, 17 | nařízení 2022/2065 čl. 14, 17; příloha 93/13/EHS bod 1 písm. g) |
| PU-13 | DŮLEŽITÉ | CS 120–127 / EN 123–129 vs. `trials.py` 7–12, 59–60, 227–239 | Popis odepření zkušebního období neodpovídá kódu; netransparentní | čl. 6, 7 směrnice 2005/29/ES; zák. 634/1992 § 4 a násl. (číslování ověřit) |
| PU-14 | DŮLEŽITÉ | CS 168–176, 183–185 / EN 168–178, 185–188 | Čl. 4a: tiché odmítnutí a jednostranné ukončení programu bez důvodu a bez ochrany vzniklých nároků | § 1813, § 1814, § 1753 OZ; příloha 93/13/EHS bod 1 písm. j), k) |
| PU-15 | DŮLEŽITÉ | CS 133–185 / EN 134–188 | Čl. 4a: odměna a označení reklamního sdělení; platící doporučovatel nedostane nic; storno odměny nerozhodnuto | čl. 6, 7, příloha I bod 11 a 14 směrnice 2005/29/ES; zák. 480/2004 § 7 |
| PU-16 | DŮLEŽITÉ | CS 500–507 / EN 514–521 | Důvod změny podmínek „změna obchodních podmínek“ je kruhový | § 1752 OZ; § 1814 OZ; příloha 93/13/EHS bod 1 písm. j) |
| PU-17 | DŮLEŽITÉ | CS 41–54 / EN 42–56 | Rámování „není investiční poradenství“ je správné, ale nerozhoduje; výstupy typu fair value | zák. 256/2004 Sb. (ověřit aktuální znění); MiFID II čl. 4 odst. 1 bod 4; nařízení 596/2014 čl. 3 odst. 1 bod 34 |
| PU-18 | DŮLEŽITÉ | CS 515–521 / EN 529–534 | Jazyk smlouvy a rovnocennost verzí; aplikace je ve 9 jazycích, podmínky jen CS/EN | čl. 5 směrnice 93/13/EHS; čl. 6 odst. 7 směrnice 2011/83/EU; § 1811 OZ |
| PU-19 | DROBNÉ | CS 515–517 / EN 529–531 | „jiný stát EU“ – Řím I chrání spotřebitele z kteréhokoli státu | nařízení 593/2008 čl. 6 odst. 2 |
| PU-20 | DROBNÉ | CS 41–45 / EN 42–47 | CS „nepředává“ vs. EN „receive or transmit“ – jiný význam | zák. 256/2004 (příjem a předávání pokynů) |
| PU-21 | DROBNÉ | CS 233 / EN 237–238 | EN věta o konci lhůty lze číst jako 15 dní | vzorové poučení NV 29/2023 Sb. |
| PU-22 | DROBNÉ | CS 299–313 / EN 305–321 | Reklamace a ADR: písemné odůvodnění zamítnutí, informace o orgánu dohledu | zák. 634/1992 § 13, § 14, § 19; § 1820 odst. 1 písm. s) OZ |
| PU-23 | DROBNÉ | CS 203–209 / EN 206–213 | Popis cesty ke zrušení a výpisu z účtu nemusí odpovídat aplikaci | čl. 6 odst. 1 písm. o) směrnice 2011/83/EU |
| PU-24 | DROBNÉ | CS 25–27, 229, 465–469 / EN 26–28, 233, 478–482 | Chybí definice „spotřebitel“/„podnikatel“; čl. 6 mluví o spotřebitelích, ale text oslovuje všechny | § 419 OZ |
| PU-25 | DROBNÉ | CS 315–319 / EN 323–327 | Podmínky mlčí o AI/ML a sekundárním využití dat | (SaaS přehled; GDPR čl. 5 odst. 1 písm. b) – řeší balíček o zásadách) |
| PU-26 | DROBNÉ | `billing.py` 64–72 vs. CS 249–260 | Zastaralý komentář v kódu (poměrná úhrada) odporuje politice plného vrácení | konzistence |
| PU-27 | DROBNÉ | `legal_acceptance.py` 36 vs. CS hlavička | Verze textu `2026-11-24` se nezvýšila přes přidání čl. 4a | § 1751 OZ (prokazatelnost zpřístupnění podmínek) |

(Celkem 27 záznamů; 2 KRITICKÉ, 16 DŮLEŽITÉ, 9 DROBNÉ. Dílčí nálezy PU-03, PU-08 a PU-26 jsou převážně mimo text podmínek, ale
týkají se jejich souladu s tím, co kód dělá.)

---

## 2a) Podrobnosti k nálezům

### PU-01 – KRITICKÉ – Tlačítko pro odstoupení a potvrzení odstoupení

- **Text:** CS 6.2 „Odstoupit můžete jakýmkoli jednoznačným prohlášením … například dopisem nebo e-mailem … nebo smazáním pracovního prostoru“; „Přijetí odstoupení vám potvrdíme e-mailem“. Ve značce `[[PRÁVNÍK]]` (CS 289) je to uvedeno jako otevřená otázka (e).
- **Právní základ:** čl. 11a směrnice 2011/83/EU (vložen směrnicí (EU) 2023/2673, použitelný od 19. 6. 2026 `[model – ověřit]`); § 1830a OZ.
  Podle článků, které jsem četl, vstupuje „tlačítková novela“ (Sb. č. 159/2026 – číslo ze sagit.cz/epravo.cz, text nečten) v ČR v účinnost **1. 1. 2027**,
  vzorové poučení a formulář se změnily od 19. 6. 2026 (NV 66/2026 Sb.). Povinnosti podle těchto článků: tlačítko dostupné po celou lhůtu,
  potvrzení přijetí odstoupení s **kopií odstoupení a datem a časem odeslání** (vyskakovací okno nestačí), informace v předsmluvních údajích, že lze odstoupit online a kde,
  pokuta **až 5 mil. Kč**, dozor ČOI. `[web – ověřit proti plnému znění 159/2026 Sb.; zdroje: epravo.cz „tlačítkový zákon 2026“, advokatnidenik.cz 2026-07-16]`. Zdroje se v datu rozcházejí (dauc.cz: 1. 1. 2027; jiné zdroje: 19. 6. 2026).
- **Proč je to problém:** platby jsou dnes vypnuté, ale zapnou se pravděpodobně po 1. 1. 2027. Bez tlačítka a bez náležitého potvrzení by Provozovatel porušoval zákon od prvního dne, a pokuta se vztahuje i na samotné potvrzení. Podmínky (čl. 6.2) a poučení navíc neinformují, že tlačítko existuje a kde je.
- **Pozor na MoR:** ani tlačítko, ani potvrzení nelze „přenechat“ Stripe/Link, dokud není vyjasněno, kdo je podnikatel (PU-02).
- **Navržené znění (CS 6.2, vložit za první větu):**
  „Odstoupit od smlouvy můžete také tlačítkem **„Odstoupit od smlouvy“** ve Službě (Nastavení → Předplatné), které je dostupné po celou dobu lhůty podle čl. 6.1. Po jeho použití vám bez zbytečného odkladu potvrdíme přijetí odstoupení e-mailem; potvrzení obsahuje kopii vašeho odstoupení a datum a čas jeho odeslání.“
  EN: “You can also withdraw using the **‘Withdraw from the contract’** button in the Service (Settings → Subscription), available throughout the period in Section 6.1. We will confirm receipt of your withdrawal by e-mail without undue delay; the confirmation contains a copy of your withdrawal and the date and time it was sent.”
  Do předsmluvních informací (stránka Ceník) přidat větu, že lze odstoupit online a kde je tlačítko (§ 1820 odst. 1 písm. i) OZ). Doplněk z pokynu č. 4 vzorového poučení vložit až při zavedení tlačítka.

### PU-02 – KRITICKÉ – Kdo je prodávající

- **Text (CS 29–32):** „Smlouvu o užívání Služby, včetně placených tarifů, uzavíráte s Provozovatelem. Platby … přijímá a doklady k nim vystavuje Platební partner.“
  **Text (CS 189–196):** Platební partner platby „zpracovává a jako **prodejce** (tzv. *Merchant of Record*) je přijímá“. Stránka Ceník (`Pricing.jsx` 310–312) říká „Link … as the **seller of record**“, na výpisu je „LINK.COM* PORTFYL“, Stripe dokumentace uvádí „Sold through Link“ `[web]`.
- **Právní základ:** § 1820 odst. 1 písm. b), c) OZ a čl. 6 odst. 1 písm. b), c) směrnice 2011/83/EU (totožnost podnikatele, a pokud jedná za jiného, i jeho údaje); pravidlo výkladu nejasných ujednání ve prospěch spotřebitele (OZ, spotřebitelská část § 1810 a násl.; **přesné číslo paragrafu jsem neověřil**, u PU-02, PU-07 a PU-14 jej právník doplní).
- **Proč je to problém:** spotřebitel dostane dvě protichůdné informace. Z toho plyne nejistota, komu adresovat odstoupení, kdo odpovídá za vady digitální služby (§ 2389a a násl. OZ), kdo plní informační povinnosti a kdo potvrdí odstoupení. Při sporu budou nejasnosti vykládány proti Provozovateli. Poznámky pro právníka (bod 3, otázky 1 a (a) v čl. 6) to uvádějí jako otevřené, ale text v současné podobě tvrdí obojí zároveň.
  Veřejně dostupné „Managed Payments Service Terms“ (náhled NZ) jsem nenašel ve verzi pro EHP, kde by bylo jasné, zda MoR uzavírá smlouvu se spotřebitelem; nález **ověřit podle skutečných podmínek pro EHP, které Stripe zobrazí při platbě**.
- **Navržené řešení (varianta A – Link jako prodejce, Provozovatel jako dodavatel služby; nutné potvrdit právníkem):**
  CS čl. 1 (třetí odstavec): „Placené předplatné vám prodává [[název a sídlo subjektu Stripe/Link]] (dále „**Platební partner**“) jako prodejce; přijímá platbu, vystavuje doklady a odvádí DPH. Digitální službu Portfyl vám poskytuje Provozovatel, který odpovídá za její funkčnost, aktualizace a vady (čl. 7). Práva z čl. 6 (odstoupení) a čl. 7 (vady) můžete uplatnit u Provozovatele; Provozovatel je oprávněn přijmout odstoupení i jménem Platebního partnera a zajistí vrácení platby.“
  EN: “The paid subscription is sold to you by [[name and address of the Stripe/Link entity]] (the ‘Payment Partner’) as seller; it takes payment, issues receipts and accounts for VAT. The Operator provides the Portfyl digital service and is responsible for its functioning, updates and defects (Section 7). You can exercise your rights under Section 6 (withdrawal) and Section 7 (defects) against the Operator; the Operator may accept the withdrawal also on behalf of the Payment Partner and will arrange the refund.”
  Slovo „prodejce“ vypustit z čl. 5.1, nebo ho nechat jen tam a opravit čl. 1. Obě místa sjednotit se stránkou Ceník.

### PU-03 – DŮLEŽITÉ – Tlačítko „objednávka zavazující k platbě“ (mimo text, ale kritické pro go-live)

- **Fakta z kódu:** tlačítko v aplikaci je „Upgrade to {plan}“ (`Pricing.jsx` 404), vede přes `/billing/checkout` na hostovanou stránku Stripe Managed Payments (`billing.py` 193–206). Závazné tlačítko je tedy na straně Stripe a jeho text nelze z repozitáře ověřit. `Pricing.jsx` 334–346 má zaškrtávací pole se souhlasem se zahájením.
- **Právní základ:** § 1826a OZ: bezprostředně před objednávkou musí být zřetelně zobrazeny údaje podle § 1820 odst. 1 (hlavní vlastnosti, celková cena, doba trvání a ukončení, minimální doba), spotřebitel musí výslovně potvrdit, že je povinen platit; tlačítko musí znít „Objednávka zavazující k platbě“ nebo jednoznačně obdobně. **Při nesplnění je smlouva neplatná, pokud se spotřebitel neodvolá na její platnost** `[web – ověřit]`. Čl. 8 odst. 2 směrnice 2011/83/EU.
- **Proč je to problém:** následkem je neplatnost, tedy potenciálně nutnost vrátit vše. Poznámky pro právníka to zmiňují (část B, „Označení tlačítka“), ale není to uzavřeno.
- **Navržené kroky:** v Stripe testovacím režimu ověřit skutečné znění tlačítka a zobrazených údajů (cena, období, auto-obnovení, odkaz na podmínky); do zaškrtávacího pole na stránce Ceník přidat výslovné potvrzení závazku k platbě a odkaz na podmínky a ceny (dnes odkaz chybí). Znění tlačítka v aplikaci změnit z „Upgrade to Pro“ na „Objednat s povinností platby“ (nebo jinou jednoznačnou obdobu), aby nevznikl dojem, že je to jen přechod.

### PU-04 – DŮLEŽITÉ – Nedoplněné povinné údaje

- **Text:** CS 19 `[[DOPLNIT: plátce/neplátce DPH, DIČ]]`; CS 21 telefon; CS 102 `[[DOPLNIT: URL ceníku]]`; CS 191–195 název a sídlo subjektu Stripe/Link. EN odpovídá (20, 22, 105, 192–195).
- **Právní základ:** § 1820 odst. 1 písm. b), c) OZ (identifikace, adresa, kontakt). Soudní dvůr EU (C-649/17 Amazon EU, 10. 7. 2019 `[model – ověřit]`) uvedl, že podnikatel nemusí mít telefon, ale musí nabídnout další účinný kontakt vedle e-mailu (např. webový formulář). Čl. 5 směrnice 2000/31/ES (identifikace poskytovatele služby informační společnosti: obchodní rejstřík/živnostenský rejstřík, orgán dohledu, DIČ). Zákon č. 480/2004 Sb. identifikační povinnost neobsahuje (§ 5 upravuje odpovědnost hostingu); v českém právu nejblíže odpovídá § 435 OZ. (opraveno 2026-12-06 po ověření), viz `overeni/03-provozovatel.md`, oddíl 1.4.
- **Proč je to problém:** bez nich nelze podmínky zveřejnit (poznámky: bod 6, BLOKUJE) a jde o povinnou předsmluvní informaci.
- **Navržené doplnění (CS čl. 1):** „…zapsaný v živnostenském rejstříku; DIČ: CZ[[…]] / nejsem plátcem DPH; kontakt: e-mail support@portfyl.com a kontaktní formulář na portfyl.com/[[…]]. Dozor nad dodržováním spotřebitelských předpisů vykonává Česká obchodní inspekce.“ Pokud nemá telefon, řádek se telefonem vypustit a doplnit formulář. Zvlášť potvrdit, zda Provozovatel jako neplátce neuplatňuje v ceně „DPH“ (viz PU-05).

### PU-05 – DŮLEŽITÉ – Cena, měna, doba trvání

- **Text:** CS 4.1 „Aktuální … ceny jsou vždy uvedeny na stránce Ceník … Ceny jsou konečné, včetně DPH, pokud se uplatní.“ Cena a měna nejsou v podmínkách. Kód má `MONTHLY_PRICE_CENTS`, měna EUR (`billing.py` 129–132), CLAUDE.md: Investor 5,99 EUR, Pro 9,99 EUR.
- **Právní základ:** § 1820 odst. 1 písm. e) OZ (u smlouvy na dobu neurčitou cena za zúčtovací období, je-li neměnná), písm. o) a p) (doba trvání, podmínky ukončení, minimální doba); zák. 634/1992 § 12 (označování cen `[model – ověřit]`).
- **Proč je to problém:** odkaz na stránku je přípustný, pokud stránka sama splní informační povinnost bezprostředně před objednávkou. Doporučuji, aby podmínky obsahovaly aktuální ceny (a aby se při změně ceny verze podmínek zvýšila), jinak je ověřování nesnadné a při sporu má Provozovatel horší důkazní situaci. Formulace „včetně DPH, pokud se uplatní“ je vágní (není to „konečná cena“, pokud se DPH přidá později).
- **Navržené znění (CS 4.1):** „Investor stojí 5,99 EUR měsíčně, Pro 9,99 EUR měsíčně; ceny zahrnují DPH, kterou odvádí Platební partner. Předplatné je na dobu neurčitou bez minimální doby, platí se měsíčně a obnovuje se automaticky (čl. 5.2), dokud ho nezrušíte (čl. 5.3).“ Do podmínek patří i informace, že platba je v EUR a že váš poskytovatel platební karty může účtovat kurzové poplatky.

### PU-06 – DŮLEŽITÉ – Lhůta pro odstoupení: text vs. kód

- **Text:** CS 6.1 „Lhůta … končí uplynutím 14 dnů ode dne následujícího po dni uzavření smlouvy“ (shoduje se se vzorovým poučením NV 29/2023 Sb. `[web]`); CS 8.3: „Jste-li ve lhůtě 14 dnů od objednávky, považuje se smazání za odstoupení … vrátíme celou cenu“.
- **Kód:** `billing_config.py` 37–56: `WITHDRAWAL_DAYS = 14`, `withdrawal_ends_at = ordered_at + 14 × 24 h`, kde `ordered_at` je okamžik vzniku řádku předplatného (`billing.py` 113–122). `account_deletion.py` 214 vrací plnou částku jen když je `withdrawal_open`. U smazání po uplynutí 14×24 h (např. objednávka v den D v 14:00, smazání v den D+14 v 18:00) kód refundaci neprovede, ačkoli zákonná lhůta podle vzorového poučení a § 605 OZ končí **koncem** posledního dne `[model – ověřit]`.
- **Právní základ:** § 1829 odst. 1 OZ (lhůta končí uplynutím čtrnácti dnů ode dne uzavření smlouvy), § 605 OZ (počítání lhůt), čl. 9 směrnice 2011/83/EU; povinná ustanovení – nelze zkrátit (§ 1839 a § 1815 OZ `[model – ověřit]`).
- **Proč je to problém:** spotřebitel může být v krajním případě (až téměř 24 hodin) připraven o zákonné právo (opraveno 2026-12-06 po ověření); text slibuje „14 dnů“, kód méně. Komentář v `billing.py` (112–121) přiznává odchylky u „incomplete“ plateb (3DS), které lhůtu zkracují o až 23 hodin.
- **Navržená oprava (kód a text):** konec lhůty počítat jako **konec dne D+14 v pásmu Europe/Prague** od dne uzavření smlouvy, kde uzavřením je okamžik potvrzení platby (nikoli `created_at` řádku u neúspěšné nebo čekající platby); v čl. 6.1 doplnit „(rozhodný je okamžik potvrzení platby)“. Do tolerantního okna (`REFUND_EXPECTED_TOLERANCE`, 15 min) přidat konec dne místo hodin.

### PU-07 – DŮLEŽITÉ – „První objednávka“

- **Text:** CS 6.1 „Smlouvou se rozumí vaše **první objednávka** placeného předplatného … Toto právo máte k jedné smlouvě o předplatném jen jednou; automatické obnovení … novou lhůtu nezakládá.“
- **Právní základ:** C-565/22 Sofatutor (5. 10. 2023): jedna lhůta k jedné smlouvě i po bezplatném zkušebním období, je-li spotřebitel předem jasně informován `[web – z poznámek; ověřit]`; § 1829 OZ; § 1812 odst. 2 OZ.
- **Proč je to problém:** nový nákup po zrušení nebo po vypršení prvního předplatného je **nová smlouva** a nová lhůta; stejně tak případně změna tarifu, která zakládá novou smlouvu nebo podstatnou změnu. Slovo „první“ lze číst tak, že nárok je jednorázový na celý život účtu, což by bylo neplatné (čl. 9, 25 směrnice 2011/83/EU) a v kódu to platí jinak (nové předplatné = nový řádek = nové okno).
- **Navržené znění (CS 6.1):** „Smlouvou se rozumí **každá vaše objednávka** placeného předplatného. Lhůta začíná běžet znovu u nové objednávky po ukončení předchozího předplatného; automatickým měsíčním obnovením stejného předplatného nová lhůta nezačíná. Plánovaná změna tarifu na konci období [[PRÁVNÍK: nová smlouva?]] novou lhůtu nezakládá.“ Právník musí rozhodnout, zda změna tarifu (Investor ↔ Pro) je nová smlouva; kód plánuje změnu bez poměrného vyúčtování.

### PU-08 – DŮLEŽITÉ – Potvrzení smlouvy a poučení na trvalém nosiči

- **Právní základ:** čl. 8 odst. 7 směrnice 2011/83/EU (do rozumné doby po uzavření a nejpozději při zahájení plnění podnikatel poskytne potvrzení smlouvy na trvalém nosiči včetně informací dle čl. 6 a potvrzení výslovného souhlasu se zahájením); § 1824a a § 1828 odst. 3, 4 OZ (podle § 1837 – odkaz z textu `[web – ověřit]`).
- **Proč je to problém:** podmínky neříkají, kdo a čím toto potvrzení posílá (Provozovatel, nebo „receipt“ od Link), a zda obsahuje poučení o odstoupení, vzorový formulář, podmínky a výslovný souhlas se zahájením. Kód ukládá souhlas jen do audit logu (`billing.py` 217–228, `CHECKOUT_CONSENT_VERSION`), spotřebiteli žádné potvrzení neposílá. Z obsahu účtenky Link nelze v repozitáři nic ověřit.
- **Navržené kroky:** po `checkout.session.completed` poslat Provozovatelem (Brevo) potvrzovací e-mail s: identitou prodejce, tarifem a cenou, poučením o odstoupení, vzorovým formulářem, odkazem na podmínky v daném znění (verze) a výslovným potvrzením souhlasu se zahájením. Do čl. 6 doplnit: „Potvrzení smlouvy včetně poučení o odstoupení a vzorového formuláře vám zašleme e-mailem.“

### PU-09 – DŮLEŽITÉ – Informativní „povaha dat“ není odchylka od souladu

- **Text:** CS 2.3 „informujeme vás o tom předem a je to povaha těchto údajů“; 9.3 „Informujeme vás, že taková data bývají zpožděná nebo neúplná … to je jejich povaha“; 14.2 „Toto ustanovení upozorňuje na povahu těchto dat a nevylučuje práva spotřebitele z vadného plnění“.
- **Právní základ:** čl. 7 a 8 směrnice 2019/770 (subjektivní a objektivní soulad); čl. 8 odst. 5: odchylku od objektivních požadavků lze sjednat jen tehdy, je-li spotřebitel při uzavření smlouvy **zvlášť informován** a **výslovně a samostatně** ji přijme `[model – ověřit]`; provedení v § 2389a a násl. OZ (přesné § neověřeno).
- **Proč je to problém:** věty „informujeme vás předem“ uvnitř všeobecných podmínek odchylku nezakládají (chybí samostatný souhlas). Přitom se čl. 14.2 pokouší omezit odpovědnost za data třetích stran. Protože věta zároveň říká „bez dotčení práv z vad“, nehrozí neplatnost, ale **nejasnost**: spotřebitel může tvrdit, že zpožděná cena je vada, a Provozovatel se bude odvolávat na „povahu dat“. Praktické riziko je zvlášť vysoké, protože zdrojem je dnes Yahoo/yfinance (poznámky: bod 7).
- **Navržené řešení:** (a) vlastnosti dat definovat jako **sjednanou charakteristiku služby** (subjektivní soulad) přímo u popisu tarifů: „Ceny a kurzy pocházejí od třetích stran a mohou být zpožděny nejvýše o [[X]] minut; fundamentální údaje se aktualizují nejméně [[denně]]. Takto popsané zpoždění není vadou.“ (b) čl. 2.3, 9.3, 14.2 zkrátit: „Údaje třetích stran zobrazujeme v rozsahu a s aktuálností popsanou na stránce Ceník.“ (c) pokud mají jít za hranici popisu, zavést samostatné zaškrtávací pole a uložit ho.

### PU-10 – DŮLEŽITÉ – Opravné prostředky u vad

- **Text:** CS 7.3 „Jestliže vadu neodstraníme v přiměřené době, máte právo na přiměřenou slevu, nebo – nejde-li o nepodstatnou vadu – smlouvu ukončit.“ EN 7.3 obdobně.
- **Právní základ:** čl. 14 směrnice 2019/770: sleva nebo ukončení také tehdy, když uvedení do souladu je nemožné či nepřiměřené, vada je tak závažná, že odůvodňuje okamžitou slevu nebo ukončení, nebo podnikatel prohlásil/je zřejmé, že vadu neodstraní; čl. 22: odchylky v neprospěch spotřebitele nejsou závazné; čl. 8 odst. 2: povinnost poskytovat aktualizace (včetně bezpečnostních) po dobu, kterou spotřebitel rozumně očekává.
- **Proč je to problém:** text zužuje zákonné podmínky na jediný spouštěč („neodstraníme v přiměřené době“) a mlčí o povinnosti aktualizací. Neplatnost nehrozí (7.1 a 14.4 zachovávají zákon), ale text vyvolává mylný dojem o rozsahu práv.
- **Navržené znění (CS 7.3):** „Pokud vadu neodstraníme bez zbytečného odkladu, nebo je odstranění nemožné či nepřiměřené, nebo je vada tak závažná, že odůvodňuje okamžitou slevu či ukončení, nebo prohlásíme, že vadu neodstraníme, máte právo na přiměřenou slevu nebo – nejde-li o nepodstatnou vadu – můžete smlouvu ukončit.“ Doplnit nový čl. 7.5: „Po dobu poskytování Služby vám zajišťujeme aktualizace včetně bezpečnostních, které jsou nutné k zachování souladu Služby se smlouvou.“

### PU-11 – DŮLEŽITÉ – Získání obsahu po ukončení ze strany Provozovatele

- **Text:** CS 15.2 „Účet můžeme zablokovat nebo zrušit, pokud podstatně porušíte … Kromě naléhavých případů vás předem upozorníme“; CS 15.3 60denní lhůta s možností exportu (správně); 8.3 okamžité smazání je akt spotřebitele.
- **Právní základ:** čl. 16 odst. 3 a 4 směrnice 2019/770 (po ukončení smlouvy musí podnikatel na žádost zpřístupnit **jiný obsah než osobní údaje**, který spotřebitel poskytl nebo vytvořil, bezplatně, v běžném strojově čitelném formátu, v rozumné lhůtě) `[model – ověřit]`.
- **Proč je to problém:** u 15.2 (zablokování/zrušení účtu ze strany Provozovatele) není zaručeno, že si uživatel stáhne export. Spotřebitelský odkaz na 8.2 stačí jen pro ukončení z jeho strany.
- **Navržené znění (CS 15.2, doplnit):** „I po zablokování nebo zrušení účtu vám na žádost do 30 dnů zpřístupníme export podle čl. 8.2, ledaže to brání zákon nebo bezpečnost třetích osob.“ Ověřit, že kód umožňuje export zablokovanému účtu (kód `workspace_export.py` se nezabývá stavem účtu; nezjištěno).

### PU-12 – DŮLEŽITÉ – Blokace účtu a nařízení o digitálních službách (DSA)

- **Text:** CS 15.2; CS 17.1 uvádí „kontaktní místo podle nařízení (EU) 2022/2065“; CS 10.1 pravidla používání.
- **Právní základ:** nařízení 2022/2065: čl. 11 (kontaktní místo pro orgány), čl. 12 (kontaktní místo pro příjemce), čl. 14 (podmínky musí obsahovat informace o omezeních, včetně postupů moderace, vnitřního vyřizování stížností), čl. 16 a 17 (poskytovatelé hostingu: mechanismus oznamování a **odůvodnění** při omezení, které se týká obsahu v rozporu s podmínkami nebo nezákonného; zahrnuje pozastavení nebo ukončení účtu); čl. 19 vyjímá mikropodniky a malé podniky jen z oddílů 3 a 4 (online platformy), ne z čl. 14, 16, 17 `[model – ověřit]`.
  Příloha 93/13/EHS bod 1 písm. g) (ukončení smlouvy na dobu neurčitou bez přiměřené výpovědní doby).
- **Proč je to problém:** otevřená otázka je, zda je Portfyl poskytovatelem hostingu (ukládá informace zadané příjemcem služby, čl. 3 písm. g) bod iii)). Poznámky (otázka 11) ji ponechávají otevřenou. Pokud ano, 15.2 a 10.1 musí obsahovat popis omezení a postup stížnosti, jinak čl. 14 DSA není splněn.
- **Navržené znění (CS 15.2, doplnit):** „Při omezení nebo zrušení účtu vám sdělíme důvod (zejména ustanovení těchto podmínek, které bylo porušeno) a možnost napadnout rozhodnutí e-mailem na support@portfyl.com; na stížnost odpovíme do 14 dnů. Pro spotřebitele tím není dotčena možnost mimosoudního řešení (čl. 7.4) ani obrátit se na soud.“ Rozhodnutí o omezení činí vždy člověk; aplikace neprovádí automatizované omezení obsahu.

### PU-13 – DŮLEŽITÉ – Odepření zkušebního období: text vs. kód

- **Text:** CS 4.5 „… pokud už stejnou e-mailovou schránku, síťovou adresu, účet u brokera nebo stejnou historii transakcí použil jiný účet Portfyl … Neuvádíme, který z těchto signálů se uplatnil.“
- **Kód** (`trials.py` 7–12, 59–60, 227–239): (1) e-mail z **databáze jednorázových domén** (`disposable_domain`) je odepřen vždy; (2) opakovaný kanonický e-mail; (3) IP se uplatní až při **čtvrtém** zkušebním období z jedné IP za 30 dnů (`IP_TRIAL_LIMIT = 3`); broker a historie řeší `record_broker_marks`. Podmínky tedy nepopisují jednorázové domény a mylně naznačují, že už jediné předchozí použití sítě stačí.
  Zpráva v aplikaci (poznámky, bod 10.4) říká „… already used for this e-mail address or network“ i tehdy, když skutečným důvodem je jednorázová doména; tím vzniká nepravdivé tvrzení.
- **Právní základ:** čl. 6 a 7 směrnice 2005/29/ES (klamavé jednání a opomenutí) a zák. 634/1992 § 4 a násl. (přesná čísla neověřena); reklamní tvrzení „každý nový účet dostane 10 dní“ (poznámky, bod 10.5); § 1753 OZ (překvapivé ujednání); § 1813 OZ.
- **Proč je to problém:** nepřiznání výhody samo o sobě není zakázáno, ale (a) text musí odpovídat skutečnosti a být srozumitelný, (b) reklamní tvrzení musí zmiňovat omezení, (c) odepření podle sdílené IP (kolej, firma, mobilní operátor, CGNAT) je zbytečně agresivní a může se dotknout nevinných.
- **Navržené znění (CS 4.5):** „Zkušební období nepřiznáme, nebo ho předčasně ukončíme, pokud (a) e-mailová adresa patří mezi jednorázové (dočasné) e-mailové služby, (b) stejná e-mailová schránka už zkušební období využila, (c) z téže sítě bylo v posledních 30 dnech zahájeno více zkušebních období, nebo (d) stejný účet u brokera či stejná historie transakcí už zkušební období využily v jiném účtu Portfyl. Přesný důvod neuvádíme, aby se omezení nedala obejít. Účet zůstává na tarifu Free a placený tarif si můžete objednat kdykoli.“ Reklamní text na úvodní straně: „Každý nový účet může vyzkoušet Pro 10 dní zdarma (jedno zkušební období na osobu).“ Opravit zprávu v aplikaci, aby nesouhlasila s jedním důvodem, ale uváděla neutrální větu.

### PU-14 – DŮLEŽITÉ – Čl. 4a: tiché odmítnutí a jednostranné ukončení programu

- **Text:** CS 4a.6 „Odmítnutí probíhá **bez upozornění**: nesdělujeme, že bylo doporučení odmítnuto“; CS 4a.8 „Program můžeme kdykoli změnit, pozastavit nebo ukončit.“
- **Právní základ:** § 1813, § 1814 OZ a příloha 93/13/EHS bod 1 písm. j) a k) (jednostranná změna bez oprávněného důvodu) `[web – ověřit]`; § 1752 OZ (změny jen v přiměřeném rozsahu a s právem odmítnout); § 1753 OZ (překvapivé ujednání).
- **Proč je to problém:** pro doporučovatele, který je spotřebitelem, je smysl programu odměna. Neoznámené odmítnutí odměny a možnost kdykoli bez důvodu program ukončit včetně již vzniklých nároků zakládají riziko zneužívajícího ujednání. U shody ze signálů sdílených s trialovou ochranou (sdílená síť apod.) hrozí chybné odmítnutí oprávněné odměny bez opravného prostředku. Automatizované rozhodnutí s dopadem na nárok je také otázka pro balíček zásad (GDPR čl. 22).
- **Navržené znění:**
  4a.6 (poslední větu nahradit): „O odmítnutí doporučení vás neinformujeme v jednotlivých případech, abychom neusnadnili obcházení. Pokud se domníváte, že vám odměna nesprávně nevznikla, napište na support@portfyl.com; důvody vám sdělíme, pokud to nebude umožňovat obcházení pravidel, a rozhodnutí přezkoumá člověk.“
  4a.8: „Program můžeme změnit, pozastavit nebo ukončit z oprávněných důvodů (změna právních předpisů, zneužití, technické nebo obchodní důvody) s oznámením nejméně 30 dní předem; nároky, které vám již vznikly, vám zůstanou zachovány a odměnu poskytneme, nejpozději do 12 měsíců od vzniku nároku.“ (Právník rozhodne o lhůtě; kód používá `REWARD_GRANT_DAYS = 30`, `REWARD_WINDOW = 365 dní` – `referrals.py` 68–70.)

### PU-15 – DŮLEŽITÉ – Čl. 4a: odměna, reklamní sdělení a nezodpovězené otázky

- **Fakta z kódu:** limit 12 odměn je za **klouzavých 365 dní** (`referrals.py` 69–70), odměna je 30 denní přístupové právo Pro (`REWARD_GRANT_DAYS = 30`). Značka `[[DOPLNIT: kalendářní rok, nebo posledních 12 měsíců]]` (CS 164) je tím vyřešena; text má znít „během libovolných 365 po sobě jdoucích dnů“.
- **Text/rizika:**
  (a) CS 4a.4: platící doporučovatel odměnu **neuplatní** (jen se „eviduje“). Pokud odkaz nebo stránka programu uvádí „získejte měsíc Pro“, tvrzení platí jen pro neplatící uživatele; musí to být řečeno **předem** v místě nabídky (klamavé opomenutí).
  (b) CS 4a.3 značka `[[ROZHODNOUT]]`: co se stane s odměnou při vrácení první platby (odstoupení, chargeback). Doporučení: odměnu při vrácení první platby pozvaného odebrat a program tak omezit tím, že se odměna vydá až po uplynutí lhůty pro odstoupení (14 dnů) a chargebacku (např. 30 dnů od první platby).
  (c) CS 4a.6 zakazuje spam, ale uživatel sdílející odkaz za odměnu musí označit obchodní sdělení (skrytá reklama): čl. 7 odst. 2 a příloha I bod 11 směrnice 2005/29/ES; § 7 zák. 480/2004 (nevyžádaná obchodní sdělení; zda je Provozovatel odpovědný za sdělení, k nimž motivuje odměnou, je nutné právně posoudit `[model – ověřit]`).
  (d) Pyramidový systém (příloha I bod 14): odměna je jednostupňová a omezená, riziko je nízké, ale právník má potvrdit (poznámky 11 b).
- **Navržené znění:**
  4a.4 (doplnit): „Odměna nevzniká uživatelům, kteří již platí placený tarif; ti dostanou odměnu až po skončení předplatného, pokud je tehdy program stále v provozu.“ (nebo jednoznačně „nevzniká“; [[ROZHODNOUT]]).
  4a.6 (doplnit): „Při sdílení odkazu musíte zřetelně uvést, že za doporučení můžete získat odměnu.“

### PU-16 – DŮLEŽITÉ – Důvody změny podmínek

- **Text:** CS 16 „Podmínky můžeme měnit z důvodu změny Služby, právních předpisů **nebo obchodních podmínek**.“ EN 16 „our business terms“.
- **Právní základ:** § 1752 OZ (předem ujednaný rozsah a způsob oznámení změny, přiměřený rozsah, právo odmítnout a ukončit smlouvu s dostatečným časem); § 1814 OZ; příloha 93/13/EHS bod 1 písm. j), k) `[web – ověřit]`.
- **Proč je to problém:** „obchodní podmínky“ je kruhový důvod (podmínky se mění, protože se mění podmínky), tedy v praxi bez omezení. Ostatní části (30 dnů předem, e-mail, odůvodnění, právo na ukončení bez sankce a vrácení poměrné ceny) jsou v pořádku a splňují čl. 19 směrnice 2019/770 u změn služby.
- **Navržené znění (CS 16):** „Podmínky můžeme měnit z těchto důvodů: změna právních předpisů nebo rozhodnutí orgánu veřejné moci; změna rozsahu, funkcí nebo dodavatelů Služby; změna nákladů nebo cen dodavatelů (čl. 5.4); odstranění nejasností a chyb. Rozsah změny musí být přiměřený. Změnu nelze použít ke zhoršení již zaplaceného plnění za běžící období.“

### PU-17 – DŮLEŽITÉ – „Není investiční poradenství“ a výstupy typu fair value

- **Text:** CS 2.2 správně popírá, že jde o investiční poradenství, investiční doporučení a službu podle zák. 256/2004 Sb., že provádí/předává pokyny, drží peníze. CS 2.3 uvádí „ocenění, fair value, odhady dividend“ jako informativní.
- **Právní základ:** zák. 256/2004 Sb., o podnikání na kapitálovém trhu (platnost aktuálního znění k datu revize jsem neověřil – právník ověří); směrnice 2014/65/EU (MiFID II) čl. 4 odst. 1 bod 4 (investiční poradenství = personalizované doporučení); nařízení (EU) č. 596/2014 (MAR) čl. 3 odst. 1 bod 34 (investiční doporučení – i nepřímo, pokud je určeno veřejnosti) `[model – ověřit]`.
- **Proč je to problém:** kvalifikace se řídí **obsahem služby**, ne textem podmínek. Samotná výhrada nestačí, pokud aplikace zobrazuje „podhodnoceno/nadhodnoceno“, „koupit“ nebo personalizovaný signál. Kód používá 5letý průměr P/E pro fair value (CLAUDE.md), což je model, ale uživatel může výstup číst jako doporučení.
- **Navržené kroky:** (a) do 2.2 doplnit: „Výstupy nezohledňují vaši osobní situaci, cíle ani znalosti a nejsou personalizovaným doporučením ani investičním výzkumem.“ (b) v UI vyloučit slova „buy/sell/undervalued/overvalued“; místo toho „model odhaduje“, s uvedením metodiky. (c) právník ověří, zda funkce typu fair value, upozornění na ceny a Polymarket pozice nezakládají regulovanou činnost (ČNB); ne přímo ověřeno.
  EN: “The outputs do not take your personal situation, objectives or knowledge into account and are not a personal recommendation or investment research.”

### PU-18 – DŮLEŽITÉ – Jazyk smlouvy

- **Text:** CS 17.3 „Smlouva se uzavírá v českém nebo anglickém jazyce podle vaší volby. Obě jazykové verze jsou rovnocenné.“ `[[PRÁVNÍK: ověřit]]`. Aplikace je podle projektové paměti přeložena do 9 jazyků, ale podmínky existují jen česky a anglicky.
- **Právní základ:** čl. 5 směrnice 93/13/EHS (jasný a srozumitelný jazyk; nejasnost se vykládá ve prospěch spotřebitele); čl. 6 odst. 7 směrnice 2011/83/EU (členské státy mohou požadovat informace v místním jazyce) `[model – ověřit]`; § 1811 odst. 1 OZ.
- **Proč je to problém:** spotřebitel, který používá aplikaci např. v polštině nebo němčině, uzavírá smlouvu na základě podmínek v jazyce, který nepoužívá; „rovnocennost“ verzí bez pravidla pro rozpor je riziko (vykládá se ve prospěch spotřebitele). Rozpor mezi CS a EN jsem našel jen drobný (PU-20, PU-21).
- **Navržené znění (CS 17.3):** „Smlouva se uzavírá česky nebo anglicky podle verze, kterou jste při registraci přijali. V případě rozporu má přednost verze, kterou jste přijali; pokud vám žádná z verzí není srozumitelná, kontaktujte nás před objednávkou na support@portfyl.com.“ Pro velké trhy zvážit strojový překlad s upozorněním „nezávazný překlad“ a závaznou českou/anglickou verzí. Jde o rozhodnutí o produktu; právník ověří, zda je to dostatečné pro spotřebitele mimo CZ.

### PU-19 – DROBNÉ – „v jiném státě EU“

- **Text:** CS 17.2 „Jste-li spotřebitel s bydlištěm v jiném státě EU, nepřicházíte o ochranu … vašeho státu.“ EN 17.2 shodně.
- **Základ:** nařízení Řím I čl. 6 odst. 2 nerozlišuje stát EU a mimo EU (platí pro kteréhokoli spotřebitele s obvyklým pobytem v zemi, na kterou je činnost zaměřena). Pro soudní příslušnost čl. 17–19 nařízení 1215/2012 se vztahují na spotřebitele s bydlištěm v členském státě; pro mimo-EU spotřebitele rozhoduje případně vnitrostátní právo.
- **Navržené znění:** „Jste-li spotřebitel, nepřicházíte o ochranu, kterou vám poskytují kogentní předpisy země vašeho obvyklého pobytu.“ Odkaz v 7.4 na místní soud ponechat jen pro členské státy EU.

### PU-20 – DROBNÉ – Rozdíl ve významu CS/EN (čl. 2.2)

- CS 2.2: „neprovádí ani **nepředává** pokyny k obchodům“. EN 2.2: „does not **execute, receive or transmit** orders“. Anglická verze je širší a věcně přesnější (MiFID: „reception and transmission of orders“ = „přijímání a předávání pokynů“).
- **Oprava (CS):** „neprovádí, **nepřijímá ani nepředává** pokyny k obchodům“. Oba texty tak budou shodné.

### PU-21 – DROBNÉ – Konec lhůty v EN

- CS 6.1: „Lhůta … končí uplynutím 14 dnů ode dne následujícího po dni uzavření smlouvy“ (věrné českému vzorovému poučení). EN 6.1: “expires 14 days after the day following the day the contract is concluded” – lze číst jako 15. den po uzavření. Směrnice (vzor) říká „14 days from the day of the conclusion“.
- **Oprava (EN):** “The withdrawal period ends 14 days after the day on which the contract is concluded (counting begins on the following day).” Vyjasnit i v CS: „… (počítáno od následujícího dne)“.

### PU-22 – DROBNÉ – Reklamace a mimosoudní řešení sporů

- **Text:** CS 7.2 „Přijetí reklamace potvrdíme e-mailem a vyřídíme ji … do 30 dnů“; CS 7.4 odkaz na ČOI (adresa Štěpánská 567/15, 120 00 Praha 2, https://adr.coi.cz – údaj odpovídá všeobecně známým údajům `[model – ověřit]`).
- **Základ:** zák. 634/1992 § 19 (potvrzení o uplatnění reklamace s obsahem a požadovaným způsobem vyřízení, potvrzení o vyřízení, **písemné odůvodnění zamítnutí**; u digitálního obsahu a služeb přiměřená doba, nejvýše 30 dnů se uplatní jako horní hranice) `[web]`; § 13 (informace o rozsahu, podmínkách a způsobu reklamace); § 14 (informace o subjektu ADR na webu a v podmínkách; pokud se spor nevyřeší, informaci poskytnout na trvalém nosiči); § 1820 odst. 1 písm. s) OZ (včetně možnosti stížnosti u orgánu dohledu).
- **ODR:** čl. 7.4 neobsahuje odkaz na platformu ODR – **správně**, nařízení 524/2013 je zrušeno nařízením 2024/3228 s účinností od 20. 7. 2025 `[web: EUR-Lex]`.
- **Navržené doplnění (CS 7.2):** „Zamítnutí reklamace vám sdělíme písemně s odůvodněním.“ (CS 7.4, doplnit): „Můžete také podat podnět České obchodní inspekci jako orgánu dozoru. Pokud se spor nevyřeší přímo, informace o subjektu ADR vám znovu pošleme e-mailem.“ [[PRÁVNÍK: zda uvést, že se Provozovatel k ADR před ČOI zavazuje.]]

### PU-23 – DROBNÉ – Cesta zrušení, výpis z účtu

- **Text:** CS 5.3 „Předplatné můžete kdykoli zrušit v nastavení účtu nebo na webu Link“; CS 5.1 výpis z účtu `LINK.COM* PORTFYL`.
- **Kód:** zrušení vede přes stránku Ceník → „Manage subscription“ / „Cancel in billing portal“ → portál Stripe (`Pricing.jsx` 320–330, 378–380); v `Settings.jsx` jsem tlačítko pro zrušení předplatného nenašel. Název „LINK.COM* PORTFYL“ nelze v repozitáři ověřit.
- **Oprava:** „… na stránce Ceník (tlačítko Spravovat předplatné) nebo na webu Link“. Údaj o výpisu uvést až po ověření v testu; jinak vypustit.

### PU-24 – DROBNÉ – Spotřebitel vs. podnikatel

- Podmínky používají „Uživatel“ a „spotřebitel“ nekonzistentně: nadpis čl. 6 „(pro spotřebitele)“, ale text říká „máte právo“ všem; čl. 14.3 rozlišuje „podnikatel“. Chybí definice a pravidlo, jak se zachází s uživatelem, který službu používá i pro podnikání.
- **Základ:** § 419 OZ (spotřebitel je člověk, který mimo rámec podnikání jedná s podnikatelem).
- **Doplnit (CS čl. 1):** „**Spotřebitelem** je Uživatel, který Službu používá mimo rámec své podnikatelské nebo samostatné výdělečné činnosti. Registrací potvrzujete, že jednáte jako spotřebitel, nesdělíte-li nám, že Službu používáte pro podnikání.“

### PU-25 – DROBNÉ – AI/ML a sekundární využití dat (SaaS přehled)

- Podmínky mlčí o AI/ML trénování; čl. 8.1 omezuje oprávnění na „provoz Služby (uložení, výpočty, zobrazení, záloha)“. AI asistent byl odstraněn (CLAUDE.md). Z pohledu SaaS je to příznivé, ale doporučuji jednu větu pro transparentnost.
- **Doplnit (CS 8.1):** „Vaše data nepoužíváme k trénování modelů umělé inteligence a neprodáváme je.“ Pokud se AI funkce vrátí, nové ustanovení a nové posouzení předání dat (viz CLAUDE.md).

### PU-26 – DROBNÉ – Zastaralý komentář v kódu

- `billing.py` 64–72: komentář tvrdí, že spotřebitel při odstoupení hradí poměrnou část ceny (čl. 14 odst. 3, § 1834). To odporuje politice plného vrácení (CS 6.3) a textu zaškrtávacího pole (`Pricing.jsx` 343). Může vést k chybě při budoucí úpravě. Komentář opravit, nebo odstranit.

### PU-27 – DROBNÉ – Verze textu

- `legal_acceptance.py` 36: `LEGAL_TERMS_VERSION = "2026-11-24"`; podmínky (CS) však mezitím získaly čl. 4a (2026-11-29, poznámky řeší „verze se nezměnila“). Souhlasy uložené s touto verzí by se vztahovaly na dvě různé podoby textu.
- **Základ:** § 1751 odst. 1 OZ (podmínky musí být v době uzavření smlouvy zpřístupněny); důkazní břemeno nese Provozovatel.
- **Postup:** před zveřejněním verzi zvýšit, každou zveřejněnou verzi archivovat (CS i EN), zobrazit na `/terms` i verze a datum.

---

## 3) Co je v pořádku

- **Identifikace Provozovatele** (jméno, IČO, adresa, e-mail) je úplná kromě nedoplněných značek (PU-04).
- **Informace o službě a funkčnosti** (čl. 2.4): popis webové aplikace, požadavky na prohlížeč a cookies, závislost importu na formátu brokera (§ 1820 odst. 1 písm. r) OZ).
- **Zkušební období bez karty** (čl. 4.3): žádné automatické přeměnění na placené předplatné; kód to potvrzuje (`trials.py`, bez Stripe; konec zkušebního období vede na Free) a text i aplikace říkají totéž. Tím odpadá riziko „pasti na předplatné“.
- **Automatické obnovení a zrušení** (5.2, 5.3, 6.5): jasně, zrušení platí ke konci zaplaceného období, bez sankce, bez minimální doby; text odpovídá stránce Ceník („Cancel anytime; you keep your plan until the end of the paid month“).
- **Změna ceny** (5.4): uzavřený seznam důvodů, 30 dnů předem, právo zrušit; odpovídá příloze 93/13/EHS bodu 2 písm. b) a l) a § 1752 OZ.
- **Neúspěšná platba** (5.5): 14denní odkladná lhůta odpovídá kódu (`billing_sync.py` 32: `GRACE_PERIOD = timedelta(days=14)`).
- **Odstoupení** (čl. 6): plná refundace jako politika nad zákonné minimum (§ 1834 OZ ji nevyžaduje; konzistentní s textem zaškrtávacího pole a s nálezem v SDEU C-234/25 Sky Österreich o digitální službě `[web: tisková zpráva CURIA, 9. 7. 2026; plný rozsudek nečten]`); nepoužívá zánik práva podle § 1837 písm. a) a l) OZ; vzorový formulář a text lhůty odpovídají vzorovému poučení NV 29/2023 Sb. (ověřeno na textu `[web]`); smazání pracovního prostoru jako odstoupení je příznivé pro spotřebitele a v kódu je implementováno (`account_deletion.py` 214–225 s refundací a s výslovným souhlasem).
- **Vady a práva z vadného plnění** (čl. 7): odkaz na digitální právo (§ 2389a a násl.), 30denní lhůta, vrácení ceny za dobu po ukončení (čl. 16 odst. 1 směrnice 2019/770); čl. 7.1, 13.1, 14.4 opakovaně chrání zákonná práva.
- **Soudní příslušnost**: žádná volba soudu proti spotřebiteli; odkaz na bydliště spotřebitele (nařízení 1215/2012, čl. 17–19) je správný.
- **Export a smazání dat** (čl. 8.2, 8.3): odpovídají kódu (JSON export `workspace_export.py`; okamžité smazání s opětovným ověřením a opsáním názvu prostoru, `account_deletion.py`); upozornění na nevratnost je výrazné. Export obsahuje i záznam o přijetí podmínek a věk (`workspace_export.py` 266–272) – to je vhodné.
- **Měnové a platební informace**: „Údaje o platební kartě Provozovatel nikdy nevidí“ odpovídá kódu (jen hostované stránky Stripe; `billing.py` 4–7).
- **Změny služby** (13.2): odpovídá čl. 19 směrnice 2019/770 (oprávněný důvod, žádné další náklady, 30 dní předem, právo ukončit bez sankce, možnost ponechat původní podobu).
- **Obecné klauzule**: salvátorská klauzule (§ 576 OZ) a výhrada odpovědnosti za úmysl, hrubou nedbalost a újmu na přirozených právech (§ 2898 OZ – ověřeno na textu `[web]`) jsou správně použity.
- **Kód vs. text** se shoduje v těchto bodech: zkušební období 10 dní (`trials.py` 54), limit 12 odměn (`referrals.py` 69), odkladná lhůta 14 dnů, zrušení účtu okamžité, přijetí podmínek se ukládá s verzí (`legal_acceptance.py`).
- **SaaS přehled (automatické obnovení, změna ceny, export, ukončení, SLA, změna služby, subprocesoři, AI/ML):** automatické obnovení a změna ceny viz výše; export (8.2) a ukončení (15) jsou spotřebitelsky přijatelné s doplněním PU-11; SLA je záměrně „bez záruky“ (13.1) – u spotřebitelské služby bez smluvního SLA je to přípustné, pokud soulad vychází z popisu služby (PU-09); subprocesory a AI řeší zásady a PU-25.

---

## 4) Otevřené otázky pro skutečného advokáta

1. **Kdo je podnikatelem při Stripe Managed Payments (EHP)?** Jaký je smluvní řetězec: Link/Stripe jako prodejce předplatného a Provozovatel jako dodavatel digitální služby, nebo obráceně? Komu se doručuje odstoupení, kdo odpovídá za vady a kdo plní povinnosti podle § 1820 a 1824a OZ? Doporučuji vyžádat skutečné „Managed Payments Service Terms“ a „buyer terms“ pro EHP (veřejně jsem našel jen náhled pro NZ).
2. **Tlačítko pro odstoupení (§ 1830a OZ):** přesná účinnost (1. 1. 2027 podle většiny zdrojů) podle plného znění 159/2026 Sb., přechodná ustanovení, a zda se vztahuje na všechny smlouvy uzavřené online (včetně SaaS za předplatné). Může Provozovatel tlačítko umístit v nastavení, nebo musí být i na přihlašovací obrazovce?
3. **Je smlouva o předplatném „služba“ (čl. 16 písm. a) směrnice 2011/83/EU) nebo „digitální obsah“ (písm. m))?** Plný rozsudek C-234/25 nečten; politika plného vrácení se tomuto riziku vyhýbá, ale kód bude potřebovat správné rozlišení pro případné budoucí zúžení politiky.
4. **Je smazání pracovního prostoru platným odstoupením** a musí se uchovávat záznam o odstoupení a platbě (promlčecí lhůty, daňové záznamy) i po smazání?
5. **Lze lhůtu pro odstoupení počítat tak, jak ji kód počítá?** (PU-06). Je tolerance 15 minut vůbec potřeba, nebo má platit zákonný konec dne?
6. **Je Portfyl poskytovatelem hostingu podle DSA** (čl. 3 písm. g) bod iii))? Pokud ano, jaké minimum čl. 14, 16 a 17 je třeba splnit v mikropodniku?
7. **Hranice mezi analytickým nástrojem a investičním doporučením** (zák. 256/2004 Sb. aktuální znění; MiFID II; MAR). Zda funkce typu „fair value“, upozornění a Polymarket pozice mají být opatřeny dalšími výhradami; zda je třeba ohlašovací či jiná povinnost vůči ČNB.
8. **Doporučovací program (čl. 4a):** nekalé praktiky (příloha I bod 14), označení reklamního sdělení u sdílejících uživatelů, odpovědnost Provozovatele za nevyžádaná sdělení, sankce při zneužití, zda může být odměna zrušena (storno) při chargebacku, a výše limitu.
9. **Zkušební období a ochrana proti zneužití** (čl. 4.5): posouzení, zda odepření podle IP a sdílených signálů není klamavé vůči reklamnímu tvrzení „každý nový účet dostane 10 dní“, a zda je jednorázová e-mailová doména přijatelný důvod bez upozornění.
10. **Strop odpovědnosti (14.3)** vůči podnikatelům a zda vůbec nějaký strop pro spotřebitele (nedoporučuji; § 1814 OZ, příloha 93/13/EHS bod 1 písm. b)).
11. **Jazyk a rovnocennost verzí** (17.3) u spotřebitelů z jiných států; zda stačí CS/EN u aplikace ve 9 jazycích.
12. **Bezplatný tarif Free a směrnice 2011/83/EU čl. 3 odst. 1a / 2019/770:** pokud Provozovatel zpracovává osobní údaje nad rámec nezbytný pro poskytnutí služby (např. analytika), je i Free „smlouvou za osobní údaje“ a vztahují se na ni informační povinnosti a právo odstoupit. Ověřit podle balíčku o zásadách.
13. **Prodejní cena a DPH:** neplátce DPH jako identifikovaná osoba; jak Link zobrazuje cenu pro spotřebitele (včetně daně), aby souhlasila s „ceny včetně DPH“ (poznámky: bod 2, daňová stránka).
14. **Digital Fairness Act** a jiné chystané předpisy (např. pravidla pro „pasti na předplatné“, dark patterns): sledovat; nic z toho jsem neověřoval a text nemá další úpravy.

---

## 5) Rozsah, omezení, kontrola mimo text

- Žádný soubor repozitáře jsem neupravil. Kontrola kódu se týkala: `backend/routers/billing.py`, `backend/billing_config.py`, `backend/billing_sync.py`, `backend/trials.py`, `backend/account_deletion.py`, `backend/referrals.py`, `backend/workspace_export.py`, `backend/legal_acceptance.py`, `frontend/src/pages/Pricing.jsx` (jen části souvisejících s tvrzeními v podmínkách).
- Nedostupné: konsolidovaný text zákonů z e-Sbírky, plný rozsudek C-234/25, text zákona 159/2026 Sb., skutečné EHP podmínky Link/Stripe a text tlačítka na stránce Stripe. Nálezy závislé na těchto zdrojích jsou označeny.
- Mimo rozsah tohoto balíčku (jiné balíčky): zásady ochrany osobních údajů, cookies, bezpečnostní stránka, DPA a předání dat.
