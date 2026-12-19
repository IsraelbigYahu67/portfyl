# Charakteristika služby Portfyl (podklad pro právní posouzení)

Stav k 19. prosinci 2026. Dokument popisuje skutečný stav služby a jejího
provozu pro advokáta nebo nástroj právní rešerše. Přiložené obchodní podmínky
a zásady ochrany osobních údajů jsou **návrhy verze 0.3**; značky
`[[DOPLNIT]]`, `[[PRÁVNÍK]]`, `[[OVĚŘIT]]` a `[[ROZHODNOUT]]` v nich označují
otevřené body, ne hotové znění.

## 1. Co Portfyl je

Portfyl je webová aplikace (software jako služba) pro **evidenci a analýzu
vlastního investičního portfolia** akcií a ETF. Uživatel do ní nahraje historii
svých obchodů od brokera a aplikace z ní spočítá, kolik portfolio má, jak se mu
daří a z čeho se skládá.

- Veřejný web: `portfyl.com` (úvodní stránka, ukázky na vymyšlených datech,
  návody, kalkulačky, právní texty). Aplikace: `app.portfyl.com`.
- Webová aplikace v prohlížeči, nic se neinstaluje; na telefonu jde přidat na
  plochu jako webovou aplikaci (PWA).
- Jazyky aplikace: čeština, angličtina, němčina, španělština, francouzština,
  italština, nizozemština, polština a portugalština. Obchodní podmínky a zásady
  existují jen česky a anglicky.

## 2. Co Portfyl umí

- **Import dat:** soubory od brokerů Trading 212 (CSV), Interactive Brokers (Flex
  XML), Degiro (CSV), XTB (XLSX) nebo vlastní CSV. Před uložením ukáže náhled a
  import jde do 24 hodin vrátit.
- **Napojení na brokera přes API** (Trading 212, Interactive Brokers, eToro):
  uživatel vloží svůj API klíč, aplikace data **jen čte**. Klíče ukládáme
  šifrovaně.
- **Výpočty:** hodnota portfolia v čase, výnos dvěma metodami (časově vážený a
  peněžně vážený), rozložení podle pozic, sektorů, zemí a měn, dividendy po
  měsících, srovnání s indexem, přepočet měn.
- **Detail akcie:** cena, základní finanční údaje, **hodnocení analytiků třetích
  stran** (např. Strong Buy, Buy, Sell) a jejich cílové ceny s uvedením zdroje a
  data. **„Férovou cenu“ aplikace nezobrazuje** (oprava 2026-12-19): server ji sice
  počítá jednotnou metodikou ze současného P/E a mediánu sektoru (stejně pro
  všechny uživatele, bez ohledu na jejich situaci; `backend/routers/market.py`,
  `_build_valuation`), ale frontend ji nezobrazuje a v cloudu ji server přestane
  posílat (úloha T4.2).
- **Další funkce:** sledované seznamy akcií, upozornění na cenu a dividendy (v
  aplikaci, volitelně do Discordu), vlastní poznámky, více portfolií a jejich
  souhrnný pohled, zobrazení pozic na Polymarketu podle veřejné adresy peněženky,
  export všech dat (JSON nebo ZIP s CSV).
- Poznámky a data vidí jen uživatel sám. Nic se nezveřejňuje a uživatelé mezi
  sebou nic nesdílejí.

## 3. Co Portfyl záměrně nedělá

- Nedává investiční ani daňová doporučení a neříká, co koupit nebo prodat.
- Nepřijímá ani nepředává pokyny k obchodům a nemá u brokera oprávnění
  obchodovat (API klíče slouží ke čtení).
- Nedrží peníze ani cenné papíry uživatelů.
- Nezobrazuje reklamu a data uživatelů neprodává.
- Nepoužívá umělou inteligenci k rozhodování o uživatelích (dřívější AI
  asistent byl 2026-10-18 odstraněn).

## 4. Kdo službu provozuje

Jediná **fyzická osoba podnikající podle živnostenského zákona** v České
republice, plátce DPH, bez zaměstnanců. Provozovatel je zároveň vývojář a
správce osobních údajů. Identifikační údaje jsou v čl. 1 obchodních podmínek.
Kontakt pro uživatele i úřady: `support@portfyl.com`.

## 5. Zákazníci a fáze provozu

- Cíloví zákazníci: **spotřebitelé** (drobní investoři, 18 let a více), menšina
  podnikatelů. Nejdřív EU, vlastník plánuje i Spojené království a USA.
- **Dnešní stav:** uzavřené testování. Do aplikace se dostane jen pozvaný
  uživatel (přístup hlídá Cloudflare Access). Testerů je malý počet. Veřejná
  registrace, placení, analytika a doporučovací program jsou **vypnuté** a
  zapnou se až po vyřešení právních otázek.

## 6. Tarify a obchodní model

| Tarif | Cena (vč. DPH) | Hlavní obsah |
|---|---|---|
| Free | zdarma | přehled portfolia, rozložení, transakce, hotovost, dividendy, import souborů, sledované seznamy, upozornění v aplikaci |
| Investor | 5,99 EUR měsíčně | navíc analytika výkonnosti, rozbor dividend, detail akcií, upozornění do Discordu, napojení na brokera přes API |
| Pro | 9,99 EUR měsíčně | navíc rozšířený detail akcií, vlastní srovnávací indexy, opce, pozice na Polymarketu |

- Jen měsíční předplatné na dobu neurčitou, automaticky se obnovuje, bez
  minimální doby; zrušit jde kdykoli ke konci zaplaceného měsíce.
- **Zkušební období:** nový účet dostane 10 dní tarifu Pro zdarma, bez platební
  karty; poté automaticky tarif Free, nic se neúčtuje. Jedno zkušební období na
  osobu, hlídané pseudonymizovanými otisky (HMAC) e-mailu, IP adresy a účtu u
  brokera.
- **Platby:** Stripe Managed Payments. Platbu přijímá jako *merchant of record*
  společnost Sold through Link, LLC (skupina Stripe, značka Link, USA), která
  řeší DPH a vystavuje doklady. Podle našich podmínek je prodávajícím
  provozovatel.
- **Odstoupení:** do 14 dnů vracíme celou cenu i po užívání služby (dobrovolně
  nad zákonné minimum). Smazání účtu v této lhůtě se počítá jako odstoupení.
- **Doporučovací program** (naprogramovaný, vypnutý): kdo pozve platícího
  uživatele, dostane měsíc Pro, nebo příští měsíc zdarma, pokud už platí; při
  vrácení peněz pozvanému odměna zaniká.
- Žádná reklama, žádný prodej dat, žádné marketingové e-maily.

## 7. Osobní údaje a jejich tok

- **Údaje:** e-mail, jméno (jen při přihlášení přes Google), transakce a
  pozice z investičních účtů, šifrované API klíče, technické a bezpečnostní
  záznamy, pseudonymizované otisky proti zneužití zkušebního období. Žádné
  zvláštní kategorie údajů, žádné rodné číslo ani doklady.
- **Dodavatelé:** Google Cloud (hosting v EU, Belgie), Neon (databáze,
  Frankfurt), Google Firebase Authentication (přihlášení; data jen v USA),
  Cloudflare (DNS, ochrana, kontrola proti robotům Turnstile), Brevo (e-maily,
  Francie), Sentry (chybové záznamy serveru, region EU), PostHog EU (analytika,
  zatím vypnutá, jen se souhlasem), Stripe/Link (platby). Podrobně v zásadách
  ochrany osobních údajů, čl. 4 a 5.
- **Tržní data** (ceny, kurzy, údaje o firmách) bereme od Yahoo Finance, Alpha
  Vantage, SEC EDGAR, OpenFIGI a dalších; posíláme jim jen tickery, ne údaje o
  uživatelích. **Písemná komerční práva k zobrazování těchto dat platícím
  zákazníkům zatím nemáme**; řeší se zvlášť.
- **Smazání účtu** je okamžité a nevratné. Data zmizí z databáze hned, ze záloh
  nejpozději do 7 dnů. Výjimky (otisky proti zneužití, záznamy u platebního
  partnera) uvádějí zásady v čl. 6.

## 8. Zabezpečení

- API klíče k brokerům šifrované (Google Cloud KMS a Fernet).
- Data uživatelů oddělená na úrovni aplikace i databáze (PostgreSQL row-level
  security).
- Vlastní přihlašovací relace, které jde odvolat; seznam přihlášených zařízení,
  e-mail při přihlášení z nového zařízení, odhlášení po 14 dnech nečinnosti.
- Provozní záznamy bez obsahu portfolia a bez hesel; chybové záznamy bez IP
  adresy uživatele.

## 9. Na co se ptáme

Cílem je mít obchodní podmínky a zásady ochrany osobních údajů v pořádku
**před zapnutím placení a veřejné registrace**: kdo je prodávající při platbě
přes Stripe/Link, odstoupení od smlouvy a jeho tlačítko, automatické obnovení,
zkušební období a otisky proti zneužití, doporučovací program, cookies,
předávání údajů mimo EU, doby uchování, finanční regulace (hodnocení
analytiků, férová cena) a rozšíření do Spojeného království a USA.

## Related

- [[poznamky-pro-pravnika]]
- [[directcase-dotazy]]
- [[Portfyl]]
