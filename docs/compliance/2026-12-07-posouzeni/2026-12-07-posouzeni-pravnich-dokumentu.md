# Posouzení právních dokumentů Portfylu podle CZ a EU práva (stav k 7. 12. 2026)

Nejde o právní poradenství. Je to podklad pro rozhodnutí a pro advokáta. U každého bodu je
uvedeno, jak jistý závěr je: **OVĚŘENO** (primární zdroj nebo kód), **PRAVDĚPODOBNÉ**
(sekundární zdroj nebo moje znalost práva, zdroj jsem nečetl celý), **NEJISTÉ** (výklad,
rozhodne advokát).

**Opraveno později 7. 12. 2026** po kontrole proti textu směrnic 2011/83 a 2019/770
(plán `2026-12-07-portfyl-legal-update-2`, fáze D): telefon (P5), zpoždění dat (P7), termín
1. 1. 2027 u tlačítka (oddíl 1, P3), stav tlačítka v kódu (P3), datum použití směrnice 2019/770.

> **Pozn. 2026-12-08:** rozhodnutí vlastníka z 2026-12-07 (varianta A, poměrná část) bylo
> následující den **nahrazeno plnou náhradou 100 % do 14 dnů** (varianta B). Tento dokument
> zůstává jako záznam původního rozboru; zmínky o variantě A (poměrná část) a o tom, že
> okno „slibuje celou cenu“ jako nesoulad, už neplatí. Platné znění je v `docs/legal/podminky-uzivani-cs.md` (čl. 6.3, 8.3a) a rozhodnutí je
> zapsáno v `docs/legal/poznamky-pro-pravnika.md`.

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
| **Zákon 159/2026 Sb.** („druhá tlačítková novela“), účinnost **1. 1. 2027** | vyhlášen | nový **§ 1830a OZ**: tlačítko „Odstoupit od smlouvy“ po celou lhůtu, formulář (jméno, smlouva, e-mail), tlačítko „Potvrdit odstoupení od smlouvy“, potvrzení v textové podobě s obsahem, datem a časem. Doplněn **§ 1820 odst. 1** o informaci o možnosti odstoupit tlačítkem a kde je. Nové přestupky v § 24 odst. 16 písm. q), r) zák. 634/1992 Sb. Zbytek novely (§ 1841 a násl.) se týká finančních služeb na dálku, na Portfyl nedopadá. **1. 1. 2027 je jen český termín transpozice.** Povinnost tlačítka obsahuje už samotná směrnice 2011/83 (čl. 11a, ve znění 2023/2673), takže nelze čekat, že do 1. 1. 2027 nic neplatí. Platby (`PORTFYL_BILLING_ENABLED`) se nesmí zapnout bez fungujícího tlačítka (plán legal-update-2, B6) | OVĚŘENO (text Sbírky přes epravo.cz; čl. 11a podle konsolidovaného znění směrnice k 27. 9. 2026) |
| Nařízení vlády 29/2023 Sb. ve znění **66/2026 Sb.** (vzorové poučení a formulář) | 66/2026 účinné od 19. 6. 2026 | mění jen pokyn č. 4 českého poučení (věta „Můžete rovněž odstoupit od smlouvy online na …“); v příloze I A směrnice 2011/83 je tentýž pokyn **bod 3**, české číslování NV je třeba ověřit; **vzorový formulář se nemění**, takže příloha podmínek je v pořádku | OVĚŘENO (obsah), číslování pokynu k ověření |
| Zákon o ochraně spotřebitele 634/1992 Sb. | platný, nové přestupky od 1. 1. 2027 | nekalé praktiky (trial, referral), § 11 čeština, dozor ČOI | OVĚŘENO |
| Směrnice 2011/83/EU ve znění 2019/2161 a 2023/2673 | použitelná od 28. 5. 2022 (2019/2161) a od 19. 6. 2026 (2023/2673, čl. 11a); české provedení viz výše | čl. 11a (tlačítko), čl. 6 odst. 1 písm. c) (telefon i e-mail) a čl. 6 odst. 1 písm. h) (informace o tlačítku a kde je) platí jako směrnice nezávisle na českém termínu 1. 1. 2027 | OVĚŘENO (obsah ustanovení v konsolidovaném znění k 27. 9. 2026); data použití 28. 5. 2022 a 19. 6. 2026 konsolidovaný text neuvádí, jsou ze znalosti a z poznámek bod 6, ověřit v 2019/2161 a 2023/2673 |
| **Rozsudek SDEU C-234/25 Sky Österreich (9. 7. 2026)** | rozhodnuto | streamingové předplatné, které se přizpůsobuje uživateli, je **digitální služba**, ne digitální obsah; právo odstoupit nelze vyloučit; při odstoupení po žádosti o okamžitý start platí spotřebitel přiměřenou náhradu, zpravidla podle doby užívání. Pro Portfyl (dynamická analýza vlastních dat) to podporuje závěr, že jde o **službu** a postup v čl. 6 podmínek je správný | OVĚŘENO (tisková zpráva SDEU; plný rozsudek nečten) |
| OZ § 2389a a násl. (směrnice 2019/770 o digitálním obsahu a službách) | směrnice 2019/770 se použije od **1. 1. 2022** (čl. 24 odst. 1); datum účinnosti české novely OZ: [[OVĚŘIT datum účinnosti české novely]] | vady, aktualizace, změny služby, ukončení | PRAVDĚPODOBNÉ (čísla paragrafů jsem nečetl ve Sbírce; datum směrnice OVĚŘENO z textu) |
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
- **Odstoupení** (čl. 6): lhůta do konce 14. dne v Europe/Prague, posun na pracovní den, souhlas s okamžitým zahájením právo neruší (§ 1837 písm. a) – zaniká jen u služby poskytnuté v plném rozsahu), plné vrácení ceny nad rámec zákona. Po C-234/25 je to správný i bezpečný postup. Tlačítko podle § 1830a a čl. 11a směrnice je v aplikaci **částečně hotové** (ověřeno v kódu 7. 12. 2026, podrobně v P3): okno `WithdrawDialog.jsx`, endpoint `POST /billing/withdraw` a potvrzovací e-mail existují; chybí doslovný štítek „Zde odstoupit od smlouvy“, umístění uvedené v podmínkách, dostupnost po celou lhůtu i po ukončení předplatného a informace na ceníku před objednávkou.
- **Vzorový formulář** (příloha): odpovídá NV 29/2023 ve znění 66/2026; formulář se novelou neměnil.
- **Automatické obnovení a zrušení** (čl. 5.2, 5.3): jasné; ceník v aplikaci už obnovu uvádí.
- **Změna ceny** (čl. 5.4): důvody, 30 dní předem, právo vypovědět – v souladu s přílohou směrnice 93/13 a § 1752 OZ.
- **Vady** (čl. 7): odkaz na § 2389a a násl., ADR přes ČOI, správně bez zrušené platformy ODR.
- **Změny služby** (čl. 13.2): **neodpovídá plně** čl. 19 směrnice 2019/770 (viz plán legal-update-2, A3): právo ukončit vzniká už při zhoršení, které „není jen nepatrné“, text ale dává práh „podstatně“; chybí obsah oznámení (co a kdy se mění, právo ukončit nebo zůstat u původní podoby, na trvalém nosiči); CS verze říká, že můžete „také“ zůstat u původní podoby, EN „instead“ (čl. 19 odst. 4 je alternativa, ne doplněk). Důvody změny („technický vývoj, zlepšení“) jsou širší než čl. 19 odst. 1 písm. a).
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

### P3. Informace o tlačítku pro odstoupení (čl. 6 odst. 1 písm. h) a čl. 11a směrnice 2011/83; § 1820 odst. 1 OZ ve znění 159/2026)
Čl. 6.2 tlačítko popisuje, ale má značku `[[OVĚŘIT]]` a slovo „od 1. ledna 2027“. Upravit na trvalé znění a doplnit, **kde přesně** tlačítko je. Informace musí být i v předsmluvních informacích na ceníku, ne jen v podmínkách. **1. 1. 2027 je jen termín české transpozice** (zákon 159/2026 Sb.); povinnost obsahuje už směrnice, takže se nelze spoléhat na to, že do 1. 1. 2027 neplatí. Platby nezapínat bez tlačítka (plán legal-update-2, B6). Jistota: OVĚŘENO.

**Stav v kódu (ověřeno 7. 12. 2026, větev `claude/project-thread-68lcta`).**

Existuje:
- UI: okno `frontend/src/components/billing/WithdrawDialog.jsx` (předvyplněné jméno a e-mail účtu, údaj o smlouvě = tarif a datum objednávky, tlačítko pro odeslání „Potvrdit odstoupení od smlouvy“) a vstupní tlačítko „Odstoupit od smlouvy“ na stránce Plány (`pages/Pricing.jsx`, blok `withdrawalOpen &&`; texty „Withdraw from contract“ a „Confirm withdrawal from contract“ v `i18n/messages/*.js`, ve všech jazycích UI; čísla řádků se v `Pricing.jsx` a `cs.js` posouvají, rozpracované úpravy ceníku).
- Backend: `POST /billing/withdraw` (`backend/routers/billing.py` ř. 527–650): server rozhoduje, zda lhůta běží, zapíše do auditu `billing.withdrawal.requested` přesný čas přijetí, vrátí platby, ukončí předplatné a pracovní prostor zůstane na tarifu Free.
- Potvrzení na trvalém nosiči: e-mail `withdrawal_confirmed` (`backend/emails/catalog.py` ř. 164–184, `billing_notices.py` ř. 122–140) s tarifem, datem objednávky, datem a časem přijetí v čase Europe/Prague a částkou; odešle se na e-mail účtu a případně i na zadaný kontaktní e-mail (`billing.py` ř. 626–640).

Chybí oproti čl. 11a a plánu (B6):
- štítek je „Odstoupit od smlouvy“, ne „Zde odstoupit od smlouvy“ (čl. 11a odst. 1 připouští i „odpovídající jednoznačnou formulaci“; plán B6 chce doslovné znění);
- tlačítko je na stránce **Plány** (`/pricing`), ne v „Nastavení → Předplatné“, jak slibuje čl. 6.2 podmínek; vidí ho jen vlastník pracovního prostoru (`_require_owner`);
- není dostupné po celou lhůtu, pokud předplatné mezitím skončilo: zobrazí se jen při živém předplatném (`live_subscription`, `ended_at IS NULL`, `billing.py` ř. 551–553) a po ukončení předplatného (např. okamžitém zrušení) zmizí, i když lhůta ještě běží;
- informace o tlačítku a o tom, kde je, není na ceníku před objednávkou (v `Pricing.jsx` je jen poznámka „You can withdraw from the contract until …“ až u existujícího předplatného); čl. 6 odst. 1 písm. h) ji žádá předem;
- potvrzení smlouvy (čl. 5.6 podmínek, plán A4) neexistuje, takže tam odkaz není;
- e-mail uvádí čas **přijetí** u serveru, čl. 11a odst. 4 žádá datum a čas **odeslání** (předložení) prohlášení; plán A5 bod 4 ho řeší (`withdrawal_sent_at`);
- okno slibuje a backend vrací **celou** cenu (varianta B), nikoli poměrnou část (varianta A, rozhodnuto 7. 12. 2026).

### P4. Potvrzení smlouvy v textové podobě (§ 1824a odst. 1 OZ)
Podmínky neříkají, kdo a čím potvrdí uzavření smlouvy. Stripe posílá účtenku, ale ta nemusí obsahovat podmínky a poučení o odstoupení. Doporučuji vlastní e-mail od Portfylu po první platbě (tarif, cena, obnova, odkaz na PDF podmínek ve verzi, poučení a formulář) a zmínit ho v čl. 5. Jistota: OVĚŘENO (povinnost), NEJISTÉ (zda stačí e-mail Stripe – nutný snímek z test režimu, který je mezi úkoly vlastníka).

### P5. Telefon (§ 1820 odst. 1 písm. c) OZ)
České znění uvádí telefon a čl. 6 odst. 1 písm. c) směrnice 2011/83 ve znění 2019/2161 (použitelné od 28. 5. 2022) dnes výslovně žádá **telefonní číslo i e-mailovou adresu**; stejně příloha I A, pokyn 2 (vzorové poučení). Rozsudek SDEU C-649/17 Amazon se týkal staršího znění („je-li k dispozici“), kde šlo o to, zda musí být telefon vždy; **na dnešní znění ho nelze použít** jako důvod, že telefon být nemusí. Provoz bez telefonu proto není obhajitelný a ČOI ho může vytknout. Řešení: uvést skutečné telefonní číslo, které vede k rychlému kontaktu (ne jen nahrávka bez zpětného volání; samotná hlasová schránka nemusí stačit). Číslo musí dodat vlastník (plán legal-update-2, A1). Jistota: OVĚŘENO (text směrnice); výklad „rychlého kontaktu“ NEJISTÝ.

### P6. Orgán dozoru a kodex chování (§ 1820 odst. 1 písm. n), s))
Čl. 7.4 uvádí ČOI jako ADR. Doplnit větu „Dozor nad dodržováním povinností vykonává Česká obchodní inspekce (a v ochraně osobních údajů ÚOOÚ)“ a „Provozovatel se nehlásí k žádnému kodexu chování“. Jistota: OVĚŘENO.

### P7. Vady digitální služby – doplnit aktualizace a důkazní břemeno (čl. 7)
- povinnost poskytovat aktualizace včetně bezpečnostních po dobu smlouvy (čl. 8 odst. 2 směrnice 2019/770);
- při průběžném plnění nese důkazní břemeno o souladu Provozovatel po celou dobu (čl. 12 odst. 3);
- čl. 2.3, 9.3 a 14.2 („povaha dat“): formulace „informujeme vás předem“ jako odchylka od souladu nestačí. Samotný popis zpoždění dat jako „vlastnosti služby“ také **nestačí** proti objektivním požadavkům na soulad (čl. 8 odst. 1 směrnice 2019/770: služba musí mít vlastnosti a výkon obvyklé u služeb téhož druhu a odpovídat rozumnému očekávání spotřebitele). Od nich se lze odchýlit jen tak, že byl spotřebitel o konkrétní vlastnosti výslovně informován a při uzavření smlouvy ji **výslovně a samostatně přijal** (čl. 8 odst. 5, např. zaškrtávací políčko). Proto: v čl. 2.3 a 9.3 uvést skutečné hodnoty zpoždění a frekvence aktualizace (z kódu), doplnit, že za zaostávání dat za těmito hodnotami nebo za tím, co lze u služby tohoto druhu rozumně očekávat, odpovídáme bez ohledu na původce chyby, a případné větší zpoždění u konkrétního trhu uplatnit jen se samostatným souhlasem (plán legal-update-2, B7).
Jistota: OVĚŘENO (text čl. 8 směrnice 2019/770); použití na data brokerů PRAVDĚPODOBNÉ.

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
