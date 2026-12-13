---
plan_format: 1
title: "Portfyl: autonomní pracovní den 2026-12-13 (Stripe test režim, produkční kontroly, dokončení rozdělaných plánů)"
status: in-progress
created: 2026-12-13
approved: 2026-12-13
updated: 2026-12-13
phases:
  - name: "F0 Příprava prostředí (Docker, testovací PostgreSQL, gcloud prod konfigurace)"
    status: done
  - name: "F1 Úklid stavu plánů a starých worktree"
    status: done
  - name: "F2 Stripe test režim: CHECK.md oddíly 1, 2, 3, 8 (a 4.2, 4.3)"
    status: done
  - name: "F3 Produkční kontroly jen ke čtení (7.5, 12.3, příloha A, W3, hlavičky)"
    status: done
  - name: "F4 Kódové úkoly přes Sonnet agenty (W8 T10, combined view T9, právní aktualizace 2 kód)"
    status: done
  - name: "F5 Integrace, plné testy, push"
    status: in-progress
  - name: "F6 Zápis výsledků (CHECK.md, plány, paměť) a závěrečná zpráva"
    status: in-progress
needs_user:
  - "Stripe: v Dashboardu (sandbox i před spuštěním ostrý klíč) doplnit oprávnění restricted klíče: Customers W, Checkout Sessions W, Customer portal W, Subscriptions W, Subscription schedules W, Invoices R, Invoice payments R, Refunds W (CHECK.md 1.2); pak zopakovat 3.1, 3.2, 3.5 až 3.8 a 8.4, které blokuje 403 u refundů."
  - "Cloud Monitoring: vytvořit 2 chybějící alert politiky z deploy/monitoring-policies.json (billing sync quarantined, Stripe webhook rejected), CHECK.md 7.5."
  - "Sentry: založit projekt a nastavit SENTRY_DSN na Cloud Run (CHECK.md 6.4); v produkci teď chyby backendu nikdo nevidí."
  - "Rozhodnutí 8.2: Stripe pozastavení plateb (pause_collection) nechává předplatné aktivní a placený tarif; buď to přijmout, nebo nechat doplnit obsluhu v billing_sync (CHECK.md 8.2)."
  - "Rozhodnutí 12.3: 2 řádky broker_connections.last_error 'Instance %' v produkci nechat vyčistit uživatelům, nebo jednorázově vynulovat (zápis do produkce jen s tvým souhlasem, CHECK.md 12.3)."
  - "Rozhodnout 5 rozporů mezi podmínkami a aplikací (čl. 13.2 poznámky k verzi, čl. 2.3 zdroj a datum hodnocení analytiků, čl. 6.6 nová lhůta při změně tarifu, telefon a hlasová schránka, čl. 8.6 mazání dat po 30 dnech), CHECK.md 5.6."
  - "Stripe sandbox webhook endpoint https://app.portfyl.com/api/billing/webhook dostává 503, dokud jsou platby vypnuté, a Stripe ho časem vypne: do spuštění ho vypnout, nebo před zapnutím plateb zkontrolovat, že je Enabled (CHECK.md 6.5)."
  - "E-maily s nastaveným Brevo: lokálně neověřené potvrzení smlouvy (2.3, 2.4), dunning a 3-D Secure (8.1), zablokování účtu (4.1) a odstoupení; ve schránce testovací adresy potvrdit, že přišly a jak vypadají."
  - "F5: nasazení do produkce (build a deploy bez migrace) jen pokud ho automatická kontrola příkazů nepustí; pak ho majitel spustí jedním příkazem, který Claude připraví (po nasazení projít CHECK.md 6.6, 12.1 a 12.2)."
---
# Portfyl: autonomní pracovní den 2026-12-13

Majitel je pryč a dal volnou ruku (prohlížeč v Claude Desktop, gcloud, Cloudflare).
Cíl: udělat co nejvíc z toho, co blokuje spuštění, bez nevratných kroků.

**Hranice (platí pro celý plán):**
- Žádná migrace na produkční Neon, žádné mazání produkčních dat, žádná změna DNS,
  žádné utrácení peněz, žádná rotace tajných klíčů.
- Stripe jen v sandboxu „Portfyl sandbox“ (test režim, testovací karty).
- Lokální backend jen proti jednorázové testovací databázi (název obsahuje `test`).
- Neuložené cizí změny v `main` (SEO koncepty, `docs/legal/eu-law/`, `graph.json`,
  hub „Portfolio analytics“) patří jiné session: nesahat, necommitovat.
- Agenti (Sonnet) pracují v izolovaných worktree, krok 0 vždy `git merge --ff-only main`.
  `CHECK.md` a plány upravuje jen integrátor (tato session).

## F0 Příprava prostředí
1. Spustit Docker Desktop, zvednout `deploy/docker-compose.postgres-test.yml`.
2. Ověřit gcloud konfiguraci `newgcp` (projekt `portfyl-prod-f6shqb`) jen čtením
   (`gcloud run services describe portfyl`), aktivní konfiguraci nepřepínat trvale.
3. Ověřit Stripe CLI (sandbox) a co potřebuje backend (`STRIPE_SECRET_KEY`, ceny).

## F1 Úklid stavu
1. Plány, jejichž kód je hotový, ale hlavička to nevěděla: W6 billing frontend
   (191 a 134 jsou v `24f2629`), další podle auditu. Stav fází opravit, `plans check`.
2. Worktree sloučených větví (`integ/w4`, `feat/w4-*`, `seo/meta-lengths`): před
   `git worktree remove` odstranit junction `node_modules` (`rmdir`), větve ponechat.

## F2 Stripe test režim (CHECK.md 1, 2, 3, 8)
1. 1.1: produkty a ceny v sandboxu (Stripe CLI), lokální cloud edice s
   `PORTFYL_BILLING_ENABLED=1`, `stripe listen` na webhook, Vite v režimu cloud.
2. Testovací účet na localhost, objednávka testovací kartou, pak položky 2.x, 3.x
   (odstoupení, refund), 8.x (dunning `4000 0000 0000 0341`, SCA `4000 0027 6000 3184`,
   pozastavení, důvod zrušení, banner, ceník, downgrade), 4.2 a 4.3 (export).
3. Každý výsledek zapsat do řádku **Stav** (datum, Claude, co přesně vyšlo).
   Co nejde ověřit bez schránky nebo ostrého účtu, zapsat jako ČÁSTEČNĚ s důvodem.

## F3 Produkční kontroly jen ke čtení
1. 7.5: nálezy denní kontroly součtů (logy jobu, alert policies).
2. 12.3: `broker_connections.last_error` (read-only SQL).
3. Code review příloha A: NaN/Inf v produkci (read-only SQL); 0 řádků odblokuje C1.
4. W3: Sentry DSN v Cloud Run, deletion protection a PITR na Neonu (co jde vidět),
   bezpečnostní hlavičky `curl -I https://portfyl.com/`, alert policies z quick-wins.

## F4 Kódové úkoly (Sonnet agenti, paralelně, disjunktní soubory)
1. W8 Task 10: ověření, architektura, report (bez nových funkcí).
2. Combined view Task 9: dokumentace a článek nápovědy.
3. Právní aktualizace 2, fáze A a B: audit, co zbývá v kódu; udělat jen body, které
   nečekají na advokáta nebo rozhodnutí majitele. Texty podmínek neměnit.

## F5 Integrace
1. Sloučit větve agentů, `python scripts/build_obsidian_architecture.py`.
2. Backend rychlá sada, PostgreSQL sada, `npm test`, `npm run test:cloud`,
   `npm run build`, `npm run build:cloud`.
3. Commit, push na `main`. Nasazení bez migrace podle `deploy/cloudrun.md`
   „Routine redeploy“, pokud to kontrola příkazů dovolí; jinak připravit příkaz.

## F6 Zápis a zpráva
`CHECK.md` (Stav), dotčené plány, paměť, aktualizace handoff plánu
`2026-12-10-portfyl-handoff-co-zbyva-ty`, závěrečná zpráva česky.

## Related

- Hub: [[Portfyl]] · [[Billing and Stripe]] · [[Deploy and operations]]
- Předchozí předávka: [[2026-12-10-portfyl-handoff-co-zbyva-ty]]

## Stav k 2026-12-13 ~13:00 (předávka do terminálu)

**Hotovo (ověřeno):** W8 T10 (větev `worktree-agent-a130fbd3ab9a0fba2`, commit `47fa663`, jen report),
combined view T9 (nic ke změně; sloučený pohled ověřen lokálně se 2 portfolii, součty sedí),
právní aktualizace 2 A/B (větev `worktree-agent-a4abbe19833e205c8`, `710c124`: B7 věta o zpoždění dat na ceníku,
B18 varování při revoke; report `docs/compliance/2026-12-07-posouzeni/2026-12-13-stav-A-B.md`, 5 rozporů text vs. aplikace),
oprava 500 u souhrnu portfolia s 1 tickerem (větev `fix/single-ticker-closes`, `47a82b3`, worktree `../portfyl-fix-closes`, ověřeno i proti živému Yahoo),
plán W6 označen done.

**Rozpracováno:** Sonnet agent opravuje `manage_beta.py revoke` (pád na Firebase před odesláním DSA odůvodnění),
worktree `.claude/worktrees/agent-ae9d98eaf2c9af0f9` (pokud se session ukončí, zkontrolovat, zda je tam commit; jinak zadat znovu).

**Stripe test lokálně (sandbox) – výsledky pro CHECK.md:** 1.1 OK; 2.1 OK (políčko nezaškrtnuté, tlačítka disabled, text plná náhrada);
2.2 OK tlačítko „Zaplatit a předplatit“, snímky `docs/compliance/2026-12-13-stripe-test/`; 2.3 ČÁSTEČNĚ (audit `contract_confirmation.failed`
lokálně bez Brevo, předplatné se přesto aktivovalo = 2.4 první polovina OK); 2.6 OK (faktura 5,99 EUR, 13.12.→13.1., 31 dní);
3.1/3.2/3.6–3.8/8.4 BLOKOVÁNO: klíč `portfyl-stripe-secret-key-sandbox` (= produkční STRIPE_SECRET_KEY) je restricted bez Refunds
(GET /v1/refunds 403 `more_permissions_required`); aplikace správně vrátí 503 `subscription_refund_failed` a nic nezmění.
Potřebná oprávnění: Customers W, Checkout Sessions W, Customer portal W, Subscriptions W, Subscription schedules W, Invoices R,
Invoice payments R, Refunds W. 3.3 OK (tlačítko vidět po zrušení ke konci období i po okamžitém zrušení); 3.4 OK (DB posun created_at;
test clock nepomůže, okno měří serverový čas); 4.1 ČÁSTEČNĚ (bug výše; bez --reason odmítne OK; revoke vyžaduje řádek beta_invites);
4.2 OK; 4.3 OK; 8.1 ČÁSTEČNĚ (past_due + grace 14 dní, po zaplacení zpět; e-mail neověřen bez Brevo); 8.2 NEODPOVÍDÁ: pause_collection
nechá status active a placený tarif (rozhodnutí majitele); 8.3 OK (audit jen kód + has_comment, komentář ve Stripe); 8.5 OK (banner
desktop i 375 px, křížek jen sessionStorage, portál 200); 8.6 OK; 8.7 OK (Používáno 2, povoleno 1, jen ke čtení 1).
Lhůta odstoupení 28.12. je správně (27.12. neděle → pondělí).

**Produkce (read-only):** 12.3 = 2 řádky `Instance %` v broker_connections (rozhodnutí majitele o vynulování); příloha A NaN/Inf = 0
(odblokuje C1); alembic 0036; hlavičky OK; chybí 2 alert politiky (billing sync quarantined, Stripe webhook rejected); SENTRY_DSN
nenastaven; 9 Scheduler jobů OK; sandbox webhook endpoint na app.portfyl.com dostává 503 (billing off) – Stripe ho časem vypne;
404 na `/jak-stahnout-export-trading-212/`.

**Zbývá (pro Sonnet agenty):** F5 integrace (sloučit 4 větve do main, architektura, rychlá + PostgreSQL sada, npm test/test:cloud/
build/build:cloud, commit, push), zápis výsledků do CHECK.md (Stav u položek výše, opravit 8.2 a 8.4 text „minus poměrná část“),
needs_user: oprávnění Stripe klíče, 2 alert politiky, Sentry, rozhodnutí 8.2 a 12.3, 5 rozporů z právního reportu. Úklid: worktree
`../portfyl-stripe-test` (wip edge token, nikdy nemergovat), docker DB `portfyl_stripe_test`.

## Stav k 2026-12-13 (večer, zápis do CHECK.md a plánů)

Fáze F0, F1, F3 a F4 jsou hotové. F2 je hotová s tím, že část kontrol je blokovaná mimo kód: refundy
(3.1, 3.2, 3.5 až 3.8, 8.4) chybějícím oprávněním Stripe klíče, e-maily chybějícím Brevo lokálně, 8.2
rozhodnutím majitele. F5 (integrace, plné testy, push) a F6 (tento zápis) jsou rozpracované. Výsledky jsou
zapsané v `CHECK.md` (řádky Stav u 1.1, 2.1 až 2.4, 2.6, 3.1 až 3.8, 4.1 až 4.3, 7.5, 8.1 až 8.7, 12.3) a nové
položky 1.2, 4.5, 4.6, 5.6, 6.4, 6.5, 6.6 a oddíl 13. Plány uzavřené nebo upravené dnes: W8 (done), combined view
(done), právní aktualizace 2 (in-progress, čeká na majitele a advokáta), handoff 2026-12-10 (poznámka),
code review fixes (příloha A čistá, C1 odblokované). Odškrtnuté dnes: 2.2, 2.6, 3.4, 4.2, 4.3, 8.3, 8.6, 8.7.
