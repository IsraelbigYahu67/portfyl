# Portfyl private beta proxy

This Worker is the origin adapter for the whole-hostname Cloudflare Access
application on `app.portfyl.com`. Access makes the admission decision before
the Worker proxies an allowed request to Cloud Run.

Since 2026-10-16 it also serves the public apex `portfyl.com/*` (marketing
home and demo) from the same Cloud Run service. Only requests for
`app.portfyl.com` get `X-Portfyl-Edge-Token`; apex requests are proxied
without it, so the backend rejects any apex `/api` call with
`403 untrusted_edge`. The path-scoped Access application on `portfyl.com`
still gates the tracker paths there. The same host rule applies to `X-Portfyl-Country` (the visitor's country from
`request.cf.country`, two letters only): it is set for `app.portfyl.com` and
any client-sent copy is deleted on every hostname. Roll back the apex by removing the
`portfyl.com/*` route and redeploying.

`PORTFYL_EDGE_TOKEN` is a Wrangler secret. Never add its value to this
directory, the Wrangler configuration, or Git. Set or rotate it separately:

```powershell
Set-Location deploy/cloudflare
npm ci
npx wrangler secret put PORTFYL_EDGE_TOKEN
npm run deploy
```

Run `npm run check` before deploying. The configuration keeps `workers.dev`
and preview URLs disabled so the Worker cannot become a second public entry
point. The production route is fail closed in Cloudflare.

## Outage page

When the origin fetch throws or Cloud Run answers `5xx`, page loads (GET/HEAD
that accept HTML, outside `/api`, `/health`, `/assets`) get the bundled
`frontend/public/errors/outage.html` as a `503`; everything else keeps its
status. The logic is in `proxy.js`, the entry imports the page from its single
source file. `npm test` runs `proxy.test.mjs` offline, and `npm run check`
runs it before the dry run. See "Outage page" in `deploy/cloudrun.md`.
