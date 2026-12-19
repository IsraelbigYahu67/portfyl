# Zásady ochrany osobních údajů a cookies – Portfyl

> **NÁVRH – NEZVEŘEJŇOVAT.** Text čeká na doplnění údajů označených
> `[[DOPLNIT]]` a na kontrolu českým advokátem. Technický podklad je v
> [../compliance/data-processing-inventory.md](../compliance/data-processing-inventory.md),
> otevřené body v [poznamky-pro-pravnika.md](poznamky-pro-pravnika.md).

Účinnost od: `[[DOPLNIT: datum zveřejnění]]` \
Poslední aktualizace textu: 19. prosince 2026 \
Verze: 0.3 (návrh)

Tyto zásady vysvětlují, jaké osobní údaje služba Portfyl zpracovává, proč,
jak dlouho, komu je předává a jaká máte práva. Řídí se nařízením (EU)
2016/679 (GDPR), zákonem č. 110/2019 Sb., o zpracování osobních údajů, a
pro cookies a ukládání informací v prohlížeči také § 89 odst. 3 zákona
č. 127/2005 Sb., o elektronických komunikacích.

## 1. Správce a kontakt

**Jakub Zoubek**, IČO 67772366, místo podnikání Brusinková 1983,
252 28 Černošice, Česká republika (dále jen „**my**“).

Ve všech věcech ochrany osobních údajů nás kontaktujte na
**support@portfyl.com**. Pověřence pro ochranu osobních údajů jsme
nejmenovali, protože nám tato povinnost nevzniká. `[[PRÁVNÍK: ověřit]]`

## 2. Jaké údaje zpracováváme

| Kategorie | Příklady | Odkud je máme |
|---|---|---|
| **Údaje o účtu** | e-mail, jméno (pokud se přihlásíte přes Google), interní identifikátor účtu, datum ověření e-mailu | od vás při registraci, případně od Googlu při přihlášení přes Google |
| **Údaje o portfoliu** | názvy portfolií, transakce, tickery, počty kusů, ceny, měny, data, hotovost, dividendy, opce, poznámky | od vás (ruční zadání, import souboru) nebo od vašeho brokera, pokud ho připojíte |
| **Připojení k brokerům a službám** | šifrované API klíče, stav synchronizace, pseudonymizovaný (klíčovaný) otisk čísla účtu u brokera, šifrovaná adresa Discord webhooku | od vás |
| **Požadavky na brokery** | brokeři, které nás požádáte podporovat (název, který jste napsali), propojení s vaším účtem | od vás |
| **Údaje o předplatném** | tarif, stav a konec zaplaceného období, příznak zrušení ke konci období, případná naplánovaná změna tarifu, identifikátory zákazníka, předplatného a ceny u Platebního partnera; technické záznamy o oznámeních od Stripe (jen identifikátor a typ události a související objekt, bez jména a e-mailu) | od Platebního partnera; **číslo karty nikdy nedostáváme** a platební doklady sami neukládáme |
| **Technické a bezpečnostní údaje** | IP adresa, typ prohlížeče, otisky (hashe) přihlašovacích relací, čas posledního přihlášení, bezpečnostní záznamy (audit log), počty použití funkcí | automaticky při používání Služby |
| **Přihlášená zařízení** | u každé přihlášené relace: typ prohlížeče a operačního systému (z textu user-agent prohlížeče), země (určuje Cloudflare podle vaší IP adresy; **samotnou IP adresu s relací neukládáme**) a čas vytvoření a posledního použití. Používáme je jen k tomu, abychom vám v Nastavení ukázali přihlášená zařízení a e-mailem vás upozornili na přihlášení z neznámého zařízení nebo země | automaticky při přihlášení |
| **Záznamy proti zneužití zkušebního období** | klíčované otisky (HMAC-SHA256 s tajným klíčem) kanonického e-mailu (malá písmena, bez `+tagu`, u Gmailu bez teček), IP adresy (IPv6 zkrácená na /64), čísel účtů u brokerů a identifikátorů 5 nejstarších importovaných transakcí; značka, že zkušební období nebylo přiznáno. Samotné hodnoty neukládáme; protože klíč držíme my, jde o **pseudonymizované osobní údaje** | vytváříme je my při registraci a při importu či synchronizaci dat od brokera |
| **Doporučovací program** (návrh, program je vypnutý, dokud ho nezapneme; viz čl. 4a podmínek) | váš osobní doporučovací kód (náhodný řetězec, není odvozen z e-mailu ani z jména); doporučovací kód z odkazu, přes který se zaregistrujete; propojení doporučovatele a pozvaného uživatele (interní identifikátory účtů); stav doporučení a zaznamenaná odměna. Doporučovatel vidí jen souhrnné počty, nikdy identitu pozvaných; pozvaný se o doporučovateli nedozví. `[[PRÁVNÍK: nová kategorie je nerevidovaný návrh; viz poznámky, bod 11.]]` | vytváříme my; doporučovací kód přebíráme z odkazu při registraci |
| **Záznam o přijetí podmínek** | potvrzení věku alespoň 18 let, verze obchodních podmínek a těchto zásad, které byly při registraci zobrazeny, čas a způsob registrace (e-mailem, nebo přes Google); před ověřením e-mailu je záznam veden pod identifikátorem Firebase (nedokončená registrace, viz čl. 6). Úzká kopie tohoto záznamu (bez e-mailu, s pseudonymním identifikátorem) a záznamy o odstoupení a vrácení peněz **přežijí smazání účtu** jako důkazní záznamy (viz čl. 6) | vytváří server při registraci, odstoupení a vrácení peněz |
| **Pozvánky do uzavřené bety** | e-mailová adresa pozvaného, stav pozvánky (pozváno, přijato, zrušeno) a časy vytvoření, přijetí a vypršení | vytváříme my při pozvání do uzavřené bety |
| **Komunikace s podporou** | obsah e-mailů, které nám pošlete | od vás |
| **Analytika (jen se souhlasem)** | pseudonymní události o používání aplikace – po přihlášení je spojujeme s interním identifikátorem účtu, nikoli s e-mailem ani jménem; viz čl. 8 | automaticky, pouze pokud souhlasíte |

Nezpracováváme zvláštní kategorie údajů (např. o zdraví) a nežádáme rodné
číslo ani doklady totožnosti.

### Děti

Služba je určena jen osobám, které dosáhly věku **alespoň 18 let**. Je to
podmínka smlouvy, kterou při registraci potvrzujete zaškrtnutím. Vědomě
nezpracováváme osobní údaje osob mladších 18 let. Pokud zjistíme, že účet
patří osobě mladší 18 let, účet smažeme. Pokud se domníváte, že účet založila
osoba mladší 18 let, napište nám na support@portfyl.com.

Hlavním základem zpracování je smlouva (čl. 6 odst. 1 písm. b) GDPR), nikoli
souhlas. Věková hranice 18 let proto nevychází z čl. 8 GDPR ani z § 7 zákona
č. 110/2019 Sb. (věk, od něhož dítě samo uděluje souhlas se zpracováním
v souvislosti se službami informační společnosti), ale je smluvní podmínkou
užívání Služby.

**Povinnost poskytnout údaje.** Poskytnutí e-mailu je nutné k vytvoření
účtu – bez něj vám Službu nemůžeme poskytovat. Údaje o portfoliu, připojení
k brokerovi a Discord jsou dobrovolné; bez nich jen nebudou dostupné
příslušné funkce. Souhlas s analytikou je zcela dobrovolný a na funkčnost
nemá vliv.

## 3. Proč údaje zpracováváme a na jakém právním základě

| Účel | Právní základ (čl. 6 GDPR) |
|---|---|
| Vytvoření a správa účtu, poskytování Služby (výpočty, importy, synchronizace s brokerem, upozornění) | **plnění smlouvy** – čl. 6 odst. 1 písm. b) |
| Správa předplatného a komunikace o něm; přijímání a zpracování oznámení od Stripe o platbách a předplatném | **plnění smlouvy** – čl. 6 odst. 1 písm. b) |
| Doložení, že jste při registraci potvrdili věk alespoň 18 let a přijali podmínky, že vám byly tyto zásady zpřístupněny a že jste odstoupili od smlouvy nebo vám byly vráceny peníze; tento důkazní záznam uchováváme v úzkém rozsahu i po smazání účtu (čl. 6) | **oprávněný zájem** na prokázání uzavření smlouvy a splnění informační povinnosti a na obhajobě právních nároků – čl. 6 odst. 1 písm. f); proti žádosti o výmaz se uplatní výjimka podle čl. 17 odst. 3 písm. e) GDPR (určení, výkon nebo obhajoba právních nároků) |
| Zasílání transakčních e-mailů k účtu: ověření e-mailu, obnovení hesla, upozornění na změnu hesla a oznámení o smazání účtu (odesíláme je přes dodavatele Brevo, viz čl. 4) | **plnění smlouvy** – čl. 6 odst. 1 písm. b) |
| Zaslání bezpečnostního e-mailu, když se přihlásíte z nového zařízení nebo z nové země (obsahuje typ zařízení, zemi a čas přihlášení; odesíláme ho přes dodavatele Brevo, viz čl. 4) | **oprávněný zájem** na zabezpečení účtu – čl. 6 odst. 1 písm. f) |
| Evidence pozvaných e-mailových adres a řízení přístupu do uzavřené bety | **oprávněný zájem** na řízení přístupu do uzavřené bety – čl. 6 odst. 1 písm. f) |
| Zabezpečení Služby, prevence zneužití, ochrana oddělení dat uživatelů, řešení incidentů, chybové záznamy | **oprávněný zájem** na bezpečném provozu – čl. 6 odst. 1 písm. f) |
| Nabídnutí jednoho zkušebního období na osobu (rozpoznání, že stejná schránka, síť, účet u brokera nebo historie transakcí už zkušební období měly) | **oprávněný zájem** na ochraně zkušebního období před zneužitím – čl. 6 odst. 1 písm. f) Test vyváženosti máme zpracován a jeho shrnutí vám na požádání poskytneme. Klíčované otisky považujeme za pseudonymizované osobní údaje (klíč i e-mail držíme my). `[[PRÁVNÍK: ověřit test vyváženosti]]` |
| Provoz doporučovacího programu: přiřazení doporučovatele, vznik a evidence odměny, souhrnné počty pro doporučovatele | **plnění smlouvy** (podmínky, čl. 4a) – čl. 6 odst. 1 písm. b) `[[PRÁVNÍK: ověřit právní základ, zejména vůči pozvanému, který program sám nevyužívá]]` |
| Kontrola zneužití doporučovacího programu (doporučení sebe sama, duplicitní účty); používáme k tomu klíčované otisky jako u zkušebního období | **oprávněný zájem** na ochraně programu před zneužitím – čl. 6 odst. 1 písm. f) `[[PRÁVNÍK: rozšířit test vyváženosti na tento účel; OVĚŘIT podle zprávy W3-a1, zda se ukládají nové otisky]]` |
| Vyřizování reklamací, dotazů a uplatňování práv | **plnění smlouvy** / **právní povinnost** – čl. 6 odst. 1 písm. b) a c) |
| Plnění daňových a účetních povinností (v rozsahu, v jakém nám zákon ukládá vést záznamy o přijatých platbách) | **právní povinnost** – čl. 6 odst. 1 písm. c) |
| Ochrana našich právních nároků | **oprávněný zájem** – čl. 6 odst. 1 písm. f) |
| Analytika používání aplikace | **souhlas** – čl. 6 odst. 1 písm. a); souhlas můžete kdykoli odvolat |

Transakční e-maily uvedené výše slouží jen k provozu a zabezpečení vašeho
účtu; nejsou marketingové. Marketingové e-maily neposíláme. Pokud bychom je
v budoucnu chtěli posílat, požádáme vás předem o souhlas.

**Automatizované rozhodování (čl. 22 GDPR).** O přidělení zkušebního období
rozhoduje automaticky počítač, bez zásahu člověka. Při registraci a při
importu nebo propojení brokera porovná klíčované otisky vašeho e-mailu,
IP adresy, čísla účtu u brokera a historie transakcí (čl. 2) s otisky, které
už máme. Pokud se stejná schránka, síť, účet u brokera nebo historie
transakcí už zkušebního období zúčastnily, zkušební období se nepřizná.
Konkrétní prahy neuvádíme, aby je nešlo snadno obejít. Totéž platí pro
doporučovací program: o tom, zda se doporučení uzná, rozhoduje automaticky
porovnání otisků; neuznané doporučení se doporučovateli započítá jako
„nesplnilo podmínky“, bez uvedení důvodu a bez identity pozvaného.

*Důsledky pro vás:* Když se zkušební období nepřizná, Služba vám zůstává
dostupná v tarifu Free a placený tarif si můžete kdykoli koupit. Když se
doporučení neuzná, doporučovatel za něj nedostane odměnu; účet doporučovatele
ani pozvaného tím zůstává plně funkční.

*Vaše práva:* Máte právo na **lidský přezkum**, na **vyjádření svého
stanoviska** a na **napadení** takového rozhodnutí. Napište na
**support@portfyl.com**; případ posoudí člověk a výsledek vám sdělíme do
1 měsíce. Pokud šlo o omyl (např. sdílená síť), výsledek opravíme.
`[[PRÁVNÍK: ověřit, zda lze rozhodování opřít o čl. 22 odst. 2 písm. a) GDPR (nezbytnost pro smlouvu o zkušebním období) se zárukami podle čl. 22 odst. 3, nebo zda nedosahuje účinků podle čl. 22 odst. 1; viz DirectCase, odpověď 5.3]]`

## 4. Komu údaje předáváme

Údaje neprodáváme. Předáváme je jen dodavatelům, kteří nám pomáhají Službu
provozovat (**zpracovatelé**), a to v rozsahu nezbytném pro jejich úkol a na
základě smlouvy o zpracování osobních údajů:

| Dodavatel | Co dělá | Kde se data zpracovávají |
|---|---|---|
| Google Cloud (Google Cloud EMEA Ltd. / Google LLC) | hosting aplikace (Cloud Run), šifrovací klíče (KMS), tajná nastavení aplikace (Secret Manager), provozní záznamy (logy Cloud Run, uchovávané 30 dní a uložené u Googlu), plánované úlohy | aplikace: EU – Belgie (`europe-west1`); šifrovací klíče: EU – Frankfurt (`europe-west3`); provozní záznamy: region `[[ROZHODNOUT: EU region pro logy; dnes výchozí globální umístění, nutno přesunout do regionu EU, nebo to výslovně přiznat]]`; tajná nastavení: region `[[ROZHODNOUT: EU region pro Secret Manager; dnes automatická (globální) replikace]]`; podpora může přistupovat z USA |
| Google Firebase Authentication | registrace, přihlášení, ověření e-mailu, přihlášení přes Google (e-mail, identifikátor účtu, hash hesla, jméno z účtu Google) | **pouze USA** (Firebase Authentication zpracovává data výhradně v USA); předání se opírá o EU-U.S. Data Privacy Framework (Google LLC) a záložně o standardní smluvní doložky (čl. 5) |
| Neon, LLC (společnost skupiny Databricks, Inc.) | databáze (PostgreSQL) a zálohy (průběžná záloha s možností obnovy k okamžiku v čase, PITR; historie je dnes nastavena na 6 hodin a nikdy nepřesáhne 7 dní, viz čl. 6) `[[OVĚŘIT: název tarifu Neon, na kterém databáze běží; délka historie PITR závisí na tarifu]]` | EU – Frankfurt (AWS `eu-central-1`; region ověřen v konzoli Neonu 2026-12-06); data nejsou uložena v USA, do USA se mohou dostat jen při přístupu podpory dodavatele nebo jeho mateřské společnosti |
| Cloudflare, Inc. | **zpracovatel** pro DNS, doručování přes síť Cloudflare (CDN), šifrované spojení (TLS) a ochranu proti útokům. Kontrolu proti robotům při vytvoření nového účtu (Turnstile) popisujeme zvlášť v čl. 8 `[[OVĚŘIT: číst aktuální smlouvu o zpracování (DPA) a podmínky Turnstile, uložit verzi]]` | globální síť |
| PostHog Inc. (PostHog Cloud EU) | analytika používání – **jen pokud udělíte souhlas** | EU – Frankfurt |
| Functional Software, Inc. (Sentry) | zachytávání chyb serveru: když aplikace selže, dostane technický popis chyby (typ a text chyby, výpis volání v kódu, adresa a metoda požadavku, typ prohlížeče, verze aplikace a čas). Neposíláme mu vaši IP adresu, cookies, tělo požadavku, jméno ani e-mail a z textu chyb předem odstraňujeme přístupové klíče a hesla. Identifikátor portfolia odstraňujeme z adres požadavků i ze záznamů o událostech před chybou | EU – Německo (Frankfurt), datový region Sentry pro EU |
| **Brevo SAS** (Paříž, Francie; sídlo 9-17 rue Salneuve, 75017 Paříž; zapsaná v obchodním rejstříku v Paříži pod číslem 498 019 298) `[[OVĚŘIT: smluvní strana a sídlo podle účtu a fakturace u Brevo]]` | odesílání transakčních e-mailů z účtu (ověření e-mailu, obnovení hesla, upozornění na změnu hesla, oznámení o smazání účtu a bezpečnostní e-mail o přihlášení z nového zařízení nebo země, který obsahuje typ zařízení, zemi a čas přihlášení). Brevo dostává e-mailovou adresu příjemce a obsah zprávy (včetně odkazu, data a času události); odkazy v e-mailech vedou přes sledovací doménu Brevo. Pokud odeslání přes Brevo API selže, pošle ověřovací nebo resetovací e-mail Firebase Authentication, který jde rovněž přes Brevo | EU – Francie (OVH) a Belgie (Google Cloud); podzpracovatelé Brevo v USA (Brevo, Inc.), Indii a Německu; smlouva o zpracování (DPA) je součástí podmínek Brevo a vzniká jejich přijetím `[[OVĚŘIT: seznam podzpracovatelů, uložit verzi DPA a ověřit předání mimo EHP]]` |

**Samostatní správci** – tyto subjekty zpracovávají údaje podle vlastních
zásad:

- **Platební partner** – Sold through Link, LLC, společnost ze skupiny Stripe
  vystupující pod značkou Link (Stripe Managed Payments) `[[DOPLNIT: sídlo
  Sold through Link, LLC]]` – přijímá platby jako *merchant of record* a
  platební partner (prodávajícím je Provozovatel, ne Platební partner),
  vystavuje doklady o platbě, řeší daň a vyřizuje dotazy k platbám, vracení
  peněz a správu předplatného na webu link.com. Předání do USA viz čl. 5.
  **Platebnímu partnerovi (Stripe) předáváme** při zahájení
  platby e-mailovou adresu vašeho účtu, identifikátor vašeho pracovního
  prostoru v Portfyl (náhodné UUID, podle kterého platbu přiřadíme k vašemu
  účtu) a zvolený tarif. Údaje o platební kartě zadáváte přímo u něj a my je
  nikdy nedostaneme.
- **Google** – poskytovatel přihlášení přes účet Google (jen pokud tuto
  možnost použijete nebo si ji jen zobrazíte). Skript Google pro přihlášení
  se načte až po kliknutí na tlačítko „Pokračovat přes Google“ (a v okně pro
  smazání pracovního prostoru po kliknutí na „Potvrdit přes Google“), takže
  **Google může obdržet vaši IP adresu a technické údaje prohlížeče, teprve
  když na tlačítko kliknete**. Najetí myší nebo
  zaměření tlačítka skript nenačte. Po kliknutí a výběru účtu zpracovává Google
  údaje podle vlastních zásad
  jako samostatný správce; Portfyl od něj (přes Firebase) dostane ověřený
  e-mail a jméno z účtu Google. Google nezískává přístup k vašim datům v
  Portfylu ani k jiným službám Google.
- **Váš broker** (např. Trading 212, Interactive Brokers, eToro) – jen pokud
  ho sami připojíte; posíláme mu vaše API přihlášení a dostáváme od něj
  údaje o účtu.
- **Discord** – jen pokud si nastavíte upozornění do Discordu.
- **Polymarket** – dnes ve Službě žádné rozhraní pro Polymarket není, takže
  mu nic neposíláme. Až takové rozhraní přidáme, předáme mu adresu vaší
  peněženky (veřejný identifikátor v blockchainu) jen po vašem výslovném
  souhlasu, protože Polymarket není na seznamu EU-U.S. Data Privacy Framework.
- **Poskytovatelé tržních a instrumentových dat** (např. Yahoo Finance, SEC
  EDGAR, Alpha Vantage, Shibui Finance a OpenFIGI, které převádí ISIN a burzu na
  ticker) – dostávají pouze tickery, ISIN nebo označení burzy a časová období;
  neposíláme jim vaše jméno, e-mail, identifikátor účtu, množství ani ceny,
  takže jim nepředáváme údaje, které by vás přímo identifikovaly, ani obsah
  portfolia. Vidí jen IP adresu našeho serveru, ne vaši.

Údaje můžeme předat také orgánům veřejné moci, pokud nám to ukládá zákon.

## 5. Předávání mimo EU

Někteří dodavatelé (Google, Cloudflare, Neon, PostHog, Sentry) jsou
společnosti z USA nebo mají podporu mimo EU. Neon ukládá naše data ve
Frankfurtu; do USA se mohou dostat jen při přístupu podpory dodavatele nebo
jeho mateřské společnosti. **Google Firebase Authentication
zpracovává údaje o přihlášení (e-mail, identifikátor účtu, hash hesla)
výhradně v USA**, takže každá registrace a přihlášení je předáním do USA.
Pro každého příjemce uvádíme právní titul předání:

| Příjemce | Právní titul předání |
|---|---|
| Google LLC (Firebase Authentication, Google Cloud; Google jako samostatný správce při přihlášení) | rozhodnutí Evropské komise o odpovídající ochraně podle **EU-U.S. Data Privacy Framework** (Google LLC je certifikován); záložně **standardní smluvní doložky** ve smlouvě o zpracování `[[OVĚŘIT: výpis ze seznamu DPF a přijetí doložek v konzoli, CHECK.md 5.9]]` |
| Cloudflare, Inc. | Data Privacy Framework (Cloudflare, Inc. je certifikován); záložně standardní smluvní doložky `[[OVĚŘIT: CHECK.md 5.9]]` |
| Databricks, Inc. a Neon, LLC (databáze) | Data Privacy Framework (Databricks, Inc. je certifikován); standardní smluvní doložky ve smlouvě o zpracování `[[OVĚŘIT: zda se Neon, LLC na certifikaci vztahuje, a přijetí doložek, CHECK.md 5.9]]`. Data jsou ve Frankfurtu, do USA se mohou dostat jen přístupem podpory |
| PostHog Inc. (jen se souhlasem; dnes vypnuto) | Data Privacy Framework (PostHog Inc. je certifikován); standardní smluvní doložky (modul 2) ve smlouvě o zpracování `[[OVĚŘIT: podepsat smlouvu o zpracování před zapnutím, CHECK.md 5.9]]` |
| Functional Software, Inc. (Sentry) | Data Privacy Framework (Functional Software, Inc. je certifikován) `[[OVĚŘIT: standardní smluvní doložky ve smlouvě o zpracování, CHECK.md 5.9]]` |
| Brevo SAS a jeho podzpracovatelé | Brevo SAS je francouzská společnost. Podzpracovatel v USA (Brevo, Inc.): Data Privacy Framework; podzpracovatelé v Indii: standardní smluvní doložky `[[OVĚŘIT: aktuální seznam podzpracovatelů a verze smlouvy o zpracování, CHECK.md 5.9]]` |
| Stripe, LLC | Data Privacy Framework (Stripe, LLC je certifikován); záložně standardní smluvní doložky `[[OVĚŘIT: CHECK.md 5.9]]` |
| Sold through Link, LLC (Link, Platební partner) | `[[OVĚŘIT: pod tímto názvem není na seznamu Data Privacy Framework; zjistit, zda předání kryjí standardní smluvní doložky Stripe, nebo jiný titul; otázka podpoře Stripe, CHECK.md 5.8 a 5.9]]` |
| Polymarket (až bude rozhraní, viz čl. 4) | výslovný souhlas s předáním podle čl. 49 odst. 1 písm. a) GDPR, vyžádaný před prvním předáním |

Rozsudek Tribunálu T-553/23 (Latombe) ze 3. 9. 2025 rámec Data Privacy
Framework potvrdil (žalobu zamítl). Proti němu běží odvolání C-703/25 P, které
dosud není rozhodnuto. Proto máme jako zálohu standardní smluvní doložky.
Kopii standardních smluvních doložek vám na žádost poskytneme na
support@portfyl.com; seznam certifikovaných společností EU-U.S. Data Privacy
Framework je na https://www.dataprivacyframework.gov.

## 6. Jak dlouho údaje uchováváme

| Údaje | Doba uložení |
|---|---|
| Účet, portfolia a všechna data v aplikaci | po dobu existence účtu; po vaší žádosti o smazání viz níže |
| Zálohy databáze | zálohy sloužící k obnovení databáze (Neon, průběžná záloha s obnovou k okamžiku v čase, PITR) uchovávají smazaná data nejvýše 7 dní, poté jsou nenávratně přepsána; historie obnovy je dnes nastavena na 6 hodin `[[OVĚŘIT: tarif Neon; u tarifu s delší historií ji nutno před přechodem ručně nastavit na nejvýše 7 dní]]`. Kdybychom databázi obnovovali ze zálohy, účty smazané po okamžiku obnovy před spuštěním znovu vymažeme. |
| Záznam o výmazu | jen náhodné identifikátory a čas výmazu a, dokud nesmažeme váš záznam zákazníka u Stripe, i identifikátor zákazníka u Stripe; 30 dní, déle jen do smazání záznamu u Stripe; slouží k tomu, abychom výmaz mohli zopakovat po obnově ze zálohy a doložit ho |
| Provozní záznamy (logy) | 30 dní, uložené v EU `[[ROZHODNOUT: platí až po přesunu logů do regionu EU, viz čl. 4]]`; neobsahují obsah portfolia ani hesla |
| Chybové záznamy (Sentry) | 90 dní, pak je Sentry automaticky smaže `[[OVĚŘIT: doba uchování podle tarifu Sentry]]` |
| Záznamy o přihlašovacích relacích (včetně prohlížeče, systému a země ze seznamu vašich zařízení) | relace končí po 30 dnech, po 14 dnech bez použití nebo odhlášením; záznam se pak smaže po 30 dnech |
| Záznam o přijetí podmínek (v pracovním prostoru) | po dobu existence účtu, smaže se s ním; jeho úzká kopie přežije smazání účtu jako důkazní záznam (viz řádek níže) |
| Nedokončená registrace | záznam o přijetí podmínek vytvořený před ověřením e-mailu odstraníme nejpozději po 14 dnech. Účet v přihlašovací službě Firebase, který nebyl ověřen ani dokončen, odstraníme automaticky po 14 dnech `[[OVĚŘIT: automatický úklid zatím není v provozu zapnut (nejdřív zkušební běh); před zveřejněním ověřit v provozu, CHECK.md]]` |
| Důkazní záznamy: přijetí podmínek, potvrzení věku alespoň 18 let, verze podmínek a zásad, odstoupení od smlouvy a vrácení peněz (čas, způsob, částka a měna) | **přežijí smazání účtu.** Vedeme je odděleně od dat v aplikaci, bez e-mailu, pod pseudonymním identifikátorem (klíčovaný otisk identifikátoru účtu) a s omezeným přístupem. **3 roky** od skončení smlouvy nebo smazání účtu (u záznamu o odstoupení a vrácení peněz od jeho vzniku), pokud šlo o účet, který platil nebo od smlouvy odstoupil s vrácením peněz; **1 rok** od smazání účtu u účtů bez platby. Lhůta neběží od vzniku záznamu o přijetí podmínek. Uchováváme je k prokázání uzavření smlouvy, poskytnutých informací, věku a odstoupení v případném sporu (čl. 6 odst. 1 písm. f) a čl. 17 odst. 3 písm. e) GDPR) |
| Čítače omezení počtu požadavků (klíčovaný otisk, ne samotná IP adresa) | do uplynutí příslušného časového okna (řádově minuty); prošlé záznamy se mažou každou hodinu |
| Záznamy o využití funkcí (rezervace limitů tarifu) | 90 dní po dokončení nebo uvolnění rezervace; nejpozději se smazáním účtu |
| Záznamy o doručení upozornění (např. do Discordu) | odeslané nebo definitivně neúspěšné záznamy 90 dní; nejpozději se smazáním účtu |
| Záznamy o odeslaných upozorněních na dividendy (aby se upozornění neposlalo dvakrát) | 400 dní; nejpozději se smazáním účtu |
| Dočasná data importu z Trading 212 (surové záznamy obchodů a dividend potřebné k dokončení a kontrole importu) | 14 dní po dokončení, selhání nebo zrušení synchronizace; starší podklady ke kontrole 90 dní; poslední podklad ke kontrole u každého připojení zůstává, dokud existuje účet; nejpozději se smazáním účtu |
| Transakční e-maily (Brevo) | my kopie odeslaných e-mailů neukládáme; doba uchování záznamů o doručení u Brevo `[[OVĚŘIT: doba uchování u Brevo]]` |
| Bezpečnostní záznamy (audit log) | po dobu existence účtu, smažou se spolu s ním |
| Požadavky na brokery (názvy brokerů, které nás požádáte podporovat) | po dobu existence účtu, smažou se spolu s ním |
| Pozvánky do uzavřené bety (e-mailová adresa, stav a časy pozvánky) | nejsou součástí pracovního prostoru; e-mailovou adresu smažeme 30 dní poté, co pozvánka vyprší nebo je zrušena; přijatou pozvánku držíme, dokud máte účet (během uzavřené bety vám umožňuje přihlášení), a smažeme ji ihned při smazání vašeho účtu. Po skončení uzavřené bety, tedy po spuštění veřejné registrace, smažeme všechny záznamy o pozvánkách, včetně přijatých |
| Záznamy o zkušebním období: otisky e-mailu a údajů o brokerovi | 90 dní **od vzniku otisku**. Smazáním účtu lhůta neběží znovu: otisk, který už existuje, se smaže, až uplyne jeho původních 90 dní. Otisk zůstává i po smazání účtu do konce této lhůty, aby stejná osoba nemohla zkušební období opakovat |
| Záznam o zkušebním období: otisk IP adresy | 30 dní **od vzniku otisku** (u IPv6 otisk prvních 64 bitů, u IPv4 celé adresy). Po tuto dobu slouží i k omezení počtu zkušebních období z jedné IP adresy: za 30 dní se z jedné IP adresy přizná nejvýše 5 zkušebních období |
| Záznam o zkušebním období pracovního prostoru (začátek, konec, důvod, značka odepření) | smaže se spolu s účtem |
| Záznamy doporučovacího programu (kód, propojení doporučovatele a pozvaného, stav doporučení, odměna) | `[[DOPLNIT: doba uchování a chování při smazání účtu doporučovatele i pozvaného; doplní se podle zprávy W3-a1 a rozhodnutí o RLS]]` |
| Komunikace s podporou | 1 rok od vyřízení. **Delší lhůta 3 roky od vyřízení** platí pro reklamace, odstoupení od smlouvy, stížnosti a žádosti podle GDPR (např. námitky), v rozsahu nutném k obhajobě právních nároků |
| Údaje o předplatném u nás (zákazník a předplatné: identifikátory u Platebního partnera, tarif, stav, konec období) | smažou se okamžitě spolu s pracovním prostorem |
| Technické záznamy o oznámeních od Stripe (identifikátor, typ a stav události a související objekt; bez jména, e-mailu a platebních údajů) | 90 dní od zpracování oznámení; nejsou součástí pracovního prostoru a smazáním účtu se nemažou, mažou se po uplynutí této lhůty. Obsahují identifikátory objektů u Stripe, proto je považujeme za pseudonymizované osobní údaje |
| Doklady, platební údaje, historie plateb a vracení peněz | uchovává Platební partner jako samostatný správce podle svých zásad a právních předpisů; my je neuchováváme |
| Naše účetní a daňové záznamy (např. vyúčtování výplat od Platebního partnera a záznamy o vratkách, pokud obsahují osobní údaje) | doklady podléhající zákonu o dani z přidané hodnoty **10 let** od konce zdaňovacího období, v němž se plnění uskutečnilo (§ 35 zákona o DPH); ostatní daňové záznamy po dobu lhůty pro stanovení daně (obvykle 3 až 10 let). Doklady o platbě vystavuje Platební partner, my uchováváme jen své záznamy. Právní základ: právní povinnost (čl. 6 odst. 1 písm. c) GDPR) `[[PRÁVNÍK: ověřit, jaké doklady podle § 35 zákona o DPH skutečně vedeme my a zda vedeme daňovou evidenci, nebo účetnictví (liší se lhůty)]]` |
| Analytická data (se souhlasem) | události nejvýše 1 rok; doba uchování profilu osoby v PostHogu `[[OVĚŘIT: PostHog profil sám nemažeme; ověří úloha T3.5 před zapnutím analytiky, dnes je vypnutá]]` (viz níže) |

**Smazání účtu:** Účet smažete v Nastavení → Data a soukromí. Z
bezpečnostních důvodů vás nejprve požádáme o nové přihlášení a po upozornění
o potvrzení smazání. Smazání proběhne okamžitě a nelze je vrátit zpět. Před
smazáním si můžete data bezplatně stáhnout v Nastavení → Data a soukromí
(JSON, nebo ZIP s CSV). Okamžitě
se odstraní data vašeho pracovního prostoru z databáze (portfolia, transakce,
poznámky, připojení k brokerům, záznam o přijetí podmínek v pracovním prostoru,
naše záznamy o předplatném, relace a bezpečnostní záznamy) i vaše
přihlašovací identita ve Firebase. Jen úzký důkazní záznam (viz níže) se
nemaže hned. Ze záloh databáze zmizí nejpozději po uplynutí doby uvedené výše.
Máte-li aktivní předplatné, smazáním se ihned ukončí; ve lhůtě pro odstoupení
(14 dnů, podmínky čl. 6.1) vám vrátíme zaplacenou cenu v plné výši
(podmínky, čl. 6.3 a 8.3a), později se zbývající část
období nevrací (podmínky, čl. 6 a 8.3). Tím nejsou dotčena vaše zákonná práva
při vadném plnění digitální služby.

**Co po smazání zůstává (výjimky z okamžitého výmazu):**

- **Důkazní záznamy** (přijetí podmínek, potvrzení věku alespoň 18 let,
  verze podmínek a zásad, odstoupení a vrácení peněz) – 3 roky od skončení
  smlouvy nebo smazání účtu (u záznamu o odstoupení a vrácení peněz od jeho
  vzniku) u účtů, které platily nebo odstoupily s vrácením peněz, 1 rok od
  smazání účtu u ostatních. Bez e-mailu, pod pseudonymním identifikátorem. Slouží k obhajobě
  právních nároků (čl. 17 odst. 3 písm. e) GDPR). Záznam obsahuje jen
  pseudonymní identifikátor (klíčovaný otisk), verze dokumentů, částky a časy,
  žádný e-mail ani jméno. Na žádost o přístup (čl. 15 GDPR) ho vydáme, pokud
  nám umožníte identifikaci (např. e-mailem, ze kterého otisk spočítáme)
  `[[PRÁVNÍK: ověřit, že je tento postup identifikace dostatečný]]`.
- **Záznamy proti zneužití zkušebního období** – klíčované otisky e-mailu a
  údajů o brokerovi 90 dní a otisk IP adresy 30 dní, vždy od vzniku otisku
  (smazání účtu lhůtu neprodlužuje). Nejde o vaše surové
  údaje, ale (protože je klíč u nás) o pseudonymizované osobní údaje; uchováváme
  je na základě oprávněného zájmu, aby stejná osoba nemohla zkušební období
  opakovat. Námitku nebo žádost o výmaz tohoto záznamu vyřídíme podle čl. 7.
- **Technické záznamy o oznámeních od Stripe** (viz tabulka výše).
- **Doklady a platební údaje u Platebního partnera** (Stripe/Link), který je
  samostatným správcem; váš záznam zákazníka u něj smažeme spolu s účtem a
  Stripe si podle svých zásad ponechá jen záznamy o platbách, které musí
  uchovávat ze zákona.
- **Záznam o výmazu** (náhodné identifikátory, čas výmazu, případně
  identifikátor zákazníka u Stripe), abychom výmaz mohli zopakovat po obnově ze
  zálohy a doložit ho – 30 dní, déle jen do smazání záznamu u Stripe.
- **E-maily u Brevo** – záznamy o doručení podle jeho doby uchování.
- **Analytický profil v PostHogu**, pokud jste udělili souhlas s analytikou:
  doba uchování `[[OVĚŘIT: viz tabulka výše]]`.
- **Komunikace s podporou** – 1 rok od vyřízení, u reklamací, odstoupení,
  stížností a žádostí podle GDPR 3 roky od vyřízení.
- **Účetní a daňové záznamy** – podle čl. 6 (u dokladů podle zákona o DPH
  10 let).
- **Provozní záznamy** – 30 dní.
- **Chybové záznamy v Sentry** – nejvýše 90 dní; neobsahují jméno, e-mail, IP
  adresu ani obsah portfolia.

Zrušení předplatného účet **nemaže** – účet se jen přepne na tarif Free.

## 7. Vaše práva

Máte právo:

- **na přístup** – zjistit, jaké údaje o vás zpracováváme;
- **na opravu** nepřesných údajů;
- **na výmaz** („být zapomenut“) – účet si můžete smazat sami v aplikaci;
  záznamy, které smazání účtu přežívají (viz čl. 6), vymažeme na vaši žádost,
  pokud neexistuje důvod je uchovat. Důkazní záznamy (přijetí podmínek,
  odstoupení, vrácení peněz) a záznamy, které musíme uchovat ze zákona,
  vymazat nemůžeme, dokud neuplyne jejich lhůta (čl. 17 odst. 3 písm. b) a e)
  GDPR);
- **na omezení zpracování**;
- **na přenositelnost a vydání obsahu** – data a obsah, které jste do Služby
  vložili nebo v ní vytvořili (včetně poznámek), si můžete kdykoli bezplatně
  stáhnout v běžně používaném strojově čitelném formátu (JSON, CSV), i po
  zrušení placeného předplatného a po odstoupení od smlouvy;
- **odvolat souhlas** (např. s analytikou) – kdykoli v nastavení cookies,
  aniž by to ovlivnilo předchozí zpracování;
- **podat stížnost** u Úřadu pro ochranu osobních údajů, Pplk. Sochora 27,
  170 00 Praha 7, `https://uoou.gov.cz`, nebo u dozorového úřadu v jiném
  členském státě EU – podle čl. 77 GDPR u úřadu v zemi vašeho obvyklého
  bydliště, místa výkonu zaměstnání nebo místa údajného porušení.

**Právo vznést námitku.** Proti zpracování, které provádíme na základě
oprávněného zájmu (zabezpečení, ochrana právních nároků, výše uvedené
záznamy proti zneužití zkušebního období a kontrola zneužití doporučovacího
programu), můžete kdykoli
vznést námitku na support@portfyl.com. Zpracování ukončíme, pokud
neprokážeme závažné oprávněné důvody, které převažují nad vašimi zájmy.

**Otisky proti zneužití zkušebního období.** Otisk je jednosměrný (klíčovaný)
a pseudonymizovaný: klíč i e-mail účtu držíme my, takže jde o osobní údaj a
vztahují se na něj vaše práva. Chcete-li, aby byl váš otisk odstraněn
(námitka nebo výmaz), napište z e-mailu, kterého se týká. U otisku brokera
**musíte uvést číslo účtu u brokera** (jen název brokera nestačí): po smazání
účtu je v záznamu pouze otisk čísla účtu bez vazby na e-mail, takže bez čísla
účtu ho nedokážeme dohledat. Takový otisk se pak smaže nejpozději automaticky
po 90 dnech od vzniku. Otisk z uvedeného údaje znovu vypočítáme a odpovídající
záznam odstraníme. Odpovíme jen na e-mailovou adresu, z níž žádost přišla, a
nesdělíme třetí osobě, zda otisk existoval. Po odstranění se může stát, že
opakované zkušební období nebude rozpoznáno; žádný jiný důsledek pro vás to
nemá.

O vyřízení každé žádosti o výmaz nebo námitky proti otisku vedeme stručnou
evidenci (datum, druh žádosti, výsledek, datum výmazu). Neukládáme do ní váš
smazaný e-mail ani otisk.

Žádosti posílejte na **support@portfyl.com**. Odpovíme do 1 měsíce; v
odůvodněných případech můžeme lhůtu prodloužit o další dva měsíce a o
prodloužení vás předem informujeme. Abychom
ochránili váš účet, můžeme vás požádat o ověření, že žádost posíláte z
e-mailu svého účtu.

## 8. Cookies a úložiště v prohlížeči

**Nezbytné nebo vámi vyžádané (bez souhlasu, § 89 odst. 3 zákona
č. 127/2005 Sb.)** – bez nich Služba nefunguje nebo by si nezapamatovala vaše
nastavení:

| Název | Typ | K čemu slouží | Doba |
|---|---|---|---|
| `__Host-portfyl_session` | cookie | udržení přihlášení (náhodný identifikátor relace) | nejvýše 30 dní (po 14 dnech bez použití končí dříve) |
| `portfyl_analytics_consent` | cookie první strany, sdílená mezi `portfyl.com` a subdoménami | zapamatování vaší volby souhlasu s analytikou; ukládá rozhodnutí (přijato nebo odmítnuto), verzi textu lišty a čas rozhodnutí (ve tvaru `rozhodnutí.verze.čas`, čas jako unixové sekundy), abychom souhlas dokázali prokázat; starší hodnota bez verze a času (jen „přijato“ nebo „odmítnuto“) se dál čte jako platné rozhodnutí | 180 dní |
| `sb_theme`, `sb_theme_style`, `sb_palette`, `sb_currency`, `sb_portfolio_id`, `sb_view_mode`, `portfyl_language`, `portfyl_landing_language` | localStorage | vzhled, měna, vybrané portfolio, režim zobrazení a jazyk aplikace a úvodní stránky | dokud je nesmažete |
| `portfyl_intended_broker` | localStorage | zapamatování brokera, kterého jste si zvolili před registrací `[[PRÁVNÍK: DirectCase u této položky upozorňuje na slabší oporu ve výjimce „nezbytné“ podle § 89 odst. 3; viz odpověď 7.3]]` | dokud ho nesmažete nebo nevytvoříte první portfolio |
| `portfyl_onboarding_connect` | localStorage | zapamatování, že jste při úvodním nastavení vybrali připojení brokera (jen klíč brokera a čas), aby se krok po zavření karty nebo návratu z platby znovu otevřel | 24 hodin, poté se smaže při dalším čtení |
| `portfyl_preferences_confirmed` | localStorage | zapamatování, že jste potvrdili jazyk a měnu | dokud ho nesmažete |
| `portfyl_trial_notice:<workspaceId>` | localStorage | zapamatování, že jste oznámení o zkušebním období zavřeli | dokud ho nesmažete |
| `sb_dashboard_layout_v3`, `sb_dashboard_widget_order_v4`, `sb_dashboard_widgets_hidden`, `sb_dashboard_phone_open_v1`, `sb_stock_report_sections`, `sb_stock_report_tabs`, `sb_bottom_nav_items` | localStorage | rozložení přehledu, nastavení detailu akcie a spodní lišty na telefonu | dokud je nesmažete |
| `sb_dismissed_alerts:<portfolioId>` | localStorage | které signály na přehledu jste zavřeli | dokud je nesmažete |
| `portfyl.pastDueHidden.<workspaceId>`, `portfyl_stale_build_reload_at`, `portfyl_landing_suggestion_dismissed` | sessionStorage | skrytí upozornění na neprošlou platbu, jednorázové znovunačtení po nasazení nové verze a skrytí nabídky jazyka na úvodní stránce | do zavření karty prohlížeče |
| `__cf_bm` a další cookies Cloudflare | cookie | ochrana proti robotům a útokům | nejvýše 30 minut |

**Analytické (jen se souhlasem)** – PostHog Cloud EU. Ukládají se pouze po
tom, co analytiku přijmete:

| Název | Typ | K čemu slouží | Doba |
|---|---|---|---|
| `ph_<projekt>_posthog` | cookie a localStorage | identifikátor návštěvníka a relace pro analytiku | dle PostHogu, typicky 1 rok |
| `portfyl_captured_once:*`, `portfyl_activation_v1:*` | localStorage | aby se jednorázové události neposlaly dvakrát a aby se zapamatoval stav aktivace | dokud je nesmažete |

Měříme pouze předem určený seznam událostí (např. „otevřel ukázku“,
„vytvořil portfolio“). Po přihlášení je spojujeme s interním identifikátorem
vašeho účtu (pseudonym), nikoli s e-mailem ani jménem. Nikdy nesbíráme
e-mail, jméno, obsah portfolia, transakce, částky ani poznámky. Nahrávání
obrazovky je vypnuté. **Pokud analytiku odmítnete nebo se ještě
nerozhodnete, do PostHogu neodesíláme nic** a žádné analytické cookies ani
úložiště se nevytvářejí.

**Přihlášení přes Google.** Skript Google pro přihlášení (Google Identity
Services) se načte, **až když kliknete na tlačítko „Pokračovat přes Google“**,
a dále když jako uživatel přihlášený přes Google v okně pro smazání
pracovního prostoru kliknete na „Potvrdit přes Google“ (kvůli novému ověření
totožnosti před smazáním). Najetí myší ani zaměření tlačítka skript nenačte
Teprve po kliknutí Google obdrží vaši IP adresu a
údaje o prohlížeči a může ukládat vlastní údaje v prohlížeči podle svých zásad
(viz čl. 4). Uživatelům s heslem se skript Google v okně pro smazání nenačítá. Jde o službu, kterou si výslovně vyžádáte, proto k tomu
nepotřebujeme souhlas (§ 89 odst. 3 zákona č. 127/2005 Sb.). Portfyl tyto údaje
nevidí.

Při vytvoření nového účtu běží ve vašem prohlížeči kontrola proti robotům
Cloudflare Turnstile (skript a rám Cloudflare, `challenges.cloudflare.com`) a
jednorázový výsledek ověřujeme u Cloudflare, kterému předáváme vaši IP adresu
a údaje z prohlížeče. Portfyl si k tomu nic neukládá. Cloudflare je u DNS, sítě
a ochrany náš zpracovatel (čl. 4); u Turnstile může údaje použít i k vlastním
účelům (zlepšování služby, rozpoznávání robotů) a pak by byl v této části
samostatným správcem `[[OVĚŘIT: aktuální podmínky Turnstile a smlouva o
zpracování Cloudflare, co Turnstile v prohlížeči ukládá a čte a k jakému účelu;
podle toho se rozhodne o roli a o souhlasu; odpovědi DirectCase 7.1 a 8.5, CHECK.md
5.9]]`. `[[PRÁVNÍK: spadá kontrola zařízení v Turnstile pod výjimku „nezbytně
nutné“ podle ePrivacy?]]`

Reklamní ani sledovací cookies třetích stran nepoužíváme.

## 9. Zabezpečení

Data chráníme mimo jiné šifrovaným spojením (HTTPS), šifrováním API klíčů a
webhooků pomocí klíčů spravovaných v Google Cloud KMS, oddělením dat
jednotlivých uživatelů na úrovni databáze, odvolatelnými relacemi a
záznamem bezpečnostních událostí. Z provozních záznamů vylučujeme obsah
portfolií a tajné údaje.

## 10. Změny zásad

Zásady můžeme aktualizovat. O podstatných změnách vás informujeme e-mailem
nebo v aplikaci předem. Aktuální verze je vždy na https://portfyl.com/privacy.

## Related

- Architecture: [[Account deletion and data lifecycle]] · [[Secrets and security]] · [[Portfyl]]
- Code: [[data_retention]] · [[workspace_export]] · [[account_deletion]]
- Docs: [[legal/privacy-policy-en]] · [[compliance/data-processing-inventory]]
