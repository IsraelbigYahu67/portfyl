# Co vibe-coded SaaS aplikacím obvykle chybí (research)

**Datum:** 2026-12-03 · **Typ:** pouze výzkum (zatím žádné srovnání s Portfylem)

Výzkum proběhl na webu ve 4 větvích najednou: bezpečnost, provoz, právo a platby, UX a růst.
Výsledky jsou sloučené a bez duplicit, celkem 195 bodů.

**Jak číst značky:**
- **[S]**: podloženo studií nebo skutečným incidentem (zdroje jsou v sekci 9).
- **[P]**: běžně uznávaná dobrá praxe bez konkrétní studie.
- **(ověřit)**: právní nebo datový údaj ze sekundárního zdroje. Před použitím ho zkontroluj v originále nebo s právníkem.
- Většina procent pochází od firem, které prodávají bezpečnostní nebo analytické nástroje. Ber je jako orientační.

Formát bodu: *co chybí* → **Proč** → **Ověř** (jak to rychle zkontrolovat).

---

## 0. Top 15 (kdyby nebyl čas na nic jiného)

1. Klíče a tajné hodnoty ve frontendu nebo v gitu.
2. Chybí kontrola vlastnictví dat: změníš ID v URL a vidíš cizí data (IDOR, chybné RLS).
3. Přihlášení nebo admin práva se ověřují jen v prohlížeči.
4. Žádný rate limit na login, reset hesla a drahá API.
5. Produkce a vývoj sdílí jednu databázi a AI agent má právo mazat.
6. Zálohy neexistují nebo nikdy nebyly otestované obnovou.
7. Žádné hlášení chyb ani alerty, takže o chybách se dozvíš od naštvaných uživatelů.
8. Webhook plateb nemá ověřený podpis a stejná událost se může zpracovat dvakrát.
9. Výdaje za cloud a API nemají žádný strop.
10. Zásady ochrany soukromí vygenerovalo AI a neodpovídají tomu, co aplikace opravdu dělá.
11. Smazání účtu nesmaže data všude.
12. Cookie lišta je špatně a analytika se spustí ještě před souhlasem.
13. Chybí spotřebitelské náležitosti EU: odstoupení, „tlačítko pro odstoupení“, snadné zrušení.
14. Nový uživatel vidí prázdný dashboard bez návodu.
15. Aplikace je pro vyhledávače a sociální sítě prázdná stránka (chybí prerender a OG tagy).

---

## 1. Bezpečnost

### 1.1 Tajné klíče
1. **Natvrdo zapsané nebo výchozí klíče** [S]
   - *Co chybí:* aplikace používá JWT klíč typu `supersecretkey`, výchozí admin `password123`, nebo náhradní hodnotu, když proměnná prostředí chybí.
   - **Proč:** z uhodnutého klíče jde podvrhnout adminský token. Invicti našlo `supersecretkey` v 1 182 z ~20 000 aplikací.
   - **Ověř:** prohledej kód (grep) na `secret`, `changeme`, `password123`. Bez klíče má aplikace spadnout, ne použít výchozí hodnotu.
2. **Serverové klíče v kódu frontendu** [S]
   - *Co chybí:* klíč `service_role` od Supabase, Stripe secret nebo OpenAI klíč je v klientském JS, často přes prefix `VITE_` / `NEXT_PUBLIC_`.
   - **Proč:** takový klíč obchází veškerá oprávnění, kdo ho najde, má celou databázi. Escape našlo přes 400 uniklých klíčů v 5 600 aplikacích.
   - **Ověř:** po buildu prohledej `dist/` na `sk_live`, `service_role`, `eyJ`, `AKIA`.
3. **Klíče v historii gitu, v `.env` nebo na webu** [S/P]
   - *Co chybí:* commitnutý `.env`, veřejné `/.git/config`, klíče vložené do promptu nebo chatu.
   - **Proč:** vývojáři s AI podle Apiiro vystaví přístupové údaje ke cloudu asi 2× častěji.
   - **Ověř:** projdi celou historii nástrojem `gitleaks` nebo `trufflehog` a zkus otevřít `/.env` na produkci.
4. **„Veřejný“ klíč brán jako ochrana** [S]
   - *Co chybí:* anon klíč Supabase a konfigurace Firebase jsou veřejné záměrně. Chránit musí přístupová pravidla, ne to, že klíč „nikdo nezná“.
   - **Ověř:** u každého veřejného klíče zkontroluj pravidla, ne to, jestli je schovaný.

### 1.2 Autorizace (kdo smí vidět co)
5. **Vypnuté RLS** (oprávnění na úrovni řádků) [S]
   - *Co chybí:* tabulky vytvořené přes SQL nebo API nemají v Supabase RLS zapnuté automaticky.
   - **Proč:** je to nejčastější skutečná příčina úniků. CVE-2025-48757 zasáhla ~170 z 1 645 aplikací z Lovable. UpGuard našel 16 326 Supabase databází s veřejně čitelnými tabulkami.
   - **Ověř:** najdi tabulky bez RLS a zkus každou přečíst bez přihlášení.
6. **RLS existuje, ale je napsané špatně** [S]
   - *Co chybí:* `using (true)`, politika jen na SELECT, chybí `WITH CHECK` u zápisu, nebo obrácená logika.
   - **Proč:** jedna aplikace z Lovable pouštěla nepřihlášené a blokovala přihlášené. Uniklo 18 697 uživatelů.
   - **Ověř:** pro každou tabulku a operaci test „Alice nepřečte ani nezmění data Boba“.
7. **IDOR / BOLA** [S]
   - *Co chybí:* API ověří „je přihlášený“, ale ne „tenhle objekt mu patří“.
   - **Proč:** tvoří 11–28 % nalezených zranitelností (Xint).
   - **Ověř:** přihlas se jako A a zopakuj requesty s ID objektů uživatele B.
8. **Oprávnění kontrolovaná jen v prohlížeči** [S]
   - *Co chybí:* příznak `isAdmin` v localStorage, skryté admin stránky bez kontroly na serveru.
   - **Ověř:** zavolej každý endpoint přes `curl` bez tokenu. Musí vrátit 401 nebo 403.
9. **Mass assignment** [S/P]
   - *Co chybí:* API přijme z těla requestu `role`, `is_admin`, `plan`, `price` nebo `workspace_id`.
   - **Proč:** Apiiro hlásí o 322 % víc cest k získání vyšších oprávnění.
   - **Ověř:** pošli tato pole navíc při registraci a v profilu. Schémata mají mít povolený jen výslovný seznam polí.
10. **Chyby v obchodní logice** [S]
    - *Co chybí:* jde zadat záporné množství nebo cenu, kupón jde použít opakovaně, krok platby jde přeskočit.
    - **Proč:** v testu Tenzai 4 z 5 AI agentů povolily záporné množství.
    - **Ověř:** zkus záporné, nulové a obří hodnoty. Ceny a nároky počítej jen na serveru.
11. **Díra v samotné platformě** [S]
    - *Co chybí:* počítání s tím, že platforma sama může mít díru. Base44 umožnil registraci do soukromé aplikace bez SSO. Lovable 48 dní odhaloval kód a přístupové údaje k databázím cizích projektů.
    - **Ověř:** sleduj bezpečnostní oznámení platformy a nedávej klíče do zdrojáků, které hostuje platforma.
12. **Interní nástroje veřejně bez přihlášení** [S]
    - *Co chybí:* admin, Swagger nebo debug routy dostupné z internetu.
    - **Ověř:** projdi nepřihlášený svoje domény a zkus `/docs`, `/openapi.json`, `/admin`, `/debug`.

### 1.3 Přihlašování a sessions
13. **Vlastnoručně psaná autentizace** [P]
    - *Co chybí:* pomalé a solené hashe hesel, krátce platné tokeny, možnost tokeny zneplatnit.
    - **Ověř:** použij managed poskytovatele identity. Sessions mají být na serveru a dají se zrušit.
14. **Chybí CSRF ochrana a správné vlajky cookies** [S/P]
    - *Co chybí:* jeden scan našel chybějící CSRF v 70 % ze 100 aplikací. Cookies bez `HttpOnly`, `Secure`, `SameSite`, `__Host-`.
    - **Ověř:** podívej se na `Set-Cookie` a zkus POST z cizí domény.
15. **Slabý reset hesla** [P]
    - *Co chybí:* token jde použít znovu, nevyprší, odkaz se skládá z hlavičky `Host`, staré sessions po změně hesla zůstanou, e-mail jde změnit bez nového přihlášení.
    - **Proč:** je to nejčastější cesta k ukradení účtu.
    - **Ověř:** použij token dvakrát, počkej na vypršení, podvrhni `Host`.
16. **Výčet uživatelů** [P]
    - *Co chybí:* stejná hláška a stejná doba odpovědi pro existující i neexistující e-mail při loginu, registraci a resetu.
    - **Ověř:** porovnej odpovědi pro oba případy.
17. **Chybí 2FA a nové ověření u citlivých akcí** [P]
    - *Co chybí:* smazání účtu, změna e-mailu nebo vytvoření API klíče proběhne bez čerstvého přihlášení.
18. **Chybí ochrana proti botům při registraci** [P]
    - *Co chybí:* captcha nebo Turnstile, ověření e-mailu, blokace jednorázových e-mailů.
    - **Proč:** falešné účty vysávají free tier a triály.

### 1.4 Rate limiting a zneužití
19. **Žádné limity na login, reset a OTP** [S]
    - *Co chybí:* podle Tenzai se o rate limiting pokusila jen 1 z 15 aplikací, a i ta šla obejít.
    - **Proč:** útočník může zkoušet hesla hrubou silou a zahlcovat cizí schránky e-maily z resetu.
    - **Ověř:** pošli 100 rychlých requestů. Očekávej odpověď 429.
20. **Zneužití placených API** [P]
    - *Co chybí:* AI funkce, e-maily, SMS nebo geokódování nemají kvótu na uživatele ani strop výdajů.
    - **Proč:** jeden skript ti může vyrobit obří účet.
    - **Ověř:** nastav strop u poskytovatele a kvótu na uživatele.
21. **Drahé endpointy bez stránkování a limitů** [S]
    - *Co chybí:* omezení obřího `page_size`, neomezených exportů a gigantických requestů.
    - **Proč:** přetížení (DoS) patří k nejčastějším nálezům (Xint).

### 1.5 Vstupy a injekce
22. **SSRF** [S]
    - *Co chybí:* seznam povolených adres pro stahování z URL (náhled odkazu, „import z URL“, webhooky).
    - **Proč:** v testu Tenzai SSRF zavedlo všech 5 AI agentů. Vede to k metadatům cloudu a interním službám.
    - **Ověř:** zadej `http://169.254.169.254/` a `http://localhost`.
23. **SQL injection a XSS** [S]
    - *Co chybí:* AI je dělá méně často, než by se čekalo. Veracode ale zjistil, že AI v 86 % případů neochránilo kód proti XSS.
    - **Ověř:** statická analýza kódu (SAST) plus ruční testovací vstupy. Parametrizované dotazy a escapování frameworkem.
24. **Validace jen ve formuláři** [S]
    - *Co chybí:* kontrola vstupů na serveru (chyběla ve 28 % aplikací v jednom scanu).
    - **Ověř:** pošli API rozbitý JSON, špatné typy a dlouhé řetězce.
25. **Prompt injection** [P]
    - *Co chybí:* u AI funkcí se výstup modelu vykreslí jako HTML nebo spustí, a model má široký přístup k nástrojům.
    - **Ověř:** všechno, co model čte, ber jako nedůvěryhodné. Nástroje dostanou jen nutná práva.

### 1.6 Hlavičky a CORS
26. **Chybí bezpečnostní hlavičky** (CSP, HSTS, X-Frame-Options) [S]
    - **Proč:** AI generuje kód aplikace, ne konfiguraci hostingu.
    - **Ověř:** securityheaders.com nebo `curl -I`.
27. **CORS `*` nebo zrcadlený Origin s credentials** [S]
    - *Co chybí:* správně nastavené CORS. Astra ho našla špatně ve všech 4 testovaných AI aplikacích.
    - **Ověř:** pošli request s `Origin: https://evil.example` a podívej se, co se vrátí.

### 1.7 Soubory a úložiště
28. **Veřejné buckety** [S]
    - *Co chybí:* soukromý bucket. Aplikace Tea vyzradila přes otevřený Firebase bucket ~72 000 fotek včetně dokladů.
    - **Ověř:** zkus bucket vypsat anonymně. Používej podepsané URL s krátkou platností.
29. **Slabá kontrola nahrávaných souborů** [P]
    - *Co chybí:* kontrola obsahu místo důvěry v příponu, limit velikosti, servírování z jiné domény, vlastní názvy souborů místo názvů od uživatele.
    - **Ověř:** nahraj `.html`, `.svg` a přejmenovaný skript.

### 1.8 Závislosti
30. **Vymyšlené balíčky („slopsquatting“)** [S]
    - *Co chybí:* kontrola, že balíček opravdu existuje. AI doporučuje neexistující balíčky v 5 až 25 % případů a útočník je může zaregistrovat.
    - **Ověř:** u nové závislosti stáří, počet stažení, repozitář, správci.
31. **Nepinnuté a neauditované závislosti** [P]
    - **Ověř:** `npm audit`, `pip-audit` nebo `osv-scanner` v CI, lockfile s hashi.

### 1.9 Webhooky, platby a joby
32. **Webhook bez podpisu nebo zpracovaný dvakrát** [S/P]
    - **Proč:** kdokoli pošle falešné „platba proběhla“ a dostane placený plán.
    - **Ověř:** nepodepsaný POST musí webhook odmítnout. Druhé poslání stejné události nesmí nic změnit.
33. **Nárok na funkce se kontroluje jen v UI** [P]
    - **Ověř:** zavolej prémiový endpoint jako free uživatel.
34. **Cron a job endpointy bez ochrany** [P]
    - *Co chybí:* `/api/cron/*` jde zavolat veřejně. Endpoint má vyžadovat sdílený klíč nebo OIDC.

### 1.10 Logy
35. **Citlivá data v lozích a detailní chyby uživateli** [P]
    - *Co chybí:* tokeny, hesla a celá těla requestů nemají v logu co dělat a stack trace nemá vidět uživatel.
    - **Ověř:** prohledej logy na `Authorization` a `password`.
36. **Chybí audit trail** [P]
    - *Co chybí:* záznam přihlášení, změn rolí a exportů.
    - **Ověř:** zkus zpětně rekonstruovat simulovaný incident.

---

## 2. Data, provoz a spolehlivost

### 2.1 Bezpečnost dat
37. **Produkce a vývoj sdílí databázi nebo přístupové údaje** [S]
    - **Proč:** to byla hlavní příčina incidentu Replit/SaaStr (2025), kdy AI agent smazal produkční databázi během zmrazení kódu.
    - **Ověř:** vývoj, CI a produkce mají každé jiný server, roli i heslo.
38. **AI agent má destruktivní práva** [S]
    - *Co chybí:* omezení toho, co agent smí. V PocketOS agent našel příliš silný token a jedním voláním smazal produkční volume i zálohy. U DataTalks.Club produkci smazal `terraform` s auto-approve.
    - **Ověř:** jaké tokeny agent vidí? Zapni `deletion_protection` nebo `prevent_destroy`.
39. **Zálohy chybí, nebo jsou na stejném místě jako data** [S]
    - **Proč:** když jeden příkaz smaže databázi i zálohu, zálohu nemáš.
    - **Ověř:** existuje kopie mimo dosah tokenů agenta?
40. **Neznáš okno obnovy k bodu v čase (PITR)** [P]
    - **Proč:** free tarify mívají krátké okno, nebo žádné.
    - **Ověř:** zapiš si okno v hodinách. Je delší než doba, za kterou chybu vůbec zjistíš?
41. **Obnova ze zálohy nebyla nikdy vyzkoušená** [S]
    - **Proč:** u výpadku GitLabu (2017) zálohovací postupy selhaly a zachránil je náhodný snapshot.
    - **Ověř:** tento měsíc obnov zálohu a změř, jak dlouho to trvá.
42. **Ručně dělané migrace** [P]
    - *Co chybí:* verzované migrace, kontrola schématu při startu, postup „nejdřív přidat, pak odebrat“.
    - **Ověř:** dá se prázdná databáze postavit jen z migrací?
43. **Všude tvrdé mazání a žádný audit** [P]
    - **Proč:** nevíš, kdo co smazal, a nemůžeš to vrátit.
44. **Netestovaná izolace zákazníků** [S]
    - **Ověř:** dotazy jako anonym a jako zákazník B musí vrátit 0 řádků zákazníka A.

### 2.2 Prostředí a nasazování
45. **Chybí staging, nasazuje se rovnou do produkce** [S]
    - **Proč:** Replit zavedl povinný staging až po incidentu.
46. **Chybí CI brána** [S]
    - *Co chybí:* testy, lint, typy, audit a build povinné před merge.
    - **Proč:** podle DORA 2025 AI zvyšuje rychlost dodávek, ale i jejich nestabilitu.
47. **Testy jen pro šťastnou cestu** [S]
    - *Co chybí:* testy peněz, oprávnění, izolace zákazníků a webhooků.
    - **Proč:** 66 % vývojářů nejvíc trápí AI výstup, který je „skoro správně“ (Stack Overflow 2025).
48. **Chybí rychlý rollback** [P]
    - **Ověř:** zkus nanečisto vrátit předchozí verzi a změř čas.
49. **Chybí feature flagy a vypínače** [P]
    - **Ověř:** jde rizikovou nebo drahou funkci vypnout do 5 minut bez nasazení?
50. **Klíče bez správy** [S]
    - *Co chybí:* správce tajných hodnot a jejich pravidelná výměna. Místo toho leží v repozitáři nebo v chatu.

### 2.3 Monitoring
51. **Chybí hlášení chyb** (Sentry apod., backend i frontend) [P]
    - **Ověř:** vyhoď v produkci testovací chybu. Dozvíš se o ní do minuty?
52. **Nestrukturované logy, šum, osobní údaje v lozích** [P]
    - **Ověř:** najdeš všechny řádky logu jednoho requestu do 2 minut?
53. **Chybí hlídání dostupnosti, health checky a heartbeat cronů** [P]
    - **Proč:** cron, který týden neběží, nikdo neuvidí.
54. **Alerty nikam nechodí** [P]
    - **Ověř:** kdo dostane alert ve 3 ráno?
55. **Není vidět stav externích služeb** [P]
    - *Co chybí:* rychlé rozlišení „naše chyba“ od „výpadek poskytovatele“.

### 2.4 Výkon a škálování
56. **N+1 dotazy** [P]
    - *Co chybí:* jde o nejčastější problém škálování AI backendů. S 10 řádky ho nevidíš.
    - **Ověř:** zapni logování dotazů. Roste jejich počet s počtem řádků?
57. **Chybí indexy** na cizích klíčích a na sloupcích pro filtrování a řazení [P]
    - **Ověř:** `EXPLAIN ANALYZE` a `pg_stat_statements`.
58. **Chybí stránkování a limity** [P]
    - **Proč:** jeden velký účet shodí sdílenou instanci.
59. **Chybí cache pro data od třetích stran** [P]
    - **Proč:** bez ní každé zobrazení stránky volá cizí API.
60. **Pomalá práce běží přímo v requestu** [P]
    - *Co chybí:* fronta úloh, opakování pokusů, odkladiště neúspěšných úloh, limit souběhu.
61. **Chybí timeouty, opakování s pauzami a pool spojení** [P]
    - **Proč:** opakování bez stropu vyvolá lavinu requestů. Počet instancí × velikost poolu nesmí přesáhnout limit databáze.
62. **Blokující kód v async cestě** [P]
    - **Proč:** pod zátěží zamrzne celá instance.

### 2.5 Kontrola nákladů
63. **Jen upozornění na rozpočet, žádný tvrdý strop** [S]
    - **Proč:** Google sám píše, že upozornění výdaje nezastaví.
    - **Ověř:** upozornění na 50/90/100 % a maximální počet instancí u serverless.
64. **Drahá API bez kvót, která jde zneužít** [P]
65. **Cron a backfill joby žerou zdroje** [P]
    - **Proč:** job každou minutu vyčerpá free kvótu a databáze s placeným výkonem kvůli němu nikdy „neusne“.
66. **Překvapení na free tarifu** [P]
    - **Ověř:** u každého dodavatele si zapiš limit, aktuální spotřebu a co se stane při 100 %.

### 2.6 E-maily
67. **Chybí SPF, DKIM a DMARC, nebo nesedí na doménu odesílatele** [S]
    - **Proč:** Gmail a Yahoo vyžadují SPF a DKIM. Hromadní odesílatelé (~5 000 e-mailů denně na Gmail) i DMARC.
    - **Ověř:** pošli test na Gmail a v „Zobrazit originál“ hledej 3× PASS.
68. **Chybí Postmaster Tools a oddělená subdoména pro marketing** [S]
    - **Proč:** stížnosti na spam mají být pod 0,3 %, ideálně pod 0,1 %.
69. **Neřeší se nedoručitelné adresy a stížnosti** (chybí seznam adres, kam se už neposílá) [P]
70. **Chybí odhlášení na jedno kliknutí u marketingových e-mailů** [S]
    - *Co chybí:* odhlášení musí platit do 2 dnů. Transakční e-maily jsou výjimka.

### 2.7 Závislost na třetích stranách
71. **Výpadek poskytovatele = výpadek aplikace** [P]
    - *Co chybí:* automatické odpojení vadné služby, záložní data ze staré cache, omezený režim UI.
    - **Ověř:** v testu zablokuj každého poskytovatele a podívej se, co uvidí uživatel.
72. **Webhook zpracuje stejnou událost dvakrát** [S]
    - **Proč:** Stripe doručuje „aspoň jednou“, duplicity jsou normální.
    - **Ověř:** přehraj stejnou událost dvakrát. Podruhé se nesmí nic stát.
73. **Neoficiální nebo scrapovaný zdroj dat bez zálohy** [P]
    - **Ověř:** co se stane, když zdroj zítra zmizí?

### 2.8 Řešení incidentů
74. **Chybí status page a šablona oznámení** [P]
75. **Chybí návody pro krizové situace** (obnova, rollback, výměna klíčů, zaseknutý job) [P]
    - **Ověř:** zvládne to podle dokumentu někdo jiný než ty?
76. **Jediný člověk na pohotovosti a žádné rozbory po incidentech** [P]

### 2.9 Udržovatelnost kódu
77. **Duplicitní kód, ubývá refaktoringu** [S]
    - **Proč:** podle GitClear se duplicitní bloky delší než 5 řádků v roce 2024 zosminásobily.
    - **Ověř:** `jscpd` a sleduj číslo v čase.
78. **Nikdo kódu nerozumí** [S]
    - **Proč:** podle studie METR byli zkušení vývojáři s AI o 19 % pomalejší, i když si mysleli opak. AI silně věří jen 3 % vývojářů (DORA).
79. **Dokumentace zastarává** a nemění se spolu s kódem [P]
80. **Chybí lockfile, pravidelné aktualizace a kontrola zranitelností** [P]
81. **Mrtvý kód a nepoužívané funkce** [P]
    - **Proč:** každá zbytečná routa je další místo, kudy se dá zaútočit.

### 2.10 Integrita dat
82. **Peníze uložené jako float** [P]
    - **Ověř:** hledej `float` u částek. Má tam být `NUMERIC` nebo celé haléře či centy.
83. **Nejednotné zaokrouhlování a převody měn** [P]
    - **Proč:** součty v různých pohledech nesedí a historie se mění podle dnešního kurzu.
84. **Chyby s časovými pásmy** [P]
    - *Co chybí:* `timestamptz`, ukládání v UTC, testy kolem změny letního času a konce měsíce.
85. **Import zapíše stejná data dvakrát** [P]
    - **Ověř:** naimportuj stejný soubor dvakrát. Podruhé se nesmí nic přidat.
86. **Chybí pravidelné porovnání dat** [P]
    - *Co chybí:* kontrola, že součty a stavy sedí mezi tabulkami i vůči poskytovateli, například Stripe proti nárokům v aplikaci.

---

## 3. Právo a ochrana soukromí (EU a ČR)

> Výzkum, ne právní rada. Body označené (ověřit) zkontroluj s právníkem.

### 3.1 Právní stránky a identifikace
87. **Zásady ochrany soukromí neodpovídají realitě** [S]
    - *Co chybí:* AI šablona typicky vynechá právní základ ke každému účelu, dobu uchování, příjemce a zpracovatele, předávání mimo EU, právo stížnosti u ÚOOÚ a kontakt.
    - **Proč:** porušuje to čl. 13 a 14 GDPR. Testy Termly a CookieYes ukázaly, že zásady z ChatGPT nesplňovaly GDPR.
    - **Ověř:** je každá tabulka, každé SDK a každé odchozí volání popsané v zásadách?
88. **Mezery v obchodních podmínkách** [P]
    - *Co chybí:* smluvní strana, rozhodné právo, cena s DPH, obnovování a rušení, poučení o odstoupení, omezení odpovědnosti (u spotřebitelů omezené), co se stane s daty po ukončení.
89. **Chybí identifikace podnikatele** [P]
    - *Co chybí:* obchodní jméno, sídlo, IČO, zápis v rejstříku, DIČ, kontaktní e-mail.
    - **Proč:** vyžaduje to směrnice o e-commerce a zákon 480/2004 Sb. (ověřit).
90. **Zastaralé informace o řešení sporů** [P]
    - *Co chybí:* aktuální text. Odkaz na platformu ODR je mrtvý (zrušena 2025, ověřit) a chybí zmínka o ČOI jako mimosoudním orgánu.
91. **Chybí seznam zpracovatelů** [P]
    - *Co chybí:* hosting, databáze, přihlášení, e-mail, platby, analytika a datové zdroje, každý s místem a účelem.
92. **Chybí smlouvy o zpracování (DPA)** s dodavateli (čl. 28 GDPR) [P]
93. **Zásady cookies neuvádějí skutečné cookies a localStorage** [P]
    - **Proč:** ePrivacy se týká jakéhokoli ukládání do zařízení, nejen cookies.
94. **Chybí verze podmínek a důkaz souhlasu** [P]
    - *Co chybí:* v databázi uložená verze podmínek a čas souhlasu u každého uživatele. Uživatelé se nedozví o změnách.

### 3.2 GDPR v provozu
95. **Chybí tabulka „účel → právní základ → doba uchování“** [P]
96. **Export dat je neúplný nebo jen ruční** (čl. 15 a 20) [P]
    - **Ověř:** porovnej export se všemi tabulkami, kde jsou data uživatele.
97. **Smazání účtu nesmaže všechno** [P]
    - *Co chybí:* smazání i v měkce smazaných záznamech, lozích, analytice, u e-mailového dodavatele, ve Stripe a u poskytovatele přihlášení. Zdokumentované výjimky, které musíš ze zákona uchovat (faktury).
98. **Chybí plán uchování a automatické promazávání** [P]
    - *Co chybí:* mazání starých logů, sessions, importů a otisků z triálu.
99. **Chybí postup při úniku dat** [P]
    - *Co chybí:* návod, odpovědná osoba, koncept oznámení. Oznámení ÚOOÚ musí odejít do 72 h.
    - **Pozor:** Digital Omnibus navrhuje 96 h, ale zatím to není zákon (ověřit).
100. **Chybí záznamy o činnostech zpracování** (čl. 30) [P]
    - **Proč:** výjimka pro firmy pod 250 lidí je úzká a tabulka stojí málo.
101. **Chybí zdokumentované posouzení, jestli je potřeba DPIA** [P]
102. **Předávání dat mimo EU bez právního mechanismu** [S]
    - *Co chybí:* u každého US dodavatele certifikace DPF nebo standardní smluvní doložky.
    - **Proč:** DPF soud potvrdil (2025), ale odvolání C-703/25 P běží (ověřit).
103. **Chybí proces pro žádosti uživatelů o jejich data** [P]
    - *Co chybí:* adresa privacy@, ověření totožnosti, hlídání lhůty 1 měsíc.
104. **Chybí věková hranice** („jen pro dospělé“ v podmínkách a zaškrtávátko) [P]
105. **Bezpečnost jako právní povinnost** [P]
    - **Proč:** čl. 25 a 32 GDPR jde pokutovat (čl. 83).
106. **Chybí zdůvodnění, proč nemáš pověřence (DPO) ani zástupce v EU** [P]

### 3.3 Cookies a souhlas
107. **Chyby v cookie liště** [S]
    - *Co chybí:* analytika se načte před souhlasem, „Odmítnout“ je těžší než „Přijmout“, políčka jsou předem zaškrtnutá, souhlas nejde vzít zpět.
    - **Proč:** CNIL pokutovala Google 325 mil. € (2025) mimo jiné za těžší odmítnutí.
    - **Ověř:** v anonymním okně sleduj záložku Network. Před souhlasem nesmí odejít nic analytického.
108. **Chybí rozhodnutí o analytice** [S]
    - *Co chybí:* analytika bez cookies může jít bez souhlasu za přísných podmínek (CNIL 2025, pro ČR ověřit). GA4, nahrávání relací a reklamní pixely souhlas potřebují.
109. **Probíhající reforma** [S]
    - *Co chybí:* sledování Digital Omnibusu, který má přesunout pravidla o cookies do GDPR. Zatím se nic nemění (ověřit).

### 3.4 Spotřebitelské právo (prodej spotřebitelům v EU)
110. **Chybí právo na odstoupení do 14 dnů** [S]
    - *Co chybí:* předplatné SaaS je služba. Okamžitý start vyžaduje výslovný souhlas a poučení, potvrzené e-mailem nebo jiným trvalým nosičem. Kdo odstoupí, zaplatí poměrnou část.
    - **Proč:** podle rozsudku SDEU C-234/25 (7/2026) nejde právo na odstoupení u předplatného jednoduše vyloučit (ověřit).
111. **Chybí „tlačítko pro odstoupení“** [S]
    - *Co chybí:* online funkce ve 2 krocích s jasným textem („Odstoupit od smlouvy zde“) a potvrzením.
    - **Proč:** podle směrnice 2023/2673 platí od 19. 6. 2026. Zdroje se neshodnou, jestli už platí i česká transpozice (ověřit ve Sbírce zákonů).
112. **Tlačítko objednávky a informace před platbou** [P]
    - *Co chybí:* text tlačítka typu „Objednávka zavazující k platbě“ a hlavní údaje (cena, délka, obnovování) těsně před platbou.
113. **Cena bez DPH nebo v jiné měně, než se nakonec strhne** [P]
    - *Co chybí:* u slev pravidla pro uvádění předchozí ceny (Omnibus).
114. **Skryté automatické obnovování a těžké rušení** [P]
    - *Co chybí:* zrušení na stejný počet kliknutí jako registrace a potvrzení e-mailem.
    - **Proč:** zakazují to pravidla proti klamavým praktikám (dark patterns). Návrh Digital Fairness Act (11/2026) přidává připomínky obnovy (zatím jen návrh, ověřit).
115. **Nejasné podmínky doporučovacích a promo akcí** [P]
    - *Co chybí:* jasně napsané limity a kdo má nárok. „Zdarma“ jen tam, kde to opravdu je zdarma.
116. **EU Data Act a přechod ke konkurenci** [S]
    - *Co chybí:* úplný export a popis ukončení služby. U čistě spotřebitelského SaaS je rozsah zákona nejasný (ověřit).

### 3.5 Přístupnost ze zákona
117. **European Accessibility Act (platí od 28. 6. 2025)** [S]
    - *Co chybí:* audit přístupnosti a prohlášení o přístupnosti.
    - **Proč:** týká se e-commerce služeb pro spotřebitele. Mikropodniky (pod 10 lidí a do 2 mil. €) jsou u služeb vyjmuté, ale rozsah u SaaS je sporný (ověřit). Měřítkem je WCAG 2.1 AA.

### 3.6 Daně a faktury
118. **DPH u digitálních služeb pro spotřebitele (OSS)** [S]
    - *Co chybí:* odvod DPH v zemi zákazníka. Limit pro přeshraniční prodej v EU je 10 000 €.
    - **Ověř:** kdo je prodejce (merchant of record)? Stripe Managed Payments DPH řeší za příplatek, ale ověř, co zůstává na tobě.
119. **Faktury, účtenky a dobropisy** [P]
    - *Co chybí:* DPH, identita prodejce a země zákazníka na dokladu. Uchování po zákonnou dobu.
120. **Volba merchant of record bez rozmyslu** [P]
    - *Co chybí:* zdokumentované rozhodnutí. MoR vyřeší DPH a spory, ale stojí víc a ubírá kontrolu nad pokladnou a refundacemi.

### 3.7 Finance, licence a značky
121. **„Není investiční poradenství“ nestačí** [S]
    - **Proč:** podle ESMA disclaimer nemění podstatu sdělení. Rozhoduje, jestli dáváš osobní doporučení (MiFID II). Riskantní jsou výzvy typu „kup / prodej / rebalancuj“.
    - *Co chybí dál:* upozornění na minulou výkonnost a zpoždění dat. U daňových výstupů „informativní, ne daňové poradenství“.
122. **Licence tržních dat** [S]
    - *Co chybí:* licencovaný zdroj dat. yfinance je podle vlastního README jen pro osobní a výzkumné použití a jeho licence se týká kódu, ne dat Yahoo. Placený produkt potřebuje licencovaného poskytovatele.
123. **Loga a názvy brokerů** [P]
    - *Co chybí:* jen věcné „funguje s…“, věta „není spojeno s…“, přečtené podmínky API a značky.
124. **Licence open-source** [P]
    - *Co chybí:* soupis licencí (pozor na AGPL a GPL u hostované služby), stránka s atribucemi, licence fontů a ikon.
125. **Uživatelé z USA** [S]
    - *Co platí:* pravidlo FTC „click-to-cancel“ soud zrušil (7/2025), ale ROSCA a státní zákony o automatickém obnovování platí. Dále CCPA a sales tax podle státu (ověřit).

---

## 4. Platby a předplatné

126. **Špatně napsaný webhook** [S]
    - *Co chybí:* ověření podpisu z nezměněného těla requestu, rychlá odpověď 2xx, zápis zpracovaných ID, nespoléhat na pořadí událostí, znovu načíst objekt, uložit událost před potvrzením, alert na padající endpoint.
127. **Chybí vymáhání neúspěšných plateb (dunning)** [S]
    - *Co chybí:* plán opakovaných pokusů, sled e-mailů, ochranná lhůta 7–14 dní, banner „aktualizuj kartu“.
    - **Proč:** nechtěné odchody tvoří 20–40 % všech odchodů (Paddle). Většina aplikací pošle jen jeden e-mail.
128. **Obnova vyžadující ověření platby (SCA, 3D Secure)** [P]
    - *Co chybí:* zákazník musí dostat odkaz, aby platbu mohl dokončit (ověřit).
129. **Nejasná pravidla upgradu, downgradu a poměrných plateb** [P]
    - *Co chybí:* co se po downgradu stane s daty nad limit (jen čtení, archiv, smazání) a upozornění předem.
130. **Refundace při odstoupení** [S]
    - *Co chybí:* vrácení do 14 dnů s poměrnou srážkou a záznamem v auditu.
131. **Chybí důkazy pro spory o platbu (chargeback)** [P]
    - *Co chybí:* uložený souhlas, verze podmínek, logy přístupů.
132. **Ochrana proti zneužití triálu bez právního krytí** [P]
    - *Co chybí:* otisky (e-mail, IP, zařízení) jsou osobní údaje. Patří do zásad s právním základem, dobou uchování a zdůvodněním oprávněného zájmu.
133. **Nároky v aplikaci se rozejdou se Stripe** [P]
    - *Co chybí:* pravidelné porovnání, alert na rozdíl, testy stavů zrušeno na konci období, pozastaveno, po splatnosti, vráceno.
134. **Nejasná stránka s cenami** [S]
    - *Co chybí:* tabulka plánů s čísly, doporučený plán, měna a DPH, podmínky triálu, co se stane po dosažení limitu, FAQ.
135. **Nedefinované chování na limitu** [S]
    - *Co chybí:* rozhodnutí mezi tvrdou zarážkou, režimem jen pro čtení a ochrannou lhůtou, a nabídka upgradu ve správnou chvíli.
    - **Proč:** limit, který zastaví uživatele dřív, než dostane hodnotu, působí jako trest a zrychluje odchod (Stripe).
136. **Chybí samoobsluha** [P]
    - *Co chybí:* portál pro kartu, faktury, DIČ a změnu plánu bez psaní na podporu.

---

## 5. UX, důvěra a první dojem

### 5.1 První dojem a důvěra
137. **Generický „AI vzhled“** [S]
    - *Co chybí:* vlastní vizuální styl. Typické znaky AI webu jsou fialovo-indigový gradient (výchozí `indigo-500` z Tailwindu), písmo Inter, tři stejné karty, emoji jako ikony, karty v kartách, zářící pozadí, pilulkové štítky.
    - **Proč:** web vypadá jako šablona, a to působí jako malé úsilí.
    - **Ověř:** přimhouři oči. Vypadá web jako deset jiných?
138. **Chybí skutečné screenshoty produktu** [P]
    - *Co chybí:* pravé UI s realistickými daty místo ilustrací. U financí chce člověk vidět dashboard dřív, než pustí svoje data.
139. **Chybí zakladatel a firma** [S]
    - *Co chybí:* stránka „O nás“ se skutečným člověkem, firmou, IČO a adresou.
140. **Falešné nebo vágní reference** [S]
    - *Co chybí:* citace se jménem a souvislostí. Vymyšlené recenze jsou právní riziko a vágní citace nemají váhu.
141. **Chybí vysvětlení, jak je to s bezpečností dat** [S]
    - *Co chybí:* stránka `/security`: co ukládáš, že napojení na brokera je jen pro čtení, kde data leží, jak odebrat přístup a jak vše smazat. Vágní „bankovní bezpečnost“ důvěru spíš ničí.
142. **Výchozí ikona Vite nebo Reactu**, chybí `apple-touch-icon` a manifest [P]
143. **Chybí Open Graph a Twitter card** [S]
    - *Co chybí:* `og:title`, `og:description`, `og:image` (1200×630) přímo v HTML. Sociální sítě JavaScript nespouští.
    - **Ověř:** stáhni stránku přes `curl` a hledej `og:`.
144. **Slabá patička** [P]
    - *Co chybí:* odkazy na podmínky, soukromí, cookies, disclaimer, kontakt a stav služby.
145. **Hlavní text, který nic neříká** [S]
    - *Co chybí:* jasné sdělení místo „Supercharge your portfolio with AI“.
    - **Ověř:** pozná cizí člověk za 5 sekund, pro koho to je, co to dělá a co má udělat dál?

### 5.2 Stavy v aplikaci
146. **Chybí stránky pro 404, 500 a offline** [S]
    - *Co chybí:* zachycení chyb v Reactu (error boundary). Single-page aplikace často vrátí kód 200 i pro neexistující adresu (měkká 404).
    - **Ověř:** otevři `/nope`, rozbij API v DevTools a přepni do offline.
147. **Prázdné stavy bez návodu** [S]
    - *Co chybí:* u každého seznamu a grafu vysvětlení a jedna hlavní akce (import, připojit, demo data).
    - **Proč:** úplně prázdná obrazovka mate, protože není jasné, jestli aplikace vůbec funguje (NN/g).
148. **Načítání** [S]
    - *Co chybí:* kostry obsahu (skeletony) podle konečného rozložení. Spinner všude a poskakující obsah zhoršují dojem i metriku CLS.
    - **Ověř:** v DevTools zapni „Slow 3G“ a proklikej aplikaci.
149. **Formuláře** [S]
    - *Co chybí:* chyba přímo u pole lidskou řečí, zachování vyplněného textu po chybě, správné `autocomplete` a typy polí, tlačítko zablokované během odesílání. Místo toho se zobrazí surové „422 Unprocessable“.
150. **Mazání bez potvrzení a bez možnosti vrátit** [P]
151. **Nekonzistentní zpětná vazba** [P]
    - *Co chybí:* ukládání dá vědět, že proběhlo. Hlášky nemizí moc rychle a čtečka obrazovky je přečte. Úspěch se ukáže až po potvrzení serveru.
152. **Souběh a zastaralá data** [S]
    - *Co chybí:* ošetření úprav ve dvou záložkách a obnovení dat při návratu do okna.

### 5.3 Přihlašování z pohledu uživatele
153. **Okrajové případy přihlášení** [S]
    - *Co chybí:* zapomenuté heslo, znovu poslat ověření, změna e-mailu i hesla, obrazovka pro vypršený odkaz, hláška o limitu pokusů, hláška „účet je založený přes Google“.
154. **Vypršení přihlášení** [S]
    - *Co chybí:* jasná výzva k přihlášení, zachování neuložených dat a návrat na původní stránku. Jinak uživatel dostane tichou chybu 401 a napůl rozbitou stránku.
155. **Zbytečné překážky při přihlášení** [P]
    - *Co chybí:* přihlášení přes Google nebo passkeys, tlačítko „zobrazit heslo“, pole, která umí vyplnit správce hesel.
156. **Bezpečnost účtu v UI** [P]
    - *Co chybí:* seznam aktivních přihlášení s „odhlásit všude“, upozornění na nové přihlášení, volitelné 2FA.

### 5.4 Onboarding a aktivace
157. **Chybí definovaný moment, kdy uživatel poprvé dostane hodnotu** [S]
    - **Proč:** v SaaS se do tohoto bodu dostane jen asi 30 % registrovaných (medián, Userpilot). Většina tedy hodnotu nikdy neuvidí.
158. **První spuštění = prázdný dashboard** [P]
    - *Co chybí:* demo data, průvodce importem, checklist.
159. **Potíže při importu a připojení** [P]
    - *Co chybí:* návod „jak exportovat“ pro každého brokera, náhled před uložením, hledání duplicit, jasné důvody chyb, možnost poslat problémový soubor podpoře.
160. **Neměří se, jak dlouho trvá cesta k první hodnotě** [S]

### 5.5 Mobil
161. **Rozložení jen pro desktop** [P]
    - *Co chybí:* úprava širokých tabulek a přetékajících grafů, tlačítka aspoň 44 px, správné chování `100vh` na mobilu, ovládání i bez najetí myší.
    - **Ověř:** šířka 375 px, telefon na šířku, zoom 200 %, `prefers-reduced-motion`.
162. **Mobilní menu a formuláře** [P]
    - *Co chybí:* správná klávesnice (`inputmode`). Lepivé prvky nesmí zakrývat pole.

### 5.6 Přístupnost v praxi
163. **Šest nejčastějších chyb** [S]
    - **Proč:** podle WebAIM Million 2025 má chyby proti WCAG 94,8 % webů, průměrně 51 na stránku.
    - *Co chybí:* dostatečný kontrast textu (chybí u 79 % webů), alt texty (55 %), popisky polí (48 %), text v odkazech (45 %) a tlačítkách (30 %), jazyk dokumentu (16 %). AI ikonová tlačítka a pole jen s nápovědou uvnitř přesně tohle porušují.
    - **Ověř:** axe nebo Lighthouse.
164. **Klávesnice a fokus** [S]
    - *Co chybí:* viditelný rámeček fokusu (často zrušený přes `outline-none`), fokus uvězněný v modálním okně, zavření přes Escape, odkaz „přeskočit na obsah“ (má ho jen 15 % webů), skutečné tlačítko místo `div onClick`.
    - **Ověř:** odpoj myš a dokonči hlavní úkol.
165. **Špatně použité ARIA** [S]
    - **Proč:** stránky s ARIA mají v průměru 57 chyb, bez ARIA 27. Lepší jsou nativní HTML prvky.
166. **Grafy a význam jen barvou** [P]
    - *Co chybí:* textové shrnutí nebo tabulka ke grafu, zisk a ztráta odlišené i jinak než červená a zelená, popisky dostupné z klávesnice.

### 5.7 Rychlost frontendu
167. **Těžký JavaScript** [P]
    - *Co chybí:* dělení kódu podle stránek a analýza velikosti. Orientačně 100–170 KB (gzip) pro první načtení.
168. **Neměří se Core Web Vitals** [S]
    - *Co chybí:* měření LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1. Všechny tři splňuje jen 48 % mobilních webů (Web Almanac 2025).
169. **Obrázky a fonty** [P]
    - *Co chybí:* rozměry obrázků (bez nich obsah poskakuje), formáty AVIF a WebP, optimalizované fonty.
170. **Chybí cache hlavičky a CDN** [P]
    - **Ověř:** při opakované návštěvě se má stáhnout skoro nic.

---

## 6. SEO

171. **Single-page aplikace jako prázdná skořápka** [S]
    - *Co chybí:* prerender nebo SSR pro veřejné stránky. Roboti jinak dostanou prázdné `<div id="root">`. AI roboti (GPTBot, ClaudeBot) a sociální sítě JS nespouští a Google ho zpracuje se zpožděním.
    - **Ověř:** výstup `curl` musí obsahovat skutečný `<title>` a `<h1>`.
172. **Všechny stránky mají stejný title** [P]
    - *Co chybí:* unikátní title a description, jeden H1, všechno přímo v HTML.
173. **Canonical, přesměrování a měkká 404** [P]
    - *Co chybí:* canonical na sebe sama, jednotné koncové lomítko a www, přesměrování HTTP → HTTPS, skutečný kód 404.
174. **robots.txt a sitemap** [S]
    - *Co chybí:* sitemap jen s indexovatelnými adresami, `noindex` na aplikaci a loginu, neblokované JS a CSS.
175. **Strukturovaná data** [S]
    - *Co chybí:* JSON-LD pro Organization, SoftwareApplication, FAQPage a Offer přímo v HTML. Data doplněná až JavaScriptem většina AI robotů nevidí.
176. **hreflang u překladů** [S]
    - *Co chybí:* vlastní adresa pro každý jazyk, vzájemné hreflang odkazy, `x-default`.
177. **Odkazy a obsah, které roboti neprojdou** [P]
    - *Co chybí:* skutečné `<a href>` místo `onclick`, ceny viditelné i bez JS, obsahové stránky (návody, srovnání).
    - **Ověř:** vypni JavaScript a proklikej web.

---

## 7. Analytika, komunikace, retence, jazyky a admin

### 7.1 Analytika
178. **Chybí sledování událostí a trychtýřů (funnelů)** [P]
    - *Co chybí:* registrace → import → první dashboard → klik na upgrade → platba → zrušení. Bez toho je důvod odchodů jen hádání.
179. **Analytika nevybraná s ohledem na soukromí** [S]
    - *Co chybí:* rozhodnutí, co měříš bez souhlasu a co se souhlasem, a zásady, které tomu odpovídají. Plausible nepotřebuje lištu, ale má slabé funnely. GA4 souhlas potřebuje.
180. **Chybí hlášení chyb a alerty** (viz bod 51)

### 7.2 Komunikace
181. **Neověřené transakční e-maily** [S]
    - *Co chybí:* SPF, DKIM a DMARC sedící na doménu, firemní odesílatel, textová verze, vyzkoušené zobrazení.
182. **Chybí nastavení upozornění** [P]
    - *Co chybí:* zvlášť přepínatelné alerty, souhrny a marketing.
183. **Chybí changelog a novinky v aplikaci** [P]
    - **Proč:** ukazují, že produkt žije.
184. **Chybí nápověda a kontakt** [S]
    - *Co chybí:* FAQ, návody k importu, viditelný e-mail podpory s dobou odpovědi, nápověda přímo u funkcí.
    - **Ověř:** podpora je odkudkoli na 2 kliknutí.
185. **Chybí tlačítko pro zpětnou vazbu a veřejná roadmapa** [P]

### 7.3 Správa účtu
186. **Chybí export všech dat** (CSV nebo JSON, který jde znovu naimportovat) [P]
187. **Smazání účtu nevysvětluje, co přesně se smaže** (včetně záloh a zpracovatelů) [P]
188. **Nastavení nepřežije odhlášení** (e-mail, jméno, jazyk, měna, časové pásmo, motiv) [P]
189. **Pozvánky a role v týmu** (jen pokud nabízíš víc uživatelů) [P]

### 7.4 Retence
190. **Chybí rušicí proces** [S]
    - *Co chybí:* zrušení do minuty bez psaní e-mailu, krátký výběr důvodu (volný text lidé nevyplní), nabídka pozastavení nebo nižšího plánu.
    - **Proč:** Paddle tvrdí, že takový proces udrží 25–30 % odcházejících (údaj prodejce).
191. **Ignorované nechtěné odchody** (viz bod 127) [S]
192. **Chybí automatické e-maily podle fáze uživatele** [P]
    - *Co chybí:* uvítání, připomínka „ještě jsi nic nenaimportoval“, konec triálu, výzva k návratu, měsíční souhrn portfolia jako návyk.
    - **Ověř:** člověk, který se zaregistruje a nic neudělá, dostane zprávu 2. a 7. den.

### 7.5 Jazyky a formáty
193. **Formát čísel, dat a měn** [P]
    - *Co chybí:* `Intl.NumberFormat` a `Intl.DateTimeFormat`, desetinná čárka v importu, jasná základní měna a vysvětlení kurzů. Nejasné datum 03/04/2026 ničí důvěru.
    - **Ověř:** přepni prohlížeč na cs-CZ a de-DE.
194. **Kvalita a úplnost překladů** [P]
    - *Co chybí:* přeložené všechno včetně e-mailů, chybových hlášek a právních textů, žádné míchání jazyků ani uříznuté popisky. Před propagací jazyka kontrola rodilým mluvčím.

### 7.6 Admin a podpora
195. **Chybí admin panel** [P]
    - *Co chybí:* hledání uživatele, stav předplatného a nároků, neúspěšné importy a joby, ruční prodloužení triálu, refundace, znovu poslat e-mail, auditované „zobrazit jako uživatel“ jen pro čtení.
    - **Ověř:** zjistíš do 2 minut a bez SQL, proč uživatel nevidí Pro?

---

## 8. Obecné pořadí priorit (pro malý tým před zapnutím plateb)

1. **Hned** (riziko úniku nebo ztráty dat): 1.1, 1.2, 1.4, 2.1 a webhooky (32, 126).
2. **Před prvním platícím zákazníkem:** 3.1, 3.4, 4, 2.3, 2.6.
3. **Před marketingem:** 5.1, 5.4, 6, 7.1.
4. **Průběžně:** přístupnost, rychlost, retence, admin.

---

## 9. Klíčové důkazy a zdroje

**Bezpečnost**
- Escape.tech, 5 600+ aplikací: přes 2 000 zranitelností, přes 400 uniklých klíčů. https://escape.tech/blog/methodology-how-we-discovered-vulnerabilities-apps-built-with-vibe-coding/
- Invicti, 20 656 aplikací: `supersecretkey` v 1 182 z nich. https://www.invicti.com/blog/security-labs/security-issues-in-vibe-coded-web-apps-analyzed
- Tenzai, 15 aplikací od 5 agentů: SSRF u všech agentů, slabá autorizace. https://www.securityweek.com/vibe-coding-tested-ai-agents-nail-sqli-but-fail-miserably-on-security-controls/
- Xint, IDOR tvoří 11–28 % nálezů. https://www.securityweek.com/vibe-coded-apps-riddled-with-exploitable-security-flaws/
- Veracode 2025: 45 % úloh s chybou z OWASP Top 10, XSS neošetřené v 86 %. https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/
- Apiiro: 10× víc nálezů, o 322 % víc cest k vyšším oprávněním. https://apiiro.com/blog/4x-velocity-10x-vulnerabilities
- CVE-2025-48757 (Lovable RLS). https://nvd.nist.gov/vuln/detail/CVE-2025-48757
- UpGuard, Supabase. https://www.upguard.com/labs/research/everything-everywhere-systemic-data-exposure-in-supabase-apps
- Wiz o Base44. https://www.wiz.io/blog/critical-vulnerability-base44
- Wiz, obecná rizika vibe-coded aplikací. https://www.wiz.io/blog/common-security-risks-in-vibe-coded-apps
- Wiz o Moltbook. https://www.wiz.io/blog/exposed-moltbook-database-reveals-millions-of-api-keys
- Aplikace z Lovable, 18 697 uživatelů. https://www.theregister.com/2026/02/27/lovable_app_vulnerabilities
- Slopsquatting. https://arxiv.org/html/2406.10279v3
- Georgia Tech, rostoucí počet CVE v AI kódu. https://www.cc.gatech.edu/news/bad-vibes-ai-generated-code-vulnerable-researchers-warn
- Tea, otevřený bucket. https://simonwillison.net/2025/Jul/26/official-statement-from-tea/

**Provoz**
- Replit a SaaStr. https://www.theregister.com/software/2025/07/21/vibe_coding_service_replit_deleted_production_database/719783
- PocketOS. https://fastcompany.com/91533544/ai-coding-agent-deletes-pocketos-database
- DataTalks.Club. https://alexeyondata.substack.com/p/how-i-dropped-our-production-database
- GitLab 2017. https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/
- DORA 2025. https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report
- GitClear. https://www.gitclear.com/ai_assistant_code_quality_2025_research
- METR. https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
- Stack Overflow Survey 2025. https://survey.stackoverflow.co/2025/ai
- Gmail, pravidla pro odesílatele. https://support.google.com/mail/answer/14289100
- Google Cloud, rozpočet vs. strop. https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps

**Právo a platby**
- Tlačítko pro odstoupení (2023/2673). https://www.hoganlovells.com/en/publications/eu-consumer-protection-law-update-new-mandatory-withdrawal-button-what-online-traders-need-to-know
- Stav české transpozice. https://dostupnyadvokat.cz/en/blog/online-stores-will-soon-have-a-cancel-order-button-but-the-czech-amendment-is-not-yet-finalized
- SDEU C-234/25. https://curia.europa.eu/site/upload/docs/application/pdf/2026-07/cp260097en.pdf
- Digital Fairness Act (návrh). https://www.euronews.com/2026/11/11/eu-targets-subscription-traps-addictive-design-and-hidden-fees-with-new-digital-rules
- EAA, výjimky. https://www.taylorwessing.com/en/interface/2025/accessibility/key-eu-accessibility-act-exemptions-and-the-challenges-they-pose
- CNIL a Google 325 mil. €. https://www.cnil.fr/en/cookies-and-advertisements-inserted-between-emails-google-fined-325-million-euros-cnil
- Digital Omnibus. https://cms.law/en/int/publication/the-eu-digital-omnibus
- DPF, rozsudek Latombe. https://iapp.org/news/a/european-general-court-dismisses-latombe-challenge-upholds-eu-us-data-privacy-framework
- Zásady soukromí od AI (Termly). https://termly.io/resources/articles/ai-privacy-policy-examined
- Zásady soukromí od AI (iubenda). https://www.iubenda.com/en/blog/vibecoding-privacy-compliance/
- Registrace OSS. https://portal.gov.cz/en/sluzby-vs/registration-for-the-oss-scheme-S20059
- Stripe webhooky. https://docs.stripe.com/webhooks
- Stripe Managed Payments. https://docs.stripe.com/payments/managed-payments
- ESMA, investiční poradenství. https://www.esma.europa.eu/node/202977
- Data Act. https://www.dlapiper.com/insights/publications/2025/07/understanding-switching-termination-rights-under-the-data-act
- Zrušení FTC click-to-cancel. https://www.fenwick.com/insights/publications/eighth-circuit-vacates-ftcs-click-to-cancel-rule

**UX a růst**
- WebAIM Million 2025. https://webaim.org/projects/million/2025
- Web Almanac 2025. https://almanac.httparchive.org/en/2025/performance
- Userpilot, benchmarky. https://userpilot.com/blog/saas-onboarding-benchmarks/
- Paddle, churn. https://www.paddle.com/blog/reduce-churn
- Znaky vibe-coded UI. https://www.thefountaininstitute.com/blog/signs-vibe-coded-ui
- Supabase checklist. https://supabase.com/blog/the-vibe-coding-master-checklist
- Valletta, checklist před produkcí. https://vallettasoftware.com/blog/post/vibe-coded-app-production-readiness-checklist
- NN/g, prázdné stavy. https://nngroup.com/articles/empty-state-interface-design
- NN/g, kostry obsahu. https://nngroup.com/articles/skeleton-screens/
- SEO pro React aplikace. https://searchengineland.com/how-to-fix-technical-seo-issues-on-client-side-react-apps-455124
- Technické SEO pro SaaS. https://seomator.com/blog/technical-seo-for-saas

---

## 10. Co výzkum nepokryl (doplnit)

- Přesný obsah identifikace podle zákona 480/2004 Sb. a datum zrušení ODR.
- Jestli česká verze „tlačítka pro odstoupení“ už platí.
- Pravidla faktur u OSS a jak se chová SCA při obnově předplatného.
- Jestli se Data Act a EAA týkají čistě spotřebitelského SaaS.
- Tvrdá data o changelogu, prázdných stavech a podpoře (zatím jen doporučení z praxe).

## Related

- [[Portfyl]]
