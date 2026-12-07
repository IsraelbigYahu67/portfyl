# Posouzení právních dokumentů Portfylu podle CZ a EU práva (stav k 7. 12. 2026)

Nejde o právní poradenství. Je to podklad pro rozhodnutí a pro advokáta. U každého bodu je
uvedeno, jak jistý závěr je: **OVĚŘENO** (primární zdroj nebo kód), **PRAVDĚPODOBNÉ**
(sekundární zdroj nebo moje znalost práva, zdroj jsem nečetl celý), **NEJISTÉ** (výklad,
rozhodne advokát).

Posuzované texty (repo `main`, commit f8cd69c):

- `docs/legal/podminky-uzivani-cs.md` (+ EN) – obchodní podmínky v0.2
- `docs/legal/zasady-ochrany-osobnich-udaju-cs.md` (+ EN) – zásady OOÚ a cookies v0.2
- `docs/legal/security-cs.md` (+ EN)
- podklad: AI předrevize `docs/compliance/2026-12-06-legal-review/` (brána jako podklad, ne fakt)

---

## 1. Přehled použitelného práva a co se letos změnilo

| Předpis | Stav k 12/2026 | Dopad na Portfyl | Jistota |
|---|---|---|---|
| Občanský zákoník 89/2012 Sb., § 1810 a násl. (spotřebitelské smlouvy, distanční smlouvy) | znění od 1. 1. 2026; velká změna od **1. 1. 2027** zákonem 159/2026 Sb. | povinné předsmluvní informace (§ 1820), potvrzení smlouvy (§ 1824a), tlačítko objednávky (§ 1826a), odstoupení (§ 1829–1837) | OVĚŘENO |
| **Zákon 159/2026 Sb.** („druhá tlačítková novela“), účinnost **1. 1. 2027** | vyhlášen | nový **§ 1830a OZ**: tlačítko „Odstoupit od smlouvy“ po celou lhůtu, formulář (jméno, smlouva, e-mail), tlačítko „Potvrdit odstoupení od smlouvy“, potvrzení v textové podobě s obsahem, datem a časem. Doplněn **§ 1820 odst. 1** o informaci o možnosti odstoupit tlačítkem a kde je. Nové přestupky v § 24 odst. 16 písm. q), r) zák. 634/1992 Sb. Zbytek novely (§ 1841 a násl.) se týká finančních služeb na dálku, na Portfyl nedopadá | OVĚŘENO (text Sbírky přes epravo.cz) |
| Nařízení vlády 29/2023 Sb. ve znění **66/2026 Sb.** (vzorové poučení a formulář) | 66/2026 účinné od 19. 6. 2026 | mění jen pokyn č. 4 poučení (věta „Můžete rovněž odstoupit od smlouvy online na …“); **vzorový formulář se nemění**, takže příloha podmínek je v pořádku | OVĚŘENO |
| Zákon o ochraně spotřebitele 634/1992 Sb. | platný, nové přestupky od 1. 1. 2027 | nekalé praktiky (trial, referral), § 11 čeština, dozor ČOI | OVĚŘENO |
| Směrnice 2011/83/EU ve znění 2023/2673 | transponováno výše | – | OVĚŘENO |
| **Rozsudek SDEU C-234/25 Sky Österreich (9. 7. 2026)** | rozhodnuto | streamingové předplatné, které se přizpůsobuje uživateli, je **digitální služba**, ne digitální obsah; právo odstoupit nelze vyloučit; při odstoupení po žádosti o okamžitý start platí spotřebitel přiměřenou náhradu, zpravidla podle doby užívání. Pro Portfyl (dynamická analýza vlastních dat) to podporuje závěr, že jde o **službu** a postup v čl. 6 podmínek je správný | OVĚŘENO (tisková zpráva SDEU; plný rozsudek nečten) |
| OZ § 2389a a násl. (směrnice 2019/770 o digitálním obsahu a službách) | platné od 2023 | vady, aktualizace, změny služby, ukončení | PRAVDĚPODOBNÉ (čísla paragrafů jsem nečetl ve Sbírce) |
| GDPR 2016/679, zákon 110/2019 Sb. | beze změny | zásady OOÚ | OVĚŘENO |
| Zákon 127/2005 Sb., § 89 odst. 3 (cookies) | **beze změny**; poslední novela 219/2026 Sb. se § 89 netýká | souhlas s analytikou, nezbytné cookies | OVĚŘENO |
| **Digital Omnibus** (návrh 11/2025, cookies do nového čl. 88a/88b GDPR) | **jen návrh**, Rada má postoj, trialog běží; nic neplatí | zatím nic; až projde, výjimka pro vlastní agregované měření návštěvnosti může umožnit část analytiky bez souhlasu | OVĚŘENO (stav), NEJISTÉ (výsledné znění) |
| **Digital Fairness Act** – návrh COM(2026) 1100 z **11. 11. 2026** | jen návrh v Parlamentu | plánuje: připomínku před koncem trialu a před obnovou předplatného, snadné online zrušení, zákaz dark patterns, limity personalizovaných cen. Dnes nic neplatí; vyplatí se navrhnout produkt tak, aby to už splňoval | OVĚŘENO (stav) |
| Akt o digitálních službách (DSA) 2022/2065 | platí od 17. 2. 2024 | Portfyl ukládá obsah na žádost uživatele = **hostingová služba**: čl. 11, 12, 14, 16, 17 platí bez ohledu na velikost | PRAVDĚPODOBNÉ |
| **Data Act** 2023/2854, kapitola VI (změna poskytovatele) | platí od 12. 9. 2025; od **12. 1. 2027 zákaz jakýchkoli poplatků za přechod** | SaaS je podle výkladu Komise i regulátorů „služba zpracování dat“; platí **bez ohledu na velikost** a i pro zákazníky-spotřebitele. Smlouva má obsahovat pravidla přechodu a exportu dat (čl. 25) | NEJISTÉ, zda spotřebitelský portfolio tracker spadá pod definici; doporučuji počítat s tím, že ano |
| Zákon 424/2023 Sb. (Akt o přístupnosti, 2019/882), od 28. 6. 2025 | platí | služby elektronického obchodu ano, ale **mikropodnik poskytující služby je vyňat** (méně než 10 zaměstnanců a obrat nebo rozvaha do 2 mil. EUR). Portfyl jako OSVČ dnes vyňat | PRAVDĚPODOBNÉ |
| ZPKT 256/2004 Sb. / MiFID II, MAR 596/2014 | beze změny | výhrada „není investiční poradenství“ je správně. Riziko: zobrazování **hodnocení analytiků (Strong Buy / Buy / Sell)** a fair value | NEJISTÉ |
| AI Act | – | AI asistent odstraněn, nedopadá | OVĚŘENO (CLAUDE.md) |

---

## 2. Obchodní podmínky – co je v pořádku

- **Identifikace provozovatele** (čl. 1): jméno, místo podnikání, IČO, e-mail, plátce DPH. Splňuje § 435 a § 1820 odst. 1 písm. b), c) až na telefon (viz níže).
- **Prodávající vs. Stripe/Link** (čl. 1, 5.1, 6.4): teď správně – prodávající je Provozovatel, Link je jen merchant of record. Odpovídá Stripe Service Terms (ověřeno včera).
- **Odstoupení** (čl. 6): lhůta do konce 14. dne v Europe/Prague, posun na pracovní den, souhlas s okamžitým zahájením právo neruší (§ 1837 písm. a) – zaniká jen u služby poskytnuté v plném rozsahu), plné vrácení ceny nad rámec zákona. Po C-234/25 je to správný i bezpečný postup. Tlačítko podle § 1830a je v aplikaci připravené (texty „Odstoupit od smlouvy“ / „Potvrdit odstoupení od smlouvy“ v `cs.js`).
- **Vzorový formulář** (příloha): odpovídá NV 29/2023 ve znění 66/2026; formulář se novelou neměnil.
- **Automatické obnovení a zrušení** (čl. 5.2, 5.3): jasné; ceník v aplikaci už obnovu uvádí.
- **Změna ceny** (čl. 5.4): důvody, 30 dní předem, právo vypovědět – v souladu s přílohou směrnice 93/13 a § 1752 OZ.
- **Vady** (čl. 7): odkaz na § 2389a a násl., ADR přes ČOI, správně bez zrušené platformy ODR.
- **Změny služby** (čl. 13.2): odpovídá čl. 19 směrnice 2019/770.
- **Odpovědnost** (čl. 14): spotřebitele neomezuje, strop jen pro podnikatele.
- **Rozhodné právo** (čl. 17.2): zachována ochrana podle práva státu spotřebitele (čl. 6 Řím I).

## 3. Obchodní podmínky – návrhy úprav

Seřazeno podle důležitosti.

### P1. Doplnit článek o Data Actu: přechod k jinému poskytovateli a vydání dat (NOVÉ)
Včerejší revize to nemá. Navrhuji nový čl. 8.6:

> **Přechod k jinému poskytovateli.** Smlouvu můžete kdykoli ukončit a svá data převést jinam.
> Export (čl. 8.2) obsahuje [výčet kategorií dat]. Po ukončení smlouvy z jakéhokoli důvodu,
> s výjimkou smazání pracovního prostoru z vaší vůle, vám data zpřístupníme k exportu po dobu
> nejméně 30 dnů a poté je smažeme. Za export ani přechod nic neúčtujeme.

A v čl. 15.2 (blokace) a 15.3 (ukončení služby) výslovně zaručit export (v 15.2 dnes chybí).
Jistota: NEJISTÉ, zda Data Act dopadá; náklad úpravy je ale malý a čl. 15.2 bez exportu je
problém i podle § 2389a a násl. OZ (vrácení obsahu po ukončení).

### P2. DSA: postup pro oznámení protiprávního obsahu a odůvodnění blokace (čl. 10, 15.2)
- čl. 14 DSA: v podmínkách popsat, jaká omezení obsahu platí, jak je vymáháme (ručně, bez algoritmické moderace) a jak si lze stěžovat.
- čl. 16 DSA: přidat větu, že protiprávní obsah lze oznámit na support@portfyl.com s uvedením odůvodnění, umístění a kontaktu.
- čl. 17 DSA: v čl. 15.2 doplnit, že při blokaci nebo zrušení účtu pošleme **odůvodnění** (skutkový důvod, ustanovení podmínek, možnost bránit se).
Jistota: PRAVDĚPODOBNÉ (Portfyl je hosting; obsah je soukromý, ale definice nevyžaduje veřejné šíření).

### P3. Informace o tlačítku pro odstoupení (§ 1820 odst. 1 ve znění 159/2026) – od 1. 1. 2027
Čl. 6.2 tlačítko popisuje, ale má značku `[[OVĚŘIT]]` a slovo „od 1. ledna 2027“. Upravit na trvalé znění a doplnit, **kde přesně** tlačítko je (např. „Nastavení → Předplatné“). Informace musí být i v předsmluvních informacích na ceníku, ne jen v podmínkách. Jistota: OVĚŘENO.

### P4. Potvrzení smlouvy v textové podobě (§ 1824a odst. 1 OZ)
Podmínky neříkají, kdo a čím potvrdí uzavření smlouvy. Stripe posílá účtenku, ale ta nemusí obsahovat podmínky a poučení o odstoupení. Doporučuji vlastní e-mail od Portfylu po první platbě (tarif, cena, obnova, odkaz na PDF podmínek ve verzi, poučení a formulář) a zmínit ho v čl. 5. Jistota: OVĚŘENO (povinnost), NEJISTÉ (zda stačí e-mail Stripe – nutný snímek z test režimu, který je mezi úkoly vlastníka).

### P5. Telefon (§ 1820 odst. 1 písm. c) OZ)
České znění uvádí telefon. SDEU (C-649/17 Amazon) připouští jiný stejně účinný kontakt. Bez telefonu je to obhajitelné, ale ČOI může namítat. Levné řešení: uvést telefonní číslo, i třeba jen pro hlasovou schránku. Jistota: NEJISTÉ.

### P6. Orgán dozoru a kodex chování (§ 1820 odst. 1 písm. n), s))
Čl. 7.4 uvádí ČOI jako ADR. Doplnit větu „Dozor nad dodržováním povinností vykonává Česká obchodní inspekce (a v ochraně osobních údajů ÚOOÚ)“ a „Provozovatel se nehlásí k žádnému kodexu chování“. Jistota: OVĚŘENO.

### P7. Vady digitální služby – doplnit aktualizace a důkazní břemeno (čl. 7)
- povinnost poskytovat aktualizace včetně bezpečnostních po dobu smlouvy (čl. 8 odst. 2 směrnice 2019/770);
- při průběžném plnění nese důkazní břemeno o souladu Provozovatel po celou dobu (čl. 12 odst. 3);
- čl. 2.3, 9.3 a 14.2 („povaha dat“): formulace „informujeme vás předem“ je jako odchylka od souladu slabá; čl. 8 odst. 5 směrnice vyžaduje **zvláštní výslovné přijetí** odchylky. Bezpečnější je popsat zpoždění dat jako vlastnost služby (např. „ceny se aktualizují se zpožděním až X minut“) a nespoléhat na výluku.
Jistota: PRAVDĚPODOBNÉ.

### P8. Změna podmínek (čl. 16) – důvod je kruhový
„z důvodu změny … obchodních podmínek“ nedává důvod. Nahradit výčtem: změna Služby, právních předpisů, rozhodnutí orgánu, změna podmínek dodavatelů (Stripe, Firebase, tržní data), bezpečnost. § 1752 OZ a příloha 1 písm. j) směrnice 93/13. Jistota: PRAVDĚPODOBNÉ.

### P9. Hodnocení analytiků a fair value (čl. 2.2, 2.3)
Detail akcie zobrazuje konsenzus analytiků (Strong Buy/Buy/Sell, `StockDetail.jsx:899–902`). Šíření doporučení třetích stran může spadat pod čl. 20 MAR a nařízení 2016/958 (uvést zdroj a datum doporučení). Doporučuji u widgetu uvést zdroj a datum a v čl. 2.3 větu, že hodnocení analytiků pochází od třetích stran a Portfyl ho nepřebírá ani nehodnotí. Licenční práva k těmto datům řeší Workstream A. Jistota: NEJISTÉ.

### P10. Drobnosti
- Datum „Poslední aktualizace textu: 24. listopadu 2026“ neodpovídá změnám z 6. 12.
- Čl. 6.2 „smazání pracovního prostoru se považuje za odstoupení“ – v pořádku jako výhoda pro spotřebitele, jen hlídat, aby UI při smazání ve lhůtě opravdu poslalo potvrzení podle § 1830a odst. 5.
- Čl. 4.5 (odepření trialu) a čl. 4a (referral) – beze změny proti včerejší revizi; referral je vypnutý.
- Digital Fairness Act (návrh): trial dnes nepřechází v placený, takže připomínka před koncem trialu není nutná; doporučuji ale už teď posílat e-mail několik dní před obnovou předplatného – levné a návrh to bude vyžadovat.

---

## 4. Zásady ochrany osobních údajů – co je v pořádku

Obsahují vše podle čl. 13 GDPR: správce, kontakt, účely a právní základy, oprávněné zájmy, příjemce, předávání mimo EHP, doby uložení, práva, samostatně zvýrazněné právo vznést námitku (čl. 21 odst. 4), stížnost u ÚOOÚ, povinnost poskytnout údaje, automatizované rozhodování. Cookie část odpovídá § 89 odst. 3 ZEK (analytika až po souhlasu). Pověřenec není povinný (čl. 37 – hlavní činnost není rozsáhlé monitorování ani zvláštní kategorie). Jistota: OVĚŘENO pro obsah, PRAVDĚPODOBNÉ pro pověřence.

## 5. Zásady OOÚ – návrhy úprav

### Z1. Text o skriptu Google je zastaralý (NOVÉ, ověřeno v kódu)
Zásady (čl. 4 „Google“ a čl. 8 „Přihlášení přes Google“, EN ř. 319) píšou, že se skript Google načte **už při zobrazení** stránky přihlášení. Kód se 6. 12. změnil: skript se načte až po najetí myší, zaměření nebo stisku tlačítka Google (`GoogleSignInButton.jsx:154–157`, `firebase.js:271`). Text opravit na: „Skript Google se načte, až když najedete na tlačítko Google, zaměříte ho nebo na něj kliknete.“ Tím odpadá i značka `[[PRÁVNÍK]]` u ePrivacy – jde o službu, kterou si uživatel výslovně vyžádal.

### Z2. Doplnit známé údaje místo značek
- Brevo: smluvní strana **Brevo SAS, Paříž**, DPA je příloha podmínek Brevo, hosting OVH Francie a GCP Belgie (zjištěno včera v `overeni/04-zpracovatele.md`; před vložením ověřit v účtu Brevo).
- Neon: v čl. 5 je Neon mezi „společnostmi z USA“, ale data jsou ve Frankfurtu – upřesnit, že předání do USA je jen přes podporu nebo mateřskou společnost.
- Zálohy „nejvýše 7 dní“: platí jen pro tarif Neon Launch; na tarifu Scale je PITR až 30 dní. Ověřit, jaký tarif běží.

### Z3. Předávání mimo EHP (čl. 5)
- „Sold through Link, LLC“ není na seznamu DPF (zjištěno včera). Je samostatný správce, předání mu dělá uživatel sám při platbě, takže je to spíš jeho věc; v zásadách stačí uvést, že Link je v USA a zpracovává podle svých zásad.
- Logy Cloud Run a Secret Manager v globálním umístění: rozhodnout o přesunu do EU, nebo to výslovně uvést (značky už v textu jsou).
- DPF stále platí (Tribunál T-553/23 zamítl 3. 9. 2025, odvolání C-703/25 P běží) – ponechat SCC jako zálohu, jak text dělá.

### Z4. Právní základ pro záznam o přijetí podmínek (čl. 3)
Oprávněný zájem (čl. 6 odst. 1 písm. f)) je v pořádku; alternativně čl. 6 odst. 1 písm. c) ve spojení s § 1845a OZ (důkazní břemeno podnikatele – nový od 1. 1. 2027 jen pro finanční služby, proto zůstat u f). Značku lze po potvrzení advokátem odstranit.

### Z5. Digital Omnibus – zatím nic neměnit
Návrh by umožnil vlastní agregované měření návštěvnosti bez souhlasu. PostHog s identifikátorem účtu by výjimku stejně nesplnil. Až bude nařízení přijato, přehodnotit cookie lištu (jednoklikové odmítnutí už je, nové pravidlo: neptat se znovu dřív než za 6 měsíců po odmítnutí).

### Z6. Drobnosti
- Datum aktualizace textu (24. 11.) neodpovídá.
- Bod „doporučovací program“: nechat jen, pokud je program zapnutý, jinak by mohl působit jako zpracování, které neprobíhá.

## 6. Stránka Zabezpečení
Věcně v pořádku. Jen věta „data jsou odstraněna z databáze hned“ – po opravách z 6. 12. sedí, ale doplnit odkaz na výjimky v zásadách (otisky trialu 90 dní, logy 30 dní), aby nebyla absolutní.

---

## 7. Co musí rozhodnout vlastník nebo advokát

1. Zda Portfyl spadá pod Data Act (P1) – navrhovaný článek je levný, doporučuji ho přidat bez ohledu na odpověď.
2. Telefon v kontaktech (P5).
3. Zda stačí potvrzení smlouvy od Stripe, nebo posílat vlastní (P4).
4. Hodnocení analytiků – ponechat s uvedením zdroje, nebo skrýt v cloud edici (P9).
5. DPH při Link jako merchant of record – daňový poradce (už v seznamu).
6. Otevřené `[[PRÁVNÍK]]` značky v textech (22 v podmínkách, 28 v zásadách).

## 8. Zdroje

Texty zákonů jsem nemohl stáhnout celé: síť tohoto prostředí blokuje zakonyprolidi.cz, EUR-Lex i e-Sbírku. Ustanovení jsem četl přes webový nástroj po částech. Úplná znění:

- Občanský zákoník 89/2012 Sb.: https://www.zakonyprolidi.cz/cs/2012-89 (oddíl o distančních smlouvách: https://www.podnikatel.cz/zakony/novy-obcansky-zakonik/f4584709/)
- Zákon 159/2026 Sb.: https://www.epravo.cz/_dataPublic/sbirky/2026/Sb_2026_159_PZZ.pdf
- NV 66/2026 Sb.: https://www.epravo.cz/_dataPublic/sbirky/2026/Sb_2026_66_PZZ.pdf
- Zákon 219/2026 Sb. (novela ZEK bez dopadu na § 89): https://www.epravo.cz/_dataPublic/sbirky/2026/Sb_2026_219_PZZ.pdf
- C-234/25 Sky Österreich, tisková zpráva: https://curia.europa.eu/site/upload/docs/application/pdf/2026-07/cp260097en.pdf
- Digital Fairness Act, legislativní vlak EP: https://www.europarl.europa.eu/legislative-train/package-consumer-protection/file-digital-fairness-act
- Digital Omnibus a cookies: https://osborneclarke.com/insights/digital-omnibus-reshapes-eu-cookie-rules-leaves-banner-fatigue-largely-intact
- Data Act, přechod poskytovatele (Bundesnetzagentur): https://www.bundesnetzagentur.de/EN/Areas/Digitalisation/DataAct/DL/Factsheet4.html?nn=1108436
- Data Act a SaaS (DLA Piper): https://www.dlapiper.com/insights/publications/2025/07/understanding-switching-termination-rights-under-the-data-act
- Zákon 424/2023 Sb. o přístupnosti: https://www.epravo.cz/top/clanky/nove-pozadavky-na-pristupnost-nekterych-vyrobku-a-sluzeb-118899.html

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]] · [[legal/zasady-ochrany-osobnich-udaju-cs]] · [[legal/poznamky-pro-pravnika]]
