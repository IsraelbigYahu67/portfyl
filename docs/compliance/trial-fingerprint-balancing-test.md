# Otisky proti zneužití zkušebního období: test vyváženosti oprávněného zájmu

Stav: 2026-12-19 (revize 3; revize 2 z 2026-12-06, první verze 2026-11-24, psaná technickou
stranou z kódu `backend/trials.py`, tabulky `trial_identities`, `trial_ip_marks`,
`trial_broker_marks`). Revize 3 zapracovává odpověď DirectCase.ai č. 5 (nástroj čerpá z
českých a unijních zdrojů, **není to stanovisko advokáta**).
Vnitřní doklad o odpovědnosti správce (čl. 5 odst. 2, čl. 6 odst. 1 písm. f) GDPR, bod
odůvodnění 47), **ne právní poradenství**; český právník by ho měl potvrdit (otázka 8 v
[../legal/poznamky-pro-pravnika.md](../legal/poznamky-pro-pravnika.md)). Stav závěru:
**předběžný**, dokud nejsou doplněny náklad zkušebního období a počty `trial.withheld`
(oddíl 1.2) a dokud právník nepotvrdí oddíl 4b.

Struktura sleduje tři kumulativní podmínky z Pokynů EDPB 1/2024 (verze 2.0, přijata
10. 11. 2026): 1. oprávněný zájem, 2. nezbytnost, 3. vážení. K prevenci podvodů pokyny
(body 100 až 104) žádají, aby bylo zpracování „přísně nezbytné“, aby správce konkrétně
pojmenoval, jaké zneužití brání a jakými údaji, a aby retenci hlídal čl. 5 odst. 1 písm. e).

Značení: **OVĚŘIT** = chybí data nebo jistota, `[[ROZHODNOUT: …]]` = rozhodnutí vlastníka,
`[[DOPLNIT: …]]` = údaj zná jen vlastník.

## 1. Krok 1: oprávněný zájem

### 1.1 Účel

Každý nový cloudový workspace dostane 10denní zkušební období Pro bez karty. Účel je
poskytnout **jedno zkušební období na osobu**, aby šlo bezplatné období donekonečna
neopakovat novými účty. Zpracování slouží ještě druhému účelu: kontrole zneužití
doporučovacího programu (doporučení sebe sama, duplicitní účty), který tytéž otisky znovu
používá (oddíl 4a).

### 1.2 Proč je zájem skutečný a konkrétní

Správce je podnikatel, jehož jediným příjmem jsou placené plány (Investor 5,99 EUR, Pro
9,99 EUR měsíčně). Opakovatelné zkušební období by plány znehodnotilo. EDPB požaduje zájem
přítomný a skutečný, ne hypotetický. Doklady, které dnes existují:

| Doklad | Co ukazuje | Stav |
|---|---|---|
| Zkušební období Pro odemyká synchronizaci s brokery (API volání, fronta Cloud Tasks pro doplnění historie), vyšší využití tržních dat a vyšší limity | Každé zneužité období stojí skutečné prostředky | `[[DOPLNIT: odhad nákladu jednoho zkušebního období v EUR]]` **OVĚŘIT** |
| Období je bez karty a bez poplatku, nový e-mail je zdarma | Zneužití nic nestojí. Proto kód kanonizuje e-mail (malá písmena, bez `+tagu`, Gmail bez teček, `googlemail.com`) a drží seznam jednorázových domén; bez toho by šlo období opakovat stovkou aliasů jedné schránky | doloženo kódem (`trials.py`) |
| Doporučovací program přidává peněžní pobídku (měsíc Pro za pozvaného platícího) | Zvyšuje motivaci vytvářet duplicitní účty | program je vypnutý, doloženo návrhem |
| Počet skutečných pokusů o zneužití | **Žádná data nemáme.** Zkušební období běží od 2026-11-19, výsledek hlídání zapisuje audit událost `trial.withheld` s kódem důvodu | **OVĚŘIT**: provozovatel spočítá události `trial.withheld` podle důvodu (`audit_logs`, `action = 'trial.withheld'`) a počet vloží sem: `[[DOPLNIT: počet za období, podíl z registrací]]` |
| Obecné údaje o zneužívání bezplatných zkušebních verzí v odvětví | Žádné jsem nedohledal | **OVĚŘIT** (zdroj nebo odstranit argument) |

DirectCase.ai (odpověď 5.2 a) potvrdil čl. 6 odst. 1 písm. f) GDPR jako jediný použitelný
základ pro uchování otisků po smazání účtu (plnění smlouvy po jejím zániku neobstojí, souhlas
není pro kontrolu zneužití realistický) a upozornil na stejnou slabinu: chybí kvantifikace.
Je třeba doplnit odhad nákladu jednoho zkušebního období v EUR, odstranit nepodložené obecné
tvrzení o odvětví a po spuštění doplnit počty z `audit_logs` (`trial.withheld`).

Hodnocení kroku 1: zájem je zákonný a konkrétně formulovaný (jedna zkouška na osobu),
skutečná hrozba je technicky odůvodněná, ale **bez čísel o zneužití**. Dokud je nebude, je
tvrzení „přítomný a skutečný“ doložené jen slabě. Po doplnění počtů z auditu znovu zhodnotit.

## 2. Co se zpracovává

Klíčované otisky (HMAC-SHA256, tajný klíč v Secret Manageru, nikdy syrová hodnota):

| Otisk | Čeho | Tabulka | Uchování |
|---|---|---|---|
| e-mail | kanonický e-mail (malá písmena, bez `+tagu`, Gmail bez teček) | `trial_identities` | 90 dní od přiznání (rozhodnuto 2026-12-06, v kódu) |
| síť | IP klienta (IPv4 celá adresa, IPv6 zkrácená na /64) | `trial_ip_marks` | 30 dní; z jedné IP se za 30 dní přizná nejvýše **5 období (6. se nepřizná)**, v kódu (`IP_TRIAL_LIMIT`, `IP_WINDOW`; dříve 3) |
| broker | číslo účtu u brokera, nebo identifikátory 5 nejstarších importovaných transakcí (k ukončení období se musí shodovat 3 z 5) | `trial_broker_marks` | 90 dní od prvního zaznamenání (rozhodnuto 2026-12-06, v kódu) |

Související hodnota (v kódu): **neověřená registrace se maže po 14 dnech**
(dříve 30; účel je jen dokončit registraci, čl. 6 odst. 1 písm. b) GDPR; odpověď 5.6 označila
30 dní za horní hranici a doporučila 7 až 14 dní). Úklid neověřených účtů ve Firebase se
musí před veřejným spuštěním skutečně zapnout a ověřit.

Otisky přežívají smazání účtu záměrně. **Jsou to pseudonymizované osobní údaje, nikoli
anonymní**: správce drží klíč a z hodnoty, kterou mu někdo dodá, dokáže otisk přepočítat
(oddíl 5a). Kontrola jednorázových domén při registraci nic neukládá.

## 3. Krok 2: nezbytnost a zvažované alternativy

Otisk e-mailu je nejmenší možný prostředek, který opakování pozná: nesbírá jméno, adresu ani
doklad, hodnoty se neukládají a klíč je oddělen od databáze. Zvažoval jsem tyto alternativy:

| Alternativa | Účinnost | Proč ji nepoužívám |
|---|---|---|
| **Platební karta při registraci** | vysoká | Odporuje slibu „bez karty“, odradí poctivé uživatele, vyžaduje další údaje (karta, případně její otisk) a zapojení Stripe před jakoukoli platbou. Je invazivnější a obchodně horší než hash e-mailu |
| **Ověření telefonního čísla (SMS)** | střední (virtuální čísla jsou levná) | Sbírá další a výrazně identifikující údaj, vyžaduje nového zpracovatele SMS a případná předání do třetích zemí, stojí peníze za každou zprávu a vylučuje část uživatelů |
| **Žádné zkušební období** | zcela odstraní zpracování | Nejméně invazivní, ale ruší hlavní způsob, jak si investor před platbou vyzkouší synchronizaci s brokerem. Plán Free zůstává trvale dostupný. Zůstává záložním řešením, pokud by vážení dopadlo proti zpracování |
| **Jen otisk e-mailu** (bez IP a brokera) | nízká | Nová schránka je zdarma, takže kdo chce, období zopakuje. Samotný e-mail nestačí, proto je přidána IP (slabá, 30 dní, 5 období) a broker (stejný účet u brokera je stejná osoba i s novou schránkou) |
| **Pouze ověřený e-mail a Turnstile** | nízká | Už se používá, ale zastaví skripty, ne člověka s novou schránkou |
| **Ruční posouzení každé registrace** | vysoká | Pro jediného provozovatele neudržitelné a vyžaduje čtení více údajů o člověku |
| **Kratší retence** (90 dní místo 365) | stále použitelná | Slabší ochrana jen proti opakování po více než 90 dnech. **Zvoleno** (oddíl 6, rozhodnutí 2026-12-06) |

### 3.1 Otisky historie transakcí a účtu u brokera: samostatné zdůvodnění

Tyto otisky jsou nejcitlivější, protože se tvoří z finančních dat. Je nutné samostatně
zdůvodnit, proč nestačí e-mail: stejný účet u brokera nebo stejná historie je spolehlivější
důkaz „stejné osoby“ než e-mail, který lze vytvořit bez omezení. Opatření, která zpracování
zužují:

- otisk se tvoří jen u workspace s **aktivním zkušebním obdobím** a po skutečném importu
  nebo připojení brokera;
- demo účty (T212 demo, IBKR paper) se přeskakují;
- ukládá se jen HMAC čísla účtu, nebo HMAC klíčů 5 nejstarších transakcí (zdroj, proud,
  ID události), ne obsah transakcí; k ukončení období se musí shodovat 3 z 5;
- kontrola běží v savepointu, takže nikdy neshodí import.

`[[ROZHODNOUT: ponechat otisky historie transakcí vedle otisku čísla účtu, nebo je zrušit a
nechat jen číslo účtu (méně invazivní, ale nepokryje import CSV bez čísla účtu)]]`. Doporučení:
ponechat, ale se stejnou kratší retencí jako e-mail a dokumentovat v zásadách.

DirectCase.ai (odpověď 5.2 a) souhlasí: otisky 5 nejstarších transakcí lze ponechat vedle
otisku čísla účtu jen tehdy, jsou-li omezeny na HMAC klíčů bez finančních částek, přeskakují
demo účty a platí pro ně krátká retence. Všechny tři podmínky dnes platí (viz výše a oddíl 6).

**IP otisk a sdílené sítě (odpověď 5.5).** Za CGNAT, univerzitními a firemními sítěmi, coworkingy
a veřejnou Wi-Fi může z jedné IPv4 adresy za 30 dní přistupovat velké množství nesouvisejících
osob. Čím vyšší chybovost pravidla, tím slabší nezbytnost i vážení. Limit lze obhájit jen při
dvou zárukách: nepřiznání zkušebního období neblokuje registraci ani používání (účet běží na
plánu Free) a existuje rychlá cesta k nápravě (support@portfyl.com). Proto se limit zvyšuje ze
3 na **5 období za 30 dní** (v kódu). IP otisk je jen pomocný signál; popis (IPv4 celá adresa,
IPv6 prefix /64) musí být stejný v zásadách i v podmínkách (čl. 4.5).

Hodnocení kroku 2: zpracování je **nezbytné v rozsahu e-mail + omezená IP**; u otisků brokera
je nezbytnost přijatelná, ale slabší a závisí na rozhodnutí o retenci. Čl. 5 odst. 1 písm. c).

## 4. Krok 3: vážení

Na straně správce: ochrana jediného příjmového modelu před snadným zneužitím. Proti tomu:
zájem osoby nebýt sledována po odchodu, právo na výmaz po zrušení účtu (čl. 17) a riziko
chybného odmítnutí (sdílená síť, změněný broker).

- **Přiměřená očekávání:** osoba, která se registruje na nabídku „jedno zkušební období na
  osobu“ a je o tom informována v podmínkách (čl. 4.5) a zásadách, může očekávat kontrolu,
  že se nabídka neopakuje. Údaje se nepoužívají pro nic jiného a nikomu se neukazují.
- **Kombinace údajů:** dřívější věta „nekombinuje se s jinými údaji“ **neplatí a nesmí se
  opakovat.** Hlídání zkušebního období porovnává tři druhy otisků (e-mail, síť, broker)
  navzájem při rozhodnutí. Doporučovací program navíc používá **otisk brokera** ze zkušebního
  období a živě porovnává kanonický e-mail pozvaného s e-mailem účtu doporučovatele; IP se
  nepoužívá a vlastní `email_fingerprint` ani `ip_fingerprint` v `referral_codes` se neukládají
  (kopie se ruší, viz oddíl 4a). Údaje se tedy nepoužívají k žádnému jinému účelu než ke kontrole
  zneužití, ale jsou kombinovány a používány pro dva účely. Obojí musí být zmíněno v zásadách.
- **Dopad je nízký, ale čl. 22 se nesmí vyloučit mechanicky:** dřívější věta „čl. 22 se
  neuplatní“ je nahrazena oddílem 4b. Odmítnutí znamená, že účet začne na plánu Free; placený
  plán lze koupit kdykoli, data zůstanou.
- **Dopad není nulový:** otisky e-mailu a brokera přežijí účet o 90 dní (rozhodnuto 2026-12-06; dříve
  se uvažovalo o 12 měsících), což je vůči 10denní zkoušce přiměřené. IP otisk je držen jen 30 dní.

**Závěr (předběžný):** zpracování je pro uvedený účel zdůvoditelné podle čl. 6 odst. 1
písm. f) při dodržení záruk níže. Lhůta uchování byla zkrácena na **90 dní** (oddíl 6); **nejslabším místem zůstává**
dosud nedoložený rozsah zneužívání (krok 1).

### 4b. Automatizované rozhodnutí (čl. 22 GDPR) a lidský přezkum

Podle DirectCase.ai (odpověď 5.3, opřeno o C-634/21 SCHUFA Holding, bod 43) zakazuje čl. 22
odst. 1 rozhodnutí, které (1) existuje, (2) je založeno výhradně na automatizovaném zpracování
a (3) má právní nebo obdobně významné účinky.

- **Podmínky 1 a 2 jsou splněny:** nepřiznání nebo předčasné ukončení zkušebního období je
  rozhodnutí automatické, bez zásahu člověka.
- **Podmínka 3 je sporná.** Pro to, že obdobně významný dopad chybí: bezplatná výhoda cca
  3,3 EUR, účet Free funguje dál, placený plán lze koupit kdykoli; stanovisko generální advokátky
  ve věci C-568/25 (bod 24) žádá dopad ne jen vedlejší nebo okrajový. Proti: pokud podmínky
  slibují „nový účet dostane zdarma zkušební období“, může se nepřiznání číst jako změna
  smluvního nároku (tarif Pro vs. Free), tedy jako právní účinek.
- **Řešení, které se přijímá:** (a) zkušební období se v podmínkách (čl. 4.3) popíše jako
  podmíněná výhoda pro uživatele, kteří splní čl. 4.5 (jedno období na osobu); (b) v hlášce o
  nepřiznání a v podmínkách je **cesta k lidskému přezkumu** (support@portfyl.com: uživatel
  vyjádří stanovisko a může dosáhnout změny výsledku); (c) zásady popisují použitý postup,
  význam a důsledky (čl. 13 odst. 2 písm. f)) místo tvrzení „nepoužíváme automatizované
  rozhodování“; (d) případně se opřít o čl. 22 odst. 2 písm. a) se zárukami podle odst. 3.
  Test nezbytnosti u písm. a) je přísný (C-568/25): provozovatel musí doložit, že ruční kontrola
  všech registrací není s únosnými náklady reálná. U jediného provozovatele to tento test
  dokládá (oddíl 3, řádek „Ruční posouzení každé registrace“).
- **Která kontrola zasáhla:** uživateli se v aplikaci neprozrazuje (prahy by usnadnily obcházení).
  Hláška řekne, že období nebylo přiznáno pro nesplnění podmínky „jedno období na osobu“, a
  odkáže na podporu. Při dotazu nebo žádosti o přístup (čl. 15, 21) se po ověření identity
  sdělí, jaké údaje se o něm zpracovávají a z jakého důvodu nárok nevznikl, případně se
  prověří chyba (sdílená IP) a napraví.

Úkoly na straně textů a aplikace (mimo tento dokument): hláška a podmínky 4.3 a 4.5 (T3.x),
zásady (informace o logice). `[[PRÁVNÍK: potvrdit, že popsaná záruka stačí i při přísnějším
výkladu dozorového úřadu]]`

### 4a. Druhý účel: kontrola zneužití doporučovacího programu

Doporučovací program má od revize 3 **samostatný test vyváženosti**
([referral-balancing-test.md](referral-balancing-test.md)), protože jde o změnu účelu (čl. 6
odst. 4 GDPR) s větším dopadem (odepření odměny, ne jen zkušebního období). Níže zůstává jen
stručné shrnutí; závazný je ten dokument.

- **Zájem:** zabránit odměně za doporučení sebe sama nebo duplicitního účtu (peněžní pobídka,
  viz oddíl 1.2). Program je vypnutý; rozhodnutí se týká jeho zapnutí.
- **Nezbytnost:** nepřibývají žádné nové druhy otisků. **Rozhodnutí (2026-12-19): kopii
  `referral_codes.email_fingerprint` zrušit** a e-mail doporučení kontrolovat **živým porovnáním**
  kanonického e-mailu pozvaného s e-mailem účtu doporučovatele, bez uloženého otisku; z tabulek
  zkušebního období se používá jen otisk brokera (provedení: úlohy T4.3 a T5.1; DirectCase.ai v
  odpovědi 5.2 a potvrdil, že duplicitní ukládání bez věkového mazání by porušovalo
  minimalizaci a omezení uložení). Také kopie IP otisku se pro program ruší a IP se u doporučení
  nepoužívá (viz referral-balancing-test.md).
- **Vážení:** dřívější „tiché zamítnutí bez informování“ se **ruší** (odpověď 6.5): doporučovatel
  vidí počet „nesplnilo podmínky“ (bez důvodu a bez identity pozvaného) a může požádat o lidský
  přezkum. Odměna vzniká až po uplynutí 14denní lhůty pozvaného.
- **Retence:** po zrušení kopie `referral_codes.email_fingerprint` věkový purge odpadá; záznamy
  o doporučení se drží 1 rok po odměně nebo odmítnutí a maží se s účtem doporučovatele (viz
  referral-balancing-test.md).

## 5. Záruky

- Pouze klíčovaný hash, oddělený verzí a účelem, žádný syrový e-mail ani IP se neukládá ani
  nelogují; audit záznam odmítnutí nese jen kód důvodu.
- Uživatel je informován v podmínkách (4.5), zásadách (oddíly 2, 3, 6, 7) a v aplikaci;
  které hlídání zafungovalo, se neprozrazuje.
- Automatický purge denní úlohou `account_deletion_cleanup` (`trials.IDENTITY_RETENTION`,
  `BROKER_MARK_RETENTION`, `IP_WINDOW`).
- Přístup jen pro runtime roli aplikace; globální tabulky jsou mimo tenantové RLS
  (viz `docs/security/tenant-isolation-matrix.md`).

### 5a. Námitka a výmaz

Uživatel napíše na support@portfyl.com z e-mailu, kterého se věc týká (u otisku brokera uvede
číslo účtu u brokera, název brokera nestačí). Správce otisk z dodané hodnoty znovu spočítá a
řádek smaže (dnes ručně). Po smazání se může stát, že opakované období nebude rozpoznáno, takže
může vzniknout nárok na nové zkušební období; jiný následek není.
Návrh ověření identity (zatím nezavedeno): odpovídat jen na adresu, ze které žádost přišla,
a otisk počítat jen z hodnoty, kterou žadatel sám dodá, aby se třetí osobě neprozradilo, zda
otisk existoval. Evidence žádostí
je **ruční** (rozhodnuto 2026-12-19): zprávy se ve schránce podpory označí štítkem `Podpora-3roky`
a drží se 3 roky, k nim se vede stručná tabulka (datum, druh žádosti, výsledek, datum výmazu);
postup je v `CHECK.md` 5.10 (viz také záznamy o činnostech, oddíl 2.9).

Doplnění podle DirectCase.ai (odpověď 5.2 c):

- Zásady slibují vyhovět každé žádosti o odstranění otisku. To je z hlediska GDPR v pořádku
  (dobrovolné ustoupení právu na výmaz, čl. 17 odst. 1 písm. c) a čl. 21 odst. 1), ale slib se
  musí skutečně plnit, s odpovědí do 1 měsíce (čl. 12 odst. 3). **Rozhodnuto (2026-12-19):
  vyhovění je bezpodmínečné**, jakmile jde otisk dohledat, bez posuzování důvodů. Důsledek: po
  výmazu může vzniknout nárok na nové zkušební období. Zásady (čl. 7, i odstavec o námitce)
  to říkají všude stejně. U poctivého uživatele, který jen zrušil účet, by prokázání
  převažujících závažných důvodů podle čl. 21 odst. 1 stejně bylo obtížné.
- Po smazání účtu už syrový e-mail nedržíme (čl. 11 odst. 2 a čl. 12 odst. 6): žadatel musí
  dodat údaj, z něhož se otisk spočítá. Odpovídá se jen na adresu, z níž žádost přišla;
  třetí osobě se neprozradí, zda otisk existoval.
- **U otisku brokera** je v `trial_broker_marks` jen HMAC čísla účtu (nebo transakcí) bez vazby na
  e-mail. Název brokera nestačí: k ručnímu dohledání je nutné **číslo účtu u brokera**, jinak se
  záznam sám smaže po 90 dnech. Tuto větu musí obsahovat čl. 7 zásad (úkol pro jejich vlastníka).
- Evidence vyřízení žádosti podle čl. 12 (ruční, 3 roky, `CHECK.md` 5.10): datum, typ, výsledek,
  datum výmazu, **bez** uložení smazaného e-mailu nebo otisku v tabulce.

### 5b. Pseudonymizace, ne anonymizace (C-413/23 P)

Rozsudek SDEU ve věci C-413/23 P, EDPS v. SRB, 4. 9. 2025 (ECLI:EU:C:2025:645), bod 76:
správce, který údaje pseudonymizoval, obvykle drží dodatečné informace, a proto jsou pro něj
údaje stále osobní. Pro Portfyl, který drží HMAC klíč i `users.email`, jsou otisky
**pseudonymizované osobní údaje**. Pro informační povinnost se identifikovatelnost posuzuje
z pohledu správce v okamžiku sběru (body 106 až 114). Věc se týká nařízení 2018/1725; pro
GDPR platí obdobně (**OVĚŘIT** s právníkem).

DirectCase.ai (odpověď 5.1) závěr potvrdil: z pohledu správce jsou klíčované otisky HMAC
e-mailu, IP, čísla účtu u brokera i klíčů 5 nejstarších transakcí **pseudonymizované osobní
údaje**; bod 76 rozsudku to výslovně říká o správci, který pseudonymizaci provedl a drží klíč.
Závěry se pro GDPR berou obdobně (NSS 1 As 183/2023 podle téže odpovědi). U IP adres povahu
osobního údaje potvrzují C-582/14 Breyer a C-597/19 Mircom. Návrh zásad verze 0.3 už
terminologii sjednotil; stačí pohlídat, aby anglická verze a starší texty v aplikaci
neobsahovaly „anonymizovaný otisk“.

Důsledek: výrazy **„anonymizovaný otisk“** a **„z databáze nepoznáme, komu patří“** jsou
nepřesné a mají být nahrazeny slovem „pseudonymizovaný“ / „klíčovaný“. Zásady (CS a EN) už
mluví o pseudonymizovaných otiscích; při každé úpravě textů v aplikaci a v `docs/legal/` je
třeba pohlídat, aby se starý výraz nevrátil.

## 6. Retence: rozhodnuto vlastníkem (2026-12-06)

**Rozhodnuto: 90 dní** pro e-mailové a brokerské otisky, 30 dní pro IP otisky (dříve 365 dní).
Zásady ochrany osobních údajů (CS a EN) uvádějí 90 dní a kód to od 2026-12-06 dodržuje
(`IDENTITY_RETENTION` a `BROKER_MARK_RETENTION` v `backend/trials.py`).

Odůvodnění:

- Zkouška trvá 10 dní; 365 dní je 36násobek a čl. 5 odst. 1 písm. e) i EDPB žádají lhůtu
  úměrnou účelu.
- Proti zneužití po více než 90 dnech nemáme žádný důkaz (viz krok 1, počty chybí). Opakování
  po třech měsících stojí zneužívatele čekání a poskytovatele jedno další 10denní období,
  tedy omezenou škodu.
- Kratší lhůta zlepšuje vážení a omezuje riziko, že otisk přežije účet déle, než odpovídá
  očekávání osoby.
- 365 dní dává smysl jen tehdy, když data z kroku 1 ukážou systematické zneužívání po delším
  odstupu. Pak je třeba lhůtu písemně zdůvodnit.

Stav kódu k 2026-12-19: `IDENTITY_RETENTION` a `BROKER_MARK_RETENTION` v `backend/trials.py`
jsou **90 dní**, `IP_WINDOW` 30 dní. Zásady (CS a EN), poznámky pro právníka a inventář jsou
podle rozhodnutí upraveny.

DirectCase.ai (odpověď 5.2 b) lhůty 90 a 30 dní označil za přiměřené ve smyslu čl. 5 odst. 1
písm. e) GDPR a za bezpečnější než 365 dní. Dvě upřesnění:

- Text zásad (čl. 6) musí říkat, že 90denní lhůta **běží od vzniku záznamu** (přiznání
  zkušebního období, první zaznamenání brokera) a smazáním účtu před jejím uplynutím nezaniká;
  nepočítá se nových 90 dní od smazání účtu. Kód to tak dělá (`granted_at`, `first_seen_at`).
- Před zapnutím veřejné registrace musí být kód s textem zásad zcela sladěn.

Nové hodnoty (v kódu jako `IP_TRIAL_LIMIT = 5`, `IP_WINDOW` 30 dní a
`UNVERIFIED_ACCOUNT_RETENTION` 14 dní): limit IP **5 období za 30 dní** (dříve 3) a smazání
neověřené registrace **po 14 dnech** (dříve 30). `referral_codes.email_fingerprint` se **ruší**
(úlohy T4.3 a T5.1), takže pro něj lhůta není potřeba. Po změně textu zásad zvýšit
`LEGAL_PRIVACY_VERSION`.

## 7. Revize a vlastník

| Položka | Hodnota |
|---|---|
| Vlastník | `[[DOPLNIT: provozovatel]]` |
| Revize 3 | 2026-12-19 (odpověď DirectCase.ai č. 5) |
| Revize 2 | 2026-12-06 |
| Další revize | po doplnění nákladu zkušebního období a počtů `trial.withheld`; po ověření v provozu (IP 5 za 30 dní, 14 dní pro neověřenou registraci); před zapnutím doporučovacího programu; před veřejným spuštěním |
| Související | [zaznamy-o-cinnostech-zpracovani.md](zaznamy-o-cinnostech-zpracovani.md) (oddíly 2.5 a 2.6), [dpia-screening.md](dpia-screening.md), [referral-balancing-test.md](referral-balancing-test.md) |

## Related

- Architecture: [[Free trial]] · [[Referrals]] · [[Account deletion and data lifecycle]] · [[Portfyl]]
- Code: [[trials]] · [[referrals]]
- Docs: [[compliance/data-processing-inventory]] · [[compliance/zaznamy-o-cinnostech-zpracovani]] · [[compliance/dpia-screening]] · [[compliance/referral-balancing-test]] · [[legal/zasady-ochrany-osobnich-udaju-cs]]
