# Právní revize Portfylu – souhrn (2026-12-06)

> **Nejde o právní poradenství.** Tuto předrevizi udělalo pět AI agentů (Sonnet)
> s legal skilly (`commercial-legal:saas-msa-review`, `privacy-legal:reg-gap-analysis`,
> `privacy-legal:pia-generation`, `product-legal:launch-review`,
> `product-legal:marketing-claims-review`). Měřítkem bylo právo EU a ČR. Citace označené
> `[verify]` nebo `[ověřit]` v dílčích zprávách nebyly ověřeny v primárním zdroji. Před
> zveřejněním textů, otevřením registrací, zapnutím plateb nebo spuštěním doporučovacího
> programu musí všechno projít český advokát nebo pověřenec pro ochranu osobních údajů.

## Dílčí zprávy

| # | Rozsah | Zpráva | Krit. | Důl. | Drob. |
|---|---|---|---|---|---|
| 1 | Podmínky užívání (CS + EN) | [[01-podminky]] | 2 | 16 | 9 |
| 2 | Zásady ochrany osobních údajů (CS + EN) | [[02-zasady-oou]] | 2 | 9 | 13 |
| 3 | Interní záznamy (ROPA, test vyváženosti, retence, starší review) | [[03-compliance]] | 2 | 11 | 10 |
| 4 | Texty a souhlasy v aplikaci (cookies, pokladna, registrace, smazání, e-maily, security) | [[04-produkt-souhlasy]] | 1 | 9 | 20 |
| 5 | Marketing, ceník, trial, doporučovací program, obsahové stránky | [[05-marketing]] | 3 | 5 | 8 |

Některé nálezy se mezi balíky překrývají. Níže jsou sloučené do 16 témat.

**Ověření (2026-12-06):** otevřené body ověřené v primárních zdrojích a v kódu, včetně
oprav citací (§ 1820 písm. b), c); zák. 480/2004 Sb. identifikaci neupravuje; PU-06 až
24 h; prodávajícím je Portfyl, ne Stripe), jsou v [[overeni/README|overeni]].

## Celkový verdikt

Texty jsou obsahově pečlivé a většina tvrzení o datech odpovídá kódu: retence relací,
smazání účtu, Turnstile, analytika až po souhlasu, přijetí podmínek s verzí. Česká
a anglická verze se věcně shodují. **Na zveřejnění ani na zapnutí plateb a referralů ale
zatím nejsou hotové.** Dnešní riziko je nízké, protože beta je uzavřená a platby i referral
jsou vypnuté. Výjimkou jsou body, které se týkají veřejného webu už teď: témata 1, 9, 10
a 13.

## Sloučené nálezy

### A. Blokuje otevření registrací a zapnutí plateb

1. **Veřejné texty jsou pracovní verze s nevyplněnými místy a chybí identifikace
   provozovatele.** `/terms` a `/privacy` se renderují z návrhů s `[[značkami]]` a hlavičkou
   „NÁVRH“. Chybí účinnost, DIČ, kontakt a subjekt Link. Zápatí webu uvádí jen „© Portfyl“.
   Nic technicky nebrání vydat cloud s `VITE_PUBLIC_SIGNUP=true`.
   (§ 1820 odst. 1 písm. b), c) a § 435 OZ; § 5a zák. 634/1992 Sb.; čl. 13 GDPR; opraveno 2026-12-06 po ověření.)
   Zdroj: 4-G1, 1-PU-04, 5-D1.
   *Oprava:* doplnit údaje a přidat test v buildu nebo CI, který selže, když texty obsahují
   značky a registrace nebo platby jsou zapnuté.
2. **Není jasné, kdo je prodávající.** Čl. 1 podmínek říká, že smlouvu uzavírá Provozovatel.
   Čl. 5.1 a ceník uvádějí jako prodejce Link/Stripe (merchant of record). Od toho se odvíjí,
   komu spotřebitel odstupuje, kdo odpovídá za vady a kdo vystavuje doklady.
   (§ 1820 odst. 1 písm. b), c) OZ.)
   Zdroj: 1-PU-02, 4-B2, 2-K-1.
   *Oprava:* ověřit podmínky Stripe Managed Payments pro EHP a podle nich přepsat čl. 1 a 5.
3. **Chybí tlačítko pro odstoupení od smlouvy.** Jde o § 1830a OZ, kterým Česko provádí
   čl. 11a směrnice 2011/83 (ve znění směrnice 2023/2673). Podle českých zdrojů je účinný
   od 1. 1. 2027, přičemž směrnice sama počítala s 19. 6. 2026. Spotřebitel u měsíčního
   předplatného má právo odstoupit, takže povinnost se Portfylu týká. Dnes je jedinou cestou
   v aplikaci smazání celého prostoru.
   Zdroj: 1-PU-01, 4-B4, 5-D4. *Ověřeno:* epravo.cz, DAUC a advokatnidenik.cz se shodují na
   novém § 1830a. Přesné znění zákona č. 159/2026 Sb. je třeba přečíst ve Sbírce.
4. **Pokladna nesplňuje požadavky před objednávkou.**
   - Před objednávkou není řečeno, že se předplatné samo obnovuje.
   - Chybí odkaz na podmínky a údaj o prodávajícím.
   - Nedá se doložit, že tlačítko na stránce Stripe zní „Objednávka zavazující k platbě“.
   - `api.js` posílá souhlas s okamžitým zahájením natvrdo jako `true`.

   (Čl. 6 a 8 odst. 2 směrnice 2011/83; § 1820 a § 1826a OZ.)
   Zdroj: 4-B1, 4-B2, 1-PU-03, 5-D4.
5. **Lhůta pro odstoupení se počítá o kus kratší.** Kód počítá 14 × 24 hodin od vzniku
   předplatného. Zákonná lhůta končí až koncem 14. dne (§ 1829 a § 605 OZ), takže
   spotřebitel může přijít až téměř o 24 hodin (opraveno 2026-12-06 po ověření).
   Kód: `billing_config.py`, `account_deletion.py`. Zdroj: 1-PU-06.
6. **Neznámé právní základy a nesmazaná data u plateb.** Smazání účtu nemaže zákazníka ve
   Stripe a tabulka `stripe_events` nemá dobu uchování. Zásady přitom slibují smazání.
   (Čl. 5 odst. 1 písm. e) a čl. 17 GDPR.) Zdroj: 2-D-1, 3-D-08.

### B. Blokuje zapnutí doporučovacího programu a trialu ve veřejné verzi

7. **Trial je slíbený bez výhrad.** Landing píše: „Každý nový účet dostane 10 dní plánu Pro
   zdarma. Bez platební karty.“ (`welcomeCopy.js:33,127`, EN `:170,261`.) Kód ale trial
   odepře (`trials.py:7-16`), když:
   - jde o jednorázovou e-mailovou doménu,
   - e-mail už trial měl,
   - jde o čtvrtý trial z jedné IP za 30 dní,
   - nebo se později shoduje účet u brokera.

   Ani podmínky (čl. 4) neodpovídají kódu. (§ 5 a § 5a zák. 634/1992 Sb.; čl. 6 a 7 směrnice
   2005/29.) Zdroj: 5-K1, 1-PU-13. *Ověřeno v kódu.*
8. **Doporučovací program.**
   - Platící doporučovatel odměnu ve skutečnosti nedostane, jen se zaeviduje. UI přesto hlásí
     „Získané odměny“.
   - Doporučení se tiše odmítne při shodě IP, e-mailu nebo brokera (domácnost, kolej).
     Odmítnutá se přesto počítají mezi „přátele“.
   - Program jde ukončit kdykoli bez důvodu.
   - U veřejného sdílení chybí pokyn, že jde o placené doporučení.
   - Referral znovu používá otisky z trialu, přestože test vyváženosti tvrdí, že se
     nekombinují. Otisky e-mailu a IP v `referral_codes` a `referrals` nemají dobu uchování
     ani RLS a nejsou v ROPA.
   - `portfyl_referral_code` se ukládá do localStorage bez souhlasu. Slouží odměně
     doporučovatele, ne návštěvníkovi, takže argument „nezbytné“ je slabý.

   (§ 5a zák. 634/1992 Sb.; příloha I bod 11 směrnice 2005/29; § 1813, § 1814 a § 1753 OZ;
   čl. 5 odst. 1 písm. b), čl. 6 odst. 4 a čl. 30 GDPR; § 89 odst. 3 zák. 127/2005 Sb.)
   Zdroj: 5-K2, 5-D5, 3-K-01, 3-D-11, 1-PU-14, 1-PU-15, 2-D-2, 4-A2.
   *Ověřeno v kódu:* `lib/referral.js:31-39,73-80`. Jedinou podmínkou je edice cloud, na
   souhlas se nečeká.

### C. Ochrana osobních údajů – opravit co nejdřív (týká se i uzavřené bety)

9. **Předávání dat mimo EHP a smlouvy se zpracovateli nejsou doložené.** Zásady samy píšou
   „zatím ověřujeme“, ale zároveň tvrdí, že smlouvy se zpracovateli existují. Chybí evidence
   DPA, SCC/DPF a regionů. (Čl. 13 odst. 1 písm. e), f), čl. 28 a 44–46 GDPR.)
   Zdroj: 2-K-1, 3-K-02.
10. **Skript Google se načte už při zobrazení /login a /register, ještě před kliknutím.**
    Google tak dostane IP adresu a údaje o prohlížeči. V zásadách k tomu chybí právní základ.
    (Čl. 6, 13 a 26 GDPR; C-40/17 Fashion ID; § 89 odst. 3 ZEK.)
    *Ověřeno:* `GoogleSignInButton.jsx:38-44` (záměrně kvůli blokování popupu).
    *Oprava:* načítat skript až po interakci, například při najetí myší nebo zaměření tlačítka,
    a doplnit zásady.
11. **Cookie lišta: „Odmítnout“ je méně výrazné než „Přijmout“.** „Odmítnout“ je ghost
    tlačítko, „Přijmout“ plné. Komentář v kódu přitom tvrdí, že jsou stejně výrazná.
    (Čl. 7 GDPR; EDPB 03/2022; zpráva cookie-banner taskforce 2023.)
    *Ověřeno:* `ConsentBanner.jsx:41-46`. Oprava je jednořádková.
12. **Smazání účtu není úplné, jak texty slibují.**
    - Zůstávají data v PostHogu (až 1 rok).
    - Zůstávají `beta_invites`.
    - Neověřené účty ve Firebase se nemažou nikdy.
    - Celý User-Agent v audit logu nemá limit.
    - `security-cs.md` přesto píše „data jsou odstraněna z databáze hned“.

    (Čl. 5 odst. 1 písm. e), čl. 17 a 19 GDPR; § 5 zák. 634/1992 Sb.)
    Zdroj: 4-D1, 4-F1, 2-D-5, 2-D-7, 2-D-9, 3-D-02, 3-D-09.
13. **Zásady nezmiňují všechny příjemce a zpracování.** Chybí Polymarket (adresa peněženky),
    e-mail „nové přihlášení“ přes Brevo, Alpha Vantage a OpenFIGI. V tabulce úložiště chybí
    9 klíčů localStorage. Text o PostHogu neuvádí IP, URL ani prohlížeč.
    Zdroj: 2-D-3, 2-D-4, 2-D-5, 2-D-6, 3-D-03.
14. **Interní dokumentace (odpovědnost správce, čl. 5 odst. 2 GDPR).**
    - ROPA nemá formu podle čl. 30, tedy chybí účely, kategorie subjektů a třetí země.
    - Test vyváženosti pro otisky je jen „provisional“. 365 vs. 90 dní stále není
      rozhodnuto, přitom 90 dní test sám doporučuje.
    - Chybí screening DPIA. Dnes pravděpodobně není povinné, ale před veřejným spuštěním
      ano, protože finanční údaje a rozsah zpracování splňují kritéria ÚOOÚ / WP248.
    - `private-test-legal-status.md` je zastaralý a nemá banner.

    Zdroj: 3-D-01, 3-D-04 až 3-D-07, 3-D-10.

### D. Marketing a obsah podmínek

15. **Marketing.**
    - Veřejné screenshoty ukazují reálné kotace (MSFT a podobně) a popisek říká „ukázkové
      portfolio“. Práva k tržním datům nejsou vyřešena (5-K3).
    - „Vaše portfolio vidíte jen vy“ je absolutní tvrzení (5-D2).
    - Funkce nabízené na landingu nemají vyznačeno, od kterého plánu jsou (5-D3).
16. **Podmínky a směrnice 2019/770 o digitálním obsahu.**
    - Výluky „povahy dat“ nejsou platná odchylka od souladu (PU-09).
    - Nároky z vad jsou užší, než povoluje zákon, a chybí povinnost aktualizací (PU-10).
    - Po ukončení ze strany provozovatele chybí export dat (PU-11).
    - U blokace účtu chybí odůvodnění (DSA čl. 17, PU-12).
    - Důvod jednostranné změny podmínek je kruhový (§ 1752 OZ, PU-16).
    - Aplikace je v 9 jazycích, podmínky jen ve 2, bez pravidla pro rozpor (PU-18).
    - Výhrada „není investiční poradenství“ je správná. U fair value a hodnocení analytiků
      ale zůstává riziko podle MiFID II a MAR (PU-17, 5-M7).

## Co je v pořádku

- Analytika (PostHog) se načte a odešle data jen po souhlasu. Po odvolání se identifikátory
  v prohlížeči smažou.
- Přijetí podmínek se ukládá na serveru s verzí a časem, i při přihlášení přes Google.
  Zásady se jen předkládají, souhlas se k nim nevyžaduje.
- Transakční e-maily neobsahují marketing.
- `security-*.md` je technicky přesný, s výjimkou tématu 12.
- Na ceníku nejsou slevy ani přeškrtnuté ceny (§ 12a se neuplatní). Chybí srovnávací
  reklama i sliby výnosů. Názvy brokerů se používají jen pro jejich označení.
- Podmínky správně neodkazují na zrušenou platformu ODR (nařízení 524/2013 zrušené
  od 20. 7. 2025).
- Většina nálezů starší revize z 2026-11-06 je vyřešená (viz 03-compliance, oddíl 3).

## Stav oprav (2026-12-06, větev `fix/legal-quick-wins`)

Opravené části témat (zbytek témat dál čeká):

- **11 – cookie lišta:** „Odmítnout“ a „Přijmout“ mají stejný styl, hlídá to test.
- **8 – kód doporučení:** drží se jen v paměti stránky, do úložiště prohlížeče se nezapisuje;
  starý klíč `portfyl_referral_code` se při načtení maže. Ostatní body tématu 8 jsou otevřené.
- **10 – Google:** skript a spojení s Googlem až po najetí, zaměření nebo stisku tlačítka
  Google. Doplnit zásady o právní základ zůstává.
- **7 – trial:** landing (CS/EN/DE) už neslibuje trial „každému účtu“, ale „jeden na osobu“;
  FAQ uvádí, kdy se trial neposkytne. Podmínky (čl. 4) zůstávají k úpravě.
- **15 – screenshoty:** obrázky s reálnými kotacemi (allocation, stock, dashboard) jsou
  odstraněné, zůstala jen křivka výkonnosti; popisky jsou pravdivé.
- **1 – pojistka:** `npm run build:cloud` (a tedy Docker image) skončí chybou, když je
  `VITE_PUBLIC_SIGNUP=true` a texty v `docs/legal/` obsahují `[[značky]]` nebo hlavičku
  návrhu (`frontend/scripts/check-legal-ready.mjs`). `Dockerfile` nově předává
  `VITE_PUBLIC_SIGNUP` jako build argument. Doplnit identifikaci provozovatele zůstává.

## Doporučené pořadí

1. **Hned, jde o malé změny v kódu:**
   - zrovnoprávnit tlačítka cookie lišty (11),
   - neukládat referral kód před souhlasem nebo bez zapnutého programu (8),
   - odložit načítání skriptu Google (10),
   - opravit „Každý nový účet“ na „Nový účet obvykle dostane…“ s odkazem na podmínky (7),
   - vyměnit screenshoty za demo data (15),
   - test v buildu proti zveřejnění textů se značkami (1).
2. **Před veřejnou registrací:**
   - doplnit identifikaci provozovatele (1),
   - doplnit seznam zpracovatelů a evidenci DPA a předávání dat (9),
   - doplnit zásady (13),
   - opravit mazání dat (12),
   - opravit ROPA a provést DPIA screening (14).
3. **Před zapnutím plateb:**
   - vyjasnit, kdo je prodávající (2),
   - upravit pokladnu (4),
   - opravit výpočet lhůty (5),
   - tlačítko pro odstoupení (3) – nejpozději k 1. 1. 2027,
   - smazání zákazníka ve Stripe a doba uchování (6).
4. **Před zapnutím referralů:** přepracovat program a čl. 4a podmínek, doplnit test
   vyváženosti a zásady (8).
5. **Pro advokáta:** otázky jsou v oddílu „Otázky pro advokáta“ každé dílčí zprávy,
   dohromady asi 60.

## Related

- [[Billing and Stripe]]
- [[Referrals]]
- [[Free trial]]
- [[Account deletion and data lifecycle]]
- [[Auth and sessions]]
- [[Portfyl]]
