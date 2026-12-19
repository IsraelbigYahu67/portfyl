# Otisky proti zneužití doporučovacího programu: test vyváženosti oprávněného zájmu

Stav: 2026-12-19 (první verze, **předběžný**). Vnitřní doklad o odpovědnosti správce (čl. 5
odst. 2, čl. 6 odst. 1 písm. f) GDPR, bod odůvodnění 47), **ne právní poradenství**; český
právník by ho měl potvrdit. Opírá se o odpověď DirectCase.ai č. 6 (body 6.4 a 6.5) a č. 5
(nástroj čerpá z českých a unijních zdrojů, **není to stanovisko advokáta**, u řady bodů sám
píše „k ověření“). Vznikl, protože DirectCase.ai uvedl, že opětovné použití otisků ze zkušebního
období pro doporučovací program je **změna účelu** a nestačí na ni odkaz na původní test
([trial-fingerprint-balancing-test.md](trial-fingerprint-balancing-test.md)).

Struktura je stejná jako v testu zkušebního období a sleduje tři kumulativní podmínky z Pokynů
EDPB 1/2024: 1. oprávněný zájem, 2. nezbytnost, 3. vážení. Navíc oddíl 4 posuzuje slučitelnost
účelů podle čl. 6 odst. 4 GDPR.

Značení: **OVĚŘIT** = chybí data nebo jistota, `[[ROZHODNOUT: …]]` = rozhodnutí vlastníka,
`[[DOPLNIT: …]]` = údaj zná jen vlastník, `[[PRÁVNÍK: …]]` = bez opory v podkladech.

Program je **vypnutý** (`PORTFYL_REFERRALS_ENABLED`, výchozí 0) a zapíná se až po zapnutí plateb.
Tento dokument popisuje stav, který program musí mít při zapnutí. Co kód dnes nedělá, je
označeno jako závislost na úloze plánu.

## 1. Krok 1: oprávněný zájem

### 1.1 Účel

**Zabránit samodoporučení.** Doporučovatel získá měsíc Pro, když pozvaný poprvé zaplatí fakturu.
Bez kontroly by si mohl vytvořit druhý účet (jinou schránku, stejného brokera) a odměnu
„vydělat“ sám na sobě. Zpracování slouží jen ke kontrole, zda pozvaný není tatáž osoba jako
doporučovatel. Žádnému jinému účelu neslouží a nikomu se neukazuje.

### 1.2 Proč je zájem skutečný a konkrétní

Odměna je peněžní pobídka: měsíc tarifu Pro má cenu 9,99 EUR (VAT včetně). Samodoporučení
je tedy přímé obohacení bez protihodnoty. Pobídka zvyšuje motivaci vytvářet duplicitní účty
(viz oddíl 1.2 testu zkušebního období). Program je omezen na 12 odměněných doporučení za rok,
takže nejvyšší škoda na jednoho doporučovatele je omezená. Počet skutečných pokusů o
samodoporučení **neznáme** (program ještě neběžel) `[[DOPLNIT: po spuštění počet zamítnutých
doporučení podle audit událostí programu]]` **OVĚŘIT**.

Hodnocení kroku 1: zájem je zákonný a konkrétní (jedna odměna za skutečně nového platícího
zákazníka), ale hrozba je zatím jen předpokládaná, bez dat.

## 2. Co se zpracovává

Program **nezavádí žádný nový druh otisku a nic nového neukládá**. Používá dva signály:

| Údaj | Z čeho | K čemu v programu | Kde je uložen | Uchování |
|---|---|---|---|---|
| kanonický e-mail: **živé porovnání** | kanonický e-mail pozvaného (malá písmena, bez `+tagu`, Gmail bez teček) a kanonický e-mail, který má účet doporučovatele právě teď | pozná, že pozvaný má stejný kanonický e-mail jako doporučovatel | **nikde**: porovnání proběhne v okamžiku kontroly. Žádný otisk e-mailu se pro program neukládá; kopie `referral_codes.email_fingerprint` se **ruší** (plán T4.3, T5.1) | žádné (nic se neukládá) |
| otisk brokera | číslo účtu u brokera, nebo klíče 5 nejstarších transakcí (HMAC) | pozná, že pozvaný připojil stejný účet nebo historii jako doporučovatel | tabulka `trial_broker_marks` (společná se zkušebním obdobím; program si nevede vlastní kopii) | 90 dní od prvního zaznamenání (jako zkušební období) |
| **IP otisk: nepoužívá se** | – | – | – | – |

Živé porovnání e-mailu používá jen e-mail doporučovatele, který už držíme kvůli jeho účtu, a
e-mail pozvaného z registrace. Je to záměrně slabší než uložený otisk: doporučovatel, který si
po registraci pozvaného změnil e-mail účtu, kontrolou na alias neprojde. Toto riziko je
přijato jako cena za to, že se neukládá žádný otisk e-mailu (rozhodnutí koordinátora 2026-12-19).

Dále program drží záznamy o samotném doporučení (`referrals`, `referral_rewards`, kód v
`referral_codes`): identifikátory uživatelů, stav, datum, odměna. Nejsou v nich otisky e-mailu
ani IP. Jsou to globální tabulky bez RLS, jen s ID uživatelů; RLS zacházení čeká na bezpečnostní
revizi (viz hub Referrals).

**Doba uchování záznamů o doporučení: 1 rok po přiznání odměny nebo po odmítnutí daného
doporučení; vše se maže nejpozději se smazáním účtu doporučovatele** (rozhodnutí koordinátora
2026-12-19). Slouží pro roční limit 12 odměn, pro vyřízení nároku na odměnu a pro ochranu
právních nároků. DirectCase.ai (odpověď 6.4) konkrétní lhůty nedal; navrhl jen držet záznamy po
dobu nutnou k vyřízení nároku a ochraně práv. `[[PRÁVNÍK: ověřit, že 1 rok po odměně nebo
odmítnutí odpovídá čl. 5 odst. 1 písm. e) GDPR a promlčecí lhůtě]]`
Při smazání účtu pozvaného se vazba na pozvaného odpojí (řádek zůstane bez údajů o pozvaném, aby
šel roční limit hlídat); při smazání účtu doporučovatele se záznamy smažou a **nevyužité odměny
zaniknou**. Podmínky (čl. 4a) a zásady (čl. 6) to uvádějí předem (odpověď 6.4). `[[PRÁVNÍK:
potvrdit, že zánik nevyužité odměny při smazání účtu doporučovatele je přípustný]]`
Provedení: úlohy plánu T4.3 a T5.1.

Otisky jsou **pseudonymizované osobní údaje, ne anonymní** (C-413/23 P, bod 76; viz oddíl 5b
testu zkušebního období).

## 3. Krok 2: nezbytnost a zvažované alternativy

| Alternativa | Účinnost | Proč ji nepoužívám |
|---|---|---|
| **Bez kontroly** | žádná | Odměna by šla získat samodoporučením, program by byl neudržitelný |
| **Ruční posouzení každého doporučení** | vysoká | Pro jediného provozovatele neudržitelné a vyžaduje čtení více údajů. Lidský přezkum se zachovává u odmítnutých doporučení (oddíl 5a) |
| **Živé porovnání kanonických e-mailů pozvaného a doporučovatele** | střední (neodhalí doporučovatele, který si e-mail účtu změnil) | **Zvoleno** pro e-mail: oba e-maily už máme kvůli účtům a nic se neukládá. Po smazání účtu se neporovnává nic, protože odměnu pak nikdo nenárokuje |
| **Vlastní kopie otisků v `referral_codes`** | stejná jako sdílené otisky | Nepřináší nic navíc, jen další místo s údaji, které by si muselo hlídat vlastní lhůtu. **Zrušeno** (minimalizace, čl. 5 odst. 1 písm. c), e); DirectCase.ai v odpovědi 5.2 a) to označil za porušení zásad) |
| **IP otisk pro program** | nízká (sdílené sítě, CGNAT, univerzity, coworkingy) | Zasáhl by poctivé uživatele na sdílených sítích a odepření odměny má větší dopad než odepření zkušebního období. DirectCase.ai (odpověď 6.4) doporučil signály razantně omezit, zejména IP /64. **Nepoužívá se** |
| **Uložený otisk e-mailu ze zkušebního období** | dobrá | Nezvoleno: pro program by znamenal další uložený údaj. Otisk brokera ze zkušebního období se naopak používá (nic nového se neukládá) |

Otisk brokera je nejcitlivější, protože vzniká z finančních dat. Platí pro něj stejná omezení
jako ve zkušebním období (oddíl 3.1 testu zkušebního období): tvoří se jen u workspace s
aktivním zkušebním obdobím po skutečném importu nebo připojení brokera, demo účty se
přeskakují, ukládá se jen HMAC bez finančních částek.

Hodnocení kroku 2: nezbytné je porovnání e-mailu a brokera; IP otisk a vlastní kopie otisků
nezbytné nejsou a nepoužívají se.

## 4. Slučitelnost účelů (čl. 6 odst. 4 GDPR)

Otisky vznikly kvůli ochraně zkušebního období. Použití pro program je **změna účelu**.
Posuzuje se podle vazby účelů, okolností sběru, povahy údajů, možných důsledků a záruk:

- **Vazba účelů:** blízká. Oba účely brání tomu, aby tatáž osoba získala výhodu vícekrát.
- **Okolnosti:** uživatel je o obou použitích informován v podmínkách a zásadách (musí být
  zmíněno v obou dokumentech, viz test zkušebního období, oddíl 4).
- **Povaha údajů:** živě porovnávaný e-mail (nic se neukládá) a pseudonymizovaný otisk brokera, bez IP.
- **Důsledky:** slabé místo. Odmítnutí zkušebního období nic nestojí, odepření odměny ano
  (odpověď 6.4). Proto se přidává oddíl 5a (neutrální oznámení, lidský přezkum) a odměna vzniká
  až po 14denní lhůtě pozvaného.
- **Záruky:** pseudonymizace, krátká retence, bez IP, bez vlastní kopie, přístup jen pro runtime
  roli aplikace.

Právní základ: vůči doporučovateli je smlouva (čl. 6 odst. 1 písm. b)) obhajitelná, protože
program je součástí smlouvy. Vůči pozvanému je smlouva slabá (doporučení není nezbytné pro
plnění jeho smlouvy), proto se kontrola opírá o **oprávněný zájem** (písm. f) podle tohoto
testu. Pozvaný má právo vznést námitku podle čl. 21 GDPR (postup jako v oddíle 5a testu
zkušebního období). `[[PRÁVNÍK: potvrdit právní základ pro každou roli]]`

## 5. Krok 3: vážení

Na straně správce: ochrana programu před samodoporučením. Proti tomu: zájem osoby nebýt
sledována po odchodu, právo na výmaz (čl. 17) a riziko chybného odepření odměny (sdílená
domácnost, sdílený broker, rodinný účet).

- **Přiměřená očekávání:** osoba, která se do programu zapojí, očekává kontrolu, že odměnu
  nedostane za sebe sama. Doporučovatel vidí jen počty (kolik lidí se přidalo, kolik zaplatilo, kolik doporučení
  nesplnilo podmínky), nikdy ne to, kdo se přidal ani kdo dostal peníze zpět.
- **Dopad je omezený, ne nulový:** odepření odměny (měsíc tarifu Pro) je majetkový dopad.
  Proto kontrola používá jen dva signály (živé porovnání e-mailu a otisk brokera), nic se
  nerozhoduje podle IP a odepření se nesmí dít potichu (doporučovatel vidí počet „nesplnilo
  podmínky“ a může požádat o lidský přezkum).
- **Odměna až po 14denní lhůtě pozvaného** (odpověď 6.1): nárok vzniká teprve po uplynutí
  lhůty pro odstoupení pozvaného, nebo po jejím využití bez odstoupení. Zpětné odebírání
  vzniklého nároku se tak vyhne a zbytečně se nekomplikuje.
- **Roční limit 12 odměn** omezuje celkovou škodu i stimul ke zneužití.

**Závěr (předběžný):** při dodržení záruk (jen živé porovnání e-mailu a otisk brokera, žádný IP
otisk, žádný uložený otisk e-mailu, odměna až po 14 dnech, počet „nesplnilo podmínky“ a lidský
přezkum) je kontrola pro
uvedený účel zdůvodnitelná podle čl. 6 odst. 1 písm. f) GDPR. Nejslabším místem je chybějící
doklad o skutečném zneužívání (oddíl 1.2) a absence rozhodovací praxe k čl. 22 u odměn
(DirectCase.ai k bodům 6.2, 6.3 a 6.5 rozhodnutí nenašel).

### 5a. Neutrální oznámení a lidský přezkum (čl. 22 GDPR)

Odepření odměny je automatizované rozhodnutí. DirectCase.ai (odpověď 6.5) doporučil **tiché
odmítnutí neponechávat**: čl. 22 odst. 1 se vztahuje na rozhodnutí založená výhradně na
automatizovaném zpracování s právními nebo obdobně významnými účinky a majetková odměna je dopad,
který lze považovat za významný (k ověření oproti textu čl. 22 a C-634/21). Subjekt musí být
informován o existenci automatizovaného rozhodování a o použité logice a důsledcích (čl. 13
odst. 2 písm. f), čl. 14 odst. 2 písm. g)).

Proto platí (provedení: úlohy plánu, závisí na T4.x a T5.x):

1. Doporučovatel vidí ve Službě **počet doporučení, která nesplnila podmínky programu**
   („nesplnilo podmínky: N“), bez uvedení důvodu a bez identity pozvaného (prahy a pravidla by
   usnadnily obcházení). Oznámení u jednotlivého doporučení se nezobrazuje: doporučovatel vidí
   jen počty (rozhodnutí koordinátora 2026-12-19; plán T4.3, `referral_counts.not_eligible`).
2. Může **požádat o přezkum člověkem** (support@portfyl.com); člověk rozhodnutí posoudí a může
   ho změnit.
3. Logika kontroly je popsána v zásadách (informační povinnost), ne ve větě „automatizované
   rozhodování nepoužíváme“.
4. Dřívější pravidlo „podezřelé doporučení se tiše zamítne a nikdo o něm není informován“ se
   ruší. Doporučovatel stále vidí jen počty, nikdy ne to, kdo se zaregistroval.

`[[PRÁVNÍK: ověřit s čl. 22 odst. 1 a 2 a nárokem na odměnu]]`

## 6. Záruky

- Pro program se neukládá žádný otisk e-mailu ani IP; e-mail se porovnává živě a nelogují se.
  Otisk brokera je klíčovaný hash, oddělený verzí a účelem. Audit záznam nese jen kód důvodu.
- Uživatel je informován v podmínkách (čl. 4a) a zásadách; které pravidlo zafungovalo, se
  neprozrazuje.
- Automatický purge sdílených otisků denní úlohou (`trials.IDENTITY_RETENTION`,
  `BROKER_MARK_RETENTION`).
- Přístup jen pro runtime roli aplikace; globální tabulky jsou mimo tenantové RLS (viz
  `docs/security/tenant-isolation-matrix.md`).
- Námitka a výmaz otisku: postup z oddílu 5a testu zkušebního období. Vyhoví se vždy, jakmile
  jde otisk dohledat (u otisku brokera je třeba číslo účtu); odpověď do 1 měsíce; evidence žádostí
  je ruční (štítek ve schránce podpory, 3 roky, `CHECK.md` 5.10), bez smazané hodnoty.

## 7. Revize a vlastník

| Položka | Hodnota |
|---|---|
| Vlastník | `[[DOPLNIT: provozovatel]]` |
| Datum | 2026-12-19 |
| Další revize | před zapnutím doporučovacího programu (`PORTFYL_REFERRALS_ENABLED=1`); po doplnění počtů zamítnutých doporučení; po zavedení úloh T4.3 a T5.1; před veřejným spuštěním |
| Související | [trial-fingerprint-balancing-test.md](trial-fingerprint-balancing-test.md), [dpia-screening.md](dpia-screening.md), [zaznamy-o-cinnostech-zpracovani.md](zaznamy-o-cinnostech-zpracovani.md) |

## Related

- Architecture: [[Billing and Stripe]] · [[Referrals]] · [[Free trial]] · [[Portfyl]]
- Docs: [[compliance/trial-fingerprint-balancing-test]] · [[compliance/dpia-screening]] · [[compliance/zaznamy-o-cinnostech-zpracovani]]
