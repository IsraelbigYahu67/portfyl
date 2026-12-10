---
plan_format: 1
title: "Portfyl W9: SEO a okraj sítě (skutečná 404, immutable assets, JSON-LD, Cloudflare)"
status: in-progress
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
phases:
  - name: "Kód: skutečná HTTP 404 a immutable /assets (položka 173, část v kódu)"
    status: done
  - name: "Ověření: JSON-LD Offer se nevydává (položka 175)"
    status: done
  - name: "Cloudflare: HTTP na HTTPS, www přesměrování, veřejné /pricing (položky 173, 177)"
    status: todo
needs_user:
  - "Cloudflare (položka 173): zapnout Always Use HTTPS a přesměrovat www.portfyl.com na https://portfyl.com (kroky níže v sekci Cloudflare). Claude do Cloudflare nesahá."
  - "Cloudflare (položka 177): až budou platby zapnuté nebo se má /pricing zveřejnit, odebrat destinaci portfyl.com/pricing z Access aplikace Portfyl testing (postup v deploy/cloudrun.md, sekce Public /pricing on portfyl.com)."
  - "Po nasazení spustit kontroly z CHECK.md (curl: stavový kód 404 a hlavička immutable; přesměrování HTTP a www). Položky do CHECK.md zapisuje hlavní relace."
---
# Portfyl W9: SEO a okraj sítě

Zdroj: roadmapa [[2026-12-03-portfyl-vibe-gaps-roadmap]], sekce W9; SEO plán
[[2026-11-09-portfyl-seo]]. Hub: [[Portfyl]].

## Co se zjistilo při přípravě

Kódová část položky 173 a cache pro `/assets` už v repozitáři **jsou** (commity
`391ad18` a `7266bdc`), tahle vlna je jen ověřila a doplnila testem:

- `backend/spa_serving.py` `is_unknown_app_path` + `resolve`: cesta, kterou
  aplikace neobsluhuje (není v `dist/app-routes.json`, které píše build z
  `frontend/src/routes/appPaths.js`), dostane aplikační shell s HTTP **404**,
  `noindex` a `Cache-Control: no-cache`. Prerenderované stránky, skutečné
  soubory, přesměrování a přihlášené cesty aplikace mají dál 200 / 301.
  Bez `app-routes.json` (dev, starý build) zůstává všude 200.
- `ImmutableStaticFiles` (připojeno v `backend/main.py` na `/assets`): 200 a 304
  dostanou `Cache-Control: public, max-age=31536000, immutable`; 404 pro
  zastaralý hash ne. `index.html`, prerender a ostatní soubory zůstávají
  `no-cache`.
- Test `test_an_unknown_path_is_a_404_for_head_too_and_never_immutable`
  v `backend/tests/test_spa_seo.py` přidává HEAD a kontrolu, že 404 není
  immutable (přes `/assets` mount i SPA fallback).

## Položka 175: JSON-LD Offer

Ověřeno čtením kódu a testů: `frontend/src/seo/publicPages.js` `structuredData`
nikdy nevydává `offers` (Organization, WebSite, SoftwareApplication bez
`offers`, Article bez `offers`); `publicPages.test.js` to hlídá
(`not.toHaveProperty("offers")`). Vydávání není vázané na
`PORTFYL_BILLING_ENABLED`, takže při vypnutých platbách se Offer nevydá
vůbec. **Nestavět** Offer, dokud nejsou platby zapnuté a `/pricing` veřejné
(a v `publicPages.js`); pak přidat `offers` s cenami EUR 5.99 / 9.99 a upravit
test.

## Cloudflare (jen ruční práce majitele)

### 173a: HTTP na HTTPS

1. Cloudflare dashboard, zóna `portfyl.com`, SSL/TLS, Edge Certificates.
2. Zapnout **Always Use HTTPS**.
3. Volitelně zapnout **HSTS** až po ověření, že HTTPS běží všude (HSTS se
   špatně vrací zpět).

### 173b: www na apex

1. DNS: musí existovat záznam `www` typu CNAME na `portfyl.com` s oranžovým
   obláčkem (Proxied); bez proxy by pravidlo nezasáhlo.
2. Rules, Redirect Rules, Create rule, název `www to apex`.
3. Když: Hostname equals `www.portfyl.com`.
4. Pak: Dynamic, výraz `concat("https://portfyl.com", http.request.uri.path)`,
   stavový kód 301, zapnout **Preserve query string**.
5. Uložit a nasadit.

### 177: /pricing bez Access

Až budou platby zapnuté nebo se má `/pricing` zveřejnit: postup krok za krokem
je v `deploy/cloudrun.md`, sekce "Public /pricing on portfyl.com" (uložit
aplikaci, odebrat jen destinaci `portfyl.com/pricing`, ověřit anonymně curlem,
případně vrátit zpět). Nepřidávat wildcard.

## Ověření po nasazení (curl)

```
curl -sI http://portfyl.com/           # 301 na https://portfyl.com/
curl -sI https://www.portfyl.com/x?a=1 # 301 na https://portfyl.com/x?a=1
curl -sI https://portfyl.com/neexistuje-xyz   # HTTP 404 a x-robots-tag: noindex, nofollow
curl -sI https://portfyl.com/assets/<hashovaný soubor>  # cache-control: public, max-age=31536000, immutable
curl -sI https://portfyl.com/          # cache-control NEobsahuje immutable
```

Hashovaný název souboru je v `view-source:https://portfyl.com/`.
