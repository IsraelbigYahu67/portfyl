# Návrhy konkrétního znění obchodních podmínek a zásad (CS + EN)

Stav k 7. 12. 2026. Nejde o právní poradenství. Je to návrh pro rozhodnutí vlastníka a kontrolu
advokátem. V repu zatím nic změněno není. Číslování článků odpovídá `docs/legal/podminky-uzivani-cs.md` v0.2.
Navazuje na [posouzení](2026-12-07-posouzeni-pravnich-dokumentu.md).

> **Pozn. 2026-12-08:** rozhodnutí vlastníka z 2026-12-07 (varianta A, poměrná část) bylo
> následující den **nahrazeno plnou náhradou 100 % do 14 dnů** (varianta B). Tento dokument
> zůstává jako záznam původního rozboru; části o variantě A (a výpočtu poměrné části) už
> neplatí. Platné znění je v `docs/legal/podminky-uzivani-cs.md` (čl. 6.3, 8.3a) a rozhodnutí je
> zapsáno v `docs/legal/poznamky-pro-pravnika.md`.

---

## A. Smazání účtu uprostřed zaplaceného měsíce

### A1. Co říká zákon

| Situace | Pravidlo | Zdroj | Jistota |
|---|---|---|---|
| **Smazání do 14 dnů od objednávky** | Je to odstoupení od smlouvy. Spotřebitel má právo odstoupit i po souhlasu s okamžitým zahájením, protože služba ještě nebyla poskytnuta v plném rozsahu (§ 1837 písm. a) OZ; SDEU C-234/25). Podnikatel smí podržet **jen poměrnou část ceny** za dny, kdy služba běžela (§ 1834 OZ), a jen pokud spotřebitele předem poučil (§ 1820 odst. 1 písm. k)) a spotřebitel o zahájení výslovně požádal (§ 1824a odst. 3). Ujednání „nic se nevrací“ by v této lhůtě bylo neplatné, protože od těchto ustanovení se nelze odchýlit v neprospěch spotřebitele (§ 1812 odst. 2 OZ). | OZ, ověřeno přes podnikatel.cz (znění 2026) | OVĚŘENO |
| **Smazání po 14 dnech** | Zákon spotřebiteli nedává právo na vrácení nevyčerpané části, když smlouvu ukončí sám, bez vady a bez změny ze strany podnikatele. Ujednání „nevyčerpaná část se nevrací“ je **v zásadě platné**, pokud je **jasné a srozumitelné** a není nepřiměřené (§ 1813 OZ, směrnice 93/13). | § 1813 OZ, směrnice 93/13 | PRAVDĚPODOBNÉ |
| Kdy se vracet **musí** i po 14 dnech | vada služby, kterou neodstraníte (§ 2389a a násl. OZ, čl. 14 směrnice 2019/770); zhoršení služby více než nepatrné, kvůli kterému uživatel odchází (čl. 19 směrnice 2019/770, který se týká jen změny digitální služby); změna ceny nebo podmínek, kvůli které uživatel odchází (příloha směrnice 93/13 písm. j), l), § 1752 OZ; čl. 19 směrnice 2019/770 se na ni nevztahuje); ukončení služby nebo účtu z vaší strany bez viny uživatele | | PRAVDĚPODOBNÉ |

**K nápadu „napsat, že souhlasí, že se mu peníze nevrátí“:** Souhlas sám nic nezachrání. Nepřiměřené ujednání je neplatné, i když ho spotřebitel odsouhlasí. Rozhoduje, jestli je pravidlo férové a jasné. Pravidlo „po 14 dnech se zbytek měsíce nevrací“ férové je za těchto podmínek:

1. Uživatel má **šetrnou alternativu**: zrušit předplatné a používat Pro do konce zaplaceného měsíce, a smazat účet až potom. Portfyl to umožňuje.
2. Před smazáním ho aplikace **výslovně upozorní**, že přijde o zbytek zaplaceného měsíce. Portfyl to dělá.
3. Pravidlo platí oboustranně: když účet ruší Portfyl bez viny uživatele, vrací poměrnou část. Podmínky to dnes mají v čl. 15.2 a 15.3.
4. Pravidlo neomezuje právo na výmaz podle GDPR. Smazání se nikdy nepodmiňuje platbou ani čekáním do konce měsíce.

**Dnešní podmínky už tohle pravidlo obsahují** (čl. 6.5, 8.3 a 15.1). Je ale rozházené do tří článků. Navrhuji ho shrnout do jednoho jasného článku (A3).

### A2. Jak to mají konkurenti

| Služba | Zrušení nebo smazání uprostřed období | Zdroj |
|---|---|---|
| **getquin** (DE) | Nevyčerpaná část se nevrací (§ 8.6). Smazání účtu předplatné **neruší**, musí se zrušit zvlášť (§ 8.10). 14denní odstoupení s **poměrnou náhradou** za poskytnutou službu (§ 13). | [AGB getquin](https://www.getquin.com/general-terms-and-conditions) |
| **Sharesight** (AU/NZ, UK) | Žádné vrácení za nevyčerpanou část (čl. 4.8, 9.5). Zrušení platí ihned, přístup i data končí hned. UK spotřebitelé mají 14denní odstoupení. | [Terms of Use](https://www.sharesight.com/sharesight-terms-of-use/), [Cancel account](https://help.sharesight.com/cancel-account/) |
| **Snowball Analytics** (FR) | „Žádné vrácení, všechny platby jsou konečné“, kromě případů, kdy to vyžaduje zákon. Přístup běží do konce období. 14denní lhůtu výslovně neuvádí. | [Terms of Service](https://help.snowball-analytics.com/terms-of-service) |
| **Delta by eToro** | Placené přes App Store a Google Play, vrácení podle pravidel obchodu. O poměrné části mlčí. | [Delta support](https://support.delta.app/en/articles/2164958-how-can-i-cancel-my-pro-subscription) |
| **Fakturoid** (CZ) | Smazání účtu „automaticky ukončí tarif“. O vrácení nevyčerpané části nic. | [Smazání účtu](https://www.fakturoid.cz/podpora/nastaveni/smazani-uctu) |
| **iDoklad** (CZ) | Vrací **celou poslední platbu** do 30 dnů od ní („Hrajeme fér“), poměrné vracení neuvádí. | [Vrácení peněz](https://www.idoklad.cz/vracenipenez) |
| Kubera | Neověřeno, podmínky jsem nenašel. | – |

**Shrnutí:** po uplynutí lhůty pro odstoupení nikdo z konkurentů nevrací poměrnou část. Portfyl je na tom stejně a je to tržní standard. V prvních 14 dnech jsou dva přístupy: **poměrná náhrada** (getquin, a tak to dovoluje i zákon) nebo **vrácení celé ceny** (dnes Portfyl, podobně velkoryse iDoklad).

### A3. Doporučení

1. **Po 14 dnech:** nevracet. Pravidlo ponechat a sepsat do jednoho článku (níže).
2. **Do 14 dnů: vracet poměrnou část místo celé ceny** (doporučuji). Je to zákonné (§ 1834 OZ, C-234/25) a zabrání se tím zneužití „předplatím, 13 dní používám Pro, smažu, dostanu vše zpět, a znovu“, které s novým tlačítkem pro odstoupení bude ještě snazší. Náhrada se počítá ze skutečně uplynulé doby, ne po celých dnech: zadrženo = zaplacená cena v centech × uplynulé sekundy / sekundy zaplaceného období, zaokrouhleno **dolů** na celý cent (ve prospěch zákazníka); uplynulá doba se měří od zahájení placeného tarifu do okamžiku, kdy zákazník odstoupení **odeslal** (nikoli zpracoval), nejvýše po délku období. Příklad: 9,99 EUR (999 centů), období 30 dnů, odstoupení po 4,5 dne (uprostřed 5. dne): 999 × 388 800 s / 2 592 000 s = 149,85, dolů 149 centů, tedy **zadrženo 1,49 EUR, vráceno 8,50 EUR** (850 centů). Dřívější příklad „asi 1,67 EUR“ počítal 5 celých dnů včetně dne objednávky (9,99 / 30 × 5 = 1,665) a zaokrouhloval nahoru; vzorec z této verze by u 5 plně uplynulých dnů dal 999 × 5 / 30 = 166,5, dolů **166 centů = 1,66 EUR**.
   - Vyžaduje změnu textu zaškrtávacího políčka na ceníku, čl. 6.3 podmínek a výpočtu vrácené částky v backendu (`billing.py` / `account_deletion.py`). To je změna kódu, udělám ji jen se souhlasem.
   - Pokud chcete zůstat u plného vrácení jako marketingové výhody, je to také v pořádku. Zákon to nevyžaduje, ale ani nezakazuje.
3. **Na rozdíl od getquinu ponechat, že smazání účtu předplatné ukončí.** Opačné řešení (účet smazán, ale platba běží dál) je pro spotřebitele horší a ČOI by ho mohla považovat za nekalou praktiku.

### A4. Navrhované znění: nový článek 8.3a (nahrazuje roztroušené věty v 6.5, 8.3 a 15.1)

**Varianta A – poměrná náhrada do 14 dnů (doporučená)**

> **8.3a Smazání účtu nebo zrušení předplatného během zaplaceného období.**
>
> (a) **Do 14 dnů od objednávky** (lhůta podle čl. 6.1) se smazání pracovního prostoru považuje za odstoupení od smlouvy. Vrátíme vám zaplacenou cenu **snížené o poměrnou část** za dny, kdy jste placený tarif používali, protože jste výslovně požádali, aby předplatné začalo hned (§ 1834 občanského zákoníku). Poměrná část je zaplacená cena krát podíl doby od zahájení placeného tarifu do okamžiku, kdy jste odstoupení odeslali, a délky zaplaceného období (zaokrouhleno ve váš prospěch na celé centy). Nepožádali-li jste o okamžité zahájení, vrátíme celou cenu.
>
> (b) **Po uplynutí této lhůty** se při smazání pracovního prostoru ani při zrušení předplatného **zbývající část zaplaceného období nevrací**. Chcete-li placené funkce využít až do konce zaplaceného období, zrušte nejprve předplatné (čl. 5.3); účet zůstane aktivní a smazat ho můžete až potom. Než účet s aktivním předplatným smažete, aplikace vás na to výslovně upozorní.
>
> (c) Písmeno (b) neplatí a poměrnou část ceny za dobu po ukončení vám vrátíme, pokud smlouvu ukončujete kvůli vadě Služby, kterou jsme neodstranili (čl. 7.3), kvůli změně Služby, ceny nebo těchto podmínek (čl. 5.4, 13.2 a 16), nebo pokud účet rušíme my, aniž byste podstatně porušili tyto podmínky (čl. 15.2 a 15.3).
>
> (d) Smazání účtu není podmíněno zaplacením ani uplynutím zaplaceného období; své právo na výmaz osobních údajů můžete uplatnit kdykoli.

> **8.3a Deleting your account or cancelling during a paid period.**
>
> (a) **Within 14 days of your order** (the period under section 6.1), deleting your workspace counts as withdrawal from the contract. We refund the price you paid **less a proportionate amount** for the days on which you used the paid plan, because you expressly asked for the subscription to start immediately (Section 1834 of the Czech Civil Code). The proportionate amount is the price you paid multiplied by the share that the time from the start of the paid plan until the moment you sent your withdrawal makes up of the paid period (rounded in your favour to whole cents). If you did not ask for the subscription to start immediately, we refund the full price.
>
> (b) **After that period**, deleting your workspace or cancelling your subscription **does not refund the remaining part of the paid period**. If you want to use paid features until the end of the period you paid for, cancel the subscription first (section 5.3); your account stays active and you can delete it afterwards. Before you delete an account with an active subscription, the app warns you about this explicitly.
>
> (c) Point (b) does not apply, and we refund the proportionate price for the time after termination, if you end the contract because of a defect in the Service that we did not remedy (section 7.3), because of a change to the Service, the price or these terms (sections 5.4, 13.2 and 16), or if we close your account without you having materially breached these terms (sections 15.2 and 15.3).
>
> (d) Deleting your account is never conditional on payment or on the end of the paid period; you can exercise your right to erasure of personal data at any time.

**Varianta B – plné vrácení do 14 dnů (dnešní stav):** písmeno (a) zní: „…se považuje za odstoupení od smlouvy a vrátíme vám **celou zaplacenou cenu**, i když jste placené funkce používali. Zákon by nám umožňoval ponechat si poměrnou část (§ 1834 občanského zákoníku); nepožadujeme ji.“ / EN: „…counts as withdrawal and we refund **the full price you paid**, even if you used the paid features. The law would allow us to keep a proportionate amount (Section 1834 of the Czech Civil Code); we do not claim it.“ Písmena (b) až (d) zůstávají.

**Navazující změny při variantě A**
- Čl. 6.3 první věta: „vrátíme vám … zaplacenou cenu **sníženou o poměrnou část za dobu do odstoupení** (čl. 8.3a písm. a)).“ Odstavec o „politice nad rámec zákonného minima“ smazat.
- Políčko na ceníku (`cs.js` ř. 378): „Chci, aby předplatné začalo hned. Beru na vědomí, že pokud do 14 dnů odstoupím, zaplatím poměrnou část ceny za dny, kdy jsem předplatné používal(a), a zbytek mi Portfyl vrátí.“ / EN: „I want my subscription to start immediately. I understand that if I withdraw within 14 days, I pay a proportionate part of the price for the days I used the subscription, and Portfyl refunds the rest.“
- Okno pro smazání účtu: ve lhůtě ukázat částku, která se vrátí; po lhůtě větu „Zbývající část zaplaceného období (do {datum}) se nevrací. Chcete-li Pro používat do konce období, zrušte nejprve předplatné.“

---

## B. Ostatní návrhy znění (z posouzení)

### B1. Data Act: přechod k jinému poskytovateli – nový čl. 8.6

> **8.6 Přechod k jinému poskytovateli a vydání dat.** Smlouvu můžete kdykoli ukončit a svá data převést k jinému poskytovateli nebo k sobě. Export podle čl. 8.2 obsahuje všechny kategorie dat, které jsou v něm uvedeny, ve strojově čitelném formátu JSON. Skončí-li smlouva jinak než smazáním pracovního prostoru z vaší vůle (např. ukončením Služby podle čl. 15.3 nebo zrušením účtu podle čl. 15.2), zpřístupníme vám data k exportu nejméně po dobu **30 dnů** od skončení smlouvy a poté je smažeme. Za export ani za přechod k jinému poskytovateli nic neúčtujeme.

> **8.6 Switching provider and retrieving your data.** You may end the contract at any time and move your data to another provider or to yourself. The export under section 8.2 contains all data categories listed there, in machine-readable JSON format. If the contract ends other than by you deleting your workspace (for example when the Service ends under section 15.3 or your account is closed under section 15.2), we keep your data available for export for at least **30 days** after the contract ends and then delete it. We charge nothing for export or for switching provider.

Navazující změna v **čl. 15.2** (věta za „předem upozorníme“): „I v takovém případě vám umožníme data vyexportovat podle čl. 8.6, ledaže by to bylo v rozporu se zákonem nebo s rozhodnutím orgánu veřejné moci.“ / EN: „Even then, we let you export your data under section 8.6, unless that would breach the law or an order of a public authority.“

Pozor: musí to umět i aplikace (export pro zablokovaný účet). To je úkol pro kód.

### B2. DSA – nový čl. 10.3 a doplnění čl. 15.2

> **10.3 Oznámení protiprávního obsahu a moderace.** Obsah, který do Služby nahrajete, nevidí jiní uživatelé a nemoderujeme ho automaticky. Domníváte-li se, že Služba obsahuje protiprávní obsah, oznamte nám to na support@portfyl.com; uveďte důvod, proč obsah považujete za protiprávní, kde se nachází, své jméno a e-mail (to neplatí u oznámení trestných činů proti dětem) a prohlášení, že oznámení podáváte v dobré víře. Přijetí oznámení potvrdíme a o výsledku vás bez zbytečného odkladu informujeme. Omezíme-li váš obsah nebo účet, pošleme vám odůvodnění (čl. 15.2).

> **10.3 Reporting illegal content and moderation.** Content you upload to the Service is not visible to other users and we do not moderate it automatically. If you believe the Service contains illegal content, notify us at support@portfyl.com, stating why you consider it illegal, where it is, your name and e-mail (not required for reports of offences against children) and a statement that you are reporting in good faith. We will confirm receipt and inform you of the outcome without undue delay. If we restrict your content or account, we will send you a statement of reasons (section 15.2).

Doplnění **čl. 15.2** (nová poslední věta): „O zablokování nebo zrušení účtu vás informujeme e-mailem s odůvodněním: uvedeme skutečnosti, ze kterých vycházíme, porušené ustanovení podmínek nebo zákona a jak se můžete proti rozhodnutí ohradit (na support@portfyl.com, případně u soudu nebo orgánu pro mimosoudní řešení sporů).“ / EN: „We will inform you of any suspension or closure by e-mail with a statement of reasons: the facts we rely on, the provision of these terms or of law that was breached, and how you can contest the decision (at support@portfyl.com, or before a court or an out-of-court dispute body).“

### B3. Tlačítko pro odstoupení – čl. 6.2 první odrážka (trvalé znění)

Termín 1. 1. 2027 je jen datum české transpozice (zákon 159/2026 Sb., § 1830a OZ). Povinnost tlačítka už obsahuje směrnice 2011/83 (čl. 11a, čl. 6 odst. 1 písm. h)), proto se text nesmí vázat na 1. 1. 2027. Platby (`PORTFYL_BILLING_ENABLED`) se nesmí zapnout, dokud tlačítko, potvrzení smlouvy a informace na ceníku nefungují (plán legal-update-2, B6). Konečné znění odrážky včetně štítků „Zde odstoupit od smlouvy“ / „Potvrdit odstoupení od smlouvy“ je v plánu B6; níže je původní návrh.

> - **tlačítkem ve Službě:** v **Nastavení → Předplatné** je po celou dobu lhůty tlačítko **„Odstoupit od smlouvy“**. Po jeho použití vyplníte nebo potvrdíte jméno, údaje o smlouvě a e-mail pro potvrzení a odstoupení odešlete tlačítkem **„Potvrdit odstoupení od smlouvy“**. Bez zbytečného odkladu vám na tento e-mail pošleme potvrzení o přijetí odstoupení s jeho obsahem a s datem a časem odeslání (§ 1830a občanského zákoníku).

> - **using the button in the Service:** in **Settings → Subscription** a **“Withdraw from contract”** button is available throughout the withdrawal period. After using it, you fill in or confirm your name, the contract details and an e-mail address for the confirmation, and send the withdrawal with the **“Confirm withdrawal from contract”** button. We will send you, without undue delay, a confirmation of receipt with its content and the date and time it was sent (Section 1830a of the Czech Civil Code).

**Stav v aplikaci (ověřeno v kódu 7. 12. 2026):** okno pro odstoupení (`WithdrawDialog.jsx`), endpoint `POST /billing/withdraw` a potvrzovací e-mail s datem a časem **existují**. Tlačítko je ale na stránce **Plány** (`/pricing`), ne v „Nastavení → Předplatné“; jmenuje se „Odstoupit od smlouvy“ (ne „Zde odstoupit…“); zobrazí se jen při živém předplatném (po jeho ukončení zmizí, i když lhůta běží); a informace o něm a o jeho umístění není na ceníku před objednávkou. Text výše proto musí buď popsat skutečné umístění, nebo se má umístění upravit (plán B6). Podrobně v [posouzení](2026-12-07-posouzeni-pravnich-dokumentu.md), P3.

### B4. Potvrzení smlouvy – nový čl. 5.6

> **5.6 Potvrzení smlouvy.** Po zaplacení první platby vám bez zbytečného odkladu pošleme e-mailem potvrzení o uzavření smlouvy s tarifem, cenou, informací o automatickém obnovení, těmito podmínkami ve znění platném při objednávce (v PDF), poučením o odstoupení od smlouvy a vzorovým formulářem. Doklad o platbě vám zvlášť pošle Platební partner.

> **5.6 Contract confirmation.** After your first payment we will send you by e-mail, without undue delay, a confirmation of the contract with the plan, the price, information on automatic renewal, these terms as in force at the time of the order (as a PDF), information on the right of withdrawal and the model withdrawal form. The Payment Partner sends you the payment receipt separately.

(Vyžaduje nový e-mail v `backend/emails/`. Alternativa: ověřit, že účtenka Stripe tyto údaje obsahuje, a čl. 5.6 přepsat podle ní.)

### B5. Dozor a kodex chování – doplnit čl. 7.4

> Dozor nad dodržováním povinností Provozovatele vůči spotřebitelům vykonává Česká obchodní inspekce (www.coi.cz), v oblasti ochrany osobních údajů Úřad pro ochranu osobních údajů (www.uoou.gov.cz). Provozovatel nepřijal žádný kodex chování.

> Compliance with the Operator's consumer obligations is supervised by the Czech Trade Inspection Authority (www.coi.cz) and, for personal data protection, by the Office for Personal Data Protection (www.uoou.gov.cz). The Operator has not adopted any code of conduct.

### B6. Telefon – čl. 1 (rozhodnutí vlastníka)

> telefon: `+420 …` (hlasová schránka; nejrychleji vás vyřídíme na support@portfyl.com)

Pozor: telefonní číslo **i** e-mail jsou podle čl. 6 odst. 1 písm. c) směrnice 2011/83 ve znění 2019/2161 povinné (C-649/17 se týkalo staršího znění „je-li k dispozici“). Číslo má vést k rychlému kontaktu; samotná hlasová schránka bez zpětného volání nemusí stačit (plán legal-update-2, A1).

### B7. Vady digitální služby – doplnit čl. 7.1

> 7.1 Služba je digitální službou. Máte práva z vadného plnění podle § 2389a a násl. občanského zákoníku po celou dobu, po kterou vám Službu poskytujeme. Po tuto dobu vám poskytujeme i aktualizace, včetně bezpečnostních, potřebné k tomu, aby Služba zůstala bez vad. Vznikne-li spor o to, zda Služba byla bez vad, prokazujeme to my.

> 7.1 The Service is a digital service. You have rights for lack of conformity under Section 2389a et seq. of the Czech Civil Code for the whole time we provide the Service. During that time we also provide the updates, including security updates, needed to keep the Service in conformity. If there is a dispute about whether the Service was in conformity, the burden of proof is on us.

A **čl. 9.3** místo „Informujeme vás, že taková data bývají zpožděná…“ (pozor: popis zpoždění jako vlastnosti služby sám o sobě nestačí proti objektivním požadavkům na soulad podle čl. 8 odst. 1 směrnice 2019/770; odchylka platí jen po výslovném a samostatném přijetí podle čl. 8 odst. 5; úplné znění viz plán legal-update-2, B7):

> 9.3 Tržní data (ceny, kurzy, fundamentální údaje) přebíráme od třetích stran. Ceny se ve Službě aktualizují se zpožděním až `[[DOPLNIT: např. 15 minut]]` a nejsou určeny k obchodování v reálném čase; fundamentální údaje se aktualizují `[[DOPLNIT: např. denně]]`. Za chyby, které při převzetí nebo zpracování dat způsobíme my, odpovídáme podle čl. 7.

> 9.3 We obtain market data (prices, exchange rates, fundamentals) from third parties. Prices in the Service are updated with a delay of up to `[[TODO: e.g. 15 minutes]]` and are not intended for real-time trading; fundamentals are updated `[[TODO: e.g. daily]]`. We are liable under section 7 for errors we cause when obtaining or processing the data.

### B8. Změna podmínek – čl. 16 první věta

> Podmínky můžeme měnit jen z těchto důvodů: změna právních předpisů nebo rozhodnutí orgánu veřejné moci; změna rozsahu nebo fungování Služby (čl. 13.2); změna podmínek dodavatelů, na nichž Služba závisí (zejména platební služby, přihlašování a tržní data); bezpečnost Služby; nebo zpřesnění textu, které nemění vaše práva a povinnosti.

> We may change these terms only for the following reasons: a change in legislation or a decision of a public authority; a change in the scope or functioning of the Service (section 13.2); a change in the terms of suppliers the Service depends on (in particular payment, sign-in and market data services); security of the Service; or clarification of the text that does not change your rights and obligations.

### B9. Hodnocení analytiků – doplnit čl. 2.3

> Hodnocení analytiků (např. „Koupit“, „Prodat“) a cílové ceny zobrazujeme tak, jak je zveřejnili třetí strany, s uvedením zdroje a data. Portfyl je nevytváří, neupravuje ani nehodnotí a nejde o jeho doporučení.

> Analyst ratings (e.g. “Buy”, “Sell”) and price targets are shown as published by third parties, with their source and date. Portfyl does not create, modify or assess them, and they are not Portfyl's recommendation.

(U widgetu v aplikaci je pak potřeba skutečně ukázat zdroj a datum.)

### B10. Zásady OOÚ – skript Google (čl. 4 a čl. 8)

Nahradit věty „Skript Google pro přihlášení se načte, jakmile se zobrazí stránka přihlášení nebo registrace …“ v obou místech:

> Skript Google pro přihlášení (Google Identity Services) se načte, **až když najedete na tlačítko „Pokračovat přes Google“, zaměříte ho nebo na něj kliknete**. Teprve tehdy Google obdrží vaši IP adresu a údaje o prohlížeči a může ukládat vlastní údaje v prohlížeči podle svých zásad. Jde o službu, kterou si výslovně vyžádáte, proto k tomu nepotřebujeme souhlas (§ 89 odst. 3 zákona č. 127/2005 Sb.).

> The Google sign-in script (Google Identity Services) is loaded **only when you hover over, focus or click the “Continue with Google” button**. Only then does Google receive your IP address and browser details and may store its own data in your browser under its own policy. This is a service you explicitly request, so no consent is needed (Section 89(3) of Czech Act No. 127/2005).

(Ověřit přesný popisek tlačítka v aplikaci.)

### B11. Drobnosti
- V obou dokumentech aktualizovat „Poslední aktualizace textu“ a verzi (např. 0.3, 7. 12. 2026).
- Stránka Zabezpečení, čl. 3: za „data jsou odstraněna z databáze hned“ doplnit „; výjimky (např. záznamy proti opakovanému využití zkušebního období) popisují Zásady ochrany osobních údajů, čl. 6.“

---

## Zdroje

- Občanský zákoník, oddíl o distančních smlouvách (znění 2026): https://www.podnikatel.cz/zakony/novy-obcansky-zakonik/f4584709/
- Zákon 159/2026 Sb.: https://www.epravo.cz/_dataPublic/sbirky/2026/Sb_2026_159_PZZ.pdf
- C-234/25 Sky Österreich: https://curia.europa.eu/site/upload/docs/application/pdf/2026-07/cp260097en.pdf
- Data Act, přechod poskytovatele: https://www.bundesnetzagentur.de/EN/Areas/Digitalisation/DataAct/DL/Factsheet4.html?nn=1108436
- Konkurenti: viz tabulka A2.

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]] · [[legal/zasady-ochrany-osobnich-udaju-cs]] · [[legal/poznamky-pro-pravnika]]
