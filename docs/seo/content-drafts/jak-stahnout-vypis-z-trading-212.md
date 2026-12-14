---
slug: jak-stahnout-vypis-z-trading-212
target_query: "jak stáhnout výpis z Trading 212" # z docs/seo/keyword-research-cs.md (S8); vedlejší: "Trading 212 export CSV", "Trading 212 výpis z účtu", "Trading 212 import CSV"; objemy neověřené
title: "Jak stáhnout výpis z Trading 212: export CSV | Portfyl"
meta_description: "Jak v Trading 212 stáhnout historii obchodů, dividend, vkladů a úroků jako CSV, co v souboru musí být a jak ho nahrát do Portfylu. Návod krok za krokem."
h1: "Jak stáhnout výpis z Trading 212: export CSV a nahrání do Portfylu"
language: cs
status: draft-needs-owner-review
verified_against:
  - backend/routers/portfolio.py (MAX_IMPORT_BYTES, IMPORT_SAMPLE_LIMIT, _T212_SIGNATURE, _T212_BUY/SELL/CASH_ACTIONS, _is_t212, _t212_action_to_type, _normalize_t212_detailed, _read_import_upload, _parse_import_content, preview_import_csv, _prepare_import_transactions, _clear_t212_history_coverage, _delete_portfolio_transaction_rows, commit_import_csv, get_import_undo_status, undo_import_csv, _build_holdings docstring)
  - backend/import_workflow.py (canonical_transaction, deduplicate_rows, build_preview)
  - backend/import_undo.py (UNDO_WINDOW, save_undo_snapshot, undo_status)
  - backend/broker_sources.py (_SOURCE_BROKER, rows_broker)
  - backend/currency_codes.py (normalize_currency, GBX)
  - backend/ticker_map.py (yf_symbol)
  - backend/cash_ledger.py (EXTERNAL_FLOW_TYPES, has_external_cashflows)
  - backend/routers/analytics.py (docstring výpočtu hodnoty a toků, ř. 695-706)
  - backend/plans.py (plan_limits, MINIMUM_PLAN: csv_import, broker_sync)
  - backend/main.py (broker router připojený v obou edicích)
  - backend/routers/broker.py (require_capability("broker_sync") u připojení a synchronizace)
  - backend/t212_sync.py (_is_csv_covered, navázání na CSV export)
  - backend/tests/test_t212_import.py (hlavička a řádky exportu, podle docstringu převzaté ze skutečného exportu)
  - frontend/src/pages/Import.jsx
  - frontend/src/components/import/BrokerGuides.jsx
  - frontend/src/pages/Onboarding.jsx (beginImport)
  - frontend/src/components/onboarding/OnboardingView.jsx
  - frontend/src/lib/onboardingBrokers.js
  - frontend/src/hooks/useBrokerPortfolio.js
  - frontend/src/lib/brokerPortfolio.js (needsOwnPortfolio, describeSplit)
  - frontend/src/pages/Settings.jsx (T212ApiGuide v sekci Připojení)
  - frontend/src/components/layout/navigation.js (položka menu Import)
  - frontend/src/i18n/messages/cs.js (české popisky importu)
verification_report: docs/seo/content-drafts/jak-stahnout-vypis-z-trading-212-overeni.md  # kontrola 2026-12-14: kód + oficiální nápověda Trading 212 (bez skutečného exportu)
needs_real_export_verification:
  - "T1: Export se v Trading 212 spouští v sekci History tlačítkem exportu (oficiální nápověda: menu, History, tlačítko exportu; komunitní příspěvek: Export history vpravo nahoře); zda to platí na webu i v mobilní aplikaci a jak se položky jmenují v české verzi rozhraní."
  - "T2: Oficiální nápověda jmenuje typy orders, transactions, dividends; komunitní příspěvek říká, že jde vypnout Transactions (vklady, výběry, převody). Zda existuje zvláštní volba pro úroky a převody měn a jak se jmenují v české verzi, neověřeno."
  - "T3: Limit jednoho exportu: komunitní oznámení Trading 212 uvádí nejvýš 1 kalendářní rok, oficiální nápověda k účtu CFD uvádí 12 měsíců, oficiální nápověda k Invest/ISA limit neuvádí. Platnost pro dnešní export neověřena."
  - "T4: Oficiální nápověda: soubor se stáhne do zařízení; komunitní příspěvek: žádost se zpracuje a přijde oznámení, že je soubor ke stažení. Zda existuje seznam Recent exports u účtu Invest a jak dlouho příprava trvá, neověřeno."
  - "T5: Že stažený soubor je CSV oddělené čárkami v UTF-8 s hlavičkou Action, Time (nebo Time (UTC)), ISIN, Ticker, Name, Notes, ID, No. of shares, Price / share, Currency (Price / share), Exchange rate, Result, Total, Currency (Total), Withholding tax a sloupci pro převody měn."
  - "T6: Že sloupec Total je v měně účtu a u nákupu obsahuje i poplatek za převod měny, u prodeje je po jeho odečtení (takto s ním počítá kód Portfylu)."
  - "T7: Že částka dividendy ve sloupci Total je částka připsaná po srážkové dani (napovídá tomu jeden řádek v testovacích datech, obecně neověřeno)."
  - "T8: Jak se v exportu objevují obchody z Pies (jako běžné řádky Market buy / Market sell bez označení Pie?)."
  - "T9: Že zlomkové akcie jsou ve sloupci No. of shares jako desetinné číslo s tečkou."
  - "T10: Že časy ve sloupci Time jsou v UTC (Portfyl je tak čte)."
  - "T11: Které druhy řádků (hodnoty ve sloupci Action) se ve skutečných exportech objevují mimo ty, které Portfyl zná, a zda export bez obchodů vůbec obsahuje sloupce Ticker, No. of shares a Price / share."
  - "T12: Zda se export dělá pro každý účet zvlášť (Invest, CFD) a co obsahuje export z účtu CFD."
  - "T13: Zda Trading 212 uvádí ceny akcií z londýnské burzy v pencích (GBX) ve sloupci Currency (Price / share)."
  - "T14: Postup vytvoření klíče API v Trading 212 (Settings, API (Beta), názvy oprávnění) převzatý z návodu v aplikaci Portfyl."
---

# Jak stáhnout výpis z Trading 212: export CSV a nahrání do Portfylu

<!-- OWNER: Před zveřejněním doplňte datum ověření na skutečném exportu (plán S8, Task 0 v plánu broker integrací). Trading 212 rozhraní mění, návod kontrolujte čtvrtletně. Všechny značky [OVĚŘIT ...] musí před publikací zmizet. -->

Trading 212 umí uložit historii účtu do souboru CSV: nákupy a prodeje, dividendy, vklady, výběry a úroky. Takový výpis se hodí jako záloha a dá se nahrát do aplikace, která z něj spočítá výkonnost, rozložení a dividendy. Tento návod popisuje, jak výpis stáhnout, co v něm musí být a jak ho nahrát do Portfylu tak, aby se portfolio spočítalo správně.

Portfyl nepřipravuje daňové přiznání ani podklady pro něj; tento návod se týká jen přenosu dat.

## Dvě věci, které je dobré vědět předem

- **Export z Trading 212 v Portfylu nahrazuje obsah portfolia.** Portfyl bere výpis jako kompletní historii účtu. Každé nové nahrání celé portfolio nahradí obsahem souboru, nic se nepřidává k předchozímu stavu. Nahrávejte proto vždy jeden soubor, který pokrývá celou dobu od otevření účtu.
- **Jeden soubor najednou, nejvýš 5 MiB.** Větší soubor Portfyl odmítne.

## Krok 1: Najděte export historie

V Trading 212 otevřete menu (☰), pak **History** a klepněte na tlačítko exportu (v angličtině **Export history**, vpravo nahoře). *(Z oficiální nápovědy, neověřeno na účtu: [Can I export the trading data from my account?](https://helpcentre.trading212.com/hc/en-us/articles/360016898917-Can-I-export-the-trading-data-from-my-account), staženo 2026-12-14; název „Export history“ a umístění vpravo nahoře je z [oznámení v komunitě Trading 212](https://community.trading212.com/t/new-feature-export-your-investing-history/35612), není to oficiální nápověda.)* [OVĚŘIT NA SKUTEČNÉM EXPORTU: T1 – web i mobilní aplikace, názvy v české verzi]

Pokud máte u Trading 212 víc účtů, export se týká vždy jednoho z nich. Tento návod počítá s účtem Invest nebo ISA s akciemi a ETF. Účet CFD má podle oficiální nápovědy vlastní export s jiným členěním (jeden soubor, ve kterém řádek označuje sloupec RecordType); takový soubor Portfyl nepozná, protože v něm podle popisu nejsou sloupce Action, Ticker, No. of shares a Price / share. *(Z oficiální nápovědy, neověřeno na účtu: [How to export the trading data from my CFD account](https://helpcentre.trading212.com/hc/en-us/articles/36243765206301-How-to-export-the-trading-data-from-my-CFD-account), staženo 2026-12-14; závěr o nerozpoznání je odvozený z kódu, ne vyzkoušený.)* [OVĚŘIT NA SKUTEČNÉM EXPORTU: T12 – export po účtech, ISA, CFD]

## Krok 2: Zaškrtněte všechny typy dat

V dialogu exportu nechte zapnuté všechny typy dat, které Trading 212 nabízí. Oficiální nápověda jmenuje **orders** (obchody), **transactions** (vklady, výběry a další pohyby peněz) a **dividends** (dividendy); komunitní oznámení dodává, že **Transactions** jde vypnout, a to vypnout nesmíte. *(Z oficiální nápovědy a komunitního oznámení, neověřeno na účtu; odkazy a datum viz kroky výše a Ověření tvrzení, staženo 2026-12-14.)* Zda je v dialogu zvláštní volba pro úroky a převody měn, zdroje neříkají. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T2 – přesné názvy a počet zaškrtávacích políček v české verzi] Portfyl z exportu potřebuje tohle (jak se řádky jmenují ve sloupci Action, viz níže):

| Data | Proč je Portfyl potřebuje |
|---|---|
| Obchody (nákupy a prodeje) | Z nich vznikají pozice: počet kusů, nákupní cena a realizovaný zisk nebo ztráta. |
| Dividendy | Příjem z dividend po měsících a po titulech. |
| Vklady a výběry | Podle nich Portfyl pozná, co jste na účet vložili a co vybrali. Když ve výpisu jsou, počítá výkonnost celého účtu včetně hotovosti a vklady a výběry bere jako peníze zvenku. Když chybí, počítá jen s drženými pozicemi a hotovost nevidí. |
| Úroky z hotovosti | Zvyšují hotovost a tím i hodnotu účtu. Portfyl rozpozná řádky Interest on cash i Lending interest (úroky z půjčování akcií). Ve které volbě exportu tyto řádky jsou, neověřeno. |
| Převody měn | Bez nich by neseděla hotovost v jednotlivých měnách. Ve které volbě exportu tyto řádky jsou, neověřeno. |

Pokud ve výpisu máte i platby kartou a cashback, Portfyl je také načte a započítá do hotovosti.

Jak se z těchto řádků počítá výnos, popisuje [metodika výpočtu](/metodika-vypoctu/).

## Krok 3: Zvolte celé období

Jako začátek zvolte den, kdy jste účet otevřeli, a jako konec dnešek. Trading 212 ale délku jednoho exportu pravděpodobně omezuje: komunitní oznámení Trading 212 uvádí nejvýš jeden kalendářní rok a oficiální nápověda k účtu CFD uvádí 12 měsíců na jeden export; oficiální nápověda k účtům Invest a ISA limit neuvádí. *(Neověřeno na účtu, staženo 2026-12-14: [oznámení v komunitě](https://community.trading212.com/t/new-feature-export-your-investing-history/35612), [nápověda k CFD](https://helpcentre.trading212.com/hc/en-us/articles/36243765206301-How-to-export-the-trading-data-from-my-CFD-account).)* [OVĚŘIT NA SKUTEČNÉM EXPORTU: T3 – zda a jak dlouhý limit platí dnes u účtu Invest/ISA] Pokud vám celé období najednou nepovolí, budete potřebovat několik exportů spojených do jednoho souboru; postup je níže v části o spojení více exportů.

Nenahrávejte do Portfylu jednotlivé roky postupně. Každý soubor z Trading 212 portfolio nahradí, takže by zůstal jen ten poslední.

## Krok 4: Stáhněte soubor

Po potvrzení Trading 212 žádost zpracuje a soubor CSV se stáhne do zařízení. Zpracování může chvíli trvat; podle komunitního oznámení přijde oznámení, že je soubor ke stažení. *(Z oficiální nápovědy a komunitního oznámení, neověřeno na účtu, staženo 2026-12-14; odkazy viz krok 1.)* [OVĚŘIT NA SKUTEČNÉM EXPORTU: T4 – jak se export doručí a jak dlouho to trvá]

Stažený soubor do Portfylu nahrajte tak, jak je. Pokud si ho chcete prohlédnout v Excelu, otevřete si kopii a původní soubor znovu neukládejte. Excel s českým nastavením často ukládá CSV se středníky místo čárek a s desetinnými čárkami, a takový soubor Portfyl jako export z Trading 212 nepozná. Portfyl očekává soubor oddělený čárkami a uložený v kódování UTF-8. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T5 – oddělovač, kódování a hlavička originálního souboru]

## Krok 5: Nahrajte soubor do Portfylu

Import otevřete jedním ze dvou způsobů:

- **Při prvním spuštění** vyberte v úvodním nastavení Trading 212 a zvolte **Importovat CSV z Trading 212**. Portfyl založí prázdné portfolio a otevře import.
- **Kdykoli později** přes položku **Import** v menu.

Import má čtyři kroky: **Výběr zdroje**, **Náhled změn**, **Potvrzení importu** a **Výsledek / vrácení**.

1. **Vyberte soubor.** Přetáhněte ho do vyznačeného pole, nebo na pole klikněte a soubor vyberte. Portfyl formát rozpozná sám podle názvů sloupců. Dokud změny nepotvrdíte, nic se neuloží.
2. **Zobrazte náhled.** Po kliknutí na **Náhled importu** uvidíte čtyři čísla: **Aktuálně** (kolik transakcí v portfoliu je teď), **Přidáno**, **Odstraněno** a **Po importu**. Pod nimi je prvních 20 řádků, které se uloží, a počet přesných duplikátů, které se přeskočí. U exportu z Trading 212 je navíc červené upozornění, že se nahradí celé portfolio a kolik stávajících transakcí se odstraní. Pokud jste si k obchodům psali poznámky, náhled ukáže i to, kolik poznámek se s nimi odstraní.
3. **Potvrďte.** Tlačítkem **Pokračovat k potvrzení** se dostanete ke shrnutí a import potvrdíte tlačítkem **Nahradit portfolio (transakcí: …)**, kde je za dvojtečkou počet transakcí v souboru.
4. **Zkontrolujte výsledek.** Portfyl ukáže, kolik transakcí naimportoval a kolik předchozích odstranil, a do kdy jde import vrátit. Tlačítkem **Zobrazit portfolio** přejdete na přehled.

**Každý broker ve vlastním portfoliu.** Pokud vybrané portfolio už obsahuje data z jiného brokera nebo vaše vlastní transakce, Portfyl je nepřepíše. Pro Trading 212 založí nové portfolio s názvem „Trading 212“ a import pošle tam. V náhledu to uvidíte a můžete zvolit **Raději importovat do „…“**, pokud chcete data opravdu do původního portfolia. Pokud váš typ účtu další portfolio nedovolí, náhled vás upozorní, že import půjde do stávajícího portfolia, a v takovém případě ho nahradí.

## Vrácení importu do 24 hodin

Po každém importu si Portfyl uloží stav portfolia před ním. Na stránce Import pak uvidíte **Poslední import lze vrátit** a tlačítko **Vrátit poslední import**. Portfyl obnoví portfolio přesně do stavu před importem, včetně poznámek k obchodům.

Vrácení má tři omezení:

- platí 24 hodin od importu,
- vrací jen poslední import v daném portfoliu, a jen jednou,
- funguje, jen pokud se portfolio od importu nezměnilo (například novou transakcí, poznámkou nebo dalším importem).

## Co Portfyl ze souboru čte a proč

Portfyl pozná export z Trading 212 podle sloupců **Action**, **Time** (nebo **Time (UTC)**), **Ticker**, **No. of shares** a **Price / share**. Na velikosti písmen v názvech sloupců nezáleží.

| Sloupec | K čemu ho Portfyl používá |
|---|---|
| Action | Druh řádku. Market buy, Limit buy, Stop buy a Buy jsou nákupy, Market sell, Limit sell, Stop sell a Sell jsou prodeje, vše se slovem „Dividend“ je dividenda. Dále Portfyl zná Deposit, Withdrawal, Interest on cash, Lending interest, Card debit, Spending cashback, Currency conversion, ADR Fee a Stock split open / close. Jiná hodnota (například „Stop limit buy“, pokud ji Trading 212 používá) vyvolá chybu „unsupported Trading 212 action“, viz níže. |
| Time / Time (UTC) | Datum a čas pohybu. Portfyl čas čte jako UTC. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T10 – časové pásmo sloupce Time] |
| Ticker, Name, ISIN | Titul. Podle tickeru Portfyl dohledává ceny, ISIN si ukládá jako identifikátor nástroje. |
| No. of shares, Price / share, Currency (Price / share) | Počet kusů, cena za kus a měna titulu. |
| Total, Currency (Total) | Skutečný pohyb peněz v měně účtu. U nákupu je v něm i poplatek za převod měny, u prodeje je po jeho odečtení, u dividendy je to připsaná částka. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T6 – měna a obsah sloupce Total] [OVĚŘIT NA SKUTEČNÉM EXPORTU: T7 – dividenda v Total po srážkové dani] |
| Exchange rate | Kurz pro přepočet do korun, pokud máte účet v korunách. |
| ID | Jednoznačné označení řádku. Podle něj Portfyl pozná duplikáty. |
| Currency conversion from / to amount a jejich měny | Obě strany převodu měny. |
| Notes, Merchant name, Merchant category | Poznámka u pohybů hotovosti a převodů měn (Notes) a u plateb kartou (Merchant name a category). U nákupů, prodejů a dividend sloupec Notes Portfyl nečte. |

Tři sloupce Portfyl záměrně nečte:

- **Result.** Zisk a ztrátu si Portfyl počítá sám z nákupů a prodejů, aby čísla odpovídala jeho [metodice](/metodika-vypoctu/).
- **Withholding tax.** Dividendu Portfyl ukládá jako částku, která vám byla připsána (sloupec Total). Jak s dividendami pracuje dál, popisuje stránka [Sledování dividend](/sledovani-dividend/).
- **Currency conversion fee.** U nákupů a prodejů je poplatek už obsažený ve sloupci Total. U řádku „Currency conversion“ Portfyl poplatek bere ze sloupce Total (ten je u převodu poplatek) a oba směry převodu ze sloupců „Currency conversion from / to amount“.

## Účet ve více měnách

- **Účet v korunách:** kurz do CZK Portfyl bere přímo ze sloupce Exchange rate, takže přepočet odpovídá tomu, co použil Trading 212.
- **Účet v jiné měně (například v eurech):** kurz do CZK k datu každého obchodu Portfyl doplní z veřejně dostupných kurzů.
- **Převody měn** se uloží jako dvě strany (odkud a kam) a poplatek, takže hotovost vidíte zvlášť po měnách.
- **Ceny v pencích:** pokud je cena uvedená v pencích (GBX), Portfyl ji drží odděleně od liber, aby hodnota nevyšla stokrát vyšší. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T13 – zda Trading 212 uvádí ceny z londýnské burzy v GBX]

Měnu, ve které chcete hodnoty vidět, si v Portfylu zvolíte sami. Jak přepočet funguje, popisuje [metodika výpočtu](/metodika-vypoctu/).

## Pies a zlomkové akcie

- **Zlomkové akcie:** počet kusů s desetinami Portfyl přijme tak, jak je ve výpisu, například 0,67 kusu. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T9 – zápis zlomkových kusů v exportu]
- **Pies:** Portfyl Pies jako samostatné skupiny nezná. Každý obchod bere podle tickeru, takže akcie koupené přes Pie a stejné akcie koupené mimo Pie se sečtou do jedné pozice. Oficiální nápověda Trading 212 popisuje u Pies jiný export (informace o Pie se exportují dlouhým stisknutím grafu Pie v Holdings), než je export historie; ten Portfyl nečte a nahrávat ho nemáte. *(Z oficiální nápovědy, neověřeno na účtu, staženo 2026-12-14: [Can I export the trading data from my account?](https://helpcentre.trading212.com/hc/en-us/articles/360016898917-Can-I-export-the-trading-data-from-my-account).)* [OVĚŘIT NA SKUTEČNÉM EXPORTU: T8 – zda a jak se obchody a dividendy z Pies objeví v exportu historie]

## Když Trading 212 nepovolí celé období najednou: spojení více exportů

Protože každý export z Trading 212 portfolio nahradí, víc souborů za sebou nahrát nejde. Pokud Trading 212 délku jednoho exportu omezuje [OVĚŘIT NA SKUTEČNÉM EXPORTU: T3 – délka limitu], spojte exporty před nahráním do jednoho souboru:

1. **Stáhněte exporty, které na sebe navazují bez mezery**, ideálně bez překryvu. Chybějící týden znamená chybějící obchody a nesedící hotovost. Mírný překryv nevadí, zopakované řádky se při nahrání odstraní.
2. **Spojte je do jednoho souboru.** Hlavička (první řádek s názvy sloupců) bude nahoře jen jednou, pod ní řádky ze všech exportů. Soubory musí mít stejné sloupce ve stejném pořadí; pokud se liší, srovnejte sloupce podle názvů, ne podle pozice.
3. **Uložte výsledek jako CSV oddělené čárkami, s desetinnou tečkou a v kódování UTF-8.**
4. **Hlídejte velikost.** Spojený soubor smí mít nejvýš 5 MiB.

**Překryv exportů.** Překrývající se exporty musíte před nahráním spojit do jednoho souboru: každé nahrání souboru z Trading 212 nahradí celé portfolio, takže druhé samostatné nahrání by to první smazalo. Řádky, které jsou ve spojeném souboru dvakrát, Portfyl pozná (podle sloupce ID, a kde ID chybí, podle obsahu celého řádku) a přeskočí je jako přesné duplikáty. Platí to i pro rozdělení akcií (stock split): pokud padne do překryvu a je v souboru dvakrát, Portfyl ho uloží jen jednou. Import odmítne jen tehdy, když rozdělení nemá přesně jednu dvojici řádků open a close (například jsou u něj dva různé řádky open).

Pokud se vám spojování nechce dělat ručně, podívejte se na alternativu přes API níže.

## Když import neprojde

Pokud import neprojde, Portfyl ukáže **Import se neprovedl** a pod tím zprávu ze serveru. Zprávy jsou zatím v angličtině. Portfolio v takovém případě zůstane beze změny.

| Zpráva | Co znamená | Co s tím |
|---|---|---|
| `Upload exceeds the 5 MiB limit` | Soubor je větší než 5 MiB. | Rozdělit ho nejde, protože každý export portfolio nahradí. Můžete ze souboru odstranit sloupce, které Portfyl nečte (Result, Currency (Result), Withholding tax, Currency (Withholding tax)), nebo použít napojení přes API. |
| `Unrecognised CSV format. Missing columns: …` | Soubor nevypadá jako export z Trading 212 (chybí Action, Time, Ticker, No. of shares nebo Price / share) a zároveň není ve vlastním formátu Portfylu. Zpráva proto vypisuje sloupce vlastního formátu (date, shares, type …) a končí větou „Expected either the native format (date, ticker, type, shares, price) or a Trading 212 export.“ Seznam sloupců ve zprávě tedy není seznam sloupců Trading 212. | Nejčastěji jde o soubor znovu uložený v Excelu se středníky, nebo o jiný soubor než export historie (například export z účtu CFD). Stáhněte export znovu a nahrajte ho neupravený. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T11 – zda export bez obchodů tyto sloupce obsahuje] |
| `Could not parse CSV: …` | Soubor nejde přečíst jako text v UTF-8. | Stáhněte export znovu a neukládejte ho přes jiný program. |
| `Trading 212 import is not lossless; existing data was preserved: Row …` | Některý řádek nejde převést bez ztráty informací. Portfyl proto neuloží nic a stávající data nechá, jak jsou. Za dvojtečkou je číslo řádku v souboru a důvod. | Podle důvodu v tabulce níže. Vypíše se nejvýš 100 problémů. |
| `CSV validation failed: CSV contains no importable rows` | V souboru není žádný řádek, který by šel uložit. | Zkontrolujte, že jste vybrali celé období a všechny typy dat. |
| „Portfolio se změnilo. Zobrazte náhled souboru znovu.“ | Mezi náhledem a potvrzením se portfolio změnilo, například jinou úpravou nebo synchronizací. | Zobrazte náhled znovu a import potvrďte. |

Důvody u chyby „is not lossless“:

| Důvod | Co znamená |
|---|---|
| `unsupported Trading 212 action` | Druh řádku, který Portfyl nezná. Dejte nám vědět, o jaký řádek jde. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T11 – které druhy řádků se v reálných exportech vyskytují] |
| `invalid or missing timestamp` | Řádek nemá platné datum a čas. |
| `ticker, shares and price are required` | U obchodu nebo dividendy chybí ticker, počet kusů nebo cena. |
| `non-zero Total is required` | U obchodu, dividendy nebo pohybu hotovosti chybí částka ve sloupci Total. |
| `both currency-conversion legs are required` | U převodu měn chybí jedna ze stran převodu. |
| `stock split requires exactly one open and one close leg` | Rozdělení akcií nemá přesně jednu dvojici řádků open a close (chybí jeden řádek, nebo jsou u stejného rozdělení dva různé řádky open či close). Přesně zopakované řádky z překryvu spojených exportů tuto chybu nevyvolají, uloží se jednou. |
| `ADR fee amount is missing` | U poplatku za ADR chybí částka. |

Neupravujte ani nemažte řádky jen proto, aby import prošel. Chybějící pohyb by zkreslil hotovost i výkonnost. Jedinou výjimkou jsou zdvojené řádky rozdělení akcií popsané výše.

Při vracení importu se můžete setkat s těmito zprávami: `The import undo window has expired` (uplynulo 24 hodin), `Portfolio data changed after the import; undo was not applied` (portfolio se od importu změnilo) a `No import is available to undo` (není co vrátit).

## Jak data později aktualizovat

Stáhněte z Trading 212 nový export za celé období a nahrajte ho stejně jako poprvé. Nahradí předchozí stav portfolia. Počítejte s tím, že se přitom odstraní i poznámky k obchodům a transakce, které jste do tohoto portfolia přidali ručně; náhled vám obojí ukáže předem a do 24 hodin to jde vrátit.

## Alternativa bez CSV: napojení přes API

Portfyl se umí k Trading 212 připojit klíčem API, který data jen čte, a historii obchodů, dividend a pohybů hotovosti si pak dotahuje sám. Klíč vytvoříte v Trading 212 v nastavení API a vložíte ho v Portfylu v **Nastavení → Připojení**. [OVĚŘIT NA SKUTEČNÉM EXPORTU: T14 – názvy menu a oprávnění pro klíč API v Trading 212]

Obojí jde kombinovat: pokud už máte nahraný CSV export, synchronizace naváže tam, kde export končí, a starší řádky znovu nenačítá. Napojení přes API není součástí každého typu účtu (podrobnosti v Ceníku na [úvodní stránce](/)); import CSV je dostupný vždy. Jak napojení funguje a jaké má limity, popisuje stránka [Sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/).

## Není investiční poradenství

Portfyl zobrazuje vaše vlastní data. Není to investiční poradenství a rozhodnutí zůstávají na vás.

## Co dál

- Co z dat Trading 212 v Portfylu uvidíte: [Sledování portfolia z Trading 212](/sledovani-portfolia-trading-212/)
- Jak se počítá výkonnost a přepočet měn: [Metodika výpočtu](/metodika-vypoctu/)
- Přehled přijatých dividend po měsících: [Sledování dividend](/sledovani-dividend/)
- Ukázky funkcí na vymyšlených datech: [úvodní stránka](/)

<!-- OWNER: CTA podle stavu registrací (O6 v SEO plánu). Odkaz na /demo neexistuje (zrušeno 2026-11-15), proto jen úvodní stránka. -->

## Ověření tvrzení

Čísla řádků platí k commitu a21149d a v `backend/routers/portfolio.py` už se posunula (kontrola 2026-12-14: např. `MAX_IMPORT_BYTES` je na ř. 72, `_T212_CASH_ACTIONS` na ř. 88, `_normalize_t212_detailed` na ř. 145, `_parse_import_content` na ř. 474). Aktuální čísla řádků u tvrzení o CSV jsou v souboru `jak-stahnout-vypis-z-trading-212-overeni.md`.

| # | Tvrzení v textu | Důkaz v repu |
|---|---|---|
| 1 | Export z Trading 212 vždy nahrazuje portfolio | `backend/routers/portfolio.py:481-496` (`mandatory_replace = True`); `backend/import_workflow.py:231` (`replace = requested_replace or mandatory_replace`); `frontend/src/pages/Import.jsx:372`, `:485-487` |
| 2 | Nahrazení maže všechny transakce portfolia (i ruční) a poznámky k nim | `portfolio.py:1065-1078` `_delete_portfolio_transaction_rows`, `:1127-1130`; `:965-968` `notes_removed` |
| 3 | Nejvýš 5 MiB, jinak odmítnuto | `portfolio.py:62`, `:392-401` (HTTP 413 "Upload exceeds the 5 MiB limit"); `Import.jsx:367` |
| 4 | Jeden soubor najednou | `Import.jsx:286-293` (`multiple: false`) |
| 5 | Proč vklady a výběry: s nimi výkonnost celého účtu včetně hotovosti, bez nich jen pozice | `backend/cash_ledger.py:22`, `:52-56`; `backend/routers/analytics.py:695-706` (docstring) |
| 6 | Úroky z hotovosti i z půjčování akcií; platby kartou a cashback do hotovosti | `portfolio.py:78-85` `_T212_CASH_ACTIONS`; `backend/tests/test_t212_import.py:114-123`, `:147-158` |
| 7 | Realizovaný zisk/ztrátu počítá Portfyl sám | `portfolio.py:611-618` `_build_holdings` ("realized P&L"); sloupec `result` se nikde nečte (grep v `portfolio.py`) |
| 8 | Nahrávat jednotlivé roky postupně nejde (každý nahradí) | stejné jako #1; `import_workflow.py:239-244` |
| 9 | Očekávaný soubor: čárky, UTF-8 | `portfolio.py:470` (`pd.read_csv` s výchozím oddělovačem čárka, `decode("utf-8-sig")`) |
| 10 | Vstup z úvodního nastavení: „Importovat CSV z Trading 212“, prázdné portfolio, pak import | `frontend/src/components/onboarding/OnboardingView.jsx:53`; `frontend/src/pages/Onboarding.jsx:220-236`; `cs.js:9`, `:1577` |
| 11 | Položka Import v menu | `frontend/src/components/layout/navigation.js:50`; `cs.js:268` |
| 12 | Čtyři kroky importu a jejich české názvy | `Import.jsx:100`; `cs.js:905-908` |
| 13 | Automatické rozpoznání; nic se neuloží před potvrzením | `portfolio.py:460-496`; `Import.jsx:410`; `cs.js:930` |
| 14 | Náhled: Aktuálně, Přidáno, Odstraněno, Po importu; prvních 20 řádků; přesné duplikáty | `Import.jsx:504-542`; `portfolio.py:63` `IMPORT_SAMPLE_LIMIT = 20`, `:969-971`; `import_workflow.py:218-282`; `cs.js:623`, `:947-953` |
| 15 | Červené upozornění u Trading 212, počet odstraněných transakcí a poznámek | `Import.jsx:482-502`; `cs.js:941-946` |
| 16 | Tlačítka „Pokračovat k potvrzení“, „Nahradit portfolio“, „Zobrazit portfolio“ | `Import.jsx:549`, `:574-584`, `:624`; `cs.js:954`, `:959-960`, `:973` |
| 17 | Výsledek: kolik importováno, kolik odstraněno, do kdy jde vrátit | `Import.jsx:596-628` |
| 18 | Každý broker ve vlastním portfoliu „Trading 212“, volba „Raději importovat do …“, při nedostupném portfoliu import do stávajícího | `Import.jsx:147-166`, `:458-480`; `frontend/src/hooks/useBrokerPortfolio.js:28-44`; `frontend/src/lib/brokerPortfolio.js:26-38`; `backend/broker_sources.py:19-42`; `backend/plans.py:45` (Free = 1 portfolio); `cs.js:938-940` |
| 19 | Vrácení: 24 h, jen poslední import v portfoliu, jednou, jen bez změn, obnoví i poznámky | `backend/import_undo.py:1`, `:26`, `:261-295`, `:317-349`; `portfolio.py:1226-1268` (snímek se po vrácení maže); `Import.jsx:342-357`; `cs.js:912`, `:919-922`, `:946` |
| 20 | Rozpoznání podle sloupců Action, Time / Time (UTC), Ticker, No. of shares, Price / share; velikost písmen nevadí | `portfolio.py:69`, `:86-87`, `:474` (`str.lower()`) |
| 21 | Mapování hodnot Action | `portfolio.py:71-100`, `:168`, `:186`, `:222` |
| 22 | Time se čte jako UTC | `portfolio.py:153-156` (`pd.to_datetime(..., utc=True)`) |
| 23 | Ticker pro ceny, ISIN jako identifikátor nástroje | `portfolio.py:121-129` (`source_instrument_id`), `:277`; `backend/ticker_map.py:17-20`; `analytics.py:712-715` |
| 24 | Total = skutečný pohyb peněz v měně účtu, u nákupu s poplatkem, u prodeje po odečtení | `portfolio.py:132-145` (docstring), `:318-319` |
| 25 | Exchange rate pro přepočet do CZK u korunového účtu; jinak kurz z veřejných zdrojů | `portfolio.py:293-306`, `:979-995` (`bulk_fetch_fx`) |
| 26 | ID pro duplikáty; bez ID obsah celého řádku | `portfolio.py:121-129`; `import_workflow.py:120-162` |
| 27 | Převody měn = dvě strany + poplatek | `portfolio.py:222-250`; `test_t212_import.py:160-177` |
| 28 | Notes, Merchant name, Merchant category jako poznámka | `portfolio.py:227`, `:263-269` |
| 29 | Result, Withholding tax a Currency conversion fee se nečtou | `portfolio.py:132-331` (sloupce se v normalizaci nepoužívají; grep `result`, `withholding` bez výskytu) |
| 30 | Dividenda = připsaná částka (Total) | `portfolio.py:318` (`cash_amount = abs(total)`) |
| 31 | GBX drženo odděleně od GBP | `backend/currency_codes.py:14-23`; `portfolio.py:569-576` |
| 32 | Zlomkové kusy přijaty, jak jsou | `portfolio.py:103-110` (`float`); `test_t212_import.py:47`, `:129` (0.67) |
| 33 | Pies nemají v Portfylu žádné zvláštní zpracování, pozice po tickeru | grep `pie` v `backend/**/*.py` bez výskytu v importu; `portfolio.py:611-614` (agregace po tickeru) |
| 34 | Spojený soubor: duplikáty přeskočeny | `import_workflow.py:150-162`, `:233` |
| 35 | Zdvojený split v překryvu se uloží jednou; jiná nesrovnalost nohou = odmítnutí importu | `portfolio.py:226-230` (opakovaná noha se počítá jednou), `:335-342`, `:1320`; `test_t212_import.py` (`test_split_repeated_in_overlap_of_joined_exports_is_applied_once`) |
| 36 | Texty chyb a jejich význam | `portfolio.py:399`, `:472`, `:485-491`, `:502-509`, `:522-526`, `:160`, `:176`, `:193`, `:231`, `:255`, `:261`, `:283`, `:288`, `:326-329`, `:1105-1109`, `:1238`, `:1240-1244`; `Import.jsx:89-97`, `:193-197`, `:589-594`; `cs.js:909`, `:963` |
| 37 | Nejvýš 100 vypsaných problémů | `portfolio.py:489` (`errors[:100]`) |
| 38 | Při chybě zůstane portfolio beze změny | `portfolio.py:481-491` (chyba před zápisem), `:1190-1195` (rollback); `test_t212_import.py:243-261` |
| 39 | API: jen čtení, Nastavení → Připojení, historie obchodů, dividend, hotovosti | `frontend/src/pages/Settings.jsx:262`, `:300-301`; `onboardingBrokers.js:14-22`; S7 draft `sledovani-portfolia-trading-212.md` řádky 97, 99 (důkazy pro GET a streamy) |
| 40 | API existuje v cloudu, ale ne v každém typu účtu; CSV vždy | `backend/main.py:221` (router bez podmínky edice); `backend/routers/broker.py:410`, `:620`, `:681`, `:782`; `plans.py:77`, `:85` |
| 41 | Synchronizace navazuje na konec CSV exportu | `portfolio.py:492-495`, `:1132-1140`; `backend/t212_sync.py:1181-1185`, `:1646-1685` |

## Neověřeno

Všechno, co se týká rozhraní a obsahu exportu Trading 212, je v textu označené značkou `[OVĚŘIT NA SKUTEČNÉM EXPORTU: T…]` a vyjmenované v hlavičce (`needs_real_export_verification`). Navíc:

- **Limit jednoho exportu:** text ho nyní uvádí jako pravděpodobný (komunitní oznámení Trading 212: 1 kalendářní rok; oficiální nápověda k CFD: 12 měsíců; oficiální nápověda k Invest/ISA: neuvádí). Seznam „Recent exports“ je jen v nápovědě k CFD, v textu není. Omezení API na jeden požadavek za minutu (z `keyword-research-cs.md`) se zdrojem nepotvrdilo a v textu není. Všechno z webu je podle stavu 2026-12-14 a neověřeno na účtu.
- **Hlavička a řádky exportu** v `backend/tests/test_t212_import.py` jsou podle docstringu „verbatim lines from a real Trading 212 export“ jednoho korunového účtu. Je to nejlepší důkaz v repu, ale nejde o ověření aktuální podoby exportu ani účtů v jiné měně.
- **Dividenda po srážce:** testovací řádek SPGI (0,35 ks × 0,8245 USD × 20,9675 = 6,05 CZK, Withholding tax 0,05 USD) naznačuje, že Price / share i Total jsou u dividendy už po srážce. Jeden řádek nestačí, proto značka T7.
- **Excel a středníky:** že Excel s českým nastavením ukládá CSV se středníky, je obecná zkušenost, ne ověření v tomto repu. Text proto říká „často“. Že soubor se středníky Portfyl nepozná, plyne z kódu (`pd.read_csv` s výchozí čárkou).
- **Že odstranění nečtených sloupců zmenší soubor pod 5 MiB:** kód ty sloupce nečte, takže odstranění je bezpečné, ale o kolik se soubor zmenší, záleží na exportu. Zároveň hrozí, že soubor při úpravě uloží Excel se středníky.
- **Ceny podle tickeru z Trading 212:** Portfyl dohledává ceny podle tickeru ze souboru (`ticker_map.py` má jediné přemapování). U titulů z evropských burz se ticker Trading 212 nemusí shodovat se symbolem zdroje cen; jak často to nastává, ověřené není. Text to proto neslibuje ani nevyvrací.
- **Kurzy z veřejných zdrojů** u účtu v jiné měně než CZK: kód je doplňuje přes `bulk_fetch_fx`; úplnost a přesnost se neměřila.
- **Snímky obrazovky** plán S8 chce, žádné jsem nevytvářel.

### Nálezy v kódu pro vlastníka (text je obchází, nemění)

1. **Zavádějící věta v aplikaci (opraveno).** `BrokerGuides.jsx` říkalo „Řádky, které už v portfoliu jsou, se rozpoznají a přeskočí, takže překrývající se exporty jsou v pořádku.“ Pro Trading 212 to mezi dvěma nahráními neplatí: druhé nahrání portfolio nahradí. Platí jen uvnitř jednoho spojeného souboru. Obecná věta nyní začíná „Pro brokery jiné než Trading 212“ a návod k Trading 212 má krok o spojení více exportů do jednoho souboru.
2. **Zdvojený split po spojení exportů shazoval import (opraveno).** `_normalize_t212_detailed` počítal nohy splitu před deduplikací, takže stejný split ve dvou překrývajících se exportech skončil chybou. Nyní se přesně zopakovaná noha (stejné ID, nebo bez ID stejný obsah řádku) počítá jednou; kontrola „právě jedna dvojice open a close“ zůstává pro všechno ostatní.
3. **Zastaralý komentář (opraveno)** na `portfolio.py:100` („lending interest / unknown → skip“): lending interest se mapuje na úrok a neznámý řádek je chyba, ne přeskočení.
4. **Trading 212 nemá žádný návod pro více exportů.** Na rozdíl od IBKR (jedno XML za rok, append) Portfyl spojení více exportů Trading 212 nepodporuje. Pokud Trading 212 limit opravdu má, stálo by za to zvážit append režim pro T212 CSV nebo spojení více souborů v jednom nahrání.
5. **Chybové zprávy importu jsou jen anglicky** (`Import.jsx:89` je záměrně nepřekládá). Pro českou SEO stránku je to slabé místo; tabulka chyb je proto psaná s anglickým textem a českým vysvětlením.

### Rozhodnutí pro vlastníka

1. **Kontakt pro „unsupported Trading 212 action“.** Text říká „Dejte nám vědět“ bez odkazu, protože povolené interní odkazy jsou jen `/`, `/sledovani-portfolia-trading-212/`, `/metodika-vypoctu/` a `/sledovani-dividend/`. Doplnit kontakt (stránka O nás, S6)?
2. **Rada odstranit sloupce u příliš velkého souboru.** Je technicky bezpečná, ale láká k úpravám v Excelu. Ponechat, nebo nechat jen odkaz na API?
3. **Kanibalizace s S7.** Obě stránky popisují import CSV. Tato cílí na „jak stáhnout výpis z Trading 212“, S7 na „sledování portfolia Trading 212“; S7 by mělo na tuto stránku odkazovat místo vlastního tříkrokového postupu.
4. **Registrace v `frontend/src/seo/pages/index.js` / `publicPages.js`** tento draft nedělá.
5. **Autor a podpis (O5)** chybí, YMYL text ho potřebuje.

## Related

- [[Onboarding and CSV import]]
- [[Broker importers and sync]]
- [[2026-11-09-portfyl-seo]]
