# Získané odkazy a zmínky (S14): seznam cílů a hotové texty

Stav k **2026-12-14**. Plán SEO, úkol S14 (`docs/superpowers/plans/2026-11-09-portfyl-seo.md`,
sekce 5, tabulka 4b: "S14 earned links: not started"). Tohle je příprava. **Nic
z toho nebylo odesláno, zveřejněno ani zaregistrováno.** Žádný účet nevznikl.

Pravidla pro čtení:

- "Ověřeno 2026-12-14" znamená, že jsem stránku nebo její pravidla ten den
  opravdu otevřel nebo našel vyhledáváním. U každého cíle je napsáno, co přesně.
- "neověřeno" znamená, že se mi to nepodařilo potvrdit (stránka mě pustila jen
  přes přihlášení, Reddit z mého prostředí vůbec neotevřel, nebo cíl nenašel
  vyhledávač). Takový cíl před použitím zkontroluj ručně podle kroků u něj.
- Texty k odeslání používají **jen tvrzení, která už jsou na živých stránkách**
  (`frontend/src/seo/pages/`) nebo ve schváleném `docs/operations/press-fact-sheet.md`
  (naposledy zkontrolován 2026-11-30). Žádná čísla uživatelů, žádné ceny, žádný
  Tax Report ani Screener, žádné investiční rady.

## Přehled na jeden pohled

| Cíl | Zdarma? | Kdy | Pracnost |
|---|---|---|---|
| 0. Příprava (fact sheet, 4 snímky, jméno autora, ověření brokerů) | ano | **GO NOW** | střední (2 až 4 h) |
| 1. FindMyMoat (showcase + hlavní adresář) | ano (showcase je zdarma, ověřeno) | WAIT na veřejnou registraci | nízká |
| 2. AllInvestView (srovnávací a "best of" články) | neověřeno (není formulář pro zápis) | WAIT, nízká priorita | nízká |
| 3. Freenance (freenance.io, články "best trackers") | neověřeno (žádný postup zápisu) | WAIT, nízká priorita | nízká |
| 4. AlternativeTo | ano (třetí strana říká zdarma, oficiální FAQ cenu neuvádí) | WAIT na veřejnou registraci | nízká |
| 5. SaaSHub | neověřeno (cena na formuláři není) | WAIT (waitlist stránky odmítá) | nízká |
| 6. Product Hunt | ano ("Launching costs nothing") | WAIT na veřejnou registraci | vysoká (příprava, den spuštění) |
| 7. Fórum Trading 212 (community.trading212.com) | ano | WAIT, a nejdřív se zeptat moderátorů | střední, vysoké riziko |
| 8. Reddit (r/Trading212, r/eupersonalfinance, český subreddit) | ano | WAIT, pravidla neověřena | střední |
| 9. Český Discord "Trading 212 - Czech" | ano | WAIT, aktivita neověřena | nízká |
| 10. České Facebook skupiny o investování | ano | neověřeno, že skupiny existují | nízká |
| 11. Lupa.cz (startupy, redakce) | ano (tip redakci) | WAIT na veřejné spuštění | střední |
| 12. CzechCrunch (cc.cz) | tip ano, "Brand story" je placená | WAIT na veřejné spuštění | střední |
| 13. Finex.cz (spolupráce, hostující článek) | neověřeno (nabízí inzerci) | **GO NOW po splnění podmínek** | střední |
| 14. FinHacker.cz (blog, e-mail) | neověřeno (blog žije z affiliate) | **GO NOW po splnění podmínek** | nízká |
| 15. Autoři článků "nejlepší tracker" (G8) | ano | WAIT na veřejnou registraci | střední |
| 16. Firmy.cz (Seznam) | neověřeno | WAIT, potřebuje údaje o provozovateli | nízká |

Souhrn: **16 cílů** (+ příprava č. 0). **Hned jde** jen příprava a dva nabídkové
e-maily s hostujícím článkem (13, 14), a to až po splnění podmínek v sekci
"Co musí být hotovo před prvním odesláním". **Čeká na veřejné spuštění**
všechno ostatní.

## Proč většina cílů čeká

Stav podle `CLAUDE.md` a fact sheetu: veřejná registrace do cloudu ještě
nebyla spuštěna (uzavřená beta), platby jsou vypnuté (`PORTFYL_BILLING_ENABLED`
není zapnuto) a doporučení (referral) program neběží. Sama pravidla cílů to
potvrzují:

- **SaaSHub** (ověřeno 2026-12-14): produkt musí být vydaný, a "landing pages
  with waitlist forms" nepřijímá.
- **Product Hunt** (ověřeno 2026-12-14): preferuje plně spuštěné a hned
  použitelné produkty, před-spuštění přijímá jen výjimečně; produkt, který
  nabízí jen zápis e-mailu, nejde na hlavní stránku.
- Fact sheet sám říká, že zavřená beta je špatný okamžik pro adresáře, které
  posílají lidi na registraci, kterou nemohou dokončit.

Co **jde bez registrace** a je dobrý předmět odkazu už teď: bezplatné kalkulačky
(`/kalkulacky/`, `/en/calculators/`), metodika výpočtů (`/metodika-vypoctu/`,
`/en/how-portfyl-calculates-returns/`), vysvětlení TWR vs XIRR (`/twr-vs-xirr/`,
`/en/twr-vs-xirr/`) a interaktivní ukázky na úvodní stránce. Na tyhle stránky
směřuj články a hostující texty, ne na registraci.

## Co musí být hotovo před prvním odesláním (GO NOW podmínky)

Tohle je úkol č. 0. Dokud to není hotové, neodesílej nic.

1. **Jméno za projektem.** Plán O5 počítá s uvedením provozovatele a autora,
   ale stránka "O nás" není zveřejněná (draft `docs/seo/content-drafts/o-nas.md`,
   status `draft-needs-owner-review`). Redaktoři a správci adresářů se zeptají,
   kdo to je. Doplň v `press-fact-sheet.md` sekci 6: jméno zakladatele, e-mail,
   provozovatel (IČO, adresa), profily. Dokud tam stojí `[owner to fill in]`,
   pitche nepodepisuj vymyšleným jménem.
2. **Potvrdit brokery.** Fact sheet (sekce 4) říká, že nejsou ověřené importy
   z reálných výpisů. V textech proto stojí bezpečná formulace "Trading 212,
   Interactive Brokers a další přes soubor nebo CSV". Importní návod pro
   Trading 212 (S8) je jen draft. Než napíšeš "podporuje X" někde mimo
   portfyl.com, ověř X na reálném exportu.
3. **Čtyři snímky obrazovky se syntetickými daty** (fact sheet sekce 7, zatím
   TODO). Bez cen a kotací, jen procenta a váhy.
4. **Stav plateb a registrace.** Před každým odesláním přečti sekci 2 a 3
   fact sheetu. Dokud `PORTFYL_BILLING_ENABLED` není zapnuto, v textech nejsou
   ceny, zkušební doba ani věty "koupit". Tady nejsou ani teď.
5. **UTM značky.** Plán růstu §5 definuje `alternativeto`, `saashub`, `firmy`
   (`utm_medium=directory`, `utm_campaign=listing`). Pro ostatní cíle nejdřív
   doplň §5, ať se zdroje nesmíchají. Navržené hodnoty: `findmymoat`
   (`directory`, `listing`), `producthunt` (`launch`, `launch-2026`),
   `lupa` a `czechcrunch` (`pr`, `launch-2026`), `trading212forum`
   (`community`, `forum`). Do UTM nikdy nepatří e-mail, ID uživatele ani
   pracovního prostoru.
6. **Záznam.** Veď si tabulku mimo repozitář (datum, cíl, odkaz, odpověď,
   výsledek), jak radí G6 v plánu růstu. Měsíčně vyhodnoť, co přivedlo registrace.

Po splnění těchto bodů přidej do `CHECK.md` položku (Proč, Postup, Má vyjít,
Stav, česky) pro ruční kontrolu, že každý odeslaný text odpovídá fact sheetu.
Tento dokument `CHECK.md` nemění, protože se píše jen tento soubor.

---

## Cíle podrobně

### 1. FindMyMoat

- **URL:** https://www.findmymoat.com (adresář nástrojů), odevzdání:
  https://www.findmymoat.com/showcase/submit, kontakt:
  https://www.findmymoat.com/contact
- **Jak zapsat (ověřeno 2026-12-14):** dvě cesty.
  (a) **Showcase**: self-service formulář, potřeba bezplatný účet, vstup je
  zdarma a bez placené varianty; čtenáři hlasují každý měsíc. Jeden nástroj
  na autora a "edici", v edici je až 25 nástrojů, další čekají na příští.
  Nástroj musí pomáhat investorům zkoumat, analyzovat nebo sledovat investice.
  Nepřijímají brokery, signální služby ani tvrzení o výnosech.
  (b) **Hlavní adresář**: e-mail `support@findmymoat.com` pro nástroje, které
  už jsou známé a hojně používané. Nástroj, který už v hlavním adresáři je, do
  showcase nepatří. Stránka kontaktu uvádí, že návrh jen zahájí kontrolu a
  nekoupí pozici ani hodnocení.
- **Zdarma?** Ano pro showcase (ověřeno). Pro hlavní adresář cena neuvedena,
  "suggest" nic nekupuje.
- **Kdy:** **WAIT** na veřejnou registraci. Čtenáři showcase hlasují pro
  nástroj, který si mají vyzkoušet. Do té doby jen příprava textu.
- **Pravidla a rizika:** v textu nesmí být tvrzení o výnosech (Portfyl je
  neslibuje). FindMyMoat prosí, aby se neposílaly přihlašovací údaje, klíče
  ani výpisy. Jsi tvůrce, tak to v textu řekni. Nástroj nejde přihlásit do
  showcase i do hlavního adresáře zároveň.
- **Ohodnocení:** FindMyMoat má srovnávací stránky ("X vs Y") a stránky
  "dividend trackers". Portfyl má CZ a EU specifika a obstojí tam.

**Text (EN, pole "popis nástroje"):**

> Portfyl is a portfolio overview for stocks and ETFs. It reads the trades from
> your broker (Trading 212, Interactive Brokers, or a CSV file) and shows
> performance, allocation and dividends in one view. Before an import is saved
> you see a preview and duplicates are marked, and you can undo it within 24
> hours. Portfyl is read-only: it cannot trade or move money. Methodology
> (TWR, XIRR, currency conversion) with formulas and a worked example is
> public. Not investment advice. I am the founder.

**Text (CS, pro vlastní přípravu a e-mail):**

> Portfyl je přehled portfolia akcií a ETF. Načte obchody od brokera
> (Trading 212, Interactive Brokers nebo soubor CSV) a ukáže výkonnost,
> rozložení a dividendy na jednom místě. Před uložením importu uvidíte náhled
> s označenými duplicitami a import lze do 24 hodin vrátit. Portfyl jen čte:
> neobchoduje a nehýbe penězi. Metodika výpočtu (TWR, XIRR, přepočet měn) se
> vzorci a příkladem je veřejná. Nejde o investiční poradenství. Jsem zakladatel.

### 2. AllInvestView

- **URL:** https://www.allinvestview.com, kontakt https://www.allinvestview.com/contactus/,
  partneři https://www.allinvestview.com/partners/
- **Jak zapsat (ověřeno 2026-12-14):** **žádný postup pro zápis cizího nástroje
  není.** Kontakt je přes tiket (jen s účtem) nebo e-mail, který je na stránce
  skrytý za odkazem (nelze ho přečíst strojově). Stránka partnerů je
  affiliate program pro tvůrce obsahu, ne seznam nástrojů. Web má vlastní srovnání
  "AllInvestView vs Sharesight/Getquin/Portfolio Performance/Snowball
  Analytics/DivTracker" a články "best portfolio tracker ... Germany/UK/Australia".
  AllInvestView je přímý konkurent (v plánu SEO 3.4 má stránku "Trading 212
  portfolio tracker").
- **Zdarma?** neověřeno (nejsou zveřejněné podmínky zápisu).
- **Kdy:** **WAIT**, nízká priorita. Je to vendorem psaný obsah, šance na zařazení
  konkurenta je malá a odkaz by byl málo hodnotný.
- **Rizika:** nepiš žádost jako "prosím o odkaz"; jen věcný e-mail s
  fact sheetem. Žádný nátlak, žádná výměna odkazů. Nevyplňuj tiket pod falešným účtem.
- **Text:** použij obecný e-mail pro autory seznamů z sekce 15.

### 3. Freenance (freenance.io)

- **URL:** https://freenance.io (články https://freenance.io/financial-tools/best-portfolio-trackers-2026/
  a https://freenance.io/financial-tools/best-investment-tracker-apps/)
- **Pozor na záměnu:** `freenance.com` je jiný web (osobní finanční blog), ne srovnávač.
- **Jak zapsat (ověřeno 2026-12-14):** článek o trackerech v Evropě je psán
  vendorem (aplikace Freenance, na prvním místě je sama sebe), má osm nástrojů
  (Freenance, Portfolio Performance, Delta, Yahoo Finance, Sharesight, Kubera,
  Parqet, Getquin), Trading 212 nezmiňuje. Žádný postup zápisu ani redakční
  pravidla nejsou. Jediná cesta je e-mail (v patičce, skrytý), "We respond
  within 24 hours".
- **Zdarma?** neověřeno.
- **Kdy:** **WAIT**, nízká priorita. Stejný důvod jako u AllInvestView.
- **Rizika:** web míří na polský a německý trh; pro české publikum má malou
  hodnotu. Nepřeceňuj.
- **Text:** obecný e-mail z sekce 15.

### 4. AlternativeTo

- **URL:** https://alternativeto.net (po přihlášení "Suggest new application")
- **Jak zapsat (ověřeno 2026-12-14):** zaregistruj se, v menu uživatele zvol
  "Suggest new application", vyplň platformy, licenci, popis a štítky. Aplikace
  se ověřuje a schvaluje. Pravidlo o povinném uvedení vazby tvůrce jsem
  nenašel.
- **Zdarma?** Ano podle třetí strany (říjen 2026); oficiální FAQ cenu
  neuvádí. Před odesláním zkontroluj na formuláři.
- **Kdy:** **WAIT** na veřejnou registraci. Fact sheet (sekce 8) uvádí
  AlternativeTo jako cíl s `utm_source=alternativeto`; stav "not submitted".
- **Rizika:** přidej Portfyl jako alternativu k Sharesight, Snowball Analytics,
  Parqet a getquin jen tam, kde to platí. Neposílej ho jako "lepší než".
  Neprosí o hodnocení kamarády. Odkaz u nových záznamů bývá často `nofollow`
  (nepotvrzeno), takže hlavní přínos je návštěvnost a zmínka, ne váha odkazu.
- **Text:** použij popis z č. 1 a odkaz
  `https://portfyl.com/en/?utm_source=alternativeto&utm_medium=directory&utm_campaign=listing`.

### 5. SaaSHub

- **URL:** https://www.saashub.com/services/submit
- **Jak zapsat (ověřeno 2026-12-14):** formulář s URL, kategoriemi a
  **konkurenty** (bez nich se žádost zdrží). Volitelné ověření e-mailem na
  doméně produktu zvyšuje prioritu. Každý záznam se schvaluje. Produkt musí
  být **vydaný**, anglicky, ne na bezplatné subdoméně; **waitlist landing
  pages a e-mailové žádosti nepřijímají.** Stránka žádá AI agenty, ať
  odevzdání nedělají sami.
- **Zdarma?** neověřeno (cena na formuláři neuvedena; vedle jsou odkazy
  "Feature My Product" a "Product Promotion", pravděpodobně placené).
- **Kdy:** **WAIT**, dokud nejde o vydaný produkt s registrací.
- **Rizika:** **formulář odešli člověk (vlastník), ne agent.** To požaduje sama
  stránka. Konkurenti, které uvést: Sharesight, Snowball Analytics, Parqet, getquin.
- **Text:** popis z č. 1; odkaz s `utm_source=saashub`.

### 6. Product Hunt

- **URL:** https://www.producthunt.com (nápověda: https://help.producthunt.com/en/collections/19793093-launch-guide)
- **Jak zapsat (ověřeno 2026-12-14):** zdarma ("Launching costs nothing").
  Potřeba účet, tlačítko Submit, New Product, zadáš URL. Hunter není nutný, "we
  recommend posting your own product". Můžeš zvolit až 3 štítky. Popis má
  limit 260 znaků. **Placení za hunting nebo hlasy je zakázané**; nepravé
  hlasy mohou vést k odstranění a zákazu účtu. Přímo prosit o upvote nelze,
  prosit o návštěvu a komentář lze. Zařazení na hlavní stránku je redakční
  rozhodnutí.
- **Zdarma?** Ano.
- **Kdy:** **WAIT.** Přesné pravidlo (nápověda o nevydaných produktech): produkt
  má být vydaný a hned použitelný; před-spuštění jen výjimečně; jen zápis
  e-mailu se na hlavní stránku nedostane. Potřebuješ veřejnou registraci a
  funkční ukázku bez přihlášení (growth plán G7: spouštěč nejméně 2 týdny
  od Show HN; kontrolní seznam: veřejná registrace, kontrola anglické
  úvodní stránky, demo bez přihlášení, hlídaná podpora, monitoring chyb,
  hotový fact sheet).
- **Rizika:** Nepros známé o hlasy, nepoužívej účty navíc, nekupuj hlasy.
  Buď v den spuštění k dispozici na komentáře. Trading 212 a ostatní značky
  zmiňuj jen jako zdroj dat, ne jako partnera.
- **Text (EN):**

  Název: Portfyl
  Tagline (kratší než 60 znaků): Stock and ETF portfolio overview, read-only
  Popis (do 260 znaků): "Portfyl reads trades from your broker (Trading 212,
  Interactive Brokers or CSV) and shows performance, allocation and dividends
  for stocks and ETFs in one view. Read-only: it cannot trade or move money.
  Not investment advice."

  První komentář makera:

  > Hi, I'm [jméno], the maker of Portfyl. I built it because I wanted one
  > view of my stock and ETF portfolio instead of spreadsheets. It reads your
  > trades from your broker and shows performance (including a comparison with
  > an index), allocation and dividends. An import shows a preview first, and
  > you can undo it for 24 hours. It only reads data, it cannot trade. The
  > calculation method (TWR, XIRR, currency conversion) is public, with
  > formulas and a worked example: [odkaz na /en/how-portfyl-calculates-returns/].
  > I would like honest feedback, especially on which brokers to support next.

- **Český text pro přípravu:**

  > Ahoj, jsem [jméno], autor Portfylu. Chtěl jsem jeden přehled akcií a ETF
  > místo tabulek. Portfyl načte obchody od brokera a ukáže výkonnost
  > (i oproti indexu), rozložení a dividendy. Import nejdřív ukáže náhled a
  > 24 hodin ho lze vrátit. Jen čte data, neobchoduje. Metodika výpočtu je
  > veřejná. Rád si poslechnu poctivou zpětnou vazbu.

### 7. Fórum Trading 212 (community.trading212.com)

- **URL:** https://community.trading212.com (podmínky https://community.trading212.com/tos,
  pravidla https://community.trading212.com/guidelines)
- **Pravidla (ověřeno 2026-12-14, přesně):**
  - Zásady fóra: "Don't post self-promoting materials (e.g. promo codes,
    referral links, prompts to copy pies etc.)", zákaz spamu a zákaz stejného
    příspěvku ve více tématech.
  - Podmínky použití §3.1(d): zákaz používat fórum k propagaci vlastního nebo
    cizího podnikání a k jakémukoli komerčnímu využití; §3.1(c): zákaz reklamy
    a nevyžádaných nabídek; §4.1(c): zákaz obsahu, který může působit jako
    investiční doporučení; §3.1(h): nesmíš naznačovat spojení s Trading 212.
- **Skutečnost na fóru:** vlákna "Portfolio Tracker" (od 2020), "Portfolio
  trackers and tools" a "Free Dividend & Portfolio Tracker" (duben 2024).
  V posledním tvůrce napsal "I'm the founder of ...", přidal odkaz a nabídl
  testování zdarma; moderátorský zásah v tom vlákně vidět není. To
  **nic nezaručuje**: pravidla to zakazují a moderátoři mohou příspěvek smazat.
  Plán SEO 3.4 správně píše, že fórum je plné vlastní propagace.
- **Zdarma?** Ano (jde jen o to, co je dovoleno).
- **Kdy:** **WAIT**, a před prvním příspěvkem **napsat moderátorům** (soukromá
  zpráva přes fórum) s otázkou, zda je odpověď s odkazem na bezplatný nástroj
  v pořádku. Neověřil jsem, jak se moderátorům píše (fórum je pod přihlášením),
  proto neověřeno.
- **Postup, kdy odpovídat:** jen na dotaz, který se na takový nástroj ptá
  ("jaký tracker pro Trading 212 CSV?"); nejdřív věcná odpověď bez odkazu
  (jak export udělat, kde je v aplikaci), odkaz nanejvýš na neutrální stránku
  bez registrace (např. `/en/twr-vs-xirr/` nebo `/en/calculators/`), **vždy**
  s větou, že jsi autor. Max. jeden příspěvek týdně. Žádné referral kódy
  Portfylu (referral program stejně neběží).
- **Rizika:** smazání příspěvku, upozornění, zákaz účtu; ztráta důvěry u
  komunity. Nikdy neradit "kup/prodej".
- **Text (EN, jako odpověď na dotaz o trackeru):**

  > Disclosure: I'm the author of Portfyl, so take this with that in mind.
  > For the CSV: in Trading 212 go to History, export the history file for the
  > period you need, and keep the full history in one file. Any tracker that
  > imports it will show the same trades, so check that the first and last
  > dates match. If you want to see how a tracker calculates return, the
  > difference between TWR and XIRR explains most gaps versus the broker's
  > number: [odkaz]. I'm not allowed to promote anything here, so tell me if
  > a link is a problem and I'll remove it. This is not investment advice.

  (Kroky exportu uváděj jen po ověření na reálném exportu; jinak větu o
  exportu vypusť.)

### 8. Reddit

- **Cíle:** r/Trading212 (angličtina), r/eupersonalfinance (angličtina, celé EU),
  případně český subreddit o investicích.
- **Ověřeno 2026-12-14:** Reddit z mého prostředí **nešlo otevřít** (nástroj ho
  blokuje). Z vyhledávání: zrcadlo r/trading212 z září 2024 uvádí, že
  referral odkazy a promo kódy jsou dovoleny jen v jednom měsíčním vlákně
  (neověřeno u zdroje, mohlo se změnit); r/investing má pravidlo bez
  sebepropagace. Existenci r/Trading212 a r/eupersonalfinance potvrzuje jen
  obecná znalost a plán růstu G6, **ne** moje ověření. **Český subreddit jsem
  nenašel**; plán G6 sám říká "zjisti, které jsou aktivní".
- **Jak zkontrolovat ručně (pro vlastníka):**
  1. Otevři reddit.com, do hledání zadej `Trading212`, `eupersonalfinance`,
     `investice`, `czech`.
  2. U každého otevři postranní panel a "Rules"; opiš pravidlo o propagaci.
  3. Zapiš aktivitu (počet příspěvků za týden) do záznamu.
- **Zdarma?** Ano.
- **Kdy:** **WAIT.** G6: 1 až 2 hodiny týdně, jeden účet vlastníka, vždy říct,
  že jsi zakladatel, bez falešných účtů a bez žádostí o upvote.
- **Dobrý vstup (G6):** průzkum "který broker používáte" v českých skupinách.
- **Text:** použij odpověď z č. 7 a místo odkazu na fórum odkaz s
  `utm_source=reddit&utm_medium=community&utm_campaign=<komunita>`.

### 9. Český Discord "Trading 212 - Czech"

- **URL:** https://discord.me/trading-212---czech (seznam serveru)
- **Ověřeno 2026-12-14:** záznam existuje, popis česky ("investiční skupina"),
  počet členů není uveden, poslední příspěvek v seznamu je z 2024-12-28.
  **Aktivita neověřena**, server může být mrtvý.
- **Zdarma?** Ano.
- **Kdy:** **WAIT.** Nejdřív se připoj jako čtenář, přečti pravidla kanálů a
  zjisti, zda se tam smí nástroje zmiňovat. Teprve pak jednu věcnou zprávu s
  upozorněním, že jsi autor.
- **Text (CS):**

  > Dobrý den, jsem autor Portfylu, takže beru svůj návrh s rezervou. Pokud
  > hledáte přehled portfolia z Trading 212, jde to přes CSV nebo API. Rád
  > vysvětlím, jak počítat výnos (TWR vs XIRR): [odkaz]. Pokud odkaz
  > pravidla serveru nedovolují, klidně ho smažu. Není to investiční
  > poradenství.

### 10. České Facebook skupiny o investování

- **Ověřeno 2026-12-14:** vyhledávání **nenašlo** konkrétní českou nebo
  slovenskou Facebook skupinu o Trading 212; Facebook je za přihlášením.
  **neověřeno.**
- **Jak zkontrolovat ručně:** na Facebooku hledej `Trading 212 Česko`,
  `Investování ETF`, `Finanční nezávislost`; u každé skupiny přečti
  "O skupině" a pravidla (zakázaná reklama?), podívej se na datum
  posledních příspěvků.
- **Zdarma?** Ano.
- **Kdy:** **WAIT.** Pravidla jako u č. 9 a 8. Používej jen vlastní účet.

### 11. Lupa.cz (Česká média, startupy)

- **URL:** https://www.lupa.cz/kontakt/
- **Jak (ověřeno 2026-12-14):** jen e-maily, žádný formulář. Obecná redakce
  `redakce@lupa.cz`; šéfredaktor David Slížek `david.slizek@lupa.cz` (spolupráce
  a obsah); startupy a e-commerce Iva Brejlová `iva.brejlova@lupa.cz` (v odkazu
  na stránce je jiný pravopis, potvrď před odesláním); podnikové IT a
  technologické startupy Jan Sedlák `jan.sedlak@lupa.cz`. Stránka uvádí, že
  redakce na nevyžádané texty obvykle neodpovídá.
- **Zdarma?** Ano (redakční tip). Placená spolupráce jde přes obchod
  (`obchod@iinfo.cz`), tu nechceš.
- **Kdy:** **WAIT** na veřejné spuštění. Plán růstu G7: krátký pitch se skutečnými
  čísly při veřejném spuštění.
- **Rizika:** bez zpravodajské hodnoty (nová veřejná služba, skutečná čísla)
  dostaneš mlčení. Nepošli stejný text více redakcím naráz bez úpravy.
  **Nevymýšlej čísla.**
- **Text (CS):**

  > Předmět: Nový český nástroj na přehled portfolia akcií a ETF (veřejné spuštění [datum])
  >
  > Dobrý den, jsem [jméno], zakladatel Portfylu. Portfyl načte obchody od
  > brokera (Trading 212, Interactive Brokers, soubor CSV) a ukáže výkonnost,
  > rozložení a dividendy akcií a ETF na jednom místě. Jen čte data, neobchoduje
  > a není investičním poradenstvím. Od [datum] je otevřená veřejná
  > registrace. Metodika výpočtů (TWR, XIRR, přepočet měn) je veřejná se vzorci
  > a příkladem: [odkaz]. [Sem doplň jen skutečná čísla, třeba počet
  > uživatelů po spuštění. Pokud žádná nejsou, větu vypusť.] Pošlu rád
  > fact sheet, logo a čtyři snímky se syntetickými daty. S pozdravem [jméno], support@portfyl.com

- **Text (EN):**

  > Subject: New Czech portfolio overview for stocks and ETFs (public launch [date])
  >
  > Hello, I'm [name], founder of Portfyl. It reads trades from your broker
  > (Trading 212, Interactive Brokers, CSV file) and shows performance,
  > allocation and dividends for stocks and ETFs in one view. It is read-only,
  > does not trade and is not investment advice. Public sign-up opened on
  > [date]. The calculation method (TWR, XIRR, currency conversion) is public
  > with formulas and a worked example: [link]. [Real numbers only, otherwise
  > delete this sentence.] I can send a fact sheet, logos and four screenshots
  > with synthetic data. [name], support@portfyl.com

### 12. CzechCrunch (cc.cz)

- **URL:** https://cc.cz/redakce/
- **Jak (ověřeno 2026-12-14):** tipy a náměty na články na `redakce@cc.cz`,
  obecný kontakt `info@cc.cz`; jednotliví redaktoři mají e-maily na stránce
  (nejblíže tématu startupů a podnikání Peter Brejčák). Výslovné pravidlo
  pro tisková sdělení není. **"Brand story" v mediakitu 2026 je placený
  formát**, tedy ne redakční zmínka.
- **Zdarma?** Tip redakci ano; placený článek ne (nechceš).
- **Kdy:** **WAIT** na veřejné spuštění (G7).
- **Rizika:** pozor, ať nezaplatíš za "zmínku" a nevydává se to za redakční
  obsah bez označení. Text jako u č. 11, jedna úprava pro jinou redakci.

### 13. Finex.cz (spolupráce a hostující článek)

- **URL:** https://finex.cz/kontakt/ (formulář), inzerce https://finex.cz/reklama/
- **Jak (ověřeno 2026-12-14):** provozovatel FINEX MEDIA s.r.o.; formulář
  "Kontaktujte nás" (e-mail, jméno, firma, předmět, zpráva) a telefon. Web
  výslovně vítá "návrhy na spolupráci", hostující články neuvádí. Dotazy na
  konkrétní aplikace chce v komentářích pod článkem. Inzerce je zvláštní stránka.
- **Zdarma?** neověřeno; web žije z reklamy, redakční zmínku **nekupuj**.
- **Kdy:** **GO NOW po splnění podmínek 1 a 4** (jméno autora, stav plateb).
  Nabídka hostujícího článku nepotřebuje otevřenou registraci. Nabídni **text**
  (vysvětlení výnosu portfolia), ne reklamu na Portfyl.
- **Rizika:** zmínka Portfylu v článku musí být jasně označená jako vlastní
  produkt autora. Neslibuj výnosy. Neposílej stejný text na víc webů s
  duplicitním obsahem (hostující článek má být původní).
- **Text (CS):**

  > Předmět: Nabídka článku: TWR vs XIRR, proč se výnos portfolia liší od čísla brokera
  >
  > Dobrý den, jsem [jméno], autor nástroje Portfyl. Nabízím původní článek pro
  > Finex o tom, proč se výnos portfolia v aplikaci brokera liší od
  > přepočtu a jak se liší TWR (měří investice) a XIRR (měří vaše peníze).
  > Obsahuje příklad s vklady a uvádí i omezení obou měr. Podobné vysvětlení máme
  > na [odkaz na /twr-vs-xirr/], text pro Finex bych napsal nově a s jinými
  > příklady. Portfyl bych zmínil jen na konci s označením, že jde o můj
  > produkt, nebo vůbec, podle vašeho přání. Nejde o investiční poradenství.
  > Napíšete mi, zda by to pro vás bylo zajímavé? [jméno], support@portfyl.com

- **Text (EN, jako příprava):**

  > Subject: Guest article offer: TWR vs XIRR, why your portfolio return differs from your broker's number
  >
  > Hello, I'm [name], the author of Portfyl. I can write an original article
  > on why the return you see in a broker app differs from a recalculated one,
  > and how TWR (measures the investments) and XIRR (measures your money)
  > differ, with a worked example of deposits and the limits of both. Portfyl
  > would be mentioned only at the end and labelled as my own product, or not
  > at all. This is not investment advice. Would you be interested? [name]

### 14. FinHacker.cz

- **URL:** https://www.finhacker.cz (kontakt: `info@finhacker.cz`)
- **Ověřeno 2026-12-14:** osobní český blog o investování, ETF a brokerech,
  má sekci nástrojů a stránku "Moje portfolio". Web uvádí **sponzorované
  odkazy a affiliate** (Trading 212 označen jako "Sponzorovaný odkaz", Saxo
  affiliate; bonusy a referral kódy u brokerů).
- **Zdarma?** neověřeno; autor monetizuje affiliate, očekávej, že o nástroji
  napíše jen, pokud ho zaujme.
- **Kdy:** **GO NOW po splnění podmínek 1 a 4**, jako věcný e-mail jednomu autorovi.
- **Rizika:** nenabízej provizi ani výměnu odkazů (to je nákup odkazů).
  Pokud autor chce provizi, odmítni; referral program Portfylu neběží.
- **Text (CS):** jako č. 13, ale kratší a osobní: představ se, napiš, co
  nástroj dělá (odstavec z úvodu), odkaz na metodiku a ptej se, zda by bylo
  užitečné, abys ho nechal vyzkoušet a řekl, co v něm chybí. Nic nežádej jako
  protislužbu.

### 15. Autoři článků "nejlepší tracker portfolia" (G8)

- **Co to je:** články, které se umisťují na "best portfolio tracker 2026" (EN)
  a "nejlepší aplikace na sledování portfolia" (CZ). AI asistenti z nich často
  čerpají. Plán růstu G8: poslat autorům krátkou věcnou zprávu s fact sheetem.
  Srovnávací adresáře ze S14 (č. 1 až 3) se tu neopakují.
- **Ověřeno 2026-12-14:** vyhledávání pro český dotaz **nenašlo žádný český
  srovnávač trackerů portfolia**, jen přehledy brokerských aplikací (Testado,
  Finex, BrokerChooser). To potvrzuje závěr plánu SEO 3.4, že česká obchodní
  hledání jsou volná; stejně tak to znamená, že není komu psát. Anglicky existuje
  řada vendor-psaných seznamů. Z nich jsem ověřil EU Personal Finance
  (eupersonalfinance.eu, recenze Sharesight), kontakt a podmínky ale
  **neověřeno**.
- **Zdarma?** ano, jde o e-mail autorovi.
- **Kdy:** **WAIT** na veřejné spuštění.
- **Postup:** najdi 5 až 10 nezávislých článků (ne vendorů), u každého přečti,
  kdo je autor a zda má transparentní pravidla (affiliate, kritéria). Piš
  každému zvlášť a věcně, bez šablony a bez nátlaku.
- **Text (EN):**

  > Subject: A tracker for your "best portfolio tracker" list: Portfyl (Czech/EU)
  >
  > Hello [name], I read your [název článku]. I'm [jméno], founder of Portfyl,
  > a portfolio overview for stocks and ETFs that reads trades from Trading 212,
  > Interactive Brokers or CSV and shows performance, allocation and
  > dividends. It is read-only and not investment advice. Public sign-up is
  > open since [date]. I attach a short fact sheet. I'm not asking for a
  > specific rating or placement, only that you consider it if it fits your
  > criteria. If it doesn't, no problem. [jméno]

- **Text (CS):** stejný obsah česky, začni konkrétní větou o jejich článku.

### 16. Firmy.cz (Seznam)

- **URL:** https://www.firmy.cz (fact sheet sekce 8)
- **Ověřeno 2026-12-14:** nenašel jsem podmínky zápisu ani cenu, **neověřeno**.
  Fact sheet říká, že formulář pravděpodobně chce údaje provozovatele (IČO,
  adresa), které v repozitáři chybí (`[owner to fill in]`).
- **Zdarma?** neověřeno (fact sheet píše "free business directory").
- **Kdy:** **WAIT** na doplnění údajů provozovatele a veřejné spuštění.
- **Text (CS, do popisu firmy):** použij větu z fact sheetu: "Přehled
  investičního portfolia pro akcie a ETF." a odkaz
  `https://portfyl.com/?utm_source=firmy&utm_medium=directory&utm_campaign=listing`.

---

## Doporučené pořadí

1. **Teď:** úkol č. 0 (jméno autora, ověření brokerů, 4 snímky, rozšíření UTM v §5).
   Zapiš datum a stav do fact sheetu.
2. **Teď, po splnění č. 0:** nabídka hostujícího článku Finexu (13) a věcný e-mail
   FinHackeru (14). Žádný odkaz na registraci, jen na metodiku a výklad TWR vs XIRR.
3. **Týden před veřejným spuštěním:** ručně zkontroluj pravidla a aktivitu
   (Reddit, Discord, Facebook, fórum Trading 212) a napiš moderátorům fóra.
4. **V den veřejného spuštění:** AlternativeTo (4), SaaSHub (5), FindMyMoat
   showcase (1), Firmy.cz (16), tipy redakcím (11, 12).
5. **Nejdřív o dva týdny později:** Product Hunt (6), podle G7 nejméně 2 týdny
   od Show HN; AllInvestView a Freenance (2, 3) a autoři seznamů (15).
6. **Průběžně:** odpovědi v komunitách (7 až 10) jen tam, kde to pravidla dovolují.

## Co nikdy nedělat

- **Nekupovat odkazy.** Žádné placené "hostující příspěvky" s dofollow odkazem,
  žádné sítě webů, žádné výměny odkazů ("ty mně, já tobě"), žádné odkazy
  výměnou za provizi. Plán SEO to zakazuje výslovně ("No link buying").
  Placená "Brand story" nebo inzerce jsou reklama a musí být označené jako reklama; do tohoto plánu nepatří.
- **Nespamovat fóra a komunity.** Žádný stejný příspěvek ve více vláknech
  (zakazují to i zásady fóra Trading 212), žádné odkazy bez odpovědi na dotaz,
  žádné referral kódy, žádné výzvy "kopírujte moje pie". Vždy napsat, že jsi autor.
  Jeden účet, vlastní.
- **Žádné falešné recenze ani hlasy.** Žádné účty navíc, žádné hodnocení od
  známých na G2, Capterra, AlternativeTo nebo Product Hunt, žádné nákupy hlasů
  (Product Hunt je zakazuje a hrozí zákaz účtu), žádné prosby o upvote.
- **Nic nevymýšlet.** Žádná čísla uživatelů, žádné ohlasy, žádné citáty, žádné
  výnosy, žádné "nejlepší" a žádné srovnání s konkurencí, které není na
  živé srovnávací stránce (ta je zatím jen draft, S12).
- **Nezmiňovat Tax Report, Screener, Options ani Polymarket.** V cloudu nejsou
  (CLAUDE.md, fact sheet sekce 5).
- **Neslibovat to, co ještě není.** Ceny, zkušební dobu, platby, referral
  program ani "podporujeme broker X", dokud to není živé a ověřené na reálném exportu.
- **Žádné investiční rady.** Texty tvrdí jen, co Portfyl ukazuje, a vždy
  uvádějí, že nejde o investiční poradenství.
- **Neposílat do adresářů žádné klíče ani přístupy.** FindMyMoat o to prosí
  výslovně; platí to všude.
- **Neautomatizovat odesílání.** SaaSHub žádá, aby odevzdání dělal člověk;
  zpráva do komunity nebo redakci odchází pod jménem vlastníka, ručně.

## Poznámky k ověření (co jsem nemohl potvrdit, 2026-12-14)

- Reddit se z mého prostředí neotevřel; pravidla subredditů i jejich
  existence (kromě zrcadla r/trading212 z 2024) jsou **neověřena**.
- Facebook skupiny: **neověřeno**.
- Pravidla fóra Trading 212 jsem přečetl (zásady a podmínky). Neověřil jsem,
  jak se píše moderátorům, protože fórum je za přihlášením.
- AlternativeTo: cenu potvrzuje jen třetí strana; oficiální stránka formuláře
  vyžaduje přihlášení.
- SaaSHub: cena základního zápisu **neověřena**.
- FindMyMoat: přímé otevření formuláře showcase vrátilo chybu 429; podmínky
  showcase vycházejí z výsledků vyhledávání a z potvrzujícího textu na stránce kontaktu.
- Firmy.cz, Finex (guest články), FinHacker (ochota psát o nástrojích),
  AllInvestView a Freenance (podmínky zápisu): **neověřeno**.
- E-mailové adresy redakcí jsem převzal z jejich veřejných stránek; před
  odesláním zkontroluj pravopis (u Lupa.cz je v odkazu jiný zápis).

## Related

- Architektura: [[Portfyl]] · [[Frontend structure]] · [[Billing and Stripe]] · [[Free trial]] · [[Referrals]]
- Plán a podklady: [[2026-11-09-portfyl-seo]] · [[2026-11-28-portfyl-growth-channels]] · [[keyword-research-cs]] · [[operations/press-fact-sheet]]
