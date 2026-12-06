# 03 – Identifikace provozovatele, DSA, Impressum, jazyk podmínek (ověření faktů)

Stav k 2026-12-06. **Nejde o právní poradenství.** Ověřeno v primárních zdrojích tam, kde je u tvrzení
uvedena URL nebo `soubor:řádek`. Co jsem v primárním zdroji neviděl, je označeno **NEJISTÉ**.
O provozovateli píšu jen jako o „údajích provozovatele“; žádné osobní údaje do zprávy nekopíruji.

Kdo je provozovatel (z `docs/legal/poznamky-pro-pravnika.md:19-25, 273-279` a `docs/legal/podminky-uzivani-cs.md:16-21`):
**fyzická osoba podnikající podle živnostenského zákona (OSVČ)**, má IČO a místo podnikání, kontakt je
support@portfyl.com. Chybí: stav plátce DPH / DIČ (`poznamky:275-276`, `podminky-cs:19`), telefon
(`podminky-cs:21`), název a sídlo subjektu Stripe/Link (`podminky-cs:191`). Žádná obchodní firma
(OSVČ jedná vlastním jménem, § 422 OZ) a žádný zápis v obchodním rejstříku.

Staženo lokálně (jen ke čtení) do
`C:\Users\tomzo\AppData\Local\Temp\claude\s\721679134089\scratchpad\legal-verify\src\`
(`oz.txt`, `z634.txt`, `z480.txt`, `z455.txt`, `32022R2065.txt`, `32011L0083.txt`, `dir2000.txt`, `31993L0013.txt`, `cj649.txt`, `ddg*.txt`).

## 0. Stručné verdikty

| Položka | Verdikt | Jádro |
|---|---|---|
| **D1** zápatí/úvodní stránka bez identifikace | **POTVRZENO** (fakt i české právo); „Impressum podle § 5 DDG“ **NEJISTÉ, spíše není formální povinnost** | Zápatí = „© Portfyl“ + e-mail (`LandingFooter.jsx:36,64`). § 435 odst. 1 OZ žádá jméno a sídlo ve veřejně zpřístupněných informacích na dálku. § 5 DDG se na českého poskytovatele podle § 3 DDG a čl. 3 směrnice 2000/31 nevztahuje; věcně ale stejné údaje požaduje spotřebitelské právo. |
| **PU-04** nedoplněné povinné údaje | **ČÁSTEČNĚ POTVRZENO** | DIČ, subjekt Link, rejstřík = otevřené; **telefon NENÍ bezpodmínečná povinnost** (C-649/17), ale musí být jiný účinný kontakt. Odkaz na „zák. 480/2004“ jako provedení čl. 5 směrnice je **VYVRÁCEN** (§ 5 tam je odpovědnost hostingu). |
| **PU-12** blokace účtu, DSA čl. 14, 17 | **POTVRZENO s upřesněním; použitelnost DSA NEJISTÁ** | Čl. 19 DSA vyjímá mikro/malé jen oddíl 3 (online platformy); čl. 14, 16, 17 velikost nerozlišují. Zda je Portfyl „hosting“, je otevřené. Čl. 17 se týká jen omezení z důvodu **obsahu**, ne každé blokace. PU-12 nezmiňuje čl. 16 (mechanismus oznamování). |
| **PU-18** jazyk podmínek | **ČÁSTEČNĚ POTVRZENO / NEJISTÉ** | Obecná povinnost mít podmínky ve všech 9 jazycích **neexistuje** (**VYVRÁCENO**). Čeština je povinná pro vybrané informace českým spotřebitelům. Riziko u spotřebitelů z jiných států (čl. 6 odst. 7 směrnice 2011/83, čl. 5 směrnice 93/13) zůstává **NEJISTÉ**. |

## 1. Identifikace podnikatele: co přesně říká zákon

### 1.1 § 435 OZ (zákon 89/2012 Sb.) – znění ověřeno
Zdroj: https://www.zakonyprolidi.cz/cs/2012-89 (stažený text „Aktuální znění 01.01.2026 – 31.12.2026“, § 435 = `oz.txt:1531-1536`).

> (1) Každý podnikatel musí uvádět na obchodních listinách a v rámci informací zpřístupňovaných veřejnosti
> prostřednictvím dálkového přístupu své **jméno a sídlo**. Podnikatel zapsaný v obchodním rejstříku uvede na
> obchodní listině též údaj o tomto zápisu včetně oddílu a vložky; podnikatel zapsaný v jiném veřejném rejstříku
> uvede údaj o svém zápisu do tohoto rejstříku; podnikatel nezapsaný ve veřejném rejstříku uvede **údaj o svém
> zápisu do jiné evidence**. Byl-li podnikateli přidělen **identifikující údaj, uvede i ten**.

Co z toho plyne pro OSVČ bez obchodní firmy:
- **jméno** (= vlastní jméno a příjmení, § 422 OZ: podnikatel bez obchodní firmy jedná pod vlastním jménem; dodatky nesmí být klamavé),
- **sídlo** (u OSVČ místo podnikání; § 31 odst. 2 živnostenského zákona 455/1991 výslovně počítá s tím, že sídlo se může lišit od bydliště),
- **IČO** (identifikující údaj),
- **údaj o zápisu do jiné evidence** = zápis v živnostenském rejstříku (ten není „veřejný rejstřík“ ve smyslu OZ, je to informační systém veřejné správy, § 60 odst. 1 zák. 455/1991).

Přesnost: gramaticky věta o jméně a sídle výslovně zahrnuje „informace zpřístupňované veřejnosti prostřednictvím dálkového přístupu“, kdežto věta o rejstříku mluví o „obchodní listině“. Že má být údaj o zápisu **i na webu**, plyne spíše z čl. 5 odst. 1 písm. d) směrnice 2000/31 (viz 1.4) než z doslovného znění § 435. **NEJISTÉ**, doporučuji uvést vždy.

Poznámka k soukromí (informativně, **NEJISTÉ** jak se to zobrazuje veřejně): do živnostenského rejstříku se u fyzické osoby zapisuje i adresa bydliště (§ 60 odst. 2 písm. a) bod 1 zák. 455/1991). Pokud provozovatel nechce na webu uvádět bydliště, musí mít **jiné skutečné místo podnikání** (sídlo ≠ bydliště je v § 31 odst. 2 zák. 455/1991 předpokládáno).

### 1.2 § 1811 a § 1820 OZ – znění ověřeno (`oz.txt:5944-5962, 6005-6030`)

**Oprava citace v README (téma 1, řádek 40):** „§ 1820 odst. 1 písm. a)–c)“ není správně jako citace identifikace. Podle skutečného znění:

| Písm. § 1820 odst. 1 | Obsah |
|---|---|
| a) | hlavní vlastnosti zboží nebo služby (**ne** identifikace) |
| **b)** | **údaje o své totožnosti** |
| **c)** | **adresu sídla, telefonní číslo a adresu pro doručování elektronické pošty, případně i údaje o jiném prostředku on-line komunikace** určeném k rychlé a účinné komunikaci, který umožňuje uchovat komunikaci v textové podobě (včetně data a času) |
| d) | adresa provozovny, liší-li se od sídla |
| e) | celková cena; u smlouvy na dobu neurčitou i cena za zúčtovací období (měsíc), je-li neměnná |
| o), p) | doba trvání závazku a podmínky ukončení, automatické prodloužení; nejkratší doba povinností |
| s) | existence a podmínky mimosoudního řešení sporů, vč. údaje, zda se lze obrátit na orgán dohledu |

§ 1820 platí pro distanční smlouvy (použití prostředku komunikace na dálku). Údaje se sdělí „v dostatečném předstihu“ před uzavřením smlouvy nebo před závaznou nabídkou. Má-li prostředek komunikace omezený prostor, musí spotřebitel před uzavřením smlouvy dostat alespoň údaje podle písm. a), b), e), i), o) (§ 1824 odst. 2); zbytek (vč. adresy a e-mailu) „vhodným způsobem“ (§ 1824 odst. 1). Totožnost (písm. b) je tedy vždy před objednávkou.

§ 1811 odst. 1: „Veškerá sdělení vůči spotřebiteli musí podnikatel učinit jasně a srozumitelně v jazyce, ve kterém se uzavírá smlouva.“ (relevantní pro oddíl 4).

**Telefon:** české znění § 1820 odst. 1 písm. c) uvádí „telefonní číslo“ bezpodmínečně. Směrnice 2011/83 čl. 6 odst. 1 písm. c) říká „telephone number, fax number and e-mail address, **where available**“ a čl. 4 zakazuje odlišnou vnitrostátní úpravu (plná harmonizace). SDEU **C-649/17** (10. 7. 2019) rozhodl, že vnitrostátní předpis ukládající uvést telefon za všech okolností je **neslučitelný** se směrnicí, obchodník nemusí zřizovat telefonní linku ani e-mail, ale musí nabídnout prostředek přímé a účinné komunikace (může jít i o webový formulář s písemnou odpovědí nebo zpětné volání). Zdroj: výrok a body 51–53, https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62017CJ0649 (ověřeno přes Publications Office: `cj649.txt`); text čl. 4 a 6 směrnice 2011/83: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011L0083 (`32011L0083.txt`). Jak české soudy použijí unijně konformní výklad § 1820 odst. 1 písm. c), jsem neověřoval: **NEJISTÉ** (rozumný postup: neslibovat telefon, ale nabídnout formulář a e-mail).

### 1.3 § 5a zákona 634/1992 Sb. (ochrana spotřebitele) – znění ověřeno
Zdroj: https://www.zakonyprolidi.cz/cs/1992-634 („Aktuální znění 20.08.2025 – 31.12.2026“; § 5a = `z634.txt:173-185`).

§ 5a odst. 3: „Nejsou-li patrné ze souvislosti, považují se v případě **nabídky ke koupi** za podstatné tyto informace: a) hlavní znaky …, **b) adresa a totožnost prodávajícího** nebo osoby, která jedná jeho jménem nebo na jeho účet, c) cena včetně daní …, d) platební podmínky …, e) právo na odstoupení …“. Pozor: jde o **klamavé opomenutí u nabídky ke koupi**, tj. ceník / pokladna. Pro samotnou úvodní stránku bez ceny je přímým základem spíš § 435 OZ. U Portfylu (Link jako prodávající) je „prodávající“ otevřená otázka (PU-02), proto musí ceník/pokladna ukazovat prodávajícího, ne jen provozovatele.

### 1.4 Zákon 480/2004 Sb. § 5 – dřívější pochybnost je **opodstatněná**
Zdroj: https://www.zakonyprolidi.cz/cs/2004-480 (`z480.txt`, na stránce je záhlaví „Aktuální znění 23.03.2023 (verze 12)“, ale obsahuje i § 10a o dozoru podle DSA; stáří záhlaví tedy neberu jako důkaz neaktuálnosti, **NEJISTÉ**).

- § 5 **existuje**, ale jmenuje se „Odpovědnost poskytovatele služby za ukládání obsahu informací poskytovaných uživatelem“ (hosting liability, provedení čl. 14 směrnice 2000/31). Je tam odpovědnost za uložený obsah, **žádná identifikace poskytovatele**.
- Ve všech §§ zákona jsem nenašel povinnost uvést jméno, IČO, sídlo ani zápis do rejstříku na webu (jediné související: § 7 odst. 4 písm. b) zakazuje obchodní e-mail utajující totožnost odesílatele).
- Odkaz v `01-podminky.md:115` („české provedení v zák. 480/2004 třeba dohledat“) a v `05-marketing.md:91` je proto potřeba opravit: **identifikační povinnost čl. 5 směrnice 2000/31 není v zák. 480/2004**. Kde přesně je provedena, jsem v primárním zdroji nenašel; nejpravděpodobnější je § 435 OZ (formulace „informace zpřístupňované veřejnosti prostřednictvím dálkového přístupu“ odpovídá čl. 5) – **NEJISTÉ**, jde o můj závěr, ne o citaci důvodové zprávy.

Čl. 5 odst. 1 směrnice 2000/31 (ověřeno, `dir2000.txt:146-175`; konsolidované znění z Publications Office, https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02000L0031-20240217): poskytovatel musí zpřístupnit „easily, directly and permanently“ (snadno, přímo a trvale) alespoň: a) jméno, b) zeměpisnou adresu usazení, c) údaje umožňující rychlý a přímý kontakt **včetně e-mailu**, d) je-li zapsán v obchodním či podobném rejstříku, rejstřík a číslo zápisu, e) orgán dohledu u činností vyžadujících povolení, f) regulované profese, g) DIČ pro činnost podléhající DPH. Odst. 2: ceny uvádět jasně, vč. informace o dani.

### 1.5 Živnostenský zákon 455/1991 § 31
Zdroj: https://www.zakonyprolidi.cz/cs/1991-455 („Aktuální znění 01.01.2026 – 31.12.2026“; § 31 = `z455.txt:362-373`).
§ 31 odst. 2 ukládá viditelně označit **objekt** (budovu) se sídlem obchodní firmou/jménem a IČO. § 17 odst. 7 pak označení **provozovny** (`z455.txt:279`). Jde o **fyzické označení objektu**, ne o web. Pro web živnostenský zákon **žádnou** povinnost neukládá. (Samostatně: provozovatel musí mít oprávnění, poznámky bod 6 – mimo tuto zprávu.)

### 1.6 Seznam konkrétních položek (OSVČ, web, bez telefonu)

| Položka | Základ | Povinnost |
|---|---|---|
| jméno a příjmení | § 435(1), § 422 OZ; čl. 5(1)(a) | ANO |
| sídlo / místo podnikání (adresa) | § 435(1), § 1820(1)(c) OZ; čl. 5(1)(b) | ANO |
| IČO | § 435(1) věta poslední | ANO |
| zápis v živnostenském rejstříku (+ úřad, který ho vede) | § 435(1); čl. 5(1)(d) | ANO (gramatika § 435 NEJISTÁ, čl. 5 ano) |
| e-mail | § 1820(1)(c); čl. 5(1)(c) | ANO |
| další prostředek rychlé komunikace (formulář, odpověď do N dnů) | čl. 6(1)(c) + C-649/17; § 1820(1)(c) „jiný prostředek“; čl. 12 DSA | ANO, pokud není telefon |
| telefon | § 1820(1)(c) vs. čl. 6(1)(c) „where available“ | jen je-li k dispozici (NEJISTÉ domácí použití) |
| DIČ / stav plátce | čl. 5(1)(g); § 435 „identifikující údaj“ | NEJISTÉ; uvést, je-li přiděleno |
| orgán dohledu | čl. 5(1)(e) | NE (volná živnost; ověřit, že není koncese) |
| prodávající a jeho sídlo u plateb | § 1820(1)(b),(c), § 5a(3)(b) | ANO v ceníku a pokladně, pokud je prodávajícím Link (PU-02) |

## 2. DSA (nařízení 2022/2065)

Text: Publications Office, https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065 (`32022R2065.txt`).

**Kontaktní místa.**
- Čl. 11: určit **jediné kontaktní místo** pro orgány, zveřejnit informace a uvést jazyky; ty musí zahrnovat „a language broadly understood by the largest possible number of Union citizens“ a **alespoň jeden úřední jazyk státu hlavní usedlosti** (čl. 11 odst. 3) → čeština + angličtina (shoduje se s `podminky-cs:511-513`).
- Čl. 12: jediné kontaktní místo pro příjemce, „directly and rapidly, by electronic means … including by allowing recipients … to choose the means of communication, which shall not solely rely on automated tools“. Veřejně zpřístupnit. E-mail s lidskou odpovědí je asi dostačující, nabídka dvou cest je bezpečnější (**NEJISTÉ**, žádný výklad Komise jsem nečetl).
- Obě povinnosti platí pro **všechny** poskytovatele zprostředkovatelských služeb bez ohledu na velikost; kontaktní údaje mají být „easily accessible“ – tedy ne jen uvnitř podmínek, ale i v bloku „Provozovatel“ v zápatí.

**Je Portfyl „hosting“?** Čl. 3 písm. g) bod iii): hosting = „the storage of information provided by, and at the request of, a recipient of the service“. Portfyl ukládá importované transakce, poznámky, sledované tituly na žádost uživatele; to doslovnému znění vyhovuje. Argumenty proti: čl. 2 odst. 2 vylučuje služby, které nejsou zprostředkovatelské; Portfyl je hlavně analytický nástroj nad vlastními daty uživatele, nic se nezveřejňuje (kartu „Rok v číslech“ kreslí prohlížeč a nic se nenahrává, `frontend/src/components/share/ShareYearCard.jsx:36-37`), sdílení pracovního prostoru se nenabízí (`podminky-cs:88-90`). Online platformou (čl. 3 písm. i) = hosting + šíření veřejnosti) Portfyl **není**. Recitál k definici online platformy: cloud a web-hosting jako infrastruktura samy o sobě nejsou „šířením veřejnosti“ (`32022R2065.txt:47`). Sekundární zdroj (advokátní kancelář Heuking, https://www.heuking.de/en/news-events/newsletter-articles/detail/eu-digital-law-what-legal-obligations-will-providers-of-saas-software-as-a-service-services-face-in-the-future.html) tvrdí, že řada SaaS s úložištěm spadá do hostingu bez výjimky podle velikosti. Autoritativní výklad Komise ani judikaturu k čistému SaaS jsem nenašel. **Závěr: NEJISTÉ; obezřetně počítat s tím, že ano** (náklady minimální, `podminky-cs:511` už DSA kontaktní místo deklaruje a tím se k režimu přihlašuje).

**Které články se na hosting vztahují a velikostní výjimky (ověřeno z textu):**
- Čl. 14 (podmínky): oddíl 1, platí pro všechny zprostředkovatele. Podmínky musí obsahovat informace o omezeních užívání ve vztahu k informacím od příjemců, vč. politik, postupů a nástrojů moderace obsahu (algoritmické i lidské) a pravidel vnitřního vyřizování stížností (čl. 14 odst. 1); informovat o významné změně (odst. 2); jednat „diligent, objective and proportionate“ (odst. 4). Povinnost mít podmínky v úředních jazycích všech států je **jen pro VLOP/VLOSE** (čl. 14 odst. 6), pro Portfyl tedy ne.
- Čl. 15 odst. 2: zprávy o transparentnosti se nevztahují na mikro/malé podniky (OSVČ jím je).
- Čl. 16 (oznamování a opatření): oddíl 2 pro hosting, platí „regardless of their size“ (recitál); **PU-12 ho nezmiňuje**, přitom je u hostingu hlavní povinností: elektronický mechanismus, potvrzení přijetí, oznámení rozhodnutí.
- Čl. 17 (odůvodnění): platí pro omezení uložená z důvodu, že informace od příjemce je **nezákonný obsah nebo v rozporu s podmínkami**; zahrnuje pozastavení nebo ukončení účtu (odst. 1 písm. d), jen pokud jsou známy elektronické kontakty (odst. 2). Obsah odůvodnění odst. 3 písm. a)–f), vč. poučení o opravných prostředcích. **Neplatí pro každé zablokování**: zrušení účtu kvůli neplacení, zneužití zkušebního období, bezpečnosti nebo věku (čl. 15.2 draftu) není omezením „z důvodu obsahu“. U „podstatného porušení čl. 10“ záleží, zda jde o obsah (např. nezákonná poznámka) nebo jednání (scraping, přeprodej) – **NEJISTÉ**.
- Čl. 19: „This Section, with the exception of Article 24(3)“ (oddíl 3 = čl. 19–28, online platformy) se nevztahuje na mikro a malé platformy. **Netýká se čl. 14, 16, 17.** Tvrzení v `01-podminky.md:171` je tedy **správné**. Čl. 20 (vnitřní stížnostní systém) je v oddílu 3, takže ho Portfyl povinen není ani kdyby byl platformou; čl. 14 odst. 1 ale vyžaduje popsat pravidla stížností, pokud je má.
- Dozor v ČR: Český telekomunikační úřad (§ 10a zák. 480/2004, `z480.txt`).

**Závěr k PU-12:** návrh nového textu 15.2 (důvod, možnost napadnout rozhodnutí e-mailem, odpověď do 14 dnů) je rozumný a levný; doporučuji doplnit (a) věty do čl. 10/15 o tom, že Portfyl neprovádí proaktivní kontrolu obsahu a že omezení z důvodu obsahu oznámí s odůvodněním dle čl. 17(3), (b) adresu pro oznámení nezákonného obsahu podle čl. 16 (na stejný e-mail), (c) veřejné vypsání kontaktního místa a jazyků (čl. 11–12) v bloku „Provozovatel“. Příloha směrnice 93/13 bod 1 písm. g) je ověřena (ukončení smlouvy na dobu neurčitou bez přiměřené výpovědní doby, kromě závažných důvodů; `31993L0013.txt:105-106`); draft 15.2 „kromě naléhavých případů vás předem upozorníme“ to z části řeší.

## 3. Německé Impressum (§ 5 DDG)

Zdroj: https://www.gesetze-im-internet.de/ddg/__5.html, `__3.html`, `__1.html`, `__2.html` (`ddg*.txt`).

- § 5 odst. 1 DDG: poskytovatelé „geschäftsmäßige, in der Regel gegen Entgelt angebotene digitale Dienste“ musí „leicht erkennbar und unmittelbar erreichbar“ a „ständig verfügbar“ držet: **jméno a adresu** (u právnických osob i právní formu a zástupce), **údaje pro rychlý elektronický kontakt včetně e-mailu a přímou komunikaci**, orgán dohledu u povolovaných činností, **Handelsregister nebo podobný rejstřík + číslo**, regulované profese, **DIČ (USt-IdNr.) nebo Wirtschafts-Id**, pokud je má, údaje o likvidaci u kapitálových společností.
- Územní působnost: § 1 odst. 1 DDG se věcně vztahuje na všechny „Diensteanbieter“, výslovné územní omezení v § 5 není. Ale **§ 3 DDG (princip země původu)**: odst. 1 – německy usazení poskytovatelé podléhají německému právu i při službách v jiných státech EU; **odst. 2 – volný pohyb digitálních služeb poskytovaných v Německu poskytovateli usazenými v jiném členském státě se neomezuje** (s výhradou odst. 5–7, kde „Interessen der Verbraucher“ může odůvodnit omezení jen proporcionálním opatřením v postupu čl. 3 odst. 4 b) a odst. 5 směrnice 2000/31). Odst. 3 ponechává mimo působnost mj. „Vorschriften für vertragliche Schuldverhältnisse in Bezug auf Verbraucherverträge“ a ochranu osobních údajů.
- Směrnice 2000/31: čl. 3 odst. 1–2 (home-state control, zákaz omezovat volný pohyb z jiného státu) a „koordinovaná oblast“ čl. 2 písm. h) zahrnuje požadavky na „behaviour of the service provider“ a obsah služby vč. reklamy a smluv; výjimka přílohy: „contractual obligations concerning consumer contracts“. (`dir2000.txt:55-97, 98-125, 329-357`.) Informační povinnost čl. 5 je transparentnostní povinnost poskytovatele, spadá tedy do home-state pravidla; předsmluvní informace spotřebiteli (čl. 6 směrnice 2011/83, plně harmonizované) jsou ze smluvní výjimky a platí v obsahu stejně v ČR i v DE.
- **Závěr:** pro **Portfyl usazený v ČR** není § 5 DDG jako německá norma formální povinností (základ: § 3 odst. 2 DDG + čl. 3 směrnice 2000/31; to je můj výklad z textu, ne citace komentáře). **NEJISTÉ v praxi:** v německé praxi se objevují rozsudky, které po zahraničních poskytovatelích mířících na německé spotřebitele požadují německé Impressum (uvádí je jen advokátní blog – https://www.it-recht-kanzlei.de/rechtssicheres-impressum-internationaler-webshop-sprache-anwendbares-recht.html, LG Frankfurt a KG Berlin; rozsudky jsem neotevřel, a článek se týká staršího § 5 TMG). Zda německá landing page (/de) cílí na Německo, je zjevné (němčina). **Doporučení:** protože věcný obsah je podmnožina toho, co česká/unijní úprava (§ 435 OZ, čl. 5 a 6 směrnic) vyžaduje stejně, dát na německou verzi stránku „Impressum“ v němčině se stejnými údaji = nulové náklady a zablokuje spor. Nezaměňovat „Anbieterkennzeichnung“ s ochranou osobních údajů.
- Pozorování: německé zápatí odkazuje na „Nutzungsbedingungen (EN)“, „Datenschutz (EN)“ (`frontend/src/pages/welcomeCopy.js:416`), tj. německý spotřebitel dostane anglické podmínky (viz bod 4).

## 4. Jazyk podmínek

Ověřené základy:
- **§ 1811 odst. 1 OZ** (`oz.txt:5944-5945`): sdělení spotřebiteli „v jazyce, ve kterém se uzavírá smlouva“.
- **§ 11 odst. 1 zák. 634/1992** (`z634.txt:235`): prodávající musí zajistit, aby informace podle § 9 až 10a, 12, 13, § 16 odst. 1 a 3 a § 19 a podle § 1811 odst. 2 písm. b) a **§ 1820 odst. 1 písm. a)** OZ (hlavní vlastnosti zboží/služby), jsou-li poskytovány písemně, byly poskytnuty **v českém jazyce**. Týká se tedy popisu služby a cen pro české spotřebitele, **ne** celých podmínek a ne identifikace.
- **Čl. 5 směrnice 93/13** (`31993L0013.txt:60-61`): písemné podmínky „plain, intelligible language“; při pochybnosti výklad ve prospěch spotřebitele.
- **Čl. 6 odst. 7 směrnice 2011/83** (`32011L0083.txt:~312`): členské státy smějí zavést či zachovat **jazykové požadavky** na smluvní informace, aby je spotřebitel snadno pochopil. Je to **možnost států**, ne jednotné pravidlo; jejich konkrétní jazykové zákony (kromě ČR) jsem neověřoval.
- DSA čl. 14 odst. 6: překlad do všech jazyků jen pro VLOP/VLOSE.

Verdikt: žádný nalezený předpis neukládá mít podmínky v každém jazyce, ve kterém je aplikace přeložena (**9 jazyků vs. CS+EN: nepovinné jako obecné pravidlo**). Pro české spotřebitele je splněno češtinou (čl. 17.3 + CS verze). Rizika:
1. Spotřebitel v jiném státě může mít podle místního práva nárok na místní jazyk (čl. 6 odst. 7) – **NEJISTÉ, neověřeno po státech** (zvlášť pro DE/PL/SK/FR, kam míří překlady).
2. Transparentnost (čl. 5 směrnice 93/13): uživatel aplikace v polštině, který souhlasí s anglickými podmínkami, může tvrdit, že nebyly srozumitelné → výklad proti Portfylu, případně posouzení jako nepoctivé. **NEJISTÉ** (žádný rozsudek k jazyku podmínek jsem neověřil).
3. Klauzule 17.3 „obě verze rovnocenné“ bez pravidla pro rozpor (`podminky-cs:519-520`) je slabá; návrh PU-18 (rozhoduje verze, kterou uživatel přijal) je rozumný.
4. Německá landing page odkazuje na anglické podmínky (viz bod 3).

Praktická cesta (rozhodnutí o produktu): buď podmínky aspoň v jazycích, ve kterých je veřejný web/landing (cs, en, de), nebo u ostatních jazyků před registrací jasně sdělit, že závazné jsou CS/EN, a nabídnout nezávazný překlad. Vždy zajistit jazyk smlouvy podle § 1811 odst. 1.

## 5. Co musí obsahovat zápatí a blok „Provozovatel“ (se zástupnými značkami)

Odkaz „Provozovatel“ (v DE „Impressum“) v zápatí **každé veřejné stránky a aplikace** (čl. 5 směrnice 2000/31: „easily, directly and permanently accessible“; DSA čl. 11/12 „easily accessible“), vede na stránku (např. `/provozovatel`, alias `/impressum`) se stejným textem jako čl. 1 podmínek. Do zápatí samotného minimálně `© [ROK] [JMÉNO OSVČ]` + odkaz a e-mail; úplný blok na stránce:

```
Provozovatel služby Portfyl
[JMÉNO A PŘÍJMENÍ], fyzická osoba podnikající podle živnostenského zákona
Místo podnikání (sídlo): [ULICE ČP, PSČ MĚSTO, Česká republika]
IČO: [IČO]
DIČ: [CZ…]  /  „Neplátce DPH“  /  „Identifikovaná osoba k DPH“   (podle skutečnosti)
Zapsán v živnostenském rejstříku, vede [NÁZEV ŽIVNOSTENSKÉHO ÚŘADU]
E-mail: support@portfyl.com   Kontaktní formulář: [URL]   Telefon: [jen pokud existuje]
Kontaktní místo podle nařízení (EU) 2022/2065 (čl. 11, 12): support@portfyl.com;
  jazyky: čeština, angličtina
Oznámení nezákonného obsahu (čl. 16 DSA): [e-mail / formulář]
Dozor nad ochranou spotřebitele: Česká obchodní inspekce ([ADRESA/ODKAZ])   (pozn.: i § 1820(1)(s) OZ patří spíš do podmínek)
Platby za placené tarify: prodávající [NÁZEV A SÍDLO SUBJEKTU STRIPE/LINK] (viz Ceník/podmínky)   [jen pokud je MoR]
```

Německá varianta „Impressum“ (Angaben gemäß § 5 DDG): Name, Anschrift, E-Mail + zweiter schneller Kontaktweg (Formular), Registereintrag = Gewerberegister (CZ) mit Behörde, USt-IdNr. falls vorhanden. Doporučená jazyková verze: DE.

Další místa:
- **Ceník a pokladna** (nabídka ke koupi): totožnost a adresa prodávajícího (§ 5a(3)(b), § 1820(1)(b),(c) OZ).
- **Čl. 1 podmínek**: stejný text; doplnit DIČ/stav, vypustit telefon, přidat formulář.
- **Zápatí aplikace** (ne jen landing): `LandingFooter.jsx` je jen na veřejných stránkách; ověřit, že identifikace je dostupná i z přihlášené aplikace (neprověřeno, **NEJISTÉ**).
- Adresa: pokud provozovatel nechce zveřejnit bydliště, použít jiné skutečné místo podnikání zapsané v živnostenském rejstříku (viz 1.1).

## 6. Podrobné verdikty

**D1 (`05-marketing.md:22`)**
- „V zápatí a na úvodní stránce chybí identifikace“: **POTVRZENO**. `LandingFooter.jsx:36` = „© {rok} Portfyl“; `:64` = jediný e-mail; `grep` na „Impressum“ v `frontend/src`: nenalezeno; údaje provozovatele jsou jen v `docs/legal/podminky-uzivani-cs.md:16-21` a ta má `[[DOPLNIT]]` (`:19, :21`).
- Právní váha: § 435 OZ se týká „informací zpřístupňovaných veřejnosti prostřednictvím dálkového přístupu“; veřejný web s nabídkou a cenami to splňuje i při uzavřené registraci (**NEJISTÉ**, zda dozor řeší web v uzavřené betě; sankce § 24 zák. 634/1992 jsem neověřoval).
- „Pro německou verzi hrozí povinnost Impressum“: **NEJISTÉ, spíše formálně není** (viz oddíl 3); věcná potřeba stejných údajů zůstává.
- Otázka 4 v `05-marketing.md:76`: „Je odkaz na podmínky dostatečný?“ – směrnice požaduje „easily, directly and permanently accessible“ a § 5a(3)(b) „adresa a totožnost“ u nabídky. Odkaz na podmínky nestačí, pokud podmínky samy mají `[[DOPLNIT]]`; až jsou údaje doplněny, je přijatelné mít blok na stránce přímo z zápatí (ne schovaný v čl. 1 dlouhých podmínek). Nutnost zápisu do živnostenského rejstříku: ANO (§ 435, čl. 5(1)(d)). Status plátce DPH: DIČ/stav uvést (**NEJISTÉ**, viz 1.6).

**PU-04 (`01-podminky.md:112-117`)** – viz tabulka 0 a oddíl 1.
- Opravy: (1) § 435 OZ doplnit jako hlavní základ; (2) § 1820 odst. 1 písm. a) není identifikace; (3) zákon 480/2004 identifikační povinnost nemá; (4) telefon není povinný (C-649/17), ale návrh „kontaktní formulář“ je správný; (5) „Dozor … ČOI“ v návrhu je dobrý nápad, ale patří k § 1820(1)(s).
- Případ OSVČ: u fyzické osoby se IČO uvádí jako identifikující údaj; návrh „DIČ: CZ[[…]] / nejsem plátcem DPH“ je správný směr; správná formulace závisí na tom, zda je provozovatel jen identifikovanou osobou k DPH (poznámky:220-224) – **NEJISTÉ**, daňový poradce.

**PU-12 (`01-podminky.md:168-174`)** – viz oddíl 2 a tabulka 0.

**PU-18 (`01-podminky.md:221-226`)** – viz oddíl 4. Citace `čl. 6 odst. 7 směrnice 2011/83` a `§ 1811 odst. 1 OZ` jsou správné (ověřeno); čl. 5 směrnice 93/13 také; příloha 93/13 bod 1 písm. g) ověřena.

## 7. Co jsem nemohl ověřit
- Česká transpozice čl. 5 směrnice 2000/31 (kde přesně): nenalezeno; § 435 OZ je domněnka.
- Zda se § 31 odst. 2 / § 17 odst. 7 zák. 455/1991 aplikují na web: dle textu ne (jen objekt/provozovna), české výklady jsem nehledal.
- Rozsudky německých soudů k Impressum zahraničních poskytovatelů (jen sekundární zdroj).
- Jazykové požadavky konkrétních členských států (čl. 6 odst. 7).
- Autoritativní výklad, zda je SaaS bez veřejného sdílení „hosting“ podle DSA.
- Sankce za nesplnění § 435 OZ / § 5a zák. 634/1992.
- BGH „dva kliky“ k dostupnosti Impressum (znám jen z paměti, neověřeno).

## Zdroje (URL)
- https://www.zakonyprolidi.cz/cs/2012-89 (§ 422, 435, 1811, 1820, 1824)
- https://www.zakonyprolidi.cz/cs/1992-634 (§ 5a, § 11)
- https://www.zakonyprolidi.cz/cs/2004-480 (§ 5, § 7, § 10a)
- https://www.zakonyprolidi.cz/cs/1991-455 (§ 5, § 17, § 31, § 60)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065 (čl. 2, 3, 11, 12, 14–17, 19)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02000L0031-20240217 (čl. 2 h, 3, 5, příloha)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011L0083 (čl. 4, 6)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:31993L0013 (čl. 5, příloha 1 g)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62017CJ0649 (C-649/17)
- https://www.gesetze-im-internet.de/ddg/__5.html, `__3.html`, `__2.html`, `__1.html`
- sekundární: https://www.heuking.de/en/news-events/newsletter-articles/detail/eu-digital-law-what-legal-obligations-will-providers-of-saas-software-as-a-service-services-face-in-the-future.html ; https://www.it-recht-kanzlei.de/rechtssicheres-impressum-internationaler-webshop-sprache-anwendbares-recht.html
- (EUR-Lex přímo blokuje automatizovaný přístup; texty jsem stáhl z Publications Office `publications.europa.eu/resource/celex/<CELEX>`, jde o stejná znění v OJ; konsolidace po novelách se u 2011/83 nemusí shodovat, u čl. 4 a 6(1)(c),(7) to nic nemění.)
