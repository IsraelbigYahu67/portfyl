# DPIA screening (čl. 35 GDPR)

Stav k 2026-12-06 (oddíl 6 Data Act doplněn 2026-12-19). Interní účetní záznam správce (čl. 5 odst. 2 a čl. 24 GDPR).
**Nejde o právní poradenství**; závěr by měl potvrdit český právník.

Správce: `[[DOPLNIT: provozovatel]]`. Rozsah: cloudová edice Portfyl (analytika portfolia pro
investora, import a synchronizace z brokerů, předplatné, zkušební období, doporučovací
program). Záznamy o činnostech: [zaznamy-o-cinnostech-zpracovani.md](zaznamy-o-cinnostech-zpracovani.md).

Podklad: seznam činností vyžadujících DPIA, který vydal ÚOOÚ podle čl. 35 odst. 4 GDPR
(10 charakteristik s barvami červená, žlutá, zelená), a kritéria Pracovní skupiny čl. 29
WP248 rev.01 (devět kritérií). Obojí je shrnuto v
[ověření, téma 14](2026-12-06-legal-review/overeni/05-mazani-ropa-dpia.md). Plné znění seznamu
ÚOOÚ jsem při psaní tohoto screeningu znovu nečetl; kde se opírám jen o shrnutí, je to
označeno **OVĚŘIT**.

## 1. Seznam ÚOOÚ

Pravidlo seznamu: DPIA je povinná při **dvou a více červených** charakteristikách, nebo při
**jedné červené a nejméně pěti žlutých**. Rozsah zpracování je sám charakteristikou: velký
(červená) od 10 001 subjektů údajů nebo více než 1 ‰ obyvatel, střední (žlutá) 5 001 až
10 000, malý (zelená) do 5 000.

| Charakteristika | Barva | Splněno? | Doklad |
|---|---|---|---|
| Údaje vysoce osobní povahy (kritická data, výslovně finanční údaje: majetek, dluhy) | červená | **splněno** | Portfolia, transakce, držby, zůstatky a hotovost uživatelů (`transactions`, `broker_positions`, `broker_balances`). Nejde o zvláštní kategorie podle čl. 9 |
| Rozsah zpracování | červená od 10 001 | **nesplněno dnes** | Uzavřená beta s pozvánkami (`beta_invites`). Počet subjektů `[[DOPLNIT: aktuální počet uživatelů]]`; musí zůstat pod 5 000 pro zelenou |
| Omezený vliv subjektu na zpracování | žlutá | **splněno** | Otisky proti zneužití zkušebního období přežívají smazání účtu 90 dní (e-mail, broker; rozhodnuto a v kódu od 2026-12-06) a 30 dní (IP), záznam o doporučení přežije smazání pozvaného. Subjekt je neovlivní, jen může vznést námitku |
| Propojování s jinými zpracováními nebo údaji z jiných zdrojů | žlutá | **splněno** | Importy a API od brokerů; hlídání zkušebního období kombinuje e-mail, IP, účet u brokera a historii transakcí; doporučovací program tytéž otisky znovu používá |
| Napojení na specifikované zpracovatele | žlutá | **částečně, OVĚŘIT** | Významní zpracovatelé v USA (Firebase Auth jen USA, Google, Cloudflare, Stripe). Co přesně seznam ÚOOÚ pod touto položkou míní, je třeba ověřit v plném znění |
| Nové technologické nebo organizační řešení | žlutá | **částečně, OVĚŘIT** | Použity jsou běžné technologie (PostgreSQL, HMAC, Firebase). Novost je spíš organizační (jediný provozovatel, automatické hlídání zkušebního období). Výklad je třeba ověřit |
| Systematické sledování osob | – | nesplněno | Bez analytiky (PostHog vypnut), bez sledování polohy a chování. Audit log slouží bezpečnosti |
| Hodnocení nebo profilování osob | – | nesplněno | Žádné skóre osoby. Rozhodnutí o zkušebním období a doporučení je binární shoda otisků |
| Zranitelné subjekty | – | nesplněno | Služba je jen pro osoby od 18 let, žádní zaměstnanci ani pacienti |
| Zvláštní kategorie údajů a údaje o trestech | – | nesplněno | Nezpracováváme |

Počet: **1 červená, 2 až 4 žluté**. Pravidlo seznamu (2 červené, nebo 1 červená a 5 žlutých)
tedy dnes **není naplněno**. Dvě další červené by vznikly při 10 001 a více subjektech.

Poznámka: seznam ÚOOÚ obsahuje další charakteristiky, které jsem tu jmenoval jen podle
shrnutí. Před závěrem projít plné znění a doplnit tabulku (**OVĚŘIT**).

## 2. Kritéria WP248 rev.01

Podle WP248 zpracování, které splní **dvě a více** kritérií, vyžaduje DPIA „ve většině případů“.
Správce může nepovinnost odůvodnit a zdokumentovat.

| # | Kritérium | Splněno? | Doklad |
|---|---|---|---|
| 1 | Hodnocení nebo skórování, včetně profilování | nesplněno | Viz výše. Rozpoznání opakované registrace je shoda otisku, ne hodnocení vlastností |
| 2 | Automatizované rozhodování s právním nebo obdobným účinkem | nesplněno | Nepřiznání zkušebního období nebo odmítnutí doporučení je automatické, ale služba zůstává dostupná na plánu Free; čl. 22 se nepoužije. Vůči nároku na odměnu z doporučení `[[PRÁVNÍK: ověřit]]` |
| 3 | Systematické sledování | nesplněno dnes | Platí jen pokud se zapne PostHog (viz spouštěče) |
| 4 | Citlivé nebo vysoce osobní údaje | **splněno** | Finanční údaje a údaje z brokerů (WP248 je výslovně jmenuje jako vysoce osobní) |
| 5 | Zpracování ve velkém měřítku | nesplněno dnes | Uzavřená beta. Po veřejném spuštění pravděpodobně splněno (počet subjektů, geografie, doba) |
| 6 | Párování nebo kombinace datasetů nad rozumná očekávání | **částečně** | Hlídání zkušebního období kombinuje e-mail, IP a broker; subjekt je o něm informován v podmínkách a zásadách, takže „nad rozumná očekávání“ je sporné |
| 7 | Údaje o zranitelných subjektech | nesplněno | Jen dospělí |
| 8 | Inovativní použití nebo nové technologie | nesplněno | Běžná technologie |
| 9 | Zpracování brání výkonu práva nebo využití služby či smlouvy | **částečně** | Nepřiznání zkušebního období, tichá odmítnutí doporučení. Služba samotná zůstává dostupná, platbou lze získat plný tarif |

Počet: **1 splněno, 2 částečně**. Při přísném čtení (4 a 6) jde o hranici dvou kritérií.

## 3. Závěr

**DPIA dnes pravděpodobně není povinná.** Důvody:

1. Seznam ÚOOÚ není naplněn: 1 červená a jen 2 až 4 žluté, rozsah je zelený.
2. WP248: jedno kritérium splněno, další dvě jen částečně a sporně; zpracování je malé,
   uzavřené a transparentní.
3. Rizika pro subjekty jsou omezena: bez karet a bez zvláštních kategorií, šifrované klíče,
   izolace tenantů (RLS), okamžité smazání účtu, pseudonymizované otisky s krátkou retencí.

Tento závěr je **předběžný**. Opírá se o kódový stav 2026-12-06 a o shrnutí seznamu ÚOOÚ.
Doporučení z opatrnosti: počítat s plnou DPIA už před veřejným spuštěním, protože po 10 001
subjektech je povinná a protože její příprava (mapování toků, rizik a opatření) trvá.

Rizika, která se v plné DPIA musí posoudit (a z nichž část je dnes otevřená):

- předávání do USA (Firebase jen USA, Latombe C-703/25 P) a chybějící doklady o DPA;
- uchování otisků po smazání účtu (rozhodnuto 2026-12-06: 90 dní; kód je třeba upravit);
- osiřelé účty ve Firebase (automatické odstranění po 30 dnech je v denní úloze, nejdřív ve zkušebním režimu), Stripe zákazník a `beta_invites` (e-mail se smaže 90 dní po vypršení nebo zrušení, přijatá pozvánka ihned se smazáním účtu; obojí je v kódu);
- plný User-Agent v audit logu bez lhůty;
- chyba nebo útok na izolaci tenantů (finanční data jednoho uživatele u druhého);
- únik šifrovaných klíčů brokerů (API klíče s právem čtení účtu).

## 4. Spouštěče plné DPIA

Plná DPIA se musí udělat (nebo screening aktualizovat a závěr znovu zdůvodnit) při kterékoli
z těchto událostí, co nastane dříve:

| Spouštěč | Proč |
|---|---|
| Přibližně **10 000 subjektů údajů** (podle seznamu ÚOOÚ 10 001), prakticky už od 5 000 | rozsah se mění ze zelené na žlutou, pak červenou; druhá červená znamená povinnou DPIA |
| **Před veřejným spuštěním** (`VITE_PUBLIC_SIGNUP=true`, zrušení pozvánek) | kritérium 5 přestane být splněno jen sporně, vzniká neomezený okruh subjektů |
| **Zapnutí PostHogu** (`VITE_POSTHOG_KEY`) | systematické sledování (kritérium 3); data o chování propojená s ID uživatele. Vlastník chce analytiku zapnout později (dnes je vypnutá); před zapnutím musí být splněny tři podmínky, viz níže |
| Zapnutí plateb, doporučovacího programu nebo Stripe kreditu | nové údaje, nová kombinace otisků, vliv na nárok na odměnu |
| Nová kategorie dat nebo nový dodavatel (nové AI funkce, nový broker s vlastní adresou účtu) | nové riziko; AI asistent byl odstraněn a vyžadoval by nové DPA a revizi předání |
| Změna role zpracovatele nebo ztráta DPF (rozsudek C-703/25 P) | mění se základ pro předání do USA |
| Závažný incident s osobními údaji | nové informace o rizicích |

### Podmínky před zapnutím PostHogu

Rozhodnutí vlastníka 2026-12-06. Před zapnutím analytiky musí být splněny právě tyto tři podmínky:

1. podepsaná DPA s PostHogem;
2. implementované smazání osoby v PostHogu při smazání účtu;
3. znovu provedené toto DPIA screening.

## 5. Vlastník a další revize

| Položka | Hodnota |
|---|---|
| Vlastník screeningu | `[[DOPLNIT: provozovatel]]` |
| Datum tohoto screeningu | 2026-12-06 |
| Další revize | před veřejným spuštěním nebo nejpozději `[[ROZHODNOUT: datum, návrh 2027-06-06]]` |
| Aktuální počet subjektů | `[[DOPLNIT: počet uživatelů]]` |
| Konzultace pověřence | nepoužije se, DPO není jmenován |
| Konzultace subjektů a ÚOOÚ | u plné DPIA zvážit; předchozí konzultace s ÚOOÚ (čl. 36) jen při zbytkovém vysokém riziku |

## 6. Data Act (nařízení (EU) 2023/2854)

Doplněno 2026-12-19 podle odpovědi DirectCase.ai č. 4 (bod 4.5; nástroj čerpá z českých a
unijních zdrojů, **není to stanovisko advokáta**). Netýká se DPIA, ale stejné interní
dokumentace souladu, proto je zde.

**Závěr: kapitola VI (přechod mezi poskytovateli) se na Portfyl pravděpodobně nevztahuje.**
Míří na „služby zpracování dat“. Podle čl. 2 bodu 8 jde o digitální službu, která zákazníkovi
na vyžádání umožňuje síťový přístup ke sdílenému úložišti konfigurovatelných, rozšiřitelných a
přizpůsobitelných výpočetních zdrojů, které lze rychle uvolnit s minimální interakcí. Portfyl je
aplikace s předem danými funkcemi (evidence a analýza portfolia) a zákazníkovi neposkytuje
výpočetní zdroje, které by si konfiguroval. Kapitola VI typicky míří na IaaS a PaaS a na
konfigurovatelný cloud; hraniční jsou SaaS řešení s velkou konfigurovatelností. DirectCase.ai
sám uvádí, že příslušné body odůvodnění ani případné výjimky v čl. 31 nečetl, takže jde o jeho
odhad, ne o jistotu. `[[PRÁVNÍK: potvrdit, že Portfyl není službou zpracování dat podle čl. 2
bodu 8 Data Act]]`

**Co by platilo, kdyby se kapitola VI vztahovala** (data k 12. 1. 2027):

- čl. 29 odst. 1: od 12. 1. 2027 nesmějí poskytovatelé účtovat žádné poplatky za změnu
  poskytovatele; Portfyl export neúčtuje (čl. 8.6 podmínek);
- čl. 25 odst. 2: smlouva by musela obsahovat doložky o přechodu na jiného poskytovatele nebo o
  přenesení exportovatelných dat a digitálních aktiv na místní infrastrukturu (přechodné období
  nejvýše 30 dnů, pomoc při změně, kontinuita a bezpečnost, maximální výpovědní lhůta); okamžitý
  nevratný výmaz podle čl. 8.3 podmínek by s tím musel počítat, a 30denní doba pro export podle
  čl. 8.6 platí jen tehdy, když smlouvu ukončuje uživatel;
- čl. 27: spolupráce v dobré víře při změně poskytovatele.

**Postup:** rozhodnutí, že se Data Act (kapitola VI) na Portfyl nevztahuje, se jen **krátce
zdokumentuje** (tento oddíl). Export ve strojově čitelném formátu už Portfyl nabízí, což je dobrá
praxe i podle § 2389 a násl. občanského zákoníku. Rozhodnutí se znovu posoudí, pokud by Portfyl
začal nabízet konfigurovatelné výpočetní zdroje nebo by právník závěr vyvrátil.

## Related

- Architecture: [[Portfyl]] · [[Free trial]] · [[Referrals]] · [[Account deletion and data lifecycle]]
- Docs: [[compliance/zaznamy-o-cinnostech-zpracovani]] · [[compliance/trial-fingerprint-balancing-test]] · [[compliance/data-processing-inventory]]
