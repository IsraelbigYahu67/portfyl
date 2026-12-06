# Portfyl press fact sheet

Single source of facts for directory listings, "best portfolio tracker"
outreach notes and journalists (growth plan workstream G8,
`docs/superpowers/plans/2026-11-28-portfyl-growth-channels.md`, on branch
`feat/growth-channels-wave3` until it is merged). Every listing copies from
this file. Last checked against the code on **2026-11-30**.

How to read it: everything below is taken from the repo, with the source named.
`[owner to fill in]` means the repo does not say. Lines marked **update when
live** change when payments or sign-up open. Nothing here is a user count, a
press quote or a claim about an integration the code does not have.

**Keep in sync (rule).** When pricing, the trial, the broker list or the
product status changes, update this file **and** every listing in the
directory table below in the same working session, and change the "Last
checked" date above. Sources of truth in code: `frontend/src/lib/planPrices.js`,
`backend/billing_config.py`, `backend/plans.py`,
`frontend/src/lib/onboardingBrokers.js`, `frontend/src/pages/welcomeCopy.js`.

## 1. Name and one-liners

| | |
|---|---|
| Name | **Portfyl** (formerly "Snowball Analytics" internally; never use the old name in listings) |
| Website | https://portfyl.com (landing in three languages: `/` Czech, `/en/` English, `/de/` German) |
| Category | Portfolio tracker / portfolio analytics for stocks and ETFs (schema.org `FinanceApplication`, web app) |
| Languages of the site | Czech, English, German on the public landing; the app has eight translations plus the English source (`frontend/src/i18n/messages/`); the translations are not native-reviewed, so name only the three landing languages in listings |

One-line description (the product tagline in `welcomeCopy.js` `footer.tagline`,
the landing headline in `heading`):

- **Czech:** Přehled investičního portfolia pro akcie a ETF. (Headline: Všechny akcie a ETF v jednom přehledu.)
- **English:** Portfolio overview for stocks and ETFs. (Headline: All your stocks and ETFs in one view.)
- **German:** Portfolio-Übersicht für Aktien und ETFs. (Headline: Alle Aktien und ETFs in einer Übersicht.)

Search-snippet length (about 150 characters, from `frontend/src/seo/publicPages.js`
`DESCRIPTIONS`):

- **cs:** Portfyl je přehled investičního portfolia: výkonnost, rozložení a dividendy akcií a ETF na jednom místě. Import z Trading 212 i CSV. Vyzkoušejte interaktivní ukázky.
- **en:** Portfyl shows your stock and ETF portfolio: performance, allocation and dividends in one clear view. Import from Trading 212 or CSV. Try the interactive examples.
- **de:** Portfyl zeigt dein Aktien- und ETF-Portfolio: Performance, Aufteilung und Dividenden. Import aus Trading 212 oder CSV. Probiere die interaktiven Beispiele aus.

## 2. Descriptions (English)

**Short (about 30 words).** Portfyl reads the trades from your broker and
calculates performance, allocation and dividends for your whole stock and ETF
portfolio, so you can drop the spreadsheets. It only reads data: it cannot
trade or move money.

**Long.** Portfyl is a web app that gives a self-directed investor one clear
view of a stock and ETF portfolio. You connect a broker with an API key or
upload the export file from the broker's website. Before anything is saved,
Portfyl shows a preview of what will be added and marks trades that are already
in the portfolio; an import can be undone within 24 hours. From the imported
ledger it calculates performance (including against indexes such as the S&P
500, NASDAQ 100 and STOXX 50), allocation by position, sector and currency,
dividends month by month (shown net, after withholding tax at source), and a
detail page for each stock. Several portfolios can sit side by side and be shown
in one currency of your choice. Portfyl only reads broker data; it cannot place
trades or move money. Broker keys are stored encrypted, a portfolio is visible
only to its owner, and the account and its data can be deleted at any time.
Portfyl is not investment advice. (Sources: `welcomeCopy.js` features, steps and
`dataFacts`; `backend/secrets_crypto.py`; account deletion in `CLAUDE.md`.)

**Who it is for.** Self-directed retail investors in Europe, mainly Czech,
German and other EU users, who hold stocks and ETFs at Trading 212, Interactive
Brokers (IBKR), eToro, Degiro or XTB and want one overview. Home market is the
Czech Republic (support address and legal terms are Czech-operator based, see
`docs/legal/`). Display currencies are not limited to CZK.

**Status.** Closed beta. The landing says "Closed beta. The feature examples are
open to everyone." and offers interactive examples on made-up numbers with no
sign-up. Sign-up is invite-only unless `VITE_PUBLIC_SIGNUP` is built in; the
tracker host is behind Cloudflare Access (`docs/operations/private-beta-access.md`).
**Update when live** (public sign-up opened, date).

## 3. Pricing

Source: `frontend/src/lib/planPrices.js`, `backend/billing_config.py`
(`MONTHLY_PRICE_CENTS`), `backend/plans.py`, `deploy/cloudrun.md` Stripe catalog.
Monthly billing only, in EUR, **VAT included**, cancel any time. No annual plan.

| Plan | Price | Limits and features (from `backend/plans.py` and the landing) |
|---|---|---|
| Free | EUR 0 | 1 portfolio, unlimited positions and transactions, 3 alerts, file imports, 1 watchlist (15 symbols); no broker API connections |
| Investor | **EUR 5.99 / month** | 5 portfolios, 2 broker connections, complete analytics, broker sync once a day, 20 alerts |
| Pro | **EUR 9.99 / month** | 15 portfolios, 5 broker connections, custom benchmark indexes, broker sync every 6 hours, 100 alerts |

- **Trial:** every new account gets **10 days of the Pro plan free, no payment
  card** (`backend/trials.py`, `PORTFYL_TRIAL_DAYS`, default 10). After the
  trial the account becomes Free; data stays, and what is over the Free limit
  becomes read-only.
- Paid plans are sold through Stripe Managed Payments (Stripe, under the Link
  brand, is the merchant of record: VAT, receipts, refunds). A 14-day
  withdrawal rule applies (`WITHDRAWAL_DAYS` in `backend/billing_config.py`).
- **Payments are not switched on yet.** Billing stays off until
  `PORTFYL_BILLING_ENABLED=1` is deployed (`deploy/cloudrun.md`); until then
  plans are selectable only through a no-payment test switch. So today nobody
  can actually be charged.
  **Update when live:** state "payments on since [date]" here, and in each
  listing change "planned prices" to "prices". Until then listings must say the
  paid plans are planned, never that they can be bought.

## 4. Supported brokers (honest list)

Derived from `frontend/src/lib/onboardingBrokers.js` (`SUPPORTED_BROKERS`),
`backend/importers/formats/`, `backend/routers/broker.py`, `ibkr.py`, `etoro.py`.
API sync needs the Investor plan or higher (capability `broker_sync`); file
import is on every plan.

| Broker | API sync | File import | Notes |
|---|---|---|---|
| Trading 212 | Yes (API key and secret) | Yes, history CSV | A CSV import replaces the whole portfolio (it is the complete history); the API sync then continues from where the CSV ends |
| Interactive Brokers (IBKR) | Yes (Flex Web Service token) | Yes, Activity Flex Query as XML | Trades, dividends and cash |
| eToro | Yes (personal read key) | No | Only plain long, unleveraged stock, ETF and crypto positions (US-listed stocks/ETFs and crypto). CFDs, shorts and copy trading are counted, never imported. Needs Portfyl's own eToro app key on the server (`PORTFYL_ETORO_APP_KEY`); without it eToro connect answers "not configured" |
| Degiro | No | Yes, two CSV files (Transactions and Account Statement) | |
| XTB | No | Yes, xStation 5 cash operations as XLSX | |
| Any other broker | No | Own CSV in Portfyl's native format | `sample_portfolio.csv` at the repo root shows the format |

Not supported: Revolut, Robinhood, Coinbase, Webull, Trade Republic,
Freetrade, Moomoo, E*TRADE (`UNSUPPORTED_BROKERS`). **US-only brokers are not
supported**: Charles Schwab and Fidelity importers were removed on 2026-11-15
until US demand grows and real exports can be verified.

**Verification caveat (say it like this, do not over-claim).** All broker test
fixtures in the repo are synthetic, built from the brokers' published export
formats. Task 0 of the broker-integrations plan (collecting real exports) is
still open, and `CLAUDE.md` states this. The growth plan (§2 "Honest claims
only") therefore says importers that run on synthetic fixtures (Degiro, XTB,
eToro) must not be advertised until real exports are verified. The repo does
not record whether the Trading 212 and IBKR importers were checked against the
owner's real exports. **Owner to confirm per broker** before any listing names
it as "supported": Trading 212 `[owner to confirm]`, IBKR `[owner to confirm]`,
Degiro / XTB / eToro: not verified, name them in listings only as "import
available, verification with real exports in progress", or leave them out.
Note that the landing page itself currently lists all five brokers (see the
inconsistency list at the end).

Safe wording for listings until confirmed: "Imports your trades from Trading
212 and Interactive Brokers, plus other brokers via file or CSV import."

## 5. What the hosted (cloud) service does not include

Portfyl exists in two builds. The hosted service at portfyl.com (the "cloud
edition") deliberately does **not** include a tax report or a stock screener.
That is a product decision recorded in the growth and monetization plans
(`docs/superpowers/plans/2026-09-01-portfyl-saas-monetization.md` §2, §7, §12),
not a gap that is coming. The owner's private self-hosted build keeps a Tax
Report; the code enforces the boundary (`backend/edition.py`, capability class
`local_only`).

How to phrase this for outsiders: "Portfyl is a read-only overview of your
portfolio. It does not prepare tax returns, does not give investment advice and
does not trade for you." **Do not name Tax Report, Screener, Options or
Polymarket in any public listing or page**: the growth plan §2 forbids it for
the cloud edition.

## 6. Contact

| | |
|---|---|
| Support and general contact | support@portfyl.com (the address used in the legal pages, `docs/legal/`, the landing footer and `frontend/public/.well-known/security.txt`) |
| Founder / press contact name | `[owner to fill in]` |
| Founder direct e-mail or phone | `[owner to fill in]` |
| Operator (legal name, IČO, address) | `[owner to fill in]` (see the open items in `docs/seo/content-drafts/o-nas.md`; Firmy.cz needs these) |
| Founding year / short story | `[owner to fill in]` |
| Official profiles (LinkedIn, X, GitHub) | `[owner to fill in]` |

## 7. Assets

### Logos (exist in the repo)

| File | Use |
|---|---|
| `docs/brand/logo/portfyl-logo.svg` and `.png` (1380 x 420) | Wordmark for light backgrounds |
| `docs/brand/logo/portfyl-logo-dark.svg` and `.png` (1380 x 420) | Wordmark for dark backgrounds |
| `docs/brand/logo/portfyl-mark.svg` and `.png` (1540 x 1540) | Square mark, best for directory avatars |
| `frontend/public/logo.png` (256 x 256) | Small square logo (also the schema.org `logo`) |
| `frontend/public/portfyl-mark.svg`, `frontend/public/portfyl-mark.png` (256 x 256) | Site mark |
| `frontend/public/og/portfyl-cs.jpg`, `portfyl-en.jpg`, `portfyl-de.jpg` (1200 x 630) | Social preview images per language |

### Screenshots: TODO (not generated here)

Four screenshots with **synthetic data only**, English interface, taken from a
demo workspace on made-up numbers. Per growth plan §2, anything a stranger can
see shows **no prices, quotes or market values**: show percentages and weights,
not market data. Check each image before upload.

- [ ] 1. Portfolio performance over time against an index (percent view)
- [ ] 2. Allocation by position, sector and currency (weights)
- [ ] 3. Dividends month by month (net amounts from the synthetic ledger)
- [ ] 4. Import preview with duplicates marked (broker choice, then preview)

The allocation, dashboard and stock captures (`*-live-20260911.png`) were removed
from the repo on 2026-12-06 because they showed real tickers with live-quote
values. Only `frontend/public/landing/performance-live-20260911.png` remains (a
performance curve with no quote); the repo does not prove its data is synthetic,
so do not reuse it for press until the owner confirms (`[owner to confirm]`).

## 8. Directories and listings

All outbound links use the lowercase UTM convention of growth plan §5
(`utm_source` = directory name, `utm_medium=directory`, `utm_campaign=listing`).
Never put a user ID, e-mail or workspace ID in a UTM value. The landing records
`utm_source`, `utm_medium` and `utm_campaign` (`landing_viewed`).

| Directory | Why | `utm_source` | Link to submit | Status |
|---|---|---|---|---|
| AlternativeTo | List as an alternative to Sharesight, Snowball Analytics, Parqet and getquin | `alternativeto` | `https://portfyl.com/en/?utm_source=alternativeto&utm_medium=directory&utm_campaign=listing` | not submitted |
| SaaSHub | Software directory AI assistants read | `saashub` | `https://portfyl.com/en/?utm_source=saashub&utm_medium=directory&utm_campaign=listing` | not submitted |
| Firmy.cz | Seznam's free business directory (Czech listing; likely needs the operator data from section 6, check the form) | `firmy` | `https://portfyl.com/?utm_source=firmy&utm_medium=directory&utm_campaign=listing` | not submitted |
| G2 | Later, once a few real users can leave reviews | not defined in §5; extend §5 first (suggested `g2`, `directory`, `listing`) | n/a | not submitted (later) |
| Capterra | Later, same condition | not defined in §5; extend §5 first (suggested `capterra`, `directory`, `listing`) | n/a | not submitted (later) |

Prerequisites before the first submission: the facts above are confirmed
(section 4 broker verification, section 6 contact); payments status in
section 3 is current; the screenshots exist. A closed beta is a poor moment for
directory listings that send visitors to a sign-up they cannot use: decide with
the owner whether to wait for public sign-up or to say "closed beta, join the
waiting list" (the repo has no waiting list, so that needs a decision).

## 9. Inconsistencies found while writing this sheet

1. **Brokers advertised vs. the "honest claims" rule.** Growth plan §2 says
   Degiro, XTB and eToro (synthetic fixtures) are not advertised until real
   exports are verified, but the landing (`BrokerList.jsx`, `BrokerCheck.jsx`,
   `welcomeCopy.js` steps text) lists all five brokers and says "We support
   {name}". Either the landing or the plan needs updating.
2. **Old prices in research docs.** `docs/research/market-data-vendor-requirements-2026-09-07.md` and
   `docs/research/2026-10-16-broker-integrations.md` mention Investor EUR 4.99 and Pro EUR 7.99. These are earlier proposals; code,
   `CLAUDE.md`, `deploy/cloudrun.md`, the landing and the legal notes all agree
   on EUR 5.99 / 9.99.
3. **Pro capabilities not advertised.** `backend/plans.py` and
   `backend/edition.py` still map `options` and `polymarket` to the cloud Pro
   plan, while the landing and `CLAUDE.md` never mention them (the Options page
   was removed from the frontend on 2026-11-04 but the backend router remains).
   Do not mention them in listings.
4. **Landing screenshot.** The landing shows one 2026-09-11 capture (a
   performance curve of a test portfolio, based on historical prices); its
   caption says exactly that. The plan still waits for a new set built from the
   synthetic demo portfolio (`landingImages.js`).

## Related

- Architecture hubs: [[Portfyl]] · [[Billing and Stripe]] · [[Broker importers and sync]] · [[Edition boundary]] · [[Free trial]]
- Code: [[edition]] · [[plans]] · [[billing_config]] · [[lib.onboardingBrokers]]
- Docs: [[operations/private-beta-access]]
