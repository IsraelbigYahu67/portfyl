---
plan_format: 1
title: "Právní aktualizace 2: odstoupení (poměrná část nahrazena plnou náhradou 2026-12-08) a návrhy z posouzení 2026-12-07"
status: in-progress
approved: 2026-12-07
created: 2026-12-07
updated: 2026-12-16
spec: ../../compliance/2026-12-07-posouzeni/2026-12-07-navrhy-zneni-podminek.md
branch: claude/project-thread-68lcta
phases:
  - name: "Fáze 0 – texty v0.3 (varianta B, celé vrácení): HOTOVO na větvi"
    status: done
  - name: "Fáze A – nesoulad se směrnicemi: opravit vždy (A1–A5)"
    status: in-progress
  - name: "Fáze B – riziko: doporučené úpravy textů a kódu (B1–B19)"
    status: in-progress
  - name: "Fáze C – drobnosti (C1–C8)"
    status: done
  - name: "Fáze D – opravy v posouzení, návrzích a poznámkách (D1–D6)"
    status: done
  - name: "Fáze E – ověření ve Stripe test režimu, testy a rozhodnutí vlastníka"
    status: todo
needs_user:
  - "Advokát: je plné vrácení ceny do 14 dnů i po využití služby (rozhodnutí vlastníka 2026-12-08) slučitelné se zněním souhlasu s okamžitým zahájením (poznámky, otázka 38)?"
  - "Advokát: stačí v potvrzení smlouvy (A4) hlavní obsah podmínek + odkaz, nebo přiložit PDF/plný text (trvalý nosič)?"
  - "Dodat telefonní číslo do kontaktů (A1); vlastník 2026-12-07: přidáme později, do té doby zůstává [[DOPLNIT]] a platby se nezapínají. Podle čl. 6 odst. 1 písm. c) směrnice 2011/83 je povinné; samotná hlasová schránka nemusí stačit."
  - "Rozhodnout o hodnocení analytiků: kód od 2026-12-16 ukazuje zdroj a datum načtení (varianta „ponechat“, CHECK 4.8); zbývá potvrdit, že to stačí, nebo widget v cloud edici skrýt."
  - "Dodat snímky Stripe Checkout z test režimu: obsah účtenky (A4) a přesný text tlačítka pro zaplacení v checkoutu Link (B16)."
  - "Ověřit u Link, jak jejich podpora posuzuje žádosti o vrácení po 14 dnech (Service Terms §3.3, 60 dní)."
  - "Rozhodnout (nebo nechat na advokátovi), zda přechod na vyšší tarif zakládá novou 14denní lhůtu pro odstoupení (B13). Návrh: ano."
---

# Právní aktualizace 2

## Změna rozhodnutí 2026-12-08: varianta A nahrazena plnou náhradou

**Rozhodnutí vlastníka z 2026-12-08 nahrazuje variantu A (poměrná část, 2026-12-07).**
Při odstoupení od smlouvy nebo smazání účtu s placeným tarifem do 14 dnů od první placené
objednávky Portfyl vrací **100 % zaplacené ceny**, nic nezadržuje, bez ohledu na verzi
souhlasu. Po 14 dnech se nic nemění (smazání ihned zruší předplatné, zbytek období se
nevrací). Okno, tolerance 15 minut a pořadí vrácení, zrušení a výmazu platí dál. Verze
souhlasu v pokladně je `2026-12-08` a slibuje plné vrácení. Kód odstraňuje
`billing_config.withdrawal_retained_cents`, `consent_allows_retention`,
`PRO_RATA_CONSENT_FROM`, pole `retained_cents` ve `GET /billing/withdrawal-preview` a řádky
se zadrženou částkou v oknech i e-mailech; texty čl. 6.1, 6.3, 8.3a a 15.1, zásady,
`poznamky-pro-pravnika.md` (otázka 34 překonána, nová otázka 38), `CHECK.md`,
`deploy/cloudrun.md` a `docs/operations/withdrawal-refund.md` jsou upraveny. **Všechny
části níže, které popisují poměrnou část (oddíl „Rozhodnutí: smazání nebo odstoupení do 14
dnů“, A5, B14, B15 se zadrženou částkou, Fáze E bod 1 o částečném vrácení), jsou historické
a platí pro ně toto rozhodnutí.** Zůstává platné vše ostatní z A5 a B14 (tlačítko, políčko
jako výslovná žádost o okamžité zahájení, okamžik odeslání odstoupení, vrácení do 14 dnů
stejným platebním prostředkem, zobrazení částky v okně). Nová otevřená otázka pro právníka:
je plné vrácení po využití služby slučitelné se zněním souhlasu s okamžitým zahájením
(`poznamky-pro-pravnika.md`, otázka 38)?

## Stav k 2026-12-07 (implementace, vlny 1–3)

Hotovo na větvi (commity od `0c8c89d`):
- **Texty** A2, A3, A4, A5, B4–B13, B17–B19, C1–C8; **podklady** D1–D6.
- **Kód A5 + B15 (stav k 2026-12-07; od 2026-12-08 nahrazeno plnou náhradou, viz výše):** `billing_config.withdrawal_retained_cents`, `billing_withdrawal.py`,
  částečný refund (`create_refund(amount=…)`), `GET /billing/withdrawal-preview`, částky
  v okně odstoupení i smazání, e-mail `withdrawal_confirmed` s vrácenou a zadrženou částkou,
  `CHECKOUT_CONSENT_VERSION = 2026-12-07` (starší objednávky = celé vrácení).
- **Kód A4:** e-mail `subscription_confirmed` odchází v `billing_sync.apply_subscription`
  před aktivací tarifu; značka v auditu `billing.contract_confirmation.sent`; selhání
  neblokuje přístup, denní reconcile opakuje.
- **Kód B6:** tlačítko „Zde odstoupit od smlouvy“ / „Potvrdit odstoupení od smlouvy“,
  dostupné celou lhůtu i po zrušení nebo skončení předplatného (`withdrawal_window`
  ve `/billing/status`); konec lhůty velkoryse podle nejzápadnějšího pásma EU;
  onboarding (ConnectStep) s novým souhlasem a textem před objednávkou.
- **Kód B1:** e-mail `account_restricted` s odůvodněním (`manage_beta.py revoke --reason`).
- **Kód B2:** export funguje na každém tarifu; pro účet, který se nepřihlásí,
  `manage_beta.py export` (čl. 8.6 „na požádání“).
- **B16 + políčko A5:** ceník, text nad tlačítkem, „Objednat s povinností platby“.

Otevřené: A1 (telefon, vlastník později), B3 (analytici, `needs_user`), Fáze E (Stripe test
režim, PostgreSQL sada – Docker neběžel), `LEGAL_TERMS_VERSION` zvednout při zveřejnění v0.3,
překlady mimo CS/EN a vzorový formulář v e-mailu ke kontrole.

Uzavřeno 2026-12-08 (větev `feat/refund-gaps`): smazání účtu ve lhůtě teď vrací peníze
i u již skončeného předplatného (stejné vyhledávání objednávky jako tlačítko; po dokončeném
odstoupení se znovu nevrací; zapisuje se `billing.withdrawal.completed`); okno odstoupení
u skončeného předplatného už netvrdí „zrušili jsme předplatné“; e-mail potvrzení smlouvy
záměrně ukazuje měsíční ceníkovou cenu (opakovaná cena, kupóny se nevydávají; zaplacená
částka je na účtence Stripe), takže se nezměnil; částka po dřívějším částečném vrácení
znamená celkem vráceno = zaplaceno (zdokumentováno, otestováno; ověření `CHECK.md` 3.8).
Zbývá: smazání vrací jen jednu objednávku (živou, nebo nejnovější odstoupitelnou).

**Cíl:** zapracovat do textů i kódu všechny body z posouzení 2026-12-07
(`docs/compliance/2026-12-07-posouzeni/`) a z kontroly souladu se směrnicemi ve
složce `docs/legal/eu-law/` (7. 12. 2026). Nejde o právní poradenství; texty zůstávají
koncepty se značkami `[[…]]`, dokud je neschválí advokát.

**Podklady kontroly souladu** (složka `docs/legal/eu-law/`, na `main` zatím necommitnutá):

- **2011/83/EU** o právech spotřebitelů, konsolidované znění CS k 27. 9. 2026 (vč. novel
  2019/2161, 2023/2673 = čl. 11a „funkce pro odstoupení“, 2024/825).
- **2019/770** o digitálním obsahu a digitálních službách, EN.

Kontrola pokryla jen tyto dvě směrnice. Český OZ, 93/13 (zneužívající ujednání, změny ceny),
GDPR, DSA ani Data Act proti textu zákona ověřeny nebyly.

Body jsou seřazeny podle důležitosti: **A** = nesoulad (opravit vždy), **B** = riziko
(doporučeno), **C** = drobnost, **D** = opravy v samotných podkladech. Každý textový bod platí
pro **CS i EN** verzi (`podminky-uzivani-cs.md` + `terms-of-service-en.md`, resp. zásady),
pokud není řečeno jinak.

## Rozhodnutí: smazání nebo odstoupení do 14 dnů

> **Historické (2026-12-07), nahrazeno plnou náhradou 2026-12-08.** Níže je původní úvaha
> o variantě A; neplatí.

Zákon umožňuje zadržet jen poměrnou část ceny za dobu užívání (čl. 14 odst. 3 směrnice
2011/83, § 1834 OZ). Doporučená a předběžně zvolená **varianta A**: vrátit cenu sníženou
o poměrnou část. Po 14 dnech se zbytek období nevrací, s výjimkami v čl. 8.3a písm. c)
(rozšířenými v B9).

**Opravený vzorec (viz A5):** původní `round(cena × dny_do_odstoupení / dny_období)` se dnem
objednávky i dnem odstoupení počítanými celé přeplácí (kdo odstoupí 10 minut po objednávce,
zaplatí celý den) a `round(166.5)` v Pythonu dává 166, ne 167. Nově:

```
elapsed_s  = min(withdrawal_sent_at − service_started_at, period_s)   # UTC
period_s   = period_end − period_start                                # skutečná délka období
retained   = paid_cents * elapsed_s // period_s                       # zaokrouhleno dolů = ve prospěch zákazníka
refund     = paid_cents − retained
```

Příklad: zaplaceno 999 centů, uplynulo 4,5 dne z 30 → zadrženo 149 centů (1,49 EUR),
vráceno 850 centů. `retained = 0`, pokud chybí platná žádost o okamžitý start nebo poučení
(A5 bod 2).

---

## Fáze A – nesoulad: opravit vždy

### A1. Telefonní číslo v kontaktech
- **Kde:** podmínky čl. 1, čl. 6.2 (adresát odstoupení), příloha (vzorový formulář).
- **Proč:** 2011/83 čl. 6 odst. 1 písm. c) dnes výslovně žádá „telefonní číslo a e-mailovou
  adresu“ (novela 2019/2161); příloha I, pokyn 2 totéž. Rozsudek C-649/17 Amazon se týkal
  staršího znění.
- **Úkol:** doplnit skutečné číslo (`needs_user`), odstranit `[[DOPLNIT]]`. Číslo má vést
  k rychlému kontaktu (ne jen nahrávka bez zpětného volání).
- **Soubory:** `docs/legal/podminky-uzivani-cs.md`, `terms-of-service-en.md`.

### A2. Čl. 7.3 – práva při vadě jsou zúžená
- **Proč:** 2019/770 čl. 14 odst. 1–6 a čl. 15; čl. 22 dělá zúžení pro spotřebitele nezávazné,
  text ale zavádí.
- **Úkol:** nahradit čl. 7.3:
  > 7.3 **Vaše práva při vadě.** Máte právo, abychom Službu bezplatně, v přiměřené době od
  > oznámení vady a bez značných obtíží pro vás uvedli do souladu se smlouvou, ledaže je to
  > nemožné nebo by to vyžadovalo nepřiměřené náklady. Máte právo na přiměřenou slevu z ceny
  > nebo na ukončení smlouvy, jestliže (a) uvedení do souladu je nemožné nebo nepřiměřené,
  > (b) jsme vadu neodstranili v přiměřené době, (c) se vada projeví i přes naši snahu
  > o nápravu, (d) je tak závažná, že odůvodňuje okamžitou slevu nebo ukončení, nebo (e) jsme
  > oznámili nebo je zřejmé, že vadu neodstraníme v přiměřené době nebo bez značných obtíží.
  > Sleva se týká doby, po kterou Služba nebyla bez vad. U placeného tarifu lze smlouvu
  > ukončit jen pro vadu, která není nepatrná; že je vada nepatrná, musíme prokázat my.
  > Při ukončení vám vrátíme poměrnou část ceny za dobu, kdy byla Služba vadná, a cenu
  > zaplacenou za dobu po ukončení smlouvy.
  >
  > 7.3a **Jak ukončit.** Smlouvu ukončíte prohlášením určeným nám (např. e-mail na
  > support@portfyl.com); nemusí mít zvláštní formu. Ukončení smlouvy není smazání dat: svá
  > data si můžete stáhnout podle čl. 8.6.
- **Soubory:** jen `docs/legal/*` (podmínky CS + EN).

### A3. Čl. 13.2 – změna Služby
- **Proč:** 2019/770 čl. 19: právo ukončit vzniká při každém zhoršení, které „není jen
  nepatrné“ (ne až „podstatné“); oznámení musí na trvalém nosiči popsat změnu, její čas
  a právo ukončit; čl. 19 odst. 4 je alternativa.
- **Úkol:**
  - „podstatně zhorší“ → „zhorší více než nepatrně“;
  - doplnit obsah oznámení („co a kdy se mění a poučení o právu smlouvu ukončit nebo zůstat
    u původní podoby“);
  - ostatní změny (nad rámec udržení souladu) oznámit srozumitelně ve Službě nebo
    v poznámkách k verzi; bezpečnostní aktualizace oddělit (nejsou „změnou“, čl. 8 odst. 2);
  - zúžit důvody: místo „technický vývoj, zlepšení Služby“ → „přizpůsobení novému
    technickému prostředí nebo většímu počtu uživatelů, jiné závažné provozní důvody“;
  - CS „můžete **také** zůstat u původní podoby“ → „**namísto toho** můžete zůstat…; v takovém
    případě právo ukončit podle tohoto odstavce nemáte“ (sjednotit s EN „instead“).
- **Soubory:** `docs/legal/*`.

### A4. Čl. 5.6 – potvrzení smlouvy před zahájením služby (text + kód)
- **Proč:** 2011/83 čl. 8 odst. 7: potvrzení na trvalém nosiči „nejpozději … před tím, než
  začne plnění služby“, se všemi informacemi podle čl. 6 odst. 1. E-mail dnes neexistuje
  (`[[OVĚŘIT]]`), účtenka Stripe/Link téměř jistě nestačí.
- **Text čl. 5.6:**
  > 5.6 **Potvrzení smlouvy.** Nejpozději před zpřístupněním placených funkcí vám e-mailem
  > pošleme potvrzení o uzavření smlouvy. Obsahuje tarif a cenu za zúčtovací období včetně
  > DPH, informaci o automatickém obnovování a o tom, jak předplatné zrušit, tyto podmínky ve
  > znění platném při objednávce (PDF), poučení o odstoupení včetně informace o tlačítku
  > „Zde odstoupit od smlouvy“ a o tom, kde je najdete, vzorový formulář a záznam vaší
  > výslovné žádosti o okamžité zahájení služby (s datem a časem). Doklad o platbě vám zvlášť
  > pošle Platební partner.
- **Kód:** nový e-mail v `backend/emails/catalog.py` + `locales/`, odeslání z webhooku
  v `routers/billing.py` / `billing_notices.py`. **Placený tarif aktivovat až po předání
  e-mailu k odeslání** (ve stejném kroku zpracování webhooku). Test: entitlementy nejsou
  aktivní, dokud není e-mail zařazen. Snímek účtenky (`needs_user`) slouží jen ke kontrole,
  zda nedochází k duplicitě.
- **Soubory:** `backend/emails/`, `backend/billing_notices.py`, `backend/routers/billing.py`
  (hotspot billing – stejný task jako A5), `docs/legal/*`.

### A5. Varianta A: poměrná část při odstoupení (text + kód)
> **Nahrazeno 2026-12-08 plnou náhradou (viz začátek plánu).** Text a kód poměrné části se neprovádějí; zůstává tlačítko, políčko a okamžik odeslání.

Nahrazuje dřívější Fáze 1 a 2. Body označené (B) jsou z kategorie riziko, ale patří do
stejného balíku.

**Texty** (`docs/legal/*.md`, `frontend/src/i18n/messages/*.js`):
1. Čl. 6.3: vrátíme zaplacenou cenu **sníženou o poměrnou část** za dobu do odstoupení;
   smazat odstavec o „politice nad rámec zákona“. Vložit větu podle přílohy I A bod 6
   směrnice 2011/83 (B):
   > Pokud jste požádal(a), aby poskytování služeb začalo během lhůty pro odstoupení od
   > smlouvy, zaplatíte nám částku úměrnou rozsahu služeb poskytnutých do doby, kdy jste nás
   > informoval(a) o odstoupení, a to v porovnání s celkovým rozsahem služeb za zaplacené
   > měsíční zúčtovací období. Poměrná část je zaplacená cena krát podíl doby od zahájení
   > placeného tarifu do okamžiku, kdy jste odstoupení odeslali, a délky zaplaceného období
   > (zaokrouhleno ve váš prospěch na celé centy). Nepožádali-li jste o okamžité zahájení,
   > vrátíme celou cenu.
2. Čl. 8.3a písm. a): znění varianty A z `2026-12-07-navrhy-zneni-podminek.md` (A4),
   s opraveným vzorcem; přepočítat příklad (1,67 EUR → podle nového vzorce).
3. Odstranit značku `[[ROZHODNOUT]]` na konci čl. 8.3a a odkaz na `poznamky` bod 34.
4. (B) Políčko na ceníku (`Pricing.jsx`, i18n, všech 9 jazyků) – čl. 8 odst. 8 vyžaduje
   výslovnou žádost **a** vzetí na vědomí zániku práva:
   > Chci, aby předplatné začalo ihned po zaplacení. Beru na vědomí, že odstoupím-li od
   > smlouvy do 14 dnů, zaplatím poměrnou část ceny za dobu, po kterou jsem předplatné
   > používal(a) (čl. 6.3 podmínek), a zbytek mi Portfyl vrátí. Beru na vědomí, že právo
   > odstoupit by mi zaniklo až úplným poskytnutím služby, k čemuž u měsíčního předplatného
   > během 14 dnů nedojde.

   Políčko je **nezaškrtnuté**; bez zaškrtnutí nelze objednat. Uložit verzi textu, čas
   a objednávku (audit `billing.checkout.created`). Testy `Pricing.test.jsx`,
   `Pricing.billing.test.jsx`.
5. `poznamky-pro-pravnika.md` bod 34 → „rozhodnuto: varianta A“; `deploy/cloudrun.md`
   a komentáře v `routers/billing.py` ř. 78–85 (tvrdí „plné vrácení“).

**Kód** (hotspot `backend/` billing, jeden task naráz; žádná migrace, schéma beze změny):
1. `billing_config.py`: čistá funkce `withdrawal_retained_cents(paid_cents, period_start,
   period_end, service_started_at, withdrawal_sent_at, consent_version)` podle vzorce výše.
   Testy: odstoupení po 10 minutách, po 13,99 dne, období 28 a 31 dnů, přestupný rok, cena 0,
   `withdrawal_sent_at` před startem, výsledek nikdy záporný ani nad platbu.
2. **Nulové zadržení:** `retained = 0`, pokud u objednávky není uložena žádost o okamžitý
   start (verze + čas, pořízené před platbou) nebo pokud nebylo poskytnuto poučení
   (čl. 14 odst. 4 písm. a) směrnice 2011/83).
3. **Starší objednávky (B):** rozhoduje verze souhlasu uložená při objednávce
   (`CHECKOUT_CONSENT_VERSION`). Kdo objednal pod slibem plného vrácení, dostane plné
   vrácení (čl. 6 odst. 5). Text a kód nasadit naráz.
4. **Okamžik odstoupení (B):** `withdrawal_sent_at` = kdy zákazník odstoupení **odeslal**
   (`submitted_at` tlačítka, hlavička Date e-mailu, potvrzení smazání, čas žádosti u Link),
   ne kdy ho zpracujeme. Základem je **skutečně zaplacená** částka, ne ceníková.
5. `stripe_client.py`: `create_refund(..., amount: int | None = None)`, parametr `/refunds`;
   doplnit `StripeClientProtocol`; idempotency klíč musí zahrnout částku.
6. `account_deletion._refund_subscription_payments`: pro každou platbu spočítat zadržení;
   poslat `amount = paid − retained`. Okraje: 0 ⇒ celá platba, ≥ platba ⇒ nevracet nic
   a nezablokovat smazání.
7. `RefundOutcome` doplnit o `retained_cents`; zapsat do auditu `billing.withdrawal.completed`
   a do potvrzovacího e-mailu.
8. `routers/billing.py` `/billing/withdraw` a smazání účtu ve lhůtě: stejná funkce.
9. **Vrácení do 14 dnů** ode dne, kdy odstoupení obdržel Provozovatel **nebo Platební
   partner**, stejným platebním prostředkem, bez poplatků (čl. 13 odst. 1). Test, že se
   refund zakládá hned, ne dávkově později.
10. UI: okno pro smazání a potvrzení odstoupení ukážou vracenou i zadrženou částku (viz B15).
11. PostgreSQL integrační testy beze změny schématu.

---

## Fáze B – riziko: doporučené úpravy

### B1. DSA (čl. 10.3, 15.2) – z posouzení P2
Popsat omezení obsahu a jejich vymáhání (čl. 14 DSA), oznámení protiprávního obsahu na
support@ (čl. 16), e-mail s odůvodněním při blokaci (čl. 17).
Kód (malý): `backend/emails/catalog.py` + `locales/`. Mimo rozsah kontroly směrnic.

### B2. Data Act a export po ukončení (čl. 8.6) – z posouzení P1, spojeno s B10
Viz B10. Kód: držet data 30 dní po skončení smlouvy jinak než smazáním z vůle uživatele;
export i pro zablokovaný účet. `account_deletion.py`, `workspace_export.py`,
`routers/account.py`, test; **forward-compatible**, žádné destruktivní změny schématu.

### B3. Hodnocení analytiků (čl. 2.3) – z posouzení P9
U widgetu v `StockDetail.jsx` (ř. ~899) zobrazit zdroj a datum, nebo skrýt v cloud edici
(`needs_user`). Mimo rozsah kontroly směrnic (MAR, 2016/958).

### B4. Datum „Poslední aktualizace“ v podmínkách i zásadách sjednotit s vydáním v0.3.

### B5. Zásady OOÚ: Brevo, Neon, zálohy – z posouzení Z2, Z3
Doplnit Brevo SAS, Neon (Frankfurt, předání do USA jen podporou), tarif Neon a PITR.

### B6. Tlačítko pro odstoupení (čl. 6.2, ceník) – text + kód
- **Proč:** 2011/83 čl. 6 odst. 1 písm. h) (informace o funkci **a kde je**), čl. 11a
  (označení, nepřetržitá dostupnost, pole a)–c), potvrzení s obsahem, datem a časem),
  čl. 10 (bez informace se lhůta prodlouží o 12 měsíců).
- **Text čl. 6.2**, první odrážka:
  > **tlačítkem ve Službě:** v *Nastavení → Předplatné* [doplnit skutečné umístění] je po
  > celou dobu lhůty podle čl. 6.1 (i když předplatné mezitím zrušíte) viditelné tlačítko
  > **„Zde odstoupit od smlouvy“**. Po jeho použití vyplníte nebo potvrdíte své jméno, údaje
  > o smlouvě, od níž odstupujete, a e-mail, na který vám přijde potvrzení, a odstoupení
  > odešlete tlačítkem **„Potvrdit odstoupení od smlouvy“**. Bez zbytečného odkladu vám na
  > tento e-mail pošleme potvrzení o přijetí odstoupení s jeho obsahem a s datem a časem
  > jeho odeslání. Odstoupení je včasné, pokud ho takto odešlete před uplynutím lhůty.
- Vypustit závorku „(§ 1830a …, zákon č. 159/2026 Sb., účinný od 1. ledna 2027)“. 1. 1. 2027
  je jen český termín; směrnice povinnost už obsahuje (pro spotřebitele z jiných států EU
  může platit dřív).
- V EN uvést anglické štítky („Withdraw from the contract here“, „Confirm withdrawal from the
  contract“), ne jen české v závorce. Štítky přeložit do všech 9 jazyků UI.
- Stejnou informaci o tlačítku a jeho umístění dát na **ceník před objednávku**
  (`Pricing.jsx`, i18n).
- **Kód (nový úkol, dříve „kód: ne“):** UI + backend + e-mail. Kritéria přijetí: označení
  podle výše; dostupné po celou lhůtu i po zrušení předplatného nebo přechodu na Free;
  formulář s předvyplněným jménem, smlouvou a e-mailem; potvrzení e-mailem s obsahem, datem
  a časem odeslání; odkaz i na přehledu předplatného a v potvrzení smlouvy (A4).
- **Pravidlo: `PORTFYL_BILLING_ENABLED` nezapínat, dokud tlačítko, potvrzení (A4) a informace
  na ceníku nefungují.**

### B7. Čl. 2.3 a 9.3 – zpoždění dat
- **Proč:** 2019/770 čl. 8 odst. 5: odchylka od objektivních požadavků platí jen po
  výslovném a **samostatném** přijetí (např. zaškrtávací políčko); „informujeme vás o tom
  předem“ nestačí.
- **Úkol:** v čl. 2.3 vypustit „informujeme vás o tom předem a je to povaha těchto údajů“ a
  nahradit „míru zpoždění a aktualizace popisuje čl. 9.3 a stránka Ceník a je sjednanou
  vlastností Služby“. Na konec 2.3: „vadou je i to, když data ve Službě zaostávají za
  zpožděním, přesností nebo úplností popsanými v čl. 9.3 nebo za tím, co lze u služby
  tohoto druhu rozumně očekávat, ať je původcem chyby kdokoli.“ V čl. 9.3 doplnit skutečné
  hodnoty (zpoždění cen v minutách, frekvence fundamentů) z kódu; totéž na ceník. Případné
  větší zpoždění u konkrétního trhu jen se samostatným souhlasem.

### B8. Vyloučení odpovědnosti za data třetích stran (čl. 14.2, 9.5, 8.4, 13.1)
- **Proč:** 2019/770 čl. 20 a 22 – vůči spotřebiteli odpovídáme za vadu bez ohledu na
  původce; vůči dodavateli máme zpětný postih.
- **Úkol:**
  - 14.2 nově: „Data brokerů a poskytovatelů tržních dat pocházejí od třetích stran. Za
    jejich chyby, zpoždění nebo neúplnost odpovídáme spotřebiteli podle čl. 7 v rozsahu,
    v jakém přesahují míru popsanou v čl. 9.3 nebo to, co lze u služby tohoto druhu rozumně
    očekávat; na tom nic nemění, že chybu způsobila třetí strana. Jednáte-li jako podnikatel,
    neodpovídáme za chyby dat, které nemůžeme ovlivnit, ledaže jsme je převzali nebo
    zpracovali chybně my.“
  - 9.5 na konec: „Změní-li broker své rozhraní, upravíme připojení v přiměřené době; není-li
    to možné, postupujeme podle čl. 13.2.“
  - 8.4 na konec: „Tím nejsou dotčena vaše práva, pokud Služba data z podporovaného formátu
    zpracuje chybně.“
  - 13.1 na konec: „Přerušení Služby, které je více než zanedbatelné nebo se opakuje, je
    vadou Služby podle čl. 7.“
  - Navržené znění čl. 9.3 v `navrhy-zneni-podminek.md` (B7): „…odpovídáme podle čl. 7, a to
    ani tehdy, když chyba vznikla u třetí strany.“

### B9. Výjimky z pravidla „po 14 dnech se nevrací“ (čl. 8.3a b), c), čl. 5.3)
- **Proč:** 2019/770 čl. 13, 14 odst. 4, 16 odst. 1; 2011/83 čl. 10.
- **Úkol:**
  - 8.3a(b): „Po uplynutí lhůty pro odstoupení (včetně jejího případného prodloužení podle
    zákona) …“;
  - 8.3a(c): „…pokud smlouvu ukončujete kvůli vadě Služby (čl. 7.3), vrátíme vám poměrnou
    část ceny za dobu, kdy byla Služba vadná, a cenu zaplacenou za dobu po ukončení; při
    ukončení kvůli změně Služby, ceny nebo podmínek (čl. 5.4, 13.2, 16) poměrnou část ceny za
    dobu po ukončení; …“ a doplnit „nebo kvůli tomu, že jsme vám placený tarif nezpřístupnili
    (čl. 5.7)“;
  - čl. 5.3: v závorce výjimek doplnit „čl. 5.4, 13.2, 16“.

### B10. Čl. 8.6 – vydání dat po ukončení smlouvy
- **Proč:** 2019/770 čl. 16 odst. 3 a 4; 2011/83 čl. 13 odst. 5–7.
- **Text:**
  > 8.6 **Vydání dat po ukončení smlouvy.** Ukončení smlouvy není smazání dat. Po ukončení
  > smlouvy (ať jste ji ukončili vy, nebo my) vám data zpřístupníme k exportu bezplatně, bez
  > překážek a bez zbytečného odkladu, i na tarifu Free, nejméně po dobu 30 dnů od skončení
  > smlouvy, ve strojově čitelném formátu (JSON, CSV); poté je smažeme. Export zahrnuje i data
  > funkcí, které váš tarif již nenabízí. Obsah, který jste do Služby nahráli nebo vytvořili,
  > po skončení smlouvy nepoužíváme k jiným účelům než k uložení po tuto lhůtu a k záloze podle
  > čl. 8.3. Za export ani přechod k jinému poskytovateli nic neúčtujeme.
- `[[OVĚŘIT]]` odstranit až po B2 (kód): export pro zablokovaný účet, 30 dní uchování,
  ukončení bez smazání. Ověřit, že export není jen pro Pro.

### B11. Čl. 6.3 – odkdy běží 14 dní pro vrácení
2011/83 čl. 13 odst. 1, čl. 2 bod 2: „…nejpozději do 14 dnů ode dne, kdy odstoupení obdržel
Provozovatel **nebo Platební partner**…“

### B12. Tarif Free a zkušební období spadají pod obě směrnice
- **Proč:** údaje se zpracovávají i k jiným účelům než k poskytnutí služby (otisky proti
  zneužití zkušebního období, čl. 4.5), takže výjimka 2011/83 čl. 3 odst. 1a a 2019/770
  čl. 3 odst. 1 nejspíš neplatí.
- **Úkol:**
  - nový čl. 4.7: „Práva z vadného plnění (čl. 7), práva při změně Služby (čl. 13.2) a práva
    při ukončení smlouvy a vydání dat (čl. 8.6) máte u tarifu Free i ve zkušebním období
    stejně jako u placeného tarifu, s výjimkou těch, která předpokládají zaplacenou cenu
    (sleva a vrácení ceny). U tarifu Free a zkušebního období můžete smlouvu pro vadu ukončit
    i tehdy, je-li vada nepatrná.“
  - čl. 6.1: větu „registrace ani zkušební období zdarma ji nespouštějí“ nahradit:
    „Registrace a zkušební období zdarma nezakládají povinnost platit. Smlouvu o užívání
    Služby bez placeného tarifu můžete kdykoli bezplatně ukončit smazáním účtu (čl. 8.3),
    i v prvních 14 dnech od registrace.“

### B13. Čl. 6.6 – nedokončená věta o změně tarifu
2011/83 čl. 9 odst. 2 písm. a). Konzervativní znění (čeká na `needs_user`):
> Objednáte-li během trvání předplatného vyšší tarif, vzniká tím nová smlouva a nová 14denní
> lhůta podle čl. 6.1 vám běží ode dne této objednávky. Automatické měsíční obnovení stejného
> tarifu novou lhůtu nezakládá.

Odstranit `[[PRÁVNÍK]]`. Pokud platí, musí vrácení (plné, od 2026-12-08) zahrnovat i platbu za upgrade.

### B14. Varianta A – souhlas, poučení, starší objednávky
> **Nahrazeno 2026-12-08:** verze souhlasu se už nepoužívá pro výpočet, jen pro audit.

Zapracováno do A5 (políčko, věta z přílohy I A bod 6, verze souhlasu, okamžik odeslání).

### B15. Smazání účtu jako odstoupení (čl. 6.2, 8.3) – kód
- **Proč:** smazání je „jednoznačné prohlášení“ jen tehdy, když okno výslovně řekne, že jde
  o odstoupení; 2011/83 čl. 11 odst. 3 žádá potvrzení na trvalém nosiči.
- **Úkol:** (i) okno pro smazání ve lhůtě: „Smazáním odstoupíte od smlouvy. Vrátíme vám X,
  zadržíme Y.“ – potvrdit lze až po zobrazení částek; (ii) e-mail s potvrzením (obsah, datum,
  čas, vrácená a zadržená částka) odeslat z adresy zachycené **před** výmazem; (iii) odesílací
  úloha nesmí záviset na existenci smazaného účtu. Soubory: `account_deletion.py`, UI okna
  smazání v `components/settings/`, `backend/emails/`. Test.

### B16. Ceník a tlačítko objednávky
- **Proč:** 2011/83 čl. 8 odst. 2: bezprostředně před objednávkou zřetelně cena, automatické
  obnovení, ukončení, minimální doba (písm. a), e), o), p)); tlačítko musí říkat, že
  objednávka zavazuje k platbě. Jinak zákazník **není smlouvou vázán**. Čl. 8 odst. 3:
  přijímané způsoby platby.
- **Úkol:** text nad tlačítkem v `Pricing.jsx` (i18n, 9 jazyků):
  > Tarif Investor/Pro: 5,99 / 9,99 EUR měsíčně včetně DPH. Předplatné se automaticky
  > obnovuje každý měsíc za stejnou cenu, dokud ho nezrušíte (kdykoli v Nastavení, účinné ke
  > konci zaplaceného měsíce). Minimální doba závazku není. Platíte kartou přes Link.

  Tlačítko v Portfylu: „Objednat s povinností platby“. Ověřit text tlačítka v checkoutu Link
  (snímek, `needs_user`) a uložit jako důkaz.

### B17. Čl. 5.1 – identita a adresa Link
2011/83 čl. 6 odst. 1 písm. c), d). Doplnit sídlo a kontakt Link (dnes `[[DOPLNIT]]`)
a ověřit v podmínkách Link/Stripe Managed Payments, že tvrzení „Link není prodávajícím“
odpovídá.

### B18. Čl. 15.2 – blokace bez porušení
2019/770 čl. 8 odst. 1 písm. b), čl. 14 odst. 5. Doplnit:
> Zablokujeme-li účet nebo omezíme jeho funkce, aniž byste podstatně porušili tyto podmínky,
> za dobu blokace cenu poměrně snížíme (vrátíme ji nebo prodloužíme období); trvá-li blokace
> nepřiměřeně dlouho, můžete smlouvu ukončit a vrátíme vám cenu za dobu po ukončení.

### B19. Čl. 7.2 – lhůta 30 dnů
2019/770 čl. 14 odst. 3. Doplnit: „Třicet dnů je nejzazší lhůta pro vyřízení reklamace;
neomezuje naši povinnost odstranit vadu v přiměřené době, která podle povahy vady může být
výrazně kratší.“

---

## Fáze C – drobnosti

- **C1. Čl. 4.1 – cena** (2011/83 čl. 6 odst. 1 písm. e)): „Cena placeného tarifu je uvedena
  v EUR za jedno měsíční zúčtovací období a je konečná, včetně DPH. Žádné další poplatky vám
  neúčtujeme.“ Místo „včetně DPH, pokud se uplatní“.
- **C2. Čl. 5.2** (písm. g), p)): „Placená služba se zpřístupní ihned po zaplacení první platby.
  Neexistuje žádná minimální doba závazku; předplatné můžete zrušit kdykoli s účinností ke
  konci zaplaceného měsíce.“
- **C3. Adresa a formulář:** do CS čl. 6.2 a přílohy doplnit „Česká republika“; pole „E-mail
  účtu v Portfyl“ ve formuláři označit „(nepovinné)“ / „(optional)“; v CS příloze dopsat
  „…které provádí Přílohu I část B směrnice 2011/83/EU“.
- **C4. Čl. 7.1 – aktualizace** (2019/770 čl. 8 odst. 2): „…**informujeme vás o aktualizacích**,
  včetně bezpečnostních, potřebných k tomu, aby Služba zůstala bez vad, a poskytujeme je.“
- **C5. Nový čl. 7.5 – vrácení peněz** (2019/770 čl. 18): „Vrácení peněz a slevu podle čl. 7.3,
  5.4, 13.2 a 16 provedeme bez zbytečného odkladu, nejpozději do 14 dnů ode dne, kdy nám
  oznámíte uplatnění slevy nebo ukončení smlouvy, stejným platebním prostředkem, jakým jste
  platili (pokud výslovně nesouhlasíte s jiným), a bez jakýchkoli poplatků; platba může
  proběhnout přes Platebního partnera, odpovědnost za ni nese Provozovatel.“
- **C6. Nový čl. 5.7 – neaktivace tarifu** (2019/770 čl. 13): „Nebude-li po zaplacení placený
  tarif aktivován, napište na support@portfyl.com; tarif aktivujeme bez zbytečného odkladu,
  a pokud se tak nestane, můžete smlouvu ukončit a vrátíme vám celou zaplacenou cenu podle
  čl. 7.5.“
- **C7. Čl. 6.1 – konec lhůty:** „ve 24:00 vašeho místního času (pro spotřebitele v ČR času
  Europe/Prague)“ a „svátek v místě vašeho bydliště“ místo „státní svátek“.
- **C8. Zásady OOÚ** (`zasady-ochrany-osobnich-udaju-cs.md`, `privacy-policy-en.md`;
  2019/770 čl. 16 odst. 4, 2011/83 čl. 13 odst. 7):
  - čl. 6 za „nelze je vrátit zpět“: „Před smazáním si můžete data bezplatně stáhnout
    v Nastavení → Data a soukromí (JSON, nebo ZIP s CSV).“;
  - čl. 6 k větě „později se zbývající část období nevrací“ připojit „Tím nejsou dotčena vaše
    zákonná práva při vadném plnění digitální služby.“;
  - čl. 7 přenositelnost → „**na přenositelnost a vydání obsahu** – data a obsah, které jste do
    Služby vložili nebo v ní vytvořili (včetně poznámek), si můžete kdykoli bezplatně stáhnout
    v běžně používaném strojově čitelném formátu (JSON, CSV), i po zrušení placeného
    předplatného a po odstoupení od smlouvy.“;
  - text o skriptu Google už opraven (v0.3); po ověření odstranit `[[PRÁVNÍK]]` (posouzení Z1).

---

## Fáze D – opravy v samotných podkladech

Soubory: `docs/compliance/2026-12-07-posouzeni/*.md`, `docs/legal/poznamky-pro-pravnika.md`.

- **D1. Posouzení P5 (telefon):** „bez telefonu obhajitelné (C-649/17)“ → telefon je podle
  dnešního čl. 6 odst. 1 písm. c) povinný; Amazon se týkal staršího znění.
- **D2. Posouzení P7:** popis zpoždění jako vlastnosti služby nestačí proti objektivním
  požadavkům (čl. 8 odst. 1); jinak než souhlasem podle čl. 8 odst. 5 se od nich odchýlit
  nelze. Opravit podle B7.
- **D3. „Čl. 11a / § 1830a platí od 1. 1. 2027“** (posouzení oddíl 1, návrh B3, poznámky B):
  doplnit, že jde o český termín a že směrnice povinnost obsahuje už nyní; platby nezapínat
  bez tlačítka (B6). Nadpis „platí od 1. 1. 2027“ v návrhu B3 vypustit.
- **D4. Rozpor o tlačítku:** posouzení píše „v aplikaci připravené (texty v `cs.js`)“,
  poznámky „aplikace ho zatím nemá“. Ověřit v kódu a sjednotit.
- **D5. Návrh A1:** u změny ceny a podmínek neodkazovat na čl. 19 směrnice 2019/770 (týká se
  jen změny služby); ponechat 93/13.
- **D6. Drobnosti v posouzení:** „OZ § 2389a platné od 2023“ – směrnice 2019/770 se použije
  od 1. 1. 2022 (čl. 24); „pokyn č. 4“ – v příloze I A směrnice je to bod 3 (české číslování
  NV může být jiné, ověřit). Přepočítat příklad 1,67 EUR podle A5 v návrhu A3/A4
  a v poznámkách bod 34.

---

## Fáze E – ověření

1. **Stripe test režim (Managed Payments):** vytvořit předplatné, zavolat vrácení **bez
   `amount`** (od 2026-12-08 plné vrácení; dřívější částečné s `amount` se neprovádí) a
   ověřit: (a) vrátí se celá zaplacená částka včetně daně, kterou Managed
   Payments do vrácení zahrnuje, (b) dopad na doklad/účtenku, (c) idempotenci při
   opakování. Do ověření **nezapínat** `PORTFYL_BILLING_ENABLED`.
2. Ověřit pořadí: potvrzovací e-mail (A4) odejde dřív, než se aktivují placené funkce.
3. Ověřit tlačítko pro odstoupení end-to-end (B6): dostupnost po celou lhůtu, potvrzení
   s datem a časem.
4. U Link ověřit, jak podpora řeší žádosti o vrácení po 14 dnech (§3.3 Service Terms).
5. Backend: `python -m pytest tests/ -v` a `tests/postgres/`; frontend `npm test`,
   `npm run test:cloud`, `npm run build`, `npm run build:cloud`;
   `python scripts/build_obsidian_architecture.py --verify`.
6. Právník: výsledné texty CS+EN, otevřené body v `poznamky-pro-pravnika.md` (34–37) a body
   mimo rozsah kontroly (OZ, 93/13, DSA, Data Act, MAR).

## Pořadí a souběžná práce

- **Vlna 1 (souběžně, disjunktní soubory):**
  - task T (texty): A1, A2, A3, B4, B5, B7–B13, B17–B19, C1–C8 – jen `docs/legal/*`;
  - task D (podklady): D1–D6 – jen `docs/compliance/*`, `poznamky-pro-pravnika.md`
    (poznámky sdílí s A5 bod 5 → A5 bod 5 až ve vlně 2);
  - task F (frontend ceník): B16, políčko z A5, info o tlačítku z B6 – `Pricing.jsx`, i18n.
- **Vlna 2 (hotspot billing, jeden task):** A4 + A5 kód + B15 – `backend/billing*`,
  `stripe_client.py`, `account_deletion.py`, `routers/billing.py`, `backend/emails/`.
- **Vlna 3:** B6 kód (tlačítko, sdílí `backend/emails/` a billing), B2 (export, Data Act),
  B1 (DSA e-mail), B3 (analytici).
- **Vlna 4:** Fáze E.

## Otevřená rizika

- **Stripe Managed Payments a vrácení**: od 2026-12-08 se refund posílá bez `amount`
  (plné vrácení); zda vrátí i daň a co ukáže účtenka Link, je nepotvrzeno (Fáze E bod 1).
- **Spor u banky** není omezen našimi podmínkami; pomáhá čl. 5.6 a upozornění při smazání.
- **Data Act** se na spotřebitelský tracker nemusí vztahovat; čl. 8.6 je preventivní.
- **Hodnocení analytiků** (MAR, 2016/958): nutné rozhodnutí vlastníka.
- **„Celkový rozsah smlouvy“** (historické, týkalo se varianty A) u předplatného na dobu neurčitou (čl. 14 odst. 3): jmenovatel
  = zaplacené měsíční období je rozumný, ale nepotvrzený (advokát, C-234/25).
- **Rozsah kontroly:** jen směrnice 2011/83 a 2019/770; ostatní předpisy neověřeny proti textu.

## Stav 2026-12-13 (audit fází A a B)

Audit kódu proti plánu (Claude, 2026-12-13; větev `worktree-agent-a4abbe19833e205c8`, commit
`710c124`; report `docs/compliance/2026-12-07-posouzeni/2026-12-13-stav-A-B.md`): kód a texty fází
A a B jsou na `main` hotové (A2, A4, A5, B1, B2, B6, B8 až B12, B14, B15, B16, B18, B19). Nově doplněno
(zatím na větvi, nesloučeno): věta o zpoždění tržních dat na ceníku (B7) a varování při zablokování
placícího účtu v `manage_beta.py` (B18). Žádná položka nevyžaduje migraci. **Fáze A i B zůstávají
`in-progress`, protože zbytek čeká na majitele nebo advokáta, ne na kód:**
- A1 / B17: telefonní číslo a identita a adresa Link (`[[DOPLNIT]]`); u telefonu rozhodnout, zda stačí
  hlasová schránka.
- B3: widget Hodnocení analytiků bez zdroje a data (ponechat se zdrojem a datem, nebo skrýt v cloudu).
- B13: zda změna tarifu zakládá novou lhůtu pro odstoupení (kód počítá od vzniku předplatného).
- B5: `[[OVĚŘIT: název tarifu Neon]]`.
- A4 / A5: advokát (otázka 38, rozsah potvrzení smlouvy) a snímek účtenky Link (CHECK 2.5).
- Pět rozporů mezi texty a aplikací (čl. 13.2, čl. 2.3, čl. 6.6, telefon, čl. 8.6): rozhodnutí
  zapsat podle `CHECK.md` 5.6.
Fáze E (ověření ve Stripe test režimu) je rozdělaná: 2026-12-13 prošly 2.1, 2.2, 2.6, 3.3 (částečně),
3.4, 4.2, 4.3, 8.3, 8.5 až 8.7; odstoupení a refundy (3.1, 3.2, 3.5 až 3.8, 8.4) blokuje chybějící oprávnění
Refunds u Stripe klíče (`CHECK.md` 1.2). Texty podmínek se neměnily.

## Stav 2026-12-16 (zbytek kódu fází A a B)

Druhý průchod kódem proti plánu (Claude, 2026-12-16, větev `worktree-agent-ace69dffb1a6dc8dd`).
Žádná migrace, `EXPECTED_ALEMBIC_HEAD` beze změny.

- **B3 (hodnocení analytiků): kód hotový pro variantu „ponechat se zdrojem a datem“.**
  `GET /market/fundamentals` vrací `analyst.source` a `analyst.as_of` (den načtení dat; odpověď je
  v cache nejvýš hodinu a Yahoo datum zveřejnění nedává), detail akcie ukazuje pod kartami
  Hodnocení analytiků a Cílové ceny poznámku, že jde o názory třetích stran a ne o doporučení
  Portfylu (8 jazykových katalogů, testy `StockDetail.valuation.test.jsx`, `test_market.py`).
  Rozpor č. 2 z auditu 2026-12-13 tím mizí; rozhodnutí vlastníka (ponechat, nebo skrýt)
  zůstává v `needs_user`. Ruční kontrola: `CHECK.md` 4.8.
- **Ověřeno jako hotové beze změny kódu:** A4 (e-mail `subscription_confirmed` před aktivací
  tarifu, 8 jazyků), A5 a B14 (plná náhrada, políčko, okamžik odeslání), B1, B2 (export), B6, B15,
  B16, B18. Zbývající otevřené body fází A a B nejsou kód, ale rozhodnutí nebo podklad od vlastníka
  či advokáta:
  - A1 / B17: telefonní číslo a identita a adresa Link (`[[DOPLNIT]]`). Až číslo bude, doplnit ho i
    do e-mailu `subscription_confirmed` (adresa prodávajícího je v `backend/emails/catalog.py` a
    v 8 souborech `locales/`, i v řádku „To:“ vzorového formuláře); do té doby zůstává e-mail bez
    telefonu, protože do zákaznického e-mailu nepatří značka.
  - A3: text čl. 13.2 slibuje „poznámky k verzi“, stránka Co je nového byla odstraněna (text
    mění jen advokát, nebo rozhodnutí vlastníka vrátit poznámky).
  - B2: čl. 8.6 slibuje smazání dat 30 dní po skončení smlouvy, kód nic takového nedělá. Automatické
    mazání by bylo nový job a pravděpodobně migrace (datum skončení smlouvy), proto zde **není
    založeno**: rozhodnout, zda mazat automaticky (jiný wave, vlastník migrací), nebo text upravit.
  - B13: zda změna tarifu zakládá novou lhůtu pro odstoupení (kód počítá od vzniku předplatného).
  - B5: `[[OVĚŘIT: název tarifu Neon]]`.
  - `LEGAL_TERMS_VERSION` zvednout až při zveřejnění v0.3 (CHECK 5.4).
- **Známá mezera, nezaložená:** smazání pracovního prostoru nebo odstoupení vrací jen **jednu**
  objednávku (živou, nebo nejnovější odstoupitelnou). Zákazník se dvěma zaplacenými, dosud
  neodstoupenými objednávkami uvnitř 14 dnů (dřív skončené předplatné a nová objednávka) dostane
  zpět jen novější. Oprava (`find_withdrawable_order` a `_refund_subscription_payments` pro více
  objednávek) sahá do stavového automatu vrácení peněz a nejde ji bez Stripe test režimu ověřit
  (Fáze E, CHECK 3.7 a 3.8), proto je to odloženo na Fázi E.
- Fáze A i B zůstávají `in-progress`: zbytek čeká na majitele, advokáta a Fázi E, ne na kód.

## Related

- Architecture: [[Portfyl]] · [[Billing and Stripe]] · [[Account deletion and data lifecycle]]
- Docs: [[legal/podminky-uzivani-cs]] · [[legal/poznamky-pro-pravnika]] · [[compliance/2026-12-07-posouzeni/2026-12-07-navrhy-zneni-podminek]]
