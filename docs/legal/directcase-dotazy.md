# Dotazy pro DirectCase.ai (10 dotazů zdarma)

Připraveno 2026-12-19. Každý dotaz je samostatný: obsahuje celý kontext, výňatky
z našich textů, otázky a požadovaný tvar odpovědi. Zkopíruj vždy celý blok mezi
značkami ```` ```text ```` a vlož ho jako jeden dotaz.

**Co čekat.** DirectCase.ai je nástroj pro právní rešerši nad českou a evropskou
legislativou a judikaturou. Odpovědi jsou dobrý podklad a ušetří čas advokátovi,
ale nenahrazují jeho kontrolu (CHECK.md 5.3 chce podpis advokáta). Citace, které
nástroj uvede, ověř proklikem na plný text.

**Osobní údaje.** Dotazy neobsahují jméno, adresu ani IČO provozovatele, žádná
data uživatelů ani tajné klíče. Nic dalšího do nich nepřidávej.

**Pořadí podle důležitosti.** Dotazy 1 až 4 blokují zapnutí plateb. Dotazy 5, 7
a 8 blokují veřejnou registraci a analytiku. Dotaz 6 blokuje doporučovací
program. Dotazy 9 a 10 jsou potřeba před spuštěním, ale nic přímo neblokují.

**Oprava podkladu (2026-12-19).** Dotaz 10 (kontext a otázka 10.2) tvrdí, že aplikace
u akcie ukazuje „férovou cenu“ z průměrného P/E za 5 let. To neplatí. Server
(`backend/routers/market.py`, `_build_valuation`) odhady vnitřní hodnoty počítá
(násobky P/E a EV/EBITDA a DCF; P/E bere aktuální násobek akcie a mediánový násobek
sektoru, ne 5letý průměr), ale frontend je nevykresluje (`grep` v
`frontend/src/components/StockDetail.jsx` a `frontend/src/components/stock/` nenašel
žádné použití `fair_value` ani `valuation.methods`). Uživatel vidí jen násobky (např.
forward P/E, PEG), historii násobků a hodnocení analytiků třetích stran. Odpověď 10.2
je proto posouzením hypotetické funkce; závěr plánu (nepřidávat zobrazení „férové ceny“
a neposílat ji z cloudového serveru) z ní stále vyplývá. Text dotazu níže zůstává tak,
jak byl odeslán, aby seděl na uloženou odpověď.

**Mimo DirectCase.** Otázku 33 (DPH při prodeji přes Stripe/Link) dej daňovému
poradci; je to účetní a daňová věc, ne rešerše judikatury.

**Přílohy.** Ke každému dotazu přilož soubory podle tabulky. PDF jsou připravená
ve složce `Dokumenty\Portfyl-DirectCase` (vytváří je Claude z těchto souborů v repu;
po změně textů je nech vygenerovat znovu). Obchodní podmínky obsahují jméno a
adresu provozovatele; to je v pořádku, jsou zveřejněné na portfyl.com/terms.

| Soubor | Zdroj v repu | K dotazům |
|---|---|---|
| 1 Charakteristika Portfylu | [charakteristika-portfylu.md](charakteristika-portfylu.md) | všem |
| 2 Obchodní podmínky | [podminky-uzivani-cs.md](podminky-uzivani-cs.md) | 1, 2, 3, 4, 5, 6, 10 |
| 3 Zásady ochrany osobních údajů | [zasady-ochrany-osobnich-udaju-cs.md](zasady-ochrany-osobnich-udaju-cs.md) | 5, 6, 7, 8, 9 |
| 4 Test vyváženosti (otisky) | [../compliance/trial-fingerprint-balancing-test.md](../compliance/trial-fingerprint-balancing-test.md) | 5 |

**Kam s odpověďmi.** Ulož každou odpověď (text nebo PDF) a pošli ji Claudovi.
Zapíše výsledky do `poznamky-pro-pravnika.md`, upraví texty a odškrtne body v
`CHECK.md`.

| # | Téma | Otázky z poznámek | Blokuje |
|---|---|---|---|
| 1 | Kdo je prodávající při Stripe Managed Payments | 1, 12, 23, 36 | platby |
| 2 | Odstoupení: povaha služby, okamžité zahájení, plná náhrada | 2, 3, 5, 24, 38 | platby |
| 3 | Tlačítko pro odstoupení, upgrade tarifu, smazání účtu | 4, 6, 17, 25, 26 | platby |
| 4 | Automatické obnovení, ceník, změna ceny, Data Act | 27, 35 | platby |
| 5 | Zkušební období zdarma a otisky proti zneužití | 7, 8, 14, 16, 28, 29 | registrace |
| 6 | Doporučovací program | 18 až 22, 40 | doporučování |
| 7 | Cookies a ePrivacy: Turnstile, Google, PostHog | 10, 13 | registrace, analytika |
| 8 | Dodavatelé a předávání údajů mimo EHP | 30, 31 | registrace |
| 9 | Doby uchování a výmaz | 9, 15, 32 | spuštění |
| 10 | Finanční regulace, DSA, odpovědnost, UK a USA | 11, 37, 39 | spuštění |

---

## Dotaz 1: Kdo je prodávající, když platby přijímá Stripe Managed Payments (Link)

```text
ROLE A CÍL
Jsi zkušený advokát pro české a unijní spotřebitelské právo a e-commerce. Cílem je zjistit, zda naše smluvní konstrukce „prodávajícím je provozovatel, platby přijímá merchant of record Link“ obstojí vůči spotřebitelům v ČR a EU, a co přesně musíme splnit my a co platební partner. Výsledek použijeme k úpravě obchodních podmínek před zapnutím plateb.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia akcií a ETF: import obchodů od brokerů (soubor nebo napojení přes API, jen čtení), výpočty výkonnosti, rozložení, dividend a srovnání s indexem. Nepřijímá pokyny k obchodům, nedrží peníze ani cenné papíry, neposkytuje investiční ani daňové poradenství.
- Provozovatel: jediná fyzická osoba podnikající podle živnostenského zákona v ČR, plátce DPH, bez zaměstnanců.
- Zákazníci: převážně spotřebitelé (18+) v EU. Aplikace je v 9 jazycích, obchodní podmínky a zásady ochrany osobních údajů existují česky a anglicky.
- Tarify: Free zdarma; placené Investor 5,99 EUR a Pro 9,99 EUR měsíčně včetně DPH. Předplatné na dobu neurčitou, automaticky se obnovuje po měsících, bez minimální doby. Nový účet má 10 dní tarifu Pro zdarma bez platební karty, pak automaticky Free.
- Platby: Stripe Managed Payments. Merchant of record je Sold through Link, LLC (USA, skupina Stripe, značka Link). Platba probíhá na platební stránce Stripe (hosted checkout), kam aplikace uživatele přesměruje. Na platební stránce nemůžeme zobrazit vlastní text. Platby zatím nejsou zapnuté.
- Texty jsou návrhy (verze 0.3), dosud je nerevidoval advokát.

FAKTA K TOMUTO DOTAZU
- Podmínky Stripe Managed Payments (náš výklad, neověřeno advokátem): Link je merchant of record, vybírá platbu, řeší DPH a vystavuje doklad „ve jménu prodávajícího“; prodávajícím zboží nebo služby zůstává obchodník (my).
- Na výpisu z účtu se platba zobrazí jako „LINK.COM* PORTFYL“. Předplatné lze spravovat i na webu link.com. Podpora Link vyřizuje dotazy k platbám a může provést vrácení peněz.
- Tlačítko v naší aplikaci zní „Upgrade to Pro“ / „Přejít na Pro“ a vede na platební stránku Stripe, kde je teprve závazné potvrzení objednávky. Jeho přesný text řídí Stripe.
- Před přesměrováním ukazuje naše stránka Ceník: cenu včetně DPH, měsíční automatické obnovení, zaškrtávací pole pro okamžité zahájení služby (viz dotaz 2) a odkaz na obchodní podmínky.

VÝŇATKY Z NAŠICH OBCHODNÍCH PODMÍNEK
Čl. 1: „Smlouvu o užívání Služby, včetně placených tarifů, uzavíráte s Provozovatelem; Provozovatel je vůči vám prodávajícím. Platby za placené tarify vybírá, daň řeší a doklady k nim vystavuje Platební partner (čl. 5.1), který je jen platebním partnerem a merchant of record, nikoli prodávajícím. Za Službu, její vady a za odstoupení od smlouvy podle čl. 6 odpovídá Provozovatel; odstoupení můžete uplatnit vůči Provozovateli i přes podporu Platebního partnera.“
Čl. 5.1: „Platby za placené tarify zpracovává a přijímá jako platební partner a tzv. merchant of record společnost Sold through Link, LLC, přidružená společnost Stripe, která službu poskytuje pod značkou Link (Stripe Managed Payments) … Platební partner platbu vybírá, zajišťuje daňové náležitosti a vystavuje doklady o platbě. Není prodávajícím a smluvní stranou smlouvy o užívání Služby se nestává. Dotazy k platbám a platební spory vyřizuje podle svých podmínek pro kupující … Za Službu, její obsah, vady a za odstoupení od smlouvy odpovídá Provozovatel.“
Čl. 5.6: „Nejpozději před zpřístupněním placených funkcí vám e-mailem pošleme potvrzení o uzavření smlouvy. Obsahuje tarif a cenu za zúčtovací období včetně DPH, informaci o automatickém obnovování a o tom, jak předplatné zrušit, hlavní obsah těchto podmínek a odkaz na jejich znění platné při objednávce, poučení o odstoupení včetně informace o tlačítku ‚Zde odstoupit od smlouvy‘ a o tom, kde je najdete, vzorový formulář a záznam vaší výslovné žádosti o okamžité zahájení služby (s datem a časem). Doklad o platbě vám zvlášť pošle Platební partner.“
Čl. 6.4: „Prodávajícím je Provozovatel, odpovídá proto za vyřízení odstoupení; odstoupení můžete poslat jemu, nebo ho uplatnit i přes podporu Platebního partnera (link.com). Provozovatel odstoupení přijme i tehdy, když ho zaznamená nejdřív Platební partner, a lhůta je zachována odesláním kterémukoli z nich. … vrácení provádí Provozovatel prostřednictvím Platebního partnera, případně přímo Platební partner.“

OTÁZKY
1.1 Kdo je vůči spotřebiteli „podnikatelem“ ve smyslu § 1810 a násl. OZ a směrnice 2011/83/EU: my, nebo merchant of record Link? Obstojí konstrukce „my jsme prodávající, Link je jen merchant of record“? Existuje judikatura SDEU nebo stanovisko ČOI či Komise k modelu merchant of record (platformy, „Sold through“, reselleři aplikací)? Co hrozí, pokud by soud považoval za prodávajícího Link?
1.2 Předsmluvní informace (§ 1811, § 1820 OZ, čl. 6 směrnice 2011/83/EU): kdo je musí poskytnout a stačí, že je ukážeme na naší stránce Ceník a v podmínkách před přesměrováním, zatímco samotná objednávka proběhne na stránce Stripe? Musí spotřebitel před objednávkou znát identitu obou subjektů a jejich sídla?
1.3 Potvrzení smlouvy na trvalém nosiči (§ 1824a OZ, čl. 8 odst. 7 směrnice): stačí doklad o platbě od Linku, nebo musíme poslat vlastní e-mail? Stačí e-mail s hlavním obsahem podmínek a odkazem na jejich znění, nebo musí obsahovat plný text či PDF? (Judikatura k pojmu trvalý nosič, např. C-49/11 Content Services, C-375/15 BAWAG.)
1.4 Tlačítko závazné objednávky (§ 1826a odst. 2 OZ, čl. 8 odst. 2 směrnice): náš odkaz „Přejít na Pro“ jen přesměruje, závazně se objednává až na stránce Stripe. Je to v pořádku? Jaký text musí mít závazné tlačítko a kdo odpovídá, když ho řídí Stripe?
1.5 Jaké záznamy o předplatném, objednávkách a odstoupeních musíme sami vést, když doklady a platby eviduje Link (zákon o ochraně spotřebitele, OZ, GDPR; daňové otázky vynech)?
1.6 Odpovědnost za vady digitální služby (§ 2389a a násl. OZ, směrnice 2019/770): nese ji provozovatel i v tomto modelu? Je v pořádku, že podmínky odkazují na podporu Linku jako další místo pro odstoupení, a co když ho Link nepředá?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a s pokyny či rozhodnutími ČOI, Komise nebo jiných úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí (pokuta ČOI, neplatnost ujednání, prodloužení lhůty pro odstoupení atd.).
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 2: Odstoupení od předplatného, okamžité zahájení a plné vrácení ceny

```text
ROLE A CÍL
Jsi zkušený advokát pro české a unijní spotřebitelské právo. Cílem je ověřit, že naše pravidla pro odstoupení od měsíčního předplatného SaaS jsou platná, srozumitelná a v souladu se zákonem, a získat konkrétní úpravy textu před zapnutím plateb.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia akcií a ETF. Neposkytuje investiční ani daňové poradenství.
- Provozovatel: jediná fyzická osoba podnikající v ČR, plátce DPH. Zákazníci převážně spotřebitelé v EU.
- Tarify: Free zdarma; placené Investor 5,99 EUR a Pro 9,99 EUR měsíčně včetně DPH, předplatné na dobu neurčitou s automatickým měsíčním obnovením. 10 dní Pro zdarma bez karty pro nový účet.
- Platby přes Stripe Managed Payments (merchant of record Sold through Link, LLC); prodávajícím je podle podmínek provozovatel. Platby zatím nejsou zapnuté.
- Texty jsou návrhy (verze 0.3), nerevidované advokátem.

ROZHODNUTÍ PROVOZOVATELE (2026-12-08)
Při odstoupení do 14 dnů vracíme celou zaplacenou cenu, i když spotřebitel službu mezitím používal; je to dobrovolně nad zákonné minimum (§ 1834 OZ by dovolil poměrné snížení). Po 14 dnech se zbytek zaplaceného měsíce při ukončení nevrací; předplatné lze zrušit ke konci období.

TEXT ZAŠKRTÁVACÍHO POLE NA NAŠÍ STRÁNCE CENÍK (povinné před přesměrováním na platební stránku Stripe; ukládáme čas a verzi textu)
„Chci, aby předplatné začalo ihned po zaplacení. Beru na vědomí, že odstoupím-li od smlouvy do 14 dnů, Portfyl mi vrátí celou zaplacenou částku. Beru na vědomí, že právo odstoupit by mi zaniklo až úplným poskytnutím služby, k čemuž u měsíčního předplatného během 14 dnů nedojde.“

VÝŇATKY Z NAŠICH OBCHODNÍCH PODMÍNEK
Čl. 6.1: „Jste-li spotřebitel, máte právo odstoupit od smlouvy o placeném předplatném do 14 dnů bez udání důvodu. Lhůta běží ode dne uzavření smlouvy, tedy ode dne vaší první placené objednávky (potvrzené zaplacením). … Lhůta končí uplynutím 14. dne po dni, kdy byla smlouva uzavřena, ve 24:00 vašeho místního času (pro spotřebitele v ČR času Europe/Prague). Připadne-li tento den na sobotu, neděli nebo svátek v místě vašeho bydliště, končí lhůta uplynutím nejbližšího následujícího pracovního dne.
Souhlas s okamžitým zahájením právo neruší. Při objednávce vás požádáme o výslovný souhlas, aby Služba začala ihned (§ 1824a odst. 3 OZ), a upozorníme vás, že i po zahájení služby vám při odstoupení ve lhůtě vrátíme celou zaplacenou cenu. Tento souhlas právo odstoupit od měsíčního předplatného neodstraňuje: právo by zaniklo až poskytnutím služby v plném rozsahu (§ 1837 písm. a) OZ), což u předplatného na dobu neurčitou během 14 dnů nenastane.“
Čl. 6.3: „Pokud odstoupíte od této smlouvy, vrátíme vám bez zbytečného odkladu, nejpozději do 14 dnů ode dne, kdy odstoupení obdržel Provozovatel nebo Platební partner, zaplacenou cenu v plné výši, a to i tehdy, když jste Službu mezitím už používal(a) a požádal(a) o její okamžité zahájení. … vrácení je dobrovolně nad rámec zákonného minima … Platí to u každé placené objednávky bez ohledu na to, jaké znění souhlasu při ní bylo zobrazeno. Pro vrácení použijeme stejný platební prostředek … Odstoupením předplatné končí a účet se přepne na tarif Free.“
Čl. 6.5: „Po uplynutí lhůty podle čl. 6.1 se zbývající část zaplaceného období při ukončení smlouvy z vaší strany nevrací, s výjimkami uvedenými v čl. 8.3a písm. b) a c). Předplatné můžete zrušit tak, aby trvalo do konce zaplaceného období (čl. 5.3). Tím nejsou dotčena práva z vadného plnění (čl. 7) a další zákonná práva spotřebitele.“
Čl. 6.6: „Automatické měsíční obnovení stejného předplatného novou lhůtu pro odstoupení nezakládá. Objednáte-li placený tarif znovu poté, co předchozí předplatné skončilo, jde o novou smlouvu a lhůta podle čl. 6.1 běží znovu.“

OTÁZKY
2.1 Je placené předplatné webové analytické aplikace „službou“ (čl. 16 písm. a) a čl. 14 odst. 3 směrnice 2011/83/EU), nebo „digitálním obsahem nedodaným na hmotném nosiči“ (čl. 16 písm. m))? Zohledni rozsudek SDEU C-234/25 Sky Österreich (2026), pokud je dostupný, a výklad Komise (pokyny ke směrnici 2011/83/EU, 2021/C 525/01). Jaký je praktický rozdíl pro nás?
2.2 Je naše zaškrtávací pole platnou „výslovnou žádostí“ spotřebitele o zahájení plnění před uplynutím lhůty (§ 1823, § 1824a odst. 3 OZ, čl. 7 odst. 3 a čl. 8 odst. 8 směrnice), když je na naší stránce před přesměrováním na Stripe a ne v samotném objednávkovém kroku? Je text pole správný a úplný?
2.3 Když dobrovolně vracíme plnou cenu i po užívání: nemění to povahu souhlasu, není souhlas zbytečný nebo matoucí, a je kombinace „souhlas s okamžitým zahájením + plná náhrada“ srozumitelná pro průměrného spotřebitele? Navrhni jednodušší znění, pokud je lepší.
2.4 Zneužití: někdo může opakovaně objednat, užívat a odstoupit. Smíme pro takový případ v podmínkách stanovit omezení (např. plná náhrada jen jednou za 12 měsíců, další odstoupení s poměrným snížením podle § 1834 OZ), aniž bychom porušili zákon nebo zákaz klamavé praktiky? Smíme dobrovolnou plnou náhradu později pro nové objednávky změnit zpět na zákonné minimum a jak?
2.5 Výpočet konce lhůty: je posun na nejbližší pracovní den správně (§ 605, § 607 OZ, nařízení Rady č. 1182/71) a smí být posun takto zjednodušen ve prospěch spotřebitele? Jaké časové pásmo a které svátky platí pro spotřebitele z jiného státu EU?
2.6 Je ujednání v čl. 6.5 (po 14 dnech se zbytek měsíce nevrací, lze zrušit ke konci období) přiměřené podle § 1813 OZ a směrnice 93/13/EHS, příloha bod 1 písm. d)? Musí existovat jiná alternativa?
2.7 Lhůta pro vrácení peněz: počítá se od doručení odstoupení nám, nebo od doručení Linku? Je naše znění v čl. 6.3 správné (§ 1831, § 1832 OZ)?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a s pokyny či rozhodnutími ČOI, Komise nebo jiných úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 3: Tlačítko pro odstoupení, změna tarifu a smazání účtu jako odstoupení

```text
ROLE A CÍL
Jsi zkušený advokát pro české a unijní spotřebitelské právo. Cílem je zjistit, co přesně musí splňovat elektronická funkce (tlačítko) pro odstoupení od smlouvy podle čl. 11a směrnice 2011/83/EU (vložen směrnicí (EU) 2023/2673) a podle § 1830a občanského zákoníku (zákon č. 159/2026 Sb.), od kdy to platí pro nás, a jak správně řešit změnu tarifu a smazání účtu. Výsledek použijeme jako zadání pro úpravu aplikace před zapnutím plateb.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Provozovatel: jediná fyzická osoba podnikající v ČR, plátce DPH. Zákazníci převážně spotřebitelé v EU.
- Placené tarify Investor 5,99 EUR a Pro 9,99 EUR měsíčně včetně DPH, předplatné na dobu neurčitou s automatickým měsíčním obnovením. Platby přes Stripe Managed Payments (merchant of record Link); prodávajícím je podle podmínek provozovatel. Platby zatím nejsou zapnuté.
- Při odstoupení do 14 dnů vracíme celou cenu (dobrovolně nad zákonné minimum).
- Aplikace je v 9 jazycích (čeština, angličtina, němčina, španělština, francouzština, italština, nizozemština, polština, portugalština). Obchodní podmínky, poučení a vzorový formulář jsou jen česky a anglicky.

CO APLIKACE MÁ DNES (ověřeno v kódu 2026-12-07)
- Na stránce „Tarify“ tlačítko „Odstoupit od smlouvy“, zobrazené jen při živém předplatném během 14 dnů.
- Okno s předvyplněným jménem, označením smlouvy a e-mailem a tlačítkem „Potvrdit odstoupení od smlouvy“.
- Po odeslání: zrušení předplatného, plné vrácení přes Stripe a potvrzovací e-mail s tarifem, datem objednávky a datem a časem PŘIJETÍ odstoupení serverem.
CO CHYBÍ
- Štítek „Zde odstoupit od smlouvy“ (dnes „Odstoupit od smlouvy“).
- Umístění odpovídající podmínkám (podmínky říkají „Nastavení → Předplatné“, ve skutečnosti stránka Tarify).
- Dostupnost po celou lhůtu i po zrušení předplatného (dnes jen při živém předplatném).
- Informace o tlačítku a o tom, kde je, na ceníku před objednávkou a v potvrzení smlouvy.
- Čas ODESLÁNÍ odstoupení v potvrzení (dnes čas přijetí).

VÝŇATKY Z NAŠICH OBCHODNÍCH PODMÍNEK
Čl. 6.2: „tlačítkem ve Službě: na stránce Tarify v části Vaše předplatné je po celou dobu lhůty podle čl. 6.1 (i když předplatné mezitím zrušíte) viditelné tlačítko ‚Zde odstoupit od smlouvy‘. Po jeho použití vyplníte nebo potvrdíte své jméno, údaje o smlouvě, od níž odstupujete, a e-mail, na který vám přijde potvrzení, a odstoupení odešlete tlačítkem ‚Potvrdit odstoupení od smlouvy‘. Bez zbytečného odkladu vám na tento e-mail pošleme potvrzení o přijetí odstoupení s jeho obsahem a s datem a časem jeho odeslání. … smazáním pracovního prostoru v nastavení účtu (čl. 8.3) ve lhůtě podle čl. 6.1; takové smazání se považuje za odstoupení od smlouvy.“
Čl. 6.6: „Objednáte-li během trvání předplatného vyšší tarif, vzniká tím nová smlouva a nová 14denní lhůta podle čl. 6.1 vám běží ode dne této objednávky.“ (konzervativní znění, nerozhodnuto)
Čl. 8.3a písm. a): „Do 14 dnů od objednávky se smazání pracovního prostoru považuje za odstoupení od smlouvy. Vrátíme vám zaplacenou cenu v plné výši.“ Smazání účtu je okamžité a nevratné; před ním aplikace upozorní, že jde o odstoupení.

OTÁZKY
3.1 Od kdy musíme funkci pro odstoupení mít: čl. 11a směrnice se použije od 19. 6. 2026, český § 1830a OZ podle našich zdrojů od 1. 1. 2027. Jaké riziko nese podnikatel, který před 1. 1. 2027 spustí prodej bez plně vyhovující funkce (eurokonformní výklad, přímý účinek směrnic mezi soukromými osobami, dozor ČOI)? Ověř také, že zákon č. 159/2026 Sb. a termín jeho účinnosti uvádíme správně.
3.2 Přesné požadavky na funkci: povinné znění štítků v češtině, dvoukrokové potvrzení, jaké údaje smí formulář požadovat, obsah a forma potvrzení (trvalý nosič, datum a čas odeslání), umístění a viditelnost, dostupnost po celou lhůtu i po zrušení předplatného, a zda musí být dostupná i bez přihlášení. Splňuje náš popis v čl. 6.2 vše? Co v aplikaci podle výčtu „co chybí“ musíme doplnit a je seznam úplný?
3.3 Jazyky: musí být štítky tlačítek v každém jazyce, ve kterém nabízíme aplikaci (9 jazyků), a jaké přesné znění zvolit v angličtině a němčině? Stačí, že poučení a vzorový formulář jsou oficiálně jen česky (nařízení vlády č. 29/2023 Sb. ve znění č. 66/2026 Sb.) a anglicky jako překlad? Jaké je aktuální povinné znění poučení včetně doplňku o funkci pro odstoupení (ověř číslování pokynů v příloze)?
3.4 Je přípustné, aby se smazání účtu do 14 dnů automaticky považovalo za odstoupení od smlouvy? Musíme po smazání účtu uchovat záznam o odstoupení a platbě, jak dlouho a na jakém právním základě (čl. 6 odst. 1 písm. c) nebo f) GDPR, čl. 17 odst. 3 písm. e) GDPR)?
3.5 Změna tarifu během předplatného (Investor na Pro a zpět): je přechod na vyšší tarif novou smlouvou s novou 14denní lhůtou, nebo změnou existující smlouvy? Zohledni C-565/22 Sofatutor a další judikaturu. Platí totéž pro přechod na nižší tarif? Navrhni znění čl. 6.6 podle výsledku.

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a s pokyny či rozhodnutími ČOI, Komise nebo jiných úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“; u otázky 3.2 také kontrolní seznam požadavků na aplikaci.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 4: Automatické obnovení, ceník, změna ceny a Data Act

```text
ROLE A CÍL
Jsi zkušený advokát pro české a unijní spotřebitelské právo a pro regulaci digitálních služeb. Cílem je ověřit, že podmínky předplatného (automatické obnovení, změna ceny, neúspěšná platba, změny služby, ukončení a přenos dat) jsou platné a že stránka Ceník před objednávkou ukazuje vše povinné. Výsledek použijeme k úpravě podmínek a ceníku před zapnutím plateb.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Provozovatel: jediná fyzická osoba podnikající v ČR, plátce DPH. Zákazníci převážně spotřebitelé v EU, malé množství podnikatelů.
- Tarify: Free zdarma; Investor 5,99 EUR a Pro 9,99 EUR měsíčně včetně DPH. 10 dní Pro zdarma bez karty pro nový účet, pak automaticky Free.
- Platby přes Stripe Managed Payments (merchant of record Link). Platby zatím nejsou zapnuté.
- Export všech dat uživatele zdarma kdykoli (JSON, nebo ZIP s CSV).

VÝŇATKY Z NAŠICH OBCHODNÍCH PODMÍNEK
Čl. 4.1: „Cena placeného tarifu je uvedena v EUR za jedno měsíční zúčtovací období a je konečná, včetně DPH. Žádné další poplatky vám neúčtujeme.“
Čl. 5.2: „Placené předplatné se sjednává na dobu neurčitou s měsíčním zúčtovacím obdobím a automaticky se obnovuje na další měsíc za stejnou cenu (čl. 5.4), dokud ho nezrušíte. Cena za další měsíc se strhne na jeho začátku. Placená služba se zpřístupní ihned po zaplacení první platby. Neexistuje žádná minimální doba závazku; předplatné můžete zrušit kdykoli (čl. 5.3) s účinností ke konci zaplaceného měsíce a poté se už nic neúčtuje.“
Čl. 5.3: „Předplatné můžete kdykoli zrušit v nastavení účtu nebo na webu Link (link.com) … Zrušení se projeví ke konci již zaplaceného období … Poté se účet přepne na tarif Free. Zrušením předplatného se již zaplacená cena za běžící období nevrací (nejde-li o odstoupení podle čl. 6, o práva z vadného plnění podle čl. 7 nebo o případy podle čl. 5.4, 13.2 a 16).“
Čl. 5.4: „Cenu placeného tarifu můžeme změnit jen z těchto důvodů: (a) změna daňových předpisů nebo sazby DPH, nebo jiných poplatků stanovených zákonem; (b) podstatná změna nákladů dodavatelů, na nichž je Služba závislá (zejména hosting, platební služby a licence k tržním datům); (c) změna rozsahu nebo obsahu tarifu, kterou cena odráží. O změně ceny vás budeme informovat e-mailem nejméně 30 dní předem a uvedeme důvod. Nová cena platí až od následujícího období předplatného. Pokud s ní nesouhlasíte, můžete předplatné zrušit bez jakékoli sankce, a to do 30 dnů od oznámení nebo od účinnosti změny, podle toho, co nastane později; již zaplacenou vyšší cenu za dobu po zrušení vám vrátíme.“
Čl. 5.5: „Nepodaří-li se strhnout platbu za další období předplatného, ponecháme vám placené funkce po dobu 14 dnů (odkladná lhůta) … Není-li platba uhrazena ani do konce této lhůty, účet se přepne na tarif Free. Vaše data zůstanou zachována.“
Čl. 8.6 (zkráceně): po ukončení smlouvy si uživatel může data zdarma stáhnout ve strojově čitelném formátu; přechod k jinému poskytovateli nezpoplatňujeme. Čl. 8.6 jsme psali preventivně pro případ, že se na nás vztahuje kapitola VI Data Actu.
Čl. 13.2 (zkráceně): podstatné změny služby oznámíme předem; pokud změna spotřebitele více než nepatrně znevýhodní, může smlouvu bezplatně ukončit a vrátíme poměrnou část ceny.

OTÁZKY
4.1 Vztahují se na naše měsíční předplatné na dobu neurčitou nějaká zvláštní česká pravidla o automatickém prodlužování nebo obnovování smluv se spotřebiteli (např. § 1906a OZ nebo jiná ustanovení zavedená od roku 2023), nebo jen na smlouvy na dobu určitou? Musíme spotřebitele před každým obnovením upozorňovat?
4.2 Co přesně musí ukázat stránka Ceník před kliknutím na objednávku (cena včetně DPH, automatické obnovení, zrušení, zkušební období, informace o tlačítku pro odstoupení, předsmluvní informace podle § 1820 OZ)? Udělej kontrolní seznam.
4.3 Je doložka o změně ceny v čl. 5.4 platná podle § 1752 a § 1813 OZ a přílohy směrnice 93/13/EHS (bod 1 písm. j) a l), bod 2 písm. b) a d)) a judikatury SDEU (např. C-92/11 RWE, C-26/13 Kásler)? Stačí 30 dní předem a právo zrušit?
4.4 Je odkladná lhůta 14 dnů a přepnutí na Free při neúspěšné platbě v pořádku? Musíme spotřebitele o neúspěšné platbě a přepnutí informovat a jak?
4.5 Vztahuje se na Portfyl kapitola VI nařízení (EU) 2023/2854 (Data Act) o změně poskytovatele služeb zpracování dat? Pokud ano: co musí obsahovat smlouva (čl. 25), od kdy platí zákaz poplatků za přechod (12. 1. 2027?) a výjimky pro malé podniky (čl. 31)? Pokud ne, smíme čl. 8.6 ponechat?
4.6 Je čl. 13.2 o změnách služby v souladu s § 2389q OZ a čl. 19 směrnice 2019/770?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a s pokyny či rozhodnutími ČOI, Komise nebo jiných úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“; u otázky 4.2 kontrolní seznam.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 5: Zkušební období zdarma a pseudonymizované otisky proti zneužití

```text
ROLE A CÍL
Jsi zkušený advokát pro ochranu osobních údajů (GDPR) a spotřebitelské právo. Cílem je ověřit, že ochrana proti opakovanému čerpání zkušebního období zdarma je zákonná (právní základ, doba uchování, transparentnost, automatizované rozhodování) a že reklamní tvrzení o zkušebním období nejsou klamavá. Výsledek použijeme k úpravě zásad ochrany osobních údajů, podmínek a webu před veřejnou registrací.

PŘÍLOHY: 1 Charakteristika Portfylu; 3 Zásady ochrany osobních údajů; 2 Obchodní podmínky; 4 Test vyváženosti (otisky). Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Provozovatel (správce): jediná fyzická osoba podnikající v ČR. Uživatelé převážně spotřebitelé v EU, 18+.
- Nový účet dostane 10 dní tarifu Pro zdarma bez platební karty, pak automaticky tarif Free (nic se neúčtuje).

JAK OCHRANA FUNGUJE
- Ze vstupů se počítá klíčovaný otisk HMAC-SHA256; tajný klíč má jen provozovatel (Google Secret Manager). Ukládáme otisk, ne samotný e-mail, IP adresu nebo číslo účtu u brokera.
- Otisky: e-mail (normalizovaný: malá písmena, bez „+tag“, u Gmailu bez teček), IP adresa při registraci, identifikátor účtu u brokera a otisk historie transakcí po importu.
- Zkušební období se nepřizná, když: stejná schránka už ho měla; doména e-mailu je na seznamu jednorázových domén; ze stejné IP adresy se za 30 dní zaregistrovaly už 3 účty se zkušebním obdobím. Po importu od brokera skončí dřív, když stejný účet u brokera nebo stejnou historii už využil jiný účet Portfyl.
- Rozhodnutí je automatické. Účet se nezablokuje, jen zůstane na tarifu Free. Uživatel vidí, že zkušební období nebylo přiznáno; u kontrol při registraci neříkáme, která kontrola zasáhla, u kontroly po importu důvod uvádíme. Kdo myslí, že jde o omyl, může napsat na podporu a člověk to posoudí.
- Doba uchování: otisky e-mailu a údajů o brokerovi 90 dní, i po smazání účtu; otisk IP 30 dní.
- Před registrací běží kontrola proti robotům Cloudflare Turnstile (viz samostatný dotaz).
- Máme písemný test vyváženosti oprávněného zájmu (čl. 6 odst. 1 písm. f) GDPR).

TEXTY NA WEBU A V PODMÍNKÁCH
Úvodní stránka a ceník: „Nový účet získá 10 dní plánu Pro zdarma, bez platební karty. Zkušební období je jedno na osobu.“ Časté otázky: „… zkušební období je jedno na osobu a nemusí se poskytnout například při opakovaném použití stejného e-mailu, sítě nebo účtu u brokera.“
Čl. 4.5 podmínek vyjmenovává všechny důvody výše včetně jednorázových domén a dodává: „Porovnáváme klíčované (pseudonymizované) otisky, ne samotné údaje; podrobnosti, doba uložení a postup pro námitku nebo výmaz jsou v Zásadách ochrany osobních údajů.“
Zásady ochrany osobních údajů: „Záznamy proti zneužití zkušebního období – klíčované otisky e-mailu a údajů o brokerovi 90 dní, otisk IP adresy 30 dní. Nejde o vaše surové údaje, ale (protože je klíč u nás) o pseudonymizované osobní údaje; uchováváme je na základě oprávněného zájmu, aby stejná osoba nemohla zkušební období opakovat. Námitku nebo žádost o výmaz tohoto záznamu vyřídíme podle čl. 7.“
Nedokončená registrace: záznam o přijetí podmínek vytvořený před ověřením e-mailu a neověřený účet ve Firebase mažeme po 30 dnech.

OTÁZKY
5.1 Je klíčovaný otisk HMAC osobním údajem pro nás jako držitele klíče? Zohledni rozsudek SDEU C-413/23 P EDPS v SRB (2025), C-582/14 Breyer a pokyny EDPB 01/2025 k pseudonymizaci. Mění to něco na povinnostech nebo době uchování?
5.2 Je oprávněný zájem (čl. 6 odst. 1 písm. f), recitál 47 GDPR) správný základ pro prevenci zneužití bezplatného zkušebního období? Je 90 dní po smazání účtu přiměřených? Jak správně vyřídit námitku (čl. 21) a žádost o výmaz (čl. 17) jednoho otisku, když jeho smazání by umožnilo nové zkušební období?
5.3 Je odepření zkušebního období automatizovaným individuálním rozhodnutím s právními nebo obdobně závažnými účinky podle čl. 22 GDPR? Pokud ne, jaké informace o logice podle čl. 13 odst. 2 písm. f) přesto musíme dát? Smíme zamlčet, která kontrola zasáhla?
5.4 Je tvrzení „Nový účet získá 10 dní plánu Pro zdarma“ klamavé (§ 4 a § 5 zákona č. 634/1992 Sb., směrnice 2005/29/ES), když zkušební období v uvedených případech nepřiznáme? Stačí dovětek „jedno na osobu“ a výčet v častých otázkách a v podmínkách? Navrhni bezpečné krátké znění pro úvodní stránku.
5.5 Je kritérium „3 registrace z jedné IP adresy za 30 dní“ přiměřené (sdílené sítě, mobilní operátoři, CGNAT) a nediskriminační?
5.6 Je 30 dní pro smazání nedokončené registrace přiměřených (minimalizace, omezení uložení)?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a se stanovisky ÚOOÚ, EDPB nebo ČOI, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí (pokuta ÚOOÚ nebo ČOI apod.).
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 6: Doporučovací program (odměna za pozvání)

```text
ROLE A CÍL
Jsi zkušený advokát pro spotřebitelské právo, nekalé obchodní praktiky a GDPR. Cílem je ověřit, že doporučovací program (uživatel pozve jiného, po jeho první platbě dostane odměnu) je zákonný, srozumitelný a správně popsaný v podmínkách a zásadách. Program je naprogramovaný, ale vypnutý; zapneme ho až podle výsledku.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky; 3 Zásady ochrany osobních údajů. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Provozovatel: jediná fyzická osoba podnikající v ČR, plátce DPH. Uživatelé převážně spotřebitelé v EU, 18+.
- Tarify: Free; Investor 5,99 EUR a Pro 9,99 EUR měsíčně včetně DPH. Platby přes Stripe Managed Payments (merchant of record Link). Při odstoupení do 14 dnů vracíme plnou cenu.

JAK PROGRAM FUNGUJE
- Každý uživatel může získat osobní odkaz s náhodným kódem (není z něj poznat e-mail ani ID). Pozvaný dostane jen běžné zkušební období, žádnou výhodu navíc.
- Nárok na odměnu vzniká, až pozvaný poprvé zaplatí fakturu.
- Odměna: kdo nemá placené předplatné, dostane 1 měsíc tarifu Pro (přístupové právo, bez peněžní hodnoty). Kdo platí, dostane příští měsíční období svého tarifu zdarma (sleva 100 % na jednu fakturu přes kupón ve Stripe). Odměny se uplatňují postupně, nelze je vyplatit v penězích ani převést.
- Když pozvaný dostane peníze zpět (odstoupení do 14 dnů nebo smazání účtu v té lhůtě), odměna doporučovatele ihned zaniká; již využitou odměnu zpětně nepožadujeme. Zaniklá odměna se dál počítá do limitu.
- Limit 12 odměněných doporučení za rok na doporučovatele.
- Zneužití: doporučení, které se shoduje s doporučovatelem v otiscích používaných proti zneužití zkušebního období (e-mail, IP, účet u brokera; klíčované otisky HMAC), se tiše odmítne. Doporučovatel se to nedozví, ani důvod.
- Soukromí: doporučovatel vidí jen souhrnné počty (pozvaní, zaplatili, odměny), nikdy kdo. Pozvaný nevidí, kdo ho pozval. Ukládáme vazbu doporučovatel–pozvaný (jen interní ID), stav a odměnu.
- Doporučovatel může odkaz sdílet kdekoli (sociální sítě, e-mail známým).

VÝŇATKY Z ČL. 4a NAŠICH PODMÍNEK
4a.3: „Nárok na odměnu vzniká doporučovateli teprve tehdy, když pracovní prostor pozvaného poprvé zaplatí fakturu za placený tarif. … Vrátíme-li pozvanému zaplacenou cenu (odstoupí-li od smlouvy podle čl. 6 nebo smaže-li ve stejné lhůtě účet), nárok doporučovatele zaniká ke dni vrácení: nevyužitou odměnu zrušíme a běžící odměna skončí. Cenu za období, které už doporučovatel díky odměně zdarma využil, zpětně nepožadujeme.“
4a.4: „Nemáte-li v době vzniku nároku placené předplatné, je odměnou 1 měsíc tarifu Pro (30 dnů), poskytnutý jako přístupové právo ke Službě. Máte-li placené předplatné, je odměnou příští měsíční zúčtovací období vašeho tarifu zdarma; další období se platí jako obvykle, dokud předplatné nezrušíte. Skončí-li předplatné dřív, než se odměna uplatní, dostanete místo ní 1 měsíc tarifu Pro. Více odměn se uplatňuje postupně, vždy jedna na jedno období. Odměnu nelze vyplatit v penězích, převést na jiného uživatele ani vyměnit.“
4a.6: „Nesmíte doporučovat sami sebe, zakládat duplicitní nebo účelové účty ani program využívat způsobem, který je v rozporu s čl. 10 (včetně nevyžádaných sdělení). Při šíření odkazu nesmíte o Službě uvádět nepravdivé ani klamavé údaje. Doporučení, u něhož zjistíme nebo se důvodně domníváme, že jde o zneužití, nebo které se s doporučovatelem shoduje v signálech, které používáme u zkušebního období, odmítneme a odměna nevznikne. Odmítnutí probíhá bez upozornění: nesdělujeme, že bylo doporučení odmítnuto, ani z jakého důvodu.“
4a.8: „Program můžeme kdykoli změnit, pozastavit nebo ukončit.“ (otevřené: jak oznamovat změnu a co s již vzniklými nároky)

OTÁZKY
6.1 Je odměna správně pojata (přístupové právo bez peněžní hodnoty; u plátce sleva na příští fakturu)? Je přípustný zánik již vzniklého nároku po vrácení peněz pozvanému, jak ho popisuje 4a.3, a je srozumitelný (§ 1811, § 1813 OZ, směrnice 93/13/EHS)?
6.2 Nekalé obchodní praktiky (zákon č. 634/1992 Sb., směrnice 2005/29/ES): je takový program v pořádku? Musí doporučovatel při sdílení odkazu označit, že za pozvání dostane odměnu (skrytá reklama, body 11 a 22 přílohy I směrnice 2005/29/ES, pokyny Komise 2021/C 526/01, zákon č. 40/1995 Sb. o regulaci reklamy)? Odpovídáme za klamavá tvrzení doporučovatelů? Jak to formulovat v podmínkách?
6.3 Je sdílení odkazu e-mailem známým „obchodním sdělením“ podle zákona č. 480/2004 Sb. a jaké povinnosti z toho plynou nám a doporučovateli?
6.4 GDPR: právní základ pro uložení vazby doporučovatel–pozvaný a pro odměnu (plnění smlouvy, nebo oprávněný zájem?), znovupoužití otisků ze zkušebního období pro kontrolu zneužití programu (slučitelnost účelů, čl. 6 odst. 4), přiměřená doba uchování a co se má stát při smazání účtu doporučovatele a pozvaného.
6.5 Je tiché odmítnutí doporučení bez oznámení slučitelné s transparentností (čl. 5, 12 až 14 GDPR), s čl. 22 GDPR a se spotřebitelským právem? Pokud ne, jaká minimální informace stačí, aby se kontrola nedala obejít?
6.6 Smíme program kdykoli změnit nebo ukončit (4a.8)? Jak musíme změnu oznámit a co musíme zachovat u již vzniklých nároků?
6.7 Je „příští měsíc zdarma“ slevou podléhající pravidlům pro oznamování slev (§ 12a zákona č. 634/1992 Sb., nejnižší cena za 30 dní)?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a se stanovisky ČOI, ÚOOÚ, EDPB nebo Komise, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 7: Cookies a ePrivacy: Cloudflare Turnstile, přihlášení přes Google, analytika

```text
ROLE A CÍL
Jsi zkušený advokát pro ochranu osobních údajů a ePrivacy. Cílem je zjistit, které skripty a úložiště v prohlížeči smíme použít bez souhlasu (§ 89 odst. 3 zákona č. 127/2005 Sb., čl. 5 odst. 3 směrnice 2002/58/ES) a zda je náš souhlas s analytikou správně navržený. Výsledek použijeme k úpravě zásad a aplikace před veřejnou registrací a před zapnutím analytiky.

PŘÍLOHY: 1 Charakteristika Portfylu; 3 Zásady ochrany osobních údajů. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Provozovatel (správce): jediná fyzická osoba podnikající v ČR. Uživatelé převážně spotřebitelé v EU.
- Reklamní ani sledovací cookies třetích stran nepoužíváme.

CO SE V PROHLÍŽEČI DĚJE
1) Bez souhlasu (považujeme za nezbytné nebo vyžádané): přihlašovací cookie relace (nejvýše 30 dní); cookie s volbou souhlasu s analytikou (180 dní, sdílená mezi portfyl.com a subdoménami); localStorage s nastavením vzhledu, měny, jazyka a rozložení; cookies Cloudflare `__cf_bm` (ochrana proti robotům, nejvýše 30 minut).
2) Cloudflare Turnstile: při vytvoření nového účtu běží v prohlížeči skript a rám z `challenges.cloudflare.com`, který zkoumá prohlížeč a zařízení, aby odlišil člověka od robota. Výsledek ověřujeme na serveru u Cloudflare a předáváme mu IP adresu. Bez kontroly nelze účet vytvořit. Je to obrana proti hromadnému zakládání účtů. Nemáme jasno, zda je Cloudflare v této roli náš zpracovatel, nebo samostatný správce.
3) Přihlášení přes Google: skript Google Identity Services se NEnačítá při zobrazení stránky. Načte se až ve chvíli, kdy uživatel na tlačítko „Pokračovat přes Google“ najede myší, zaměří ho klávesnicí nebo na něj klepne. Teprve tehdy Google dostane IP adresu a údaje o prohlížeči. Skript se načte i při otevření okna pro smazání účtu u uživatele přihlášeného přes Google (kvůli novému ověření totožnosti). Google je při přihlášení samostatný správce.
4) Analytika PostHog Cloud EU (zatím vypnutá): jen po souhlasu. Lišta má dvě stejně výrazná tlačítka „Odmítnout“ a „Přijmout analytiku“; dokud uživatel nerozhodne, neodesílá se nic. Měříme jen předem daný seznam událostí, po přihlášení je spojujeme s interním ID účtu (pseudonym), nikdy ne s e-mailem, jménem ani obsahem portfolia. Nahrávání obrazovky je vypnuté. Volbu lze kdykoli změnit v nastavení.

OTÁZKY
7.1 Spadá Cloudflare Turnstile pod výjimku „nezbytně nutné pro poskytnutí služby výslovně vyžádané uživatelem“? Zohledni pokyny EDPB 2/2023 k technickému rozsahu čl. 5 odst. 3 směrnice ePrivacy, stanovisko pracovní skupiny 29 č. 04/2012 a postoj ÚOOÚ. Je Cloudflare v této roli zpracovatel, nebo samostatný správce, a co musíme mít s Cloudflare smluvně a uvést v zásadách?
7.2 Je načtení skriptu Google až po najetí, zaměření nebo klepnutí na tlačítko „službou výslovně vyžádanou uživatelem“, takže souhlas nepotřebujeme? Je najetí myší dostatečným projevem vůle, nebo by se měl skript načítat až po kliknutí? Musíme v zásadách výslovně zmínit i načtení v okně pro smazání účtu?
7.3 Jsou cookies `__cf_bm`, cookie relace, cookie s volbou souhlasu a localStorage s nastavením správně zařazeny jako nezbytné? Je 180 dní pro zapamatování volby a sdílení této cookie mezi doménou a subdoménami v pořádku?
7.4 Je naše lišta pro souhlas s analytikou v souladu s čl. 4 bod 11 a čl. 7 GDPR, pokyny EDPB 05/2020 o souhlasu, zprávou EDPB z ledna 2023 o cookie lištách a praxí ÚOOÚ? Co musí lišta obsahovat (účel, příjemce, doba, odkaz, odvolání)?
7.5 Je pro analytiku bez nahrávání obrazovky a jen s pseudonymním ID nutný souhlas, nebo existuje výjimka pro měření návštěvnosti (např. podmínky CNIL pro analytiku bez souhlasu)? Platí taková výjimka v ČR?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU (např. C-673/17 Planet49, C-40/17 Fashion ID) a se stanovisky ÚOOÚ, EDPB nebo jiných dozorových úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027 (včetně návrhu Digital Omnibus ke cookies, pokud je relevantní). Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 8: Dodavatelé, předávání údajů mimo EHP a pověřenec

```text
ROLE A CÍL
Jsi zkušený advokát pro ochranu osobních údajů (GDPR). Cílem je ověřit, že naše dodavatele správně řadíme jako zpracovatele nebo samostatné správce, že předávání údajů do USA a dalších třetích zemí má platný základ a co musíme mít podepsáno a uvedeno v zásadách. Výsledek použijeme k doplnění zásad a záznamů o činnostech zpracování před veřejnou registrací.

PŘÍLOHY: 1 Charakteristika Portfylu; 3 Zásady ochrany osobních údajů. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Správce: jediná fyzická osoba podnikající v ČR, bez zaměstnanců. Uživatelé převážně spotřebitelé v EU; počet uživatelů zatím v desítkách, cílově tisíce.
- Zpracováváme: e-mail, jméno z účtu Google, přihlašovací identitu, transakce a pozice z investičních účtů (obchody, dividendy, částky), API klíče k brokerům (šifrované), technické záznamy. Nezpracováváme zvláštní kategorie údajů.

DODAVATELÉ A JEJICH ROLE PODLE NAŠEHO NÁVRHU
- Google Cloud (hosting v EU, Belgie; šifrovací klíče Frankfurt; provozní logy 30 dní): zpracovatel.
- Google Firebase Authentication: registrace a přihlášení; e-mail, ID účtu, hash hesla, jméno z Googlu. Zpracovává VÝHRADNĚ v USA. Opíráme se o EU-U.S. Data Privacy Framework (Google LLC je certifikován) a záložně o standardní smluvní doložky.
- Neon (Databricks) PostgreSQL, Frankfurt (AWS eu-central-1); přístup podpory z USA možný. Zpracovatel; Databricks je v DPF.
- Cloudflare: DNS, TLS, ochrana, kontrola proti robotům Turnstile. Role nejasná.
- PostHog Cloud EU (Frankfurt): analytika jen se souhlasem; zatím vypnutá. Zpracovatel; PostHog Inc. je v DPF.
- Brevo SAS (Francie): transakční e-maily; podzpracovatelé Brevo Inc. v USA (DPF) a v Indii (SCC). Zpracovatel.
- Sentry (Functional Software, Inc., USA; data v regionu EU, Frankfurt): zachytávání chyb serveru. V produkci ZAPNUTÝ. Posílá technické údaje o chybě, osobní údaje se nemají odesílat (vypnuté posílání PII, vlastní filtr odstraňuje citlivé údaje). V zásadách ochrany osobních údajů dosud NENÍ uveden a smlouvu o zpracování nemáme ověřenou.
- Sold through Link, LLC (USA, Stripe): merchant of record, přijímá platby; podle návrhu samostatný správce. Dostane e-mail, interní ID pracovního prostoru a tarif. Na seznamu DPF jsme Sold through Link, LLC nenašli (Stripe, LLC ano).
- Google jako poskytovatel přihlášení přes účet Google: samostatný správce.
- Brokeři (Trading 212, Interactive Brokers, eToro): jen na pokyn uživatele; posíláme jeho API přihlášení, dostáváme údaje o účtu.
- Polymarket: jen pokud uživatel použije funkci; jeho veřejnému rozhraní posíláme veřejnou adresu kryptoměnové peněženky uživatele. Polymarket není v DPF.
- Poskytovatelé tržních dat (Yahoo Finance, Alpha Vantage, OpenFIGI aj.): dostávají jen tickery, ISIN a časová období z IP adresy našeho serveru, žádné údaje o uživateli.

OTÁZKY
8.1 Stačí pro Firebase Authentication (všechna data v USA) DPF a záložně SCC? Jaký dopad má rozsudek Tribunálu T-553/23 Latombe a odvolání C-703/25 P? Potřebujeme posouzení dopadu předání (TIA) a doplňková opatření?
8.2 Je správné řadit Link (merchant of record), Google při přihlášení a brokery jako samostatné správce a co musíme uvést v zásadách? Jaký je základ předání e-mailu Linku do USA, když není v DPF (čl. 49 odst. 1 písm. b) GDPR nutnost pro plnění smlouvy, nebo SCC)?
8.3 Je veřejná adresa kryptoměnové peněženky osobním údajem a je odeslání Polymarketu na pokyn uživatele dostatečným základem předání mimo EHP (čl. 49)? Jak to správně popsat?
8.4 Sentry: jaké jsou povinnosti, když je služba v produkci zapnutá a v zásadách chybí (čl. 13, čl. 28, čl. 30 GDPR)? Co musíme udělat hned a jak riziko zmírnit? Je Functional Software, Inc. v DPF a stačí region EU?
8.5 Cloudflare: zpracovatel, nebo samostatný správce (DNS, proxy, WAF, Turnstile)? Postačuje Cloudflare DPA přijímané v rámci podmínek služby?
8.6 Musíme jmenovat pověřence pro ochranu osobních údajů (čl. 37 GDPR)? Zpracování finančních údajů (transakce, pozice) ve velkém rozsahu by mohlo být „rozsáhlé“ až při jakém počtu uživatelů? Potřebujeme posouzení vlivu (DPIA, čl. 35, seznam ÚOOÚ)?
8.7 Musíme jako správce bez provozovny ve Spojeném království jmenovat zástupce, pokud nabízíme službu i tam (UK GDPR čl. 27)? Jen stručně.

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU (např. C-311/18 Schrems II) a Tribunálu a se stanovisky ÚOOÚ a EDPB (např. doporučení 01/2020, pokyny 07/2020), které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině pro zásady ochrany osobních údajů tam, kde náš text nestačí, a seznam smluv (DPA, SCC), které musíme mít.
- Co zůstává nejisté a musí ověřit advokát nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 9: Doby uchování a co smí zůstat po smazání účtu

```text
ROLE A CÍL
Jsi zkušený advokát pro ochranu osobních údajů (GDPR) a spotřebitelské právo. Cílem je ověřit, že doby uchování v našich zásadách jsou přiměřené a že údaje, které ponecháváme po smazání účtu, mají platný základ. Výsledek použijeme k doplnění chybějících lhůt a úpravě zásad.

PŘÍLOHY: 1 Charakteristika Portfylu; 3 Zásady ochrany osobních údajů. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia. Správce: jediná fyzická osoba podnikající v ČR, plátce DPH. Uživatelé převážně spotřebitelé v EU. Platby přijímá merchant of record Link (Stripe Managed Payments), který doklady a platební údaje uchovává jako samostatný správce.
- Smazání účtu je okamžité a nevratné. Okamžitě mažeme portfolia, transakce, poznámky, připojení k brokerům, záznam o přijetí podmínek, naše záznamy o předplatném, relace, bezpečnostní záznamy a přihlašovací identitu.

CO PO SMAZÁNÍ ZŮSTÁVÁ A JAK DLOUHO (návrh)
- Zálohy databáze (obnova k okamžiku v čase): dnes nastaveno 6 hodin, v zásadách slibujeme nejvýše 7 dní. Po případné obnově ze zálohy výmaz zopakujeme.
- Záznam o výmazu (náhodné ID, čas, případně ID zákazníka u Stripe): 30 dní, déle jen do smazání záznamu u Stripe.
- Otisky proti zneužití zkušebního období: e-mail a broker 90 dní, IP 30 dní (řeší samostatný dotaz).
- Technické záznamy o oznámeních od Stripe (webhooky; ID události, typ, stav, související objekt, bez jména, e-mailu a platebních údajů): dnes se nemažou vůbec, lhůta není rozhodnutá.
- Provozní logy 30 dní; komunikace s podporou 1 rok od vyřízení; analytický profil v PostHogu (jen se souhlasem) až 1 rok.
- Pozvánky do uzavřené bety (e-mailová adresa, stav, časy): e-mail smažeme 90 dní po vypršení nebo zrušení pozvánky; přijatou pozvánku držíme po dobu existence účtu a smažeme ji ihned se smazáním účtu. Základ: oprávněný zájem.
- Záznam o přijetí podmínek (potvrzení věku 18+, verze podmínek a zásad, čas a způsob registrace): po dobu existence účtu, smaže se s účtem.
- Záznam o odstoupení od smlouvy a o vrácení ceny: dnes se smazáním účtu mizí z naší databáze; doklady o platbě a vrácení má Link.
- Naše účetní a daňové záznamy (výplaty od platebního partnera): „po dobu předepsanou předpisy“, lhůtu jsme nedoplnili.

OTÁZKY
9.1 Má minimální důkaz o přijetí obchodních podmínek (verze, čas) a o odstoupení a vrácení ceny přežít smazání účtu kvůli obraně právních nároků (čl. 17 odst. 3 písm. e) GDPR)? Jak dlouho s ohledem na promlčecí lhůty (§ 629, § 636 OZ) a dozor ČOI? Jaký minimální rozsah údajů je přiměřený?
9.2 Jakou lhůtu zvolit pro technické záznamy webhooků Stripe bez přímých identifikátorů? Jsou to vůbec osobní údaje, když obsahují ID zákazníka u Stripe?
9.3 Je 90 dní pro e-mail z nepřijaté nebo zrušené pozvánky do bety a oprávněný zájem jako základ přiměřené?
9.4 Je v pořádku slib „smazaná data zmizí ze záloh nejpozději za 7 dní“ při skutečné historii 6 hodin? Co musíme udělat při obnově ze zálohy (stanoviska EDPB nebo ÚOOÚ k výmazu a zálohám)?
9.5 Jaké lhůty platí pro účetní a daňové doklady fyzické osoby, plátce DPH, která dostává výplaty od zahraničního platebního partnera (zákon o účetnictví, § 35 zákona o DPH, daňový řád)? Uveď jen lhůty, výpočet daně vynech.
9.6 Je 1 rok pro komunikaci s podporou a 30 dní pro provozní logy přiměřený?

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a se stanovisky ÚOOÚ a EDPB, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučená doba uchování a znění řádku do tabulky v zásadách (česky) pro každý typ údajů.
- Co zůstává nejisté a musí ověřit advokát, daňový poradce nebo úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

---

## Dotaz 10: Finanční regulace, Akt o digitálních službách, odpovědnost a spuštění v UK a USA

> Poznámka 2026-12-19: tvrzení o zobrazené „férové ceně“ z 5letého průměru P/E níže
> je nepřesné, aplikace ji nevykresluje (viz „Oprava podkladu“ nahoře). Text je
> ponechán tak, jak byl odeslán.

```text
ROLE A CÍL
Jsi zkušený advokát pro regulaci finančního trhu, digitálních služeb a smluvní právo. Cílem je zjistit, zda Portfyl nespadá pod regulaci investičních služeb a investičních doporučení, jaké povinnosti máme podle Aktu o digitálních službách, zda jsou platná ujednání o odpovědnosti, licenci, rozhodném právu a jazycích, a co vyžaduje spuštění pro Spojené království a USA. Výsledek použijeme k úpravě podmínek a k rozhodnutí, ve kterých zemích spustit placenou verzi nejdřív.

PŘÍLOHY: 1 Charakteristika Portfylu; 2 Obchodní podmínky. Přílohy jsou návrhy verze 0.3; značky [[DOPLNIT]], [[PRÁVNÍK]], [[OVĚŘIT]] a [[ROZHODNOUT]] v nich označují otevřené body. Výňatky níže jsou z těchto příloh; při rozporu platí příloha.

KONTEXT (stav k prosinci 2026)
- Portfyl je webová aplikace (SaaS) pro evidenci a analýzu vlastního investičního portfolia akcií a ETF. Uživatel do ní nahraje obchody od svého brokera; aplikace počítá výkonnost (časově vážený a peněžně vážený výnos), rozložení, dividendy a srovnání s indexem. U jednotlivých akcií ukazuje: „férovou cenu“ spočítanou z průměrného P/E za 5 let (naše metodika, stejná pro všechny uživatele), hodnocení analytiků třetích stran (např. Strong Buy, Buy, Sell) a jejich cílové ceny s uvedením zdroje a data. Aplikace nepřijímá ani nepředává pokyny k obchodům, nedrží peníze ani cenné papíry a nikomu nic nedoporučuje.
- Provozovatel: jediná fyzická osoba podnikající v ČR, plátce DPH. Zákazníci převážně spotřebitelé v EU; vlastník plánuje i Spojené království a USA. Ceny 5,99 a 9,99 EUR měsíčně. Uživatel si může psát vlastní poznámky k akciím; nikdo jiný je nevidí (nic se nezveřejňuje, žádné sdílení mezi uživateli).
- Platby přes Stripe Managed Payments (merchant of record Link).

VÝŇATKY Z NAŠICH PODMÍNEK
Čl. 2.2: „Portfyl není investiční poradce ani obchodník s cennými papíry. Služba neposkytuje investiční poradenství, investiční doporučení ani jinou investiční službu ve smyslu zákona č. 256/2004 Sb., o podnikání na kapitálovém trhu, neprovádí ani nepředává pokyny k obchodům, nedrží vaše peníze ani investiční nástroje a neposkytuje daňové ani účetní poradenství.“
Čl. 2.3: „Veškeré údaje, grafy a výpočty (např. ocenění, fair value, odhady dividend) mají pouze informativní charakter. … Hodnocení analytiků (např. ‚Koupit‘, ‚Prodat‘) a cílové ceny zobrazujeme tak, jak je zveřejnily třetí strany, s uvedením zdroje a data; Portfyl je nevytváří, neupravuje ani nehodnotí; nejde o investiční doporučení ani o doporučení Portfylu.“
Čl. 14.3: „Jednáte-li jako podnikatel, je naše celková odpovědnost za škodu omezena částkou, kterou jste nám zaplatili za posledních 12 měsíců, nejméně však [částka nedoplněna]. Jste-li spotřebitel, odpovídáme v rozsahu stanoveném zákonem a toto omezení se na vás nevztahuje.“
Čl. 14.4: „Žádné ustanovení těchto podmínek nevylučuje ani neomezuje odpovědnost za škodu způsobenou úmyslně nebo z hrubé nedbalosti, odpovědnost za újmu na přirozených právech člověka (§ 2898 OZ) ani zákonná práva spotřebitele.“
Čl. 11.2: „Po dobu trvání smlouvy vám Provozovatel uděluje nevýhradní, nepřenositelnou a nepodlicencovatelnou licenci k užívání Služby pro vaši vlastní potřebu … Licence zaniká spolu se smlouvou. Zákonná oprávnění uživatele (např. podle § 66 autorského zákona) nejsou dotčena.“
Čl. 17.1: „Veškerou komunikaci, včetně kontaktního místa podle nařízení (EU) 2022/2065 (Akt o digitálních službách), vyřizujeme na support@portfyl.com v češtině nebo angličtině.“
Čl. 17.2: „Smlouva se řídí českým právem. Jste-li spotřebitel s bydlištěm v jiném státě EU, nepřicházíte o ochranu, kterou vám poskytují kogentní předpisy vašeho státu.“
Čl. 17.3: „Smlouva se uzavírá v českém nebo anglickém jazyce podle vaší volby. Pro spotřebitele z České republiky je závazná česká verze; v ostatních případech rozhoduje verze, kterou jste při registraci přijali. Aplikace je přeložena i do dalších jazyků, podmínky však existují jen česky a anglicky.“

OTÁZKY
10.1 Je zobrazení hodnocení analytiků a cílových cen třetích stran (se zdrojem a datem) šířením investičního doporučení podle čl. 3 odst. 1 bodů 34 a 35 a čl. 20 nařízení (EU) č. 596/2014 (MAR) a nařízení v přenesené pravomoci (EU) 2016/958? Jaké povinnosti bychom měli a stačí naše zřeknutí odpovědnosti? Je bezpečnější hodnocení skrýt?
10.2 Je „férová cena“ spočítaná naší metodikou (průměrné P/E za 5 let, stejná pro všechny) investičním doporučením (MAR) nebo investičním poradenstvím podle § 4 odst. 2 písm. e) zákona č. 256/2004 Sb. a MiFID II (osobní doporučení podle čl. 9 nařízení 2017/565)? Jaké znění a design snižují riziko? Hrozí i klamavá praktika podle směrnice 2005/29/ES?
10.3 Jsme poskytovatelem hostingové služby podle čl. 3 písm. g) bod iii) a čl. 6 nařízení (EU) 2022/2065 (DSA), když ukládáme jen vlastní data a poznámky uživatele, které se nezveřejňují? Jaké povinnosti z toho plynou mikropodniku (čl. 11, 12, 16, 17, výjimka čl. 19)?
10.4 Odpovědnost: je strop v čl. 14.3 pro podnikatele platný (§ 1796, § 2898 OZ) a jakou minimální částku doporučuješ? Smíme spotřebitelům odpovědnost nějak omezit (§ 1814 OZ, příloha bod 1 písm. b) směrnice 93/13/EHS)? Je čl. 14.4 úplný?
10.5 Je licenční ujednání v čl. 11.2 správně formulováno podle § 2358 a násl. OZ a § 66 autorského zákona, nebo jde spíš o smlouvu o poskytování digitální služby a licence je zbytečná?
10.6 Jsou ujednání o rozhodném právu (čl. 17.2; čl. 6 odst. 2 nařízení Řím I, C-191/15 Verein für Konsumenteninformation v Amazon) a o jazykových verzích (čl. 17.3) platná a transparentní? Je přípustné nabízet aplikaci v 9 jazycích, když podmínky jsou jen česky a anglicky (spotřebitelé v Německu, Polsku apod.)?
10.7 Spojené království: co musíme doplnit pro spotřebitele v UK (UK GDPR a zástupce podle čl. 27, Consumer Contracts Regulations 2013, Digital Markets, Competition and Consumers Act 2024 a jeho pravidla pro předplatné, FCA a finanční propagace)? USA: hlavní rizika (zákony států o automatickém obnovení, např. Kalifornie, pravidlo FTC „click to cancel“ a jeho aktuální stav, zákony států o ochraně soukromí, SEC a investiční poradenství). Doporučuješ spustit nejdřív jen EU a ostatní země přidat později? Stačí stručný přehled s odkazy na předpisy.

POŽADOVANÝ TVAR ODPOVĚDI
- U každé otázky nejdřív krátká odpověď jednou větou (ano / ne / záleží na …).
- Potom odůvodnění s přesnými ustanoveními a judikaturou SDEU, NS, NSS a ÚS a se stanovisky ČNB, ESMA, ČOI, Komise nebo jiných úřadů, které k tomu existují, vždy se spisovou značkou nebo číslem. Nevymýšlej citace: co nenajdeš, označ „nenalezeno“.
- Míra rizika (nízké / střední / vysoké) a co konkrétně hrozí.
- Doporučené znění v češtině tam, kde náš text nestačí, ve tvaru „nahradit … za …“.
- Co zůstává nejisté a musí ověřit advokát, ČNB nebo jiný úřad.
Stav práva k prosinci 2026; upozorni na změny účinné v roce 2027. Odpovídej česky a podle čísel otázek.
```

> Oprava 2026-12-19 k otázce 10.2 (odeslaný text výše se nemění): „férová cena“
> z průměrného P/E za 5 let se v aplikaci nezobrazuje. Server ji počítá ze
> současného P/E a mediánu sektoru (`backend/routers/market.py`,
> `_build_valuation`), frontend ji nevykresluje a v cloudu ji server přestane
> posílat (úloha T4.2). Odpověď 10.2 posuzuje hypotetickou funkci.

## Related

- [[poznamky-pro-pravnika]]
- [[Portfyl]]
