# Ověření otevřených bodů právní revize (2026-12-06)

> **Nejde o právní poradenství.** Pět AI agentů (Sonnet) ověřilo zbývající body revize
> v primárních zdrojích (Sbírka zákonů / zakonyprolidi.cz, EUR-Lex a Publications Office,
> CURIA, podmínky a dokumentace dodavatelů, seznam dataprivacyframework.gov) a v kódu.
> Tři nejdůležitější tvrzení (Stripe, § 1830a, Firebase) jsem ještě jednou ověřil přímo ve
> zdroji (viz „Ověřeno citací“). Co zůstalo bez primárního zdroje, je **NEJISTÉ**.

Dílčí zprávy: [[01-stripe-prodavajici]], [[02-odstoupeni]], [[03-provozovatel]],
[[04-zpracovatele]], [[05-mazani-ropa-dpia]].

## Ověřeno citací (druhé, nezávislé čtení zdroje)

| Tvrzení | Zdroj | Citace |
|---|---|---|
| Stripe/Link je „merchant of record“, ale **ne prodávající**; prodávající („Seller“) je Portfyl | [Stripe Service Terms, SMP §2.1(a), §10](https://stripe.com/en-cz/legal/ssa-service-terms) | „SMP is the merchant of record…“; „SMP is not the seller of record“ |
| SMP poskytuje „Sold through Link, LLC“ (afiliát Stripe) | tamtéž §1.1 | „provided by Stripe's Affiliate, Sold through Link, LLC“ |
| Auto-renewal a podmínky předplatného musí sdělit **Portfyl** před pokladnou nebo v ní | tamtéž §3.2 | „User must clearly and conspicuously disclose the terms of the subscription…“ |
| SMP může vracet peníze do 60 dnů, a pokud vrací ze zákona, platí to Portfyl | tamtéž §3.3 | „SMP reserves the right to issue refunds within 60 days…“ |
| § 1830a OZ (tlačítko „Odstoupit od smlouvy“ + „Potvrdit odstoupení od smlouvy“ + potvrzení s datem a časem) platí pro **všechny** online spotřebitelské smlouvy s právem odstoupit | [zák. 159/2026 Sb., čl. V bod 2](https://www.zakonyprolidi.cz/cs/2026-159) | „Má-li spotřebitel právo odstoupit od smlouvy uzavřené distančním způsobem prostřednictvím on-line rozhraní“ |
| Účinnost § 1830a: **1. 1. 2027** | tamtéž čl. XII | „nabývá účinnosti dnem 1. ledna 2027“ |
| Firebase Authentication zpracovává data **jen v USA** | [Firebase privacy](https://firebase.google.com/support/privacy) | „Firebase Authentication processes data exclusively in the United States.“ |

## Verdikty po tématech (čísla témat podle `../README.md`)

### 2. Kdo je prodávající – POTVRZENO, oprava směru

Smluvní stranou spotřebitele je **Portfyl**. Stripe/Link je jen merchant of record pro platbu
a daň.

- **Správně:** čl. 1 podmínek („smlouva s Provozovatelem“).
- **Špatně:**
  - čl. 5.1 podmínek („jako prodejce … Stripe/Link“),
  - věta „seller of record“ na ceníku (`Pricing.jsx:311`),
  - daňová poznámka v `poznamky-pro-pravnika.md` („neprodává spotřebitelům, ale Stripe“) –
    tu musí posoudit daňový poradce.

Za službu, vady i odstoupení tedy odpovídá Portfyl.

**Oprava:**
- Čl. 5 přepsat: prodávající je Provozovatel; Link/Stripe je platební partner a merchant of
  record, který vybírá platbu a vystavuje doklady.
- Odstoupení přijímat u Provozovatele i přes podporu Link.

### 3. Tlačítko pro odstoupení – POTVRZENO

Zákon č. 159/2026 Sb., § 1830a OZ, účinnost od 1. 1. 2027. Spotřebitel má právo odstoupit od
měsíčního předplatného i po souhlasu s okamžitým zahájením: výjimka v § 1837 písm. a) platí
jen pro službu poskytnutou v plném rozsahu.

Povinný je:
- viditelný prvek „Odstoupit od smlouvy“ po celou lhůtu,
- formulář (jméno, smlouva, e-mail),
- druhé tlačítko „Potvrdit odstoupení od smlouvy“,
- potvrzení e-mailem s obsahem, datem a časem.

Za přestupek hrozí pokuta podle § 24 odst. 16 písm. q), r) zák. 634/1992 Sb. Výše „až
5 mil. Kč“ je odvozená, ne citovaná (NEJISTÉ).

Původní tvrzení B4, že „§ 1830a je v legislativním procesu“, je zastaralé.

### 4. Pokladna – POTVRZENO pro aplikaci, NEJISTÉ pro stránku Stripe

- **Ceník v aplikaci:** neříká, že se předplatné obnovuje, a nemá odkaz na podmínky ani
  identitu Provozovatele. Povinnost to sdělit má Portfyl (Stripe §3.2).
- **Souhlas s okamžitým zahájením:** `api.js` posílá `true`, ale tlačítko je zablokované, dokud
  uživatel nezaškrtne políčko. Server ale zaškrtnutí neověřuje.
- **Tři různé popisy důsledku souhlasu:** komentář v kódu (poměrná část ceny), text políčka
  (plné vrácení), `cloudrun.md` („ztráta práva“). Správně je poměrná část ceny (§ 1834 OZ),
  ne ztráta práva.
- **Tlačítko na stránce Stripe:** výchozí text je „Subscribe“. Zda vyhovuje § 1826a odst. 2 OZ,
  je hraniční. Nutný je snímek obrazovky z test režimu.
- **Vlastní text na stránce Stripe:** CLAUDE.md tvrdí, že Managed Payments ho neumožňuje.
  Dokumentace Stripe `custom_text`, `consent_collection` ani `submit_type` mezi nepodporovanými
  parametry neuvádí. Je to potřeba vyzkoušet v sandboxu (NEJISTÉ).

### 5. Výpočet lhůty – POTVRZENO a závažnější

Kód počítá přesně 14 × 24 h v UTC od vzniku řádku předplatného (`billing_config.py:46-56`,
`account_deletion.py:214,221-222`, `routers/billing.py:121`). Zákon dává čas do konce dne
D+14 (§ 1829, § 605 OZ). Spotřebitel tak může přijít **až téměř o 24 h**.

**Oprava:** konec ve 24:00 dne D+14 v čase Europe/Prague, od prvního potvrzeného zaplacení.
Posun lhůty na pracovní den (§ 607 OZ) je NEJISTÝ, bezpečnější je ho započítat.

Komentář v `routers/billing.py:66-67` cituje zrušený § 1823. Správně je § 1824a odst. 3.

### 6 a 12. Mazání dat – POTVRZENO

| Data | Po smazání účtu | Stav |
|---|---|---|
| Workspace, transakce, uživatel, relace, audit, souhlasy | smazáno hned | sedí |
| Firebase identita ověřeného účtu | smazána | sedí |
| Neověřené účty ve Firebase | **nikdy se nemažou** | chybí úklidový job |
| Zákazník ve Stripe (e-mail + UUID) | **zůstává**, mazání v kódu není | chybí |
| `stripe_events` | bez lhůty | doplnit purge 90–180 dní |
| `beta_invites` (e-maily) | **zůstávají** | chybí v zásadách i v kódu |
| PostHog | žádné mazání, v produkci je ale **vypnutý** | vyřešit před zapnutím |
| Plný User-Agent v auditu (`auth.py:566`) | bez lhůty | zkrátit + purge |
| Otisky trialu | 365 / 30 / 365 dní | sedí s textem; vlastní test doporučuje 90 |
| Zálohy Neon (PITR) | Free 6 h, Launch 7 dní, Scale 30 dní | zásady „max 7 dní“ neplatí na Scale |
| Logy Cloud Run | 30 dní (`_Default`) | doplnit do zásad |

Úschova dokladů: 5 let (§ 31 zák. 563/1991 Sb.) a 10 let u daňových dokladů (§ 35 zák.
235/2004 Sb.), pokud je Portfyl plátce DPH (NEJISTÉ). Nic z toho neodůvodňuje držet
`stripe_events` nebo zákazníka ve Stripe.

### 9 a 13. Zpracovatelé a předávání dat – POTVRZENO, navíc nová zjištění

- V repozitáři není **žádný doklad o uzavřených smlouvách o zpracování (DPA)** ani o SCC.
  Zásady přitom tvrdí, že smlouvy existují.
- **DPF – na oficiálním seznamu „Active“:**
  - Google LLC,
  - Cloudflare, Inc.,
  - Databricks, Inc. (zahrnuje Neon, LLC; zásady chybně uvádějí „Neon Inc.“),
  - PostHog Inc,
  - Stripe, LLC,
  - Brevo, Inc.

  **„Sold through Link, LLC“ na seznamu DPF není** (NEJISTÉ, jak je to kryté).
- **Latombe:** Tribunál žalobu T-553/23 zamítl 3. 9. 2025, odvolání C-703/25 P je podané
  31. 10. 2025 a zatím nerozhodnuté. DPF tedy platí, ale riziko trvá – proto mít i SCC.
- **Data mimo EU navzdory zásadám:**
  - Firebase Auth jen v USA (zásady píšou „EU/USA“),
  - logy v global bucketu,
  - tajemství v Secret Manageru s automatickou (globální) replikací,
  - Firebase a KMS ve starém projektu `portfyl-cloud-fstxby`.
- **Chybějící příjemci v zásadách:**
  - Brevo pro e-mail „nové přihlášení“ (`routers/auth.py:586`),
  - Polymarket (adresa peněženky),
  - Alpha Vantage, OpenFIGI, Shibui.

  Financial Modeling Prep v kódu vůbec není.
- **Brevo:** smluvní strana Brevo SAS (Paříž), DPA je příloha 3 podmínek a vzniká
  automaticky, hosting OVH Francie a GCP Belgie.

### 1. Údaje o provozovateli – POTVRZENO, opravené citace

- Povinné údaje podle § 435 odst. 1 OZ: jméno, sídlo, IČO a zápis v rejstříku nebo jiné
  evidenci. U smlouvy na dálku navíc § 1820 odst. 1 **písm. b), c)** – ne a), jak uváděl
  souhrn.
- **Zákon č. 480/2004 Sb. identifikační povinnost nemá** (§ 5 tam upravuje odpovědnost
  hostingu). Citace v dílčích zprávách 01 a 05 jsou chybné.
- Telefon není bezpodmínečný, pokud existuje jiný účinný kontakt (C-649/17). České znění
  § 1820 ho ale uvádí – NEJISTÉ, jak to vyloží české soudy.
- **Německý Impressum (§ 5 DDG):** formálně se na českého poskytovatele spíš nevztahuje (zásada
  země původu), ale stejné údaje stejně vyžaduje spotřebitelské právo (NEJISTÉ).
- **DSA:** výjimka pro malé podniky (čl. 19) se týká jen online platforem. Pokud je Portfyl
  hosting, platí pro něj čl. 11, 12, 14, 16 a 17. Zda je hosting, je NEJISTÉ; doporučení je
  počítat s tím, že ano.
- **Jazyky:** podmínky nemusí být ve všech 9 jazycích (VYVRÁCENO jako obecné pravidlo).
  Popis služby a cena pro české spotřebitele musí být česky (§ 11 zák. 634/1992). Německé
  zápatí odkazuje na anglické texty, takže je třeba to před registrací jasně říct.

### 14. ROPA a DPIA – POTVRZENO

- **Záznamy o zpracování:** inventář nesplňuje čl. 30 – chybí účely, kategorie subjektů
  a třetí země. Chybí v něm `beta_invites`, `referral_*` a `broker_corporate_actions`.
- **DPIA:**
  - podle seznamu ÚOOÚ má Portfyl dnes 1 červenou charakteristiku (finanční údaje) a 3–4
    žluté,
  - dnes tedy pravděpodobně **není povinná**,
  - povinná bude od zhruba 10 000 subjektů,
  - screening udělat hned, plnou DPIA před veřejným spuštěním.
- **Test vyváženosti:** krok 1 je doložený slabě, krok 2 bez alternativ, krok 3 má
  nerozhodnutou retenci. Tvrzení „nekombinuje se“ je v rozporu s doporučovacím programem.
- **C-413/23 P:** pro správce, který drží klíč, zůstávají pseudonymizované údaje osobními
  údaji. Výrazy „anonymizovaný otisk“ a „nepoznáme, komu patří“ jsou proto nepřesné.

## Co může udělat jen vlastník (nelze z kódu)

1. Doplnit údaje o provozovateli (jméno, IČO, sídlo, rejstřík, kontakt) a rozhodnout, zda je
   Portfyl plátce DPH. K daňové stránce Managed Payments se poradit s daňovým poradcem.
2. Smlouvy o zpracování (DPA):
   - v dashboardech Google Cloud a Firebase (oba projekty), Neon, Cloudflare, Brevo a Stripe
     ověřit nebo přijmout DPA a uložit PDF s datem,
   - u PostHogu DPA podepsat **před** zapnutím analytiky.
3. Potvrdit region Neonu (naposledy `aws-eu-central-1`, ověřeno 2026-09-09) a rozhodnout
   o regionálním log bucketu a ručně řízené replikaci tajemství.
4. Pořídit snímky stránky Stripe Checkout z test režimu: tlačítko, auto-renewal, identita
   prodávajícího a e-mail s potvrzením. Ve Stripe Dashboardu nastavit odkaz na podmínky.
5. Rozhodnout: otisky trialu 90, nebo 365 dní? Lhůta pro `beta_invites`?
6. Dát advokátovi otázky z dílčích zpráv.

## Co může udělat Claude (kód a texty)

- **Lhůta pro odstoupení:** konec dne D+14 v čase Europe/Prague, od zaplacení. Opravit
  i komentář s § 1823.
- **Ceník:** auto-renewal, odkaz na podmínky a identita Provozovatele před tlačítkem; souhlas
  ověřovat na serveru; sjednotit tři popisy souhlasu.
- **Tlačítko pro odstoupení** podle § 1830a do 1. 1. 2027, včetně potvrzovacího e-mailu.
- **Mazání:**
  - zákazník ve Stripe,
  - purge `stripe_events`,
  - úklid neověřených účtů ve Firebase,
  - `beta_invites` při smazání a po lhůtě,
  - zkrácení User-Agent v auditu a jeho purge,
  - mazání v PostHogu před jeho zapnutím.
- **Zásady ochrany osobních údajů (CS + EN):**
  - Firebase jen USA, Neon LLC / Databricks,
  - doplnit Polymarket, Alpha Vantage, OpenFIGI, Shibui a e-mail o novém přihlášení,
  - „pseudonymizovaný“ místo „anonymizovaný“,
  - PITR a logy.
- **Podmínky:** přepsat čl. 5 (prodávající), čl. 4 (trial) a „jen jednou“ u odstoupení.
- **Interní dokumenty:** záznamy o zpracování podle čl. 30, DPIA screening, doplnění testu
  vyváženosti.
- **Citace v revizi:** opravit § 1820 písm. b), c), vypustit zákon 480/2004, PU-06 „až 24 h“.

## Related

- [[README]] (souhrn revize)
- [[Billing and Stripe]]
- [[Account deletion and data lifecycle]]
- [[Auth and sessions]]
- [[Portfyl]]
