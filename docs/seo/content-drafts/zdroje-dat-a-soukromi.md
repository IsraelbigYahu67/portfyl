---
slug: zdroje-dat-a-soukromi
target_query: unverified # no S6 recommendation in keyword-research-cs.md for this page; trust page linked from the other pages
title: "Zdroje dat a soukromí | Portfyl"
meta_description: "Odkud Portfyl bere ceny, kurzy a dividendy, jaká data od brokera ukládá, jak šifruje klíče a jak účet okamžitě smažete. Shrnutí bez právničiny."
h1: "Odkud Portfyl bere data a jak chrání ta vaše"
language: cs
status: draft-needs-owner-review
owner_inputs_needed:
  - "Region databáze Neon: před zveřejněním potvrdit v konzoli (zásady ho mají s markerem OVĚŘIT, naposledy ověřeno 2026-09-09)"
  - "Zda chcete na veřejné stránce jmenovat zdroje tržních dat (Yahoo Finance aj.), dokud nejsou vyřešená komerční práva k tržním datům"
  - "Stav analytiky (PostHog) v den zveřejnění: zapnutá se souhlasem, nebo zatím vypnutá"
verified_against:
  - backend/market_data.py (PRICE_SOURCE, yfinance wrapper, price_freshness)
  - backend/fx.py (Yahoo {CCY}CZK=X pairs via market_data.download)
  - backend/routers/analytics.py and backend/routers/portfolio.py (market_data.download / get_infos for prices, FX, dividends, index values)
  - backend/dividend_growth.py, backend/shibui_client.py, backend/routers/market.py (Shibui Finance, SEC EDGAR, Alpha Vantage)
  - backend/alphavantage_client.py (on-demand only, docstring)
  - backend/importers/openfigi.py, backend/importers/instruments.py (ISIN/venue to ticker)
  - frontend/src/lib/priceFreshness.js (source and time shown in the app)
  - backend/secrets_crypto.py (KMS envelope encryption in cloud, Fernet in local)
  - backend/routers/broker.py, backend/routers/ibkr.py, backend/routers/etoro.py (disconnect deletes the connection row)
  - backend/account_deletion.py (delete_workspace_now: owner, typed workspace name, recent re-authentication, subscription teardown)
  - frontend/src/components/DataPrivacySettings.jsx (WARNING_SECONDS = 10, typed name)
  - backend/alembic/versions/0024_remove_ai_assistant.py (AI assistant removed; repo grep finds no runtime AI client)
  - backend/routers/auth.py (revoke_all_sessions on password change)
  - docs/legal/zasady-ochrany-osobnich-udaju-cs.md (čl. 2, 4, 6, 8, 9)
  - docs/legal/security-cs.md
  - docs/compliance/data-processing-inventory.md
---

# Odkud Portfyl bere data a jak chrání ta vaše

Tato stránka stručně shrnuje, odkud Portfyl bere tržní data, co ukládá o vašem portfoliu, jak data chrání a jak je smažete. Závazné znění jsou zásady ochrany osobních údajů na adrese portfyl.com/privacy a obchodní podmínky na adrese portfyl.com/terms. Pokud by se toto shrnutí od nich lišilo, platí ony.

## Tržní data: ceny, kurzy, dividendy

| Co | Odkud |
|---|---|
| Ceny akcií a ETF (aktuální i denní historie), měnové kurzy, data o dividendách, hodnoty indexů | Yahoo Finance, přes open-source knihovnu yfinance |
| Některé údaje z výkazů firem a růst dividend | Shibui Finance, s náhradou z Yahoo Finance |
| Údaje z podání u americké SEC | SEC EDGAR |
| Převod identifikátoru cenného papíru (ISIN) na ticker při importu | OpenFIGI |
| Jedna doplňková funkce spouštěná na vaše kliknutí | Alpha Vantage |

<!-- OWNER: decide whether to name the data sources publicly while commercial market-data rights are open (Workstream A). The app already shows "Yahoo Finance" as the price source next to prices (backend/market_data.py PRICE_SOURCE, frontend/src/lib/priceFreshness.js). Make no licensing claims here. -->

Co z toho plyne:

- **Ceny mohou být zpožděné.** U ceny aplikace ukazuje, odkud je a z jaké doby. Historie používá denní zavírací ceny.
- **Data třetích stran mohou chybět nebo být nepřesná**, hlavně u méně obchodovaných titulů. Portfyl je sám nevytváří ani je neověřuje.
- **Těmto zdrojům neposíláme vaše osobní údaje ani obsah portfolia.** Dostávají jen tickery nebo identifikátory cenných papírů a časová období.

Jak z těchto dat Portfyl počítá výnos, přepočet měn a dividendy, popisuje [metodika výpočtů](/metodika-vypoctu/).

## Data od vašeho brokera

Data dostanete do Portfylu dvěma způsoby:

- **Souborem:** Trading 212 (CSV), Interactive Brokers (Flex XML), Degiro (CSV), XTB (XLSX) nebo vlastní CSV.
- **Připojením přes API:** Trading 212, Interactive Brokers a eToro. Klíč k API zadáváte vy.

Co ukládáme:

- **transakce:** nákupy, prodeje, dividendy, vklady, výběry, poplatky, úroky, převody měn a splity, s daty, cenami, měnami a kurzy;
- **hotovost a aktuální pozice**, které hlásí broker;
- **stav připojení a synchronizace**;
- **klíč k API brokera, zašifrovaný**;
- místo čísla účtu u brokera jen **nevratný otisk**, podle kterého poznáme stejný účet;
- vaše poznámky k obchodům a cílové váhy, pokud je zadáte.

Surová data z historie Trading 212, která potřebujeme k dokončení a kontrole importu, mažeme 14 dní po skončení synchronizace. Starší podklady ke kontrole nejpozději po 90 dnech. Poslední podklad ke kontrole u každého připojení zůstává, dokud existuje účet.

**Portfyl data jen čte.** Nezadává obchodní pokyny ani příkazy k výběru. Pro Portfyl vytvořte u brokera klíč jen s právem čtení, pokud to broker umožňuje. Když brokera v Portfylu odpojíte, uložený klíč se smaže. Klíč můžete kdykoli zneplatnit i přímo u brokera.

Jak vypadá import z Trading 212, popisuje [stránka o sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/).

## Jak data chráníme

- **Klíče k brokerům** (a adresy webhooků pro upozornění) ukládáme šifrovaně. Šifruje je Google Cloud KMS. Nezapisujeme je do provozních záznamů ani do exportů.
- **Šifrované spojení.** Portfyl běží jen přes HTTPS. Přihlašovací cookie skripty stránky nepřečtou.
- **Oddělení uživatelů.** Vaše data jsou od dat ostatních oddělená dvakrát: v aplikaci a přímo v databázi (zabezpečení na úrovni řádků).
- **Přihlášení.** Heslo zadáváte službě Firebase Authentication od Googlu. Portfyl ho neukládá. Portfyl si od přihlášené relace ukládá jen otisk, ne samotný token. Relace vyprší po 30 dnech. Odhlásit se můžete ze všech zařízení najednou a změna hesla odhlásí ostatní relace.
- **Provozní záznamy** neobsahují obsah portfolia ani tajné údaje a uchováváme je 30 dní.
- **Kde data jsou.** Aplikace běží v Google Cloud v EU (Belgie), databáze u společnosti Neon v EU (Frankfurt) [DOPLNIT: před zveřejněním ověřit region Neonu v konzoli].
- **Ochrana registrace.** Při vytvoření nového účtu může proběhnout kontrola proti robotům (Cloudflare Turnstile).

## Co s vašimi daty neděláme

- **Neprodáváme je.**
- **Nepoužíváme reklamní ani sledovací cookies třetích stran.**
- **Neposíláme je žádnému AI asistentovi.** Portfyl AI asistenta neobsahuje. Dřívější asistent byl v říjnu 2026 odstraněn a s ním i uložené klíče a nastavení.
- **Neposíláme marketingové e-maily.** Posíláme jen e-maily k účtu: ověření e-mailu, obnovení hesla, upozornění na změnu hesla a oznámení o smazání účtu.
- **Analytiku používání spouštíme jen s vaším souhlasem.** Nikdy přitom nesbíráme e-mail, jméno, obsah portfolia, transakce, částky ani poznámky. Bez souhlasu se do analytiky neodesílá nic. [DOPLNIT: stav analytiky v den zveřejnění]

## Export a smazání dat

**Export.** Data svého pracovního prostoru si stáhnete v Nastavení ve formátu JSON.

**Smazání účtu.** Účet smažete v Nastavení v části Data a soukromí. Nejdřív se znovu přihlásíte, přečtete si upozornění (pokračovat jde až po 10 sekundách) a opíšete název svého pracovního prostoru. Smazání pak proběhne **okamžitě a nejde vrátit**. Z databáze zmizí portfolia, transakce, poznámky, připojení k brokerům i vaše přihlašovací identita. Ze záloh databáze zmizí nejpozději do 7 dní. Máte-li aktivní předplatné, smazáním ho ukončíte; co se stane s platbou, uvádějí obchodní podmínky.

Co po smazání zůstane, a jak dlouho:

- otisky e-mailu a údajů o brokerovi, které brání opakovanému zkušebnímu období: 12 měsíců; otisk IP adresy 30 dní (nejde o samotné údaje, jen o jednosměrné otisky);
- doklady a platební údaje u platebního partnera, který je spravuje sám;
- technické záznamy o oznámeních od platebního partnera (bez jména, e-mailu a platebních údajů);
- záznamy o doručení e-mailů u odesílací služby;
- analytický profil, pokud jste s analytikou souhlasili: nejvýše 1 rok;
- komunikace s podporou: 1 rok od vyřízení;
- provozní záznamy: 30 dní.

## Kontakt

Dotazy k datům, žádosti podle GDPR i hlášení bezpečnostních chyb posílejte na **support@portfyl.com**. Kdo Portfyl provozuje, najdete na stránce [O nás](/o-nas/). Zpět na [úvodní stránku](/).

<!-- KONEC TEXTU STRÁNKY. Vše níže je pracovní podklad pro vlastníka, nepublikovat. -->

## Ověření tvrzení

| # | Tvrzení v textu | Zdroj |
|---|---|---|
| 1 | Ceny, historie, kurzy, dividendy, indexy z Yahoo Finance přes yfinance | `backend/market_data.py` (`import yfinance`, `PRICE_SOURCE = "Yahoo Finance"`, `download`, `get_infos`); `fx.py` (`{c}CZK=X` přes `market_data.download`); `analytics._load_close_panel`, `_ticker_daily_returns`; `portfolio.get_benchmarks`, `get_dividends` |
| 2 | Shibui Finance s náhradou z Yahoo | `dividend_growth.py` (preferuje Shibui, fallback yfinance, viz `sledovani-dividend.md` Neověřeno); `routers/market.py` `_shibui_fundamentals` |
| 3 | SEC EDGAR | `edgar_client.py`, `routers/market.py` (`import edgar_client`); zásady čl. 4 |
| 4 | OpenFIGI pro ISIN → ticker při importu | `importers/openfigi.py`, `importers/instruments.py` |
| 5 | Alpha Vantage jen na vyžádání | `alphavantage_client.py` docstring („only ever invoke this on explicit user action“) |
| 6 | Aplikace ukazuje zdroj a čas ceny; historie z denních zavíracích cen | `market_data.price_freshness`; `frontend/src/lib/priceFreshness.js`; `analytics._load_close_panel` (`Close`) |
| 7 | Zdrojům tržních dat jdou jen tickery a období, ne osobní údaje | zásady čl. 4 („dostávají pouze tickery a časová období“); `data-processing-inventory.md` (Yahoo/Shibui/EDGAR řádek). OpenFIGI dostává identifikátory instrumentu (`openfigi.py`) |
| 8 | Importní formáty a API brokeři | `importers/formats/`; `routers/portfolio.py`; `routers/broker.py` (T212), `ibkr.py`, `etoro.py` |
| 9 | Co ukládáme o portfoliu a připojení; nevratný otisk čísla účtu | zásady čl. 2 (tabulka); `data-processing-inventory.md` („keyed non-reversible upstream-account fingerprint“, `broker_positions`, `trade_notes`, `allocation_targets`) |
| 10 | Surová data T212: 14 dní, 90 dní, poslední podklad zůstává | zásady čl. 6; inventory „Broker sync staging“ |
| 11 | Jen čtení, žádné pokyny ani výběry; doporučení klíče jen pro čtení | `security-cs.md` úvod a čl. 4 |
| 12 | Odpojení brokera smaže klíč | `routers/broker.py:643`, `ibkr.py:573`, `etoro.py:207` (`db.delete(conn)`); `security-cs.md` čl. 3 |
| 13 | Šifrování přes Google Cloud KMS; ne v logech ani exportech | `secrets_crypto.py` (`KmsEnvelopeCipher` v cloudu); `security-cs.md` čl. 1; inventory (export bez ciphertextu) |
| 14 | HTTPS, cookie nečitelná skripty | `security-cs.md` čl. 1 (`HttpOnly`, `Secure`, `__Host-`) |
| 15 | Oddělení v aplikaci + RLS | CLAUDE.md (forced RLS, `0002_tenant_rls.py`); `security-cs.md` čl. 1 |
| 16 | Heslo u Firebase; otisk relace; 30 dní; odhlášení všude; změna hesla odhlásí ostatní | `security-cs.md` čl. 1 a 2; `routers/auth.py` (`revoke_all_sessions`); CLAUDE.md (Login) |
| 17 | Logy bez obsahu portfolia, 30 dní | zásady čl. 6 a 9; inventory „Runtime logs“ |
| 18 | Google Cloud EU Belgie, Neon EU Frankfurt | zásady čl. 4 (Neon s markerem OVĚŘIT) |
| 19 | Turnstile při vytvoření účtu | zásady čl. 8; `backend/turnstile.py` (CLAUDE.md) |
| 20 | Neprodáváme; žádné reklamní/sledovací cookies třetích stran | zásady čl. 4 a 8; `security-cs.md` čl. 3 |
| 21 | Žádný AI asistent; odstraněn v říjnu 2026 s klíči a nastavením | CLAUDE.md („DeepSeek AI assistant was removed on 2026-10-18“); `alembic/versions/0024_remove_ai_assistant.py`; inventory (migrace smazala klíče, preference a kvóty); grep backend/frontend bez runtime AI klienta |
| 22 | Jen transakční e-maily, žádný marketing | zásady čl. 3 |
| 23 | Analytika jen se souhlasem, bez e-mailu, jména, obsahu portfolia...; bez souhlasu nic | zásady čl. 8; inventory (PostHog řádek) |
| 24 | Export JSON v Nastavení | zásady čl. 7; `backend/workspace_export.py` |
| 25 | Smazání: znovu přihlášení, upozornění 10 s, opsat název, okamžitě, nevratně, včetně identity; zálohy 7 dní | `account_deletion.py` (`workspace_confirmation_mismatch`, `recent_reauthentication_required`); `DataPrivacySettings.jsx` (`WARNING_SECONDS = 10`, typed name); zásady čl. 6 |
| 26 | Aktivní předplatné se smazáním ukončí | `account_deletion.py` (`cancel_subscription`, `_teardown_subscription_before_erasure`); zásady čl. 6 |
| 27 | Co zůstane po smazání a jak dlouho | zásady čl. 6 („Co po smazání zůstává“) |
| 28 | support@portfyl.com pro data, GDPR a bezpečnost | zásady čl. 1 a 7; `security-cs.md` čl. 5 |

## Neověřeno

- **Region Neonu** (zásady ho mají s markerem `[[OVĚŘIT]]`, naposledy 2026-09-09).
- **Stav analytiky v produkci.** Inventory říká, že PostHog není zapnutý v žádném nasazeném prostředí; poslední commit (`a21149d`, consent-driven PostHog init) naznačuje, že se to může měnit. Text tvrdí jen „jen se souhlasem“, což platí v obou případech.
- **Seznam zdrojů tržních dat je úplný jen podle kódu, který jsem prošel.** Polymarket, Discord a broker API nejsou tržní data v tomto smyslu a v tabulce nejsou.
- **Že každý zdroj dostává jen tickery a období.** Opírá se o zásady a inventory; síťové požadavky jsem neměřil. OpenFIGI dostává identifikátory (ISIN, burza), ne ticker, proto text říká „tickery nebo identifikátory“.
- **Neveřejná funkce Alpha Vantage:** zda je v cloudové edici v UI dostupná, jsem neověřoval. Pokud ne, řádek tabulky smažte.

## Rozhodnutí pro vlastníka

1. Jmenovat zdroje tržních dat veřejně, nebo psát jen „veřejně dostupné zdroje“ (jak to dělají ostatní koncepty)? Aplikace už „Yahoo Finance“ u cen ukazuje.
2. Odkaz na stránku Zabezpečení (`docs/legal/security-cs.md`, `/security`) zadání nepovolovalo; až bude publikovaná, zvažte ho doplnit.
3. Sjednotit tuto stránku se zásadami po kontrole právníkem (zásady jsou stále návrh „NEZVEŘEJŇOVAT“).

## Related

- [[Secrets and security]] · [[Account deletion and data lifecycle]] · [[Market data]] · [[Broker importers and sync]] · [[2026-11-09-portfyl-seo]]
