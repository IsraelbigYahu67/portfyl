# Otisky proti zneužití zkušebního období: test vyváženosti oprávněného zájmu

Stav: 2026-12-06 (revize 2; první verze 2026-11-24, psaná technickou stranou z kódu
`backend/trials.py`, tabulky `trial_identities`, `trial_ip_marks`, `trial_broker_marks`).
Vnitřní doklad o odpovědnosti správce (čl. 5 odst. 2, čl. 6 odst. 1 písm. f) GDPR, bod
odůvodnění 47), **ne právní poradenství**; český právník by ho měl potvrdit (otázka 8 v
[../legal/poznamky-pro-pravnika.md](../legal/poznamky-pro-pravnika.md)). Stav závěru:
**předběžný**, dokud není rozhodnuto o retenci (oddíl 6).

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

Hodnocení kroku 1: zájem je zákonný a konkrétně formulovaný (jedna zkouška na osobu),
skutečná hrozba je technicky odůvodněná, ale **bez čísel o zneužití**. Dokud je nebude, je
tvrzení „přítomný a skutečný“ doložené jen slabě. Po doplnění počtů z auditu znovu zhodnotit.

## 2. Co se zpracovává

Klíčované otisky (HMAC-SHA256, tajný klíč v Secret Manageru, nikdy syrová hodnota):

| Otisk | Čeho | Tabulka | Uchování |
|---|---|---|---|
| e-mail | kanonický e-mail (malá písmena, bez `+tagu`, Gmail bez teček) | `trial_identities` | 90 dní od přiznání (rozhodnuto 2026-12-06; kód dosud 365) |
| síť | IP klienta (IPv6 zkrácená na /64) | `trial_ip_marks` | 30 dní; 4. období z jedné IP za 30 dní se nepřizná |
| broker | číslo účtu u brokera, nebo identifikátory 5 nejstarších importovaných transakcí (k ukončení období se musí shodovat 3 z 5) | `trial_broker_marks` | 90 dní od prvního zaznamenání (rozhodnuto 2026-12-06; kód dosud 365) |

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
| **Jen otisk e-mailu** (bez IP a brokera) | nízká | Nová schránka je zdarma, takže kdo chce, období zopakuje. Samotný e-mail nestačí, proto je přidána IP (slabá, 30 dní, 3 období) a broker (stejný účet u brokera je stejná osoba i s novou schránkou) |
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
  navzájem při rozhodnutí. Doporučovací program navíc **tytéž otisky znovu používá** (kanonický
  e-mail, IP okno, otisky brokera) a ukládá si do `referral_codes` vlastní `email_fingerprint`
  a `ip_fingerprint`. Otisky se tedy nepoužívají k žádnému jinému účelu než ke kontrole
  zneužití, ale jsou kombinovány a používány pro dva účely. Obojí musí být zmíněno v zásadách.
- **Dopad je nízký:** žádný právní ani obdobně významný účinek (čl. 22 se neuplatní). Odmítnutí
  znamená jen, že účet začne na plánu Free; placený plán lze koupit kdykoli, data zůstanou.
- **Dopad není nulový:** otisky e-mailu a brokera přežijí účet o 90 dní (rozhodnuto 2026-12-06; dříve
  se uvažovalo o 12 měsících), což je vůči 10denní zkoušce přiměřené. IP otisk je držen jen 30 dní.

**Závěr (předběžný):** zpracování je pro uvedený účel zdůvoditelné podle čl. 6 odst. 1
písm. f) při dodržení záruk níže. Lhůta uchování byla zkrácena na **90 dní** (oddíl 6); **nejslabším místem zůstává**
dosud nedoložený rozsah zneužívání (krok 1).

### 4a. Druhý účel: kontrola zneužití doporučovacího programu

- **Zájem:** zabránit odměně za doporučení sebe sama nebo duplicitního účtu (peněžní pobídka,
  viz oddíl 1.2). Program je vypnutý; rozhodnutí se týká jeho zapnutí.
- **Nezbytnost:** nepřibývají žádné nové druhy otisků kromě kopie e-mailového a IP otisku v
  `referral_codes`. `[[ROZHODNOUT: kopii nedržet a otisk e-mailu porovnávat jen s tabulkou
  zkušebního období]]`. Doporučení: ano, zrušit kopii.
- **Vážení:** podezřelé doporučení se tiše zamítne a nikdo o něm není informován; dopad je
  pouze to, že nevznikne odměna, a účet zůstane plně funkční. Nárok na odměnu vzniká až po
  první platbě pozvaného. `[[PRÁVNÍK: ověřit s čl. 22 a nárokem na odměnu]]`
- **Retence:** `referral_codes.email_fingerprint` dnes nemá věkový purge; musí se sladit se
  zvolenou lhůtou z oddílu 6. IP otisk se nuluje po 30 dnech.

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
broker nebo účet). Správce otisk z dodané hodnoty znovu spočítá a řádek smaže (dnes ručně).
Po smazání se může stát, že opakované období nebude rozpoznáno; jiný následek není.
Návrh ověření identity (zatím nezavedeno): odpovídat jen na adresu, ze které žádost přišla,
a otisk počítat jen z hodnoty, kterou žadatel sám dodá, aby se třetí osobě neprozradilo, zda
otisk existoval. Evidence žádostí
zatím neexistuje `[[ROZHODNOUT: zavést evidenci žádostí, viz záznamy o činnostech, oddíl 2.9]]`.

### 5b. Pseudonymizace, ne anonymizace (C-413/23 P)

Rozsudek SDEU ve věci C-413/23 P, EDPS v. SRB, 4. 9. 2025 (ECLI:EU:C:2025:645), bod 76:
správce, který údaje pseudonymizoval, obvykle drží dodatečné informace, a proto jsou pro něj
údaje stále osobní. Pro Portfyl, který drží HMAC klíč i `users.email`, jsou otisky
**pseudonymizované osobní údaje**. Pro informační povinnost se identifikovatelnost posuzuje
z pohledu správce v okamžiku sběru (body 106 až 114). Věc se týká nařízení 2018/1725; pro
GDPR platí obdobně (**OVĚŘIT** s právníkem).

Důsledek: výrazy **„anonymizovaný otisk“** a **„z databáze nepoznáme, komu patří“** v
zásadách (CS ř. 33 a 241 až 242, EN ř. 35) jsou nepřesné a mají být nahrazeny slovem
„pseudonymizovaný“ / „klíčovaný“. Zásady jsou v `docs/legal/`, které tento dokument
neupravuje; oprava je úkol pro jejich vlastníka.

## 6. Retence: rozhodnuto vlastníkem (2026-12-06)

**Rozhodnuto: 90 dní** pro e-mailové a brokerské otisky, 30 dní pro IP otisky (dříve 365 dní).
Zásady ochrany osobních údajů (CS a EN) už uvádějí 90 dní. **Kód zatím drží 365 dní**
(`IDENTITY_RETENTION` a `BROKER_MARK_RETENTION` v `backend/trials.py`); do změny konstant
se v provozu nedodržuje to, co zásady slibují.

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

Zbývá udělat (mimo tento dokument): změnit `IDENTITY_RETENTION` a `BROKER_MARK_RETENTION` v
`backend/trials.py` na 90 dní a rozhodnout lhůtu pro `referral_codes.email_fingerprint` (ta
nemá věkový purge a vlastník o ní dosud nerozhodl); po změně zvýšit `LEGAL_PRIVACY_VERSION`.
Zásady (CS a EN), poznámky pro právníka a inventář jsou podle rozhodnutí už upraveny. Žádná
konstanta zatím změněna není.

## 7. Revize a vlastník

| Položka | Hodnota |
|---|---|
| Vlastník | `[[DOPLNIT: provozovatel]]` |
| Revize 2 | 2026-12-06 |
| Další revize | po rozhodnutí o retenci; po doplnění počtů `trial.withheld`; před zapnutím doporučovacího programu; před veřejným spuštěním |
| Související | [zaznamy-o-cinnostech-zpracovani.md](zaznamy-o-cinnostech-zpracovani.md) (oddíly 2.5 a 2.6), [dpia-screening.md](dpia-screening.md) |

## Related

- Architecture: [[Free trial]] · [[Referrals]] · [[Account deletion and data lifecycle]] · [[Portfyl]]
- Code: [[trials]] · [[referrals]]
- Docs: [[compliance/data-processing-inventory]] · [[compliance/zaznamy-o-cinnostech-zpracovani]] · [[compliance/dpia-screening]] · [[legal/zasady-ochrany-osobnich-udaju-cs]]
