# Comparison pages (SEO plan S12): evidence and decisions

## Refresh 2026-12-14 (technical build of S12)

All four pages are built as registered content pages (`frontend/src/pages/content/bodies/<name>.jsx`, `frontend/src/seo/pages/<name>.js`, `lastmod` 2026-12-14) on a worktree branch that waits for the owner review. The competitor facts were re-read on official pages on 2026-12-14 (one pass per competitor, WebFetch summaries). The per-claim table for the owner is `comparison-review-checklist.md`; the sections below that date from 2026-11-30 and are kept as history.

What changed since 2026-11-30: Snowball dropped the Black Friday banner (annual prices 79.99 / 149.99 / 249.99 USD; monthly prices are unreadable on the pricing page), changed the Free benchmark wording to index funds only, shows CSV export on all plans, and published no new changelog entry; Sharesight is unchanged (its "over 200 brokers" claim comes from a July 2023 post, the home page now says "hundreds of brokers and apps"); Parqet prices are unchanged, the IBKR Autosync and DEGIRO conflicts between pages persist, and the "default return metric" claim was dropped because no page states a default; getquin's help center now confirms Trading 212, Interactive Brokers and DEGIRO (not XTB, not eToro). Wording decisions: "hodí se spíš, pokud" instead of "lepší", price variant B (billing off, planned prices non-binding), no Tax Report or Screener mentions, internal links only to registered pages.


Date read: 2026-11-30. Scope: drafts `porovnani-portfyl-vs-snowball-analytics`, `porovnani-portfyl-vs-sharesight`, `porovnani-portfyl-vs-parqet`, `alternativy-ke-snowball-analytics`. A getquin comparison page was not drafted: official pages did not confirm support for Trading 212, IBKR, XTB or DEGIRO, so getquin appears only inside the alternatives page.

## How the competitor facts were collected

Four research passes, one per competitor, read only the competitor's own domains. The fetch tool returns a **model-written summary of each page, not raw HTML**, so a quoted string can be slightly trimmed. Confidence reflects this: "vysoká" means a clear statement confirmed on an official page (several by a second fetch of mine: Sharesight EU pricing, Snowball Trading 212 import, Parqet pricing); "střední" means a table or summary reading, an older article, or two sources that partly conflict; "nízká" means a stale or contradictory source. Anything not verifiable from an official page was left out of the drafts.

Sources that were blocked or unusable: getquin pricing under `/en/pricing` and `/de/preise/` returned 404 (the working URL is `/pricing/`); the getquin broker-list blog post failed twice ("Socket is closed") and help-center collections returned 401 or 404; Snowball `/terms` returned 404 (terms read at `help.snowball-analytics.com/terms-of-service/`); Parqet `/en/integrations`, `/en/about`, `/en/imprint` returned 404. No page was blocked with 403 or 429 in this pass.

## Claims used in the drafts

### Snowball Analytics

| Claim | URL | Date | Confidence |
|---|---|---|---|
| Plans Free, Starter, Investor, Expert; USD; annual billing; Black Friday sale | https://snowball-analytics.com/pricing | 2026-11-30 | high |
| Free: 1 portfolio, 10 holdings, limited benchmarking, dividend calendar, no brokerage link | https://snowball-analytics.com/pricing | 2026-11-30 | medium (table reading) |
| 14-day trial, no card | https://snowball-analytics.com/pricing | 2026-11-30 | high |
| Trading 212 by CSV import only | https://help.snowball-analytics.com/import-trading212/ | 2026-11-30 | high (fetched twice) |
| Over 1,000 automatic broker connections via Plaid, Yodlee, SnapTrade | https://snowball-analytics.com/, https://help.snowball-analytics.com/features/ | 2026-11-30 | high |
| IBKR native automatic integration (20 Jan 2026); XTB report import and new format; TWR beta (21 May 2025) | https://help.snowball-analytics.com/changelog/ | 2026-11-30 | high |
| IBKR help article describes report import | https://help.snowball-analytics.com/import-ibkr/ | 2026-11-30 | medium (may predate the change) |
| Degiro: help page with export steps | https://help.snowball-analytics.com/import-degiro/ | 2026-11-30 | medium |
| Allocation, ETF look-through, rebalancing | https://snowball-analytics.com/portfolio-tracker | 2026-11-30 | medium (summary) |
| Languages: English; DE, PT-BR, ES added 30 Nov 2026 | https://snowball-analytics.com/, changelog | 2026-11-30 | high |
| CSV export of holdings and transactions | https://snowball-analytics.com/pricing | 2026-11-30 | medium |
| Lyon, founded 2021 | https://snowball-analytics.com/about | 2026-11-30 | medium |

### Sharesight

| Claim | URL | Date | Confidence |
|---|---|---|---|
| EUR incl. VAT: Starter 7 / 9.33, Standard 17 / 22.67, Premium 23 / 30.67 per month (annual / monthly billing) | https://www.sharesight.com/eu/pricing/ | 2026-11-30 | high (fetched twice) |
| Free 1 portfolio, 10 holdings incl. closed; Starter 30; Standard 4 portfolios; Premium 10 | https://www.sharesight.com/eu/pricing/ | 2026-11-30 | high |
| Trading 212 via SnapTrade, daily, buy/sell only, CSV manual; T212 export limited to one year | https://www.sharesight.com/partners/trading-212/ | 2026-11-30 | high |
| IBKR: new trades twice daily, history via Flex Query CSV | https://www.sharesight.com/partners/interactive-brokers/ | 2026-11-30 | high |
| Degiro CSV and trade-confirmation emails; XTB CSV upload | https://www.sharesight.com/partners/degiro/, .../xtb/ | 2026-11-30 | high / medium |
| "over 200 brokers" | https://www.sharesight.com/blog/supported-brokers-global/ | 2026-11-30 | medium (blog, date unknown) |
| Benchmarking from Starter up | https://help.sharesight.com/benchmarking/ | 2026-11-30 | high |
| Money-weighted (Modified Dietz variant) | https://help.sharesight.com/performance_calculation_method/ | 2026-11-30 | high |
| Dividends from 700,000 securities, estimates 3 years ahead (Future Income on Standard and Premium) | https://www.sharesight.com/dividend-tracker/, https://www.sharesight.com/pricing/ | 2026-11-30 | high / medium |
| 100+ currencies including CZK | https://help.sharesight.com/supported-fx-currencies/ | 2026-11-30 | high |
| CGT report only for AU and CA tax residency portfolios | https://help.sharesight.com/eu/capital_gains/ | 2026-11-30 | high |
| Export to spreadsheet, PDF, Google Drive | https://help.sharesight.com/exporting-a-report/ | 2026-11-30 | high |
| 200k+ investors; timeline from 2006; Wellington and Sydney | https://www.sharesight.com/about-us/ | 2026-11-30 | high |

### Parqet

| Claim | URL | Date | Confidence |
|---|---|---|---|
| Basic 0, Plus 11.99 EUR/month, Investor 29.99 EUR/month; 14-day trial; annual discount in months | https://parqet.com/en/pricing | 2026-11-30 | high (fetched twice) |
| Plan limits (portfolios, integrations, assets); X-Ray, comparison, tax dashboard Plus and up | https://parqet.com/en/pricing | 2026-11-30 | medium (table) |
| "50+ brokers" | https://parqet.com/en/press, https://parqet.com/en/autosync | 2026-11-30 | medium |
| Trading 212 CSV import | https://faq.parqet.com/en/articles/765626-trading-212-csv-import | 2026-11-30 | medium |
| IBKR Flex CSV import; Autosync beta (2 Oct 2026) vs "Soon" on Autosync page | blog (2022), changelog, https://parqet.com/en/autosync | 2026-11-30 | medium (conflict) |
| DEGIRO: FAQ says PDF only; changelog says CSV zero-click and Autosync beta (Nov 2026) | https://faq.parqet.com/en/articles/871912-degiro-pdf-import, changelog | 2026-11-30 | low to medium (conflict) |
| Autosync brokers (Trade Republic, Scalable, ING, comdirect, Consorsbank, finanzen.net ZERO) | https://parqet.com/en/autosync | 2026-11-30 | medium |
| Performance comparison, TTWROR | https://parqet.com/en/performance-comparison, https://faq.parqet.com/en/articles/650587-return-vs-ttwror | 2026-11-30 | medium |
| Dividend calendar 3 months vs to end of next year | https://faq.parqet.com/en/articles/870896-... | 2026-11-30 | medium |
| X-Ray | https://parqet.com/en/x-ray | 2026-11-30 | medium |
| Web app languages DE, EN, DA, ES, FR, IT, PL, PT (no Czech) | https://faq.parqet.com/de/articles/650610-wie-kann-ich-die-sprache-andern | 2026-11-30 | medium (FAQ may be stale) |
| iOS and Android apps | https://parqet.com/en/app | 2026-11-30 | high |
| Hamburg; 400,000+ users; 18B EUR assets | https://parqet.com/en/data-protection, https://parqet.com/en/press | 2026-11-30 | medium |
| CSV export for Plus and Investor | https://parqet.com/en/blog/export (2022) | 2026-11-30 | low (old article) |
| Tax dashboard: withholding tax by year and country | https://parqet.com/en/blog/tax-dashboard (2024) | 2026-11-30 | medium |

### getquin (alternatives page only)

| Claim | URL | Date | Confidence |
|---|---|---|---|
| Free, Premium 89.99 EUR/yr, Wealth 149.99 EUR/yr; prices "exclusive of country-specific taxes"; unlimited bank and broker connections | https://www.getquin.com/pricing/ | 2026-11-30 | high |
| Terms: "All prices are final prices and include the statutory value-added tax" (conflicts with pricing page) | https://www.getquin.com/general-terms-and-conditions/ | 2026-11-30 | medium |
| Open Banking import only for supported brokers; manual import for all; CSV | https://www.getquin.com/portfolio-tracker/ | 2026-11-30 | high |
| Dividend tracker free | https://www.getquin.com/dividend-tracker/ | 2026-11-30 | high |
| IRR and TTWROR; benchmark comparison | https://www.getquin.com/portfolio-performance/ | 2026-11-30 | high |
| iOS and Android | https://www.getquin.com/portfolio-tracker/ | 2026-11-30 | high |
| Servers in Germany and Europe | https://www.getquin.com/security/ | 2026-11-30 | high |
| Founded 2020, 500k+ users, Berlin | https://www.getquin.com/about-us/, https://www.getquin.com/imprint/ | 2026-11-30 | high |
| Site languages EN, DE, PT, IT, ES | https://www.getquin.com/ | 2026-11-30 | medium |

### Portfyl claims

Source: `backend/plans.py` (limits: Free 1 portfolio, unlimited positions and transactions, 0 broker connections; Investor 5 portfolios and 2 connections; Pro 15 and 5), `backend/edition.py` (capability tiers), the six published Czech pages (brokers, benchmarks, dividends, allocation, currencies, TWR and IRR), `backend/trials.py` (10-day Pro trial), `backend/routers/account.py` (JSON workspace export), `frontend/src/i18n/languages.js` (9 languages), SaaS plan (EUR 5.99 and 9.99 monthly, VAT included).

## Left out because it could not be verified from a primary source

- Snowball: monthly prices (page loaded without digits; annual prices were a Black Friday sale), VAT treatment, Czech language, CZK as base currency, tax reports, Czech brokers, exact count of reports from brokers ("15 brokers" appeared only in a summary), whether Degiro is formally supported.
- Sharesight: CZK as a portfolio base currency, interface languages, free trial, API plan eligibility, Czech tax report (only a community-forum snippet, not an official page), ownership.
- Parqet: XTB support, VAT in prices, annual prices, CZK as base currency, dividend data vendor, Czech tax report, current export-CSV gating.
- getquin: Trading 212, Interactive Brokers, XTB, Degiro support (the broker-list post was unreadable), broker count, free-plan portfolio and holding limits, trial length, CZK, export, tax reports, plan that contains benchmarking, app languages. Hence no standalone getquin comparison page.

## Owner decisions

1. **Legal comfort with naming competitors.** Comparative advertising and trademark use in the EU and Czechia: the drafts are factual, dated, sourced and non-disparaging, but a legal read is advisable before publishing, especially for a paid-product page.
2. **Price toggle.** Each draft has variant A (billing on) and B (closed beta, billing off, prices "planned, not binding"). Billing is currently off, so B is the one that matches reality today. Remove the HTML comment and choose one.
3. **Whether the pages should exist at all yet.** The Portfyl brand has no search demand (keyword research, section 0), so "portfyl vs X" queries have no volume. Only "X alternativa" or "alternativa ke X" can draw traffic. Consider shipping only the alternatives page first, or retitling the three versus pages as "Alternativa ke X".
4. **Importer verification before publishing.** The drafts say Portfyl imports IBKR, DEGIRO and XTB. CLAUDE.md states the fixtures are synthetic until real exports are collected (plan Task 0). Confirm the claims with real exports or soften them.
5. **Native mobile app.** Drafts say only "webová aplikace"; confirm this wording.
6. **Keyword data.** All target queries are guesses; none was validated with Search Console or Sklik.
7. **Update cadence.** Per the plan, re-check these pages every quarter and whenever a competitor changes pricing or plans. Suggested: a calendar reminder for 2027-02-28, and a visible "údaje k" date that updates only after a full re-read. Competitor sites changed during the research itself (Snowball shipped three new languages and a sale on the day of reading).
8. **Czech competitors.** Veverio, Trackly, Taxomat and others are not in the drafts (no verified data, and they mostly sell Czech tax). Decide whether to cover them later.
9. **Trading 212 as a named third party** appears throughout as a broker name only.
10. **Disclosure.** The pages state that Portfyl is the author's own service. Keep that.

## Related

[[2026-11-09-portfyl-seo]] · [[Portfyl]]
