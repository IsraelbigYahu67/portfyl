# English wave 3 (S11): notes on the six EN pages

Written 2026-11-30. Each EN page is the English sibling of one Czech page (same
`group`, so hreflang pairs them and English is `x-default`). Product claims are
the Czech pages' claims (checked against the cloud code on 2026-11-28); the
English text is a rewrite, not a literal translation. Metadata files and bodies
carry an `en-` prefix because body names are file names and `yield-on-cost`
already exists in Czech.

| EN path | Czech sibling | Target query | Why |
|---|---|---|---|
| `/en/trading-212-portfolio-tracker/` | `/sledovani-portfolia-trading-212/` | Trading 212 portfolio tracker | The lead English query. Competitors (Sharesight, AllInvestView, Portseido, Stock Unlock) rank on exactly this phrase. Differentiator: read-only key steps, CSV preview and undo, stated limits. |
| `/en/dividend-tracker/` | `/sledovani-dividend/` | dividend tracker | Broad head term, but the page is concrete (monthly view, 12-month forecast with a worked example, plan boundary). A "dividend tracker trading 212" variant is covered by the internal link to the first page. |
| `/en/yield-on-cost/` | `/yield-on-cost/` | yield on cost | The English term itself. Opens by excluding the real-estate meaning. Currency example rewritten for a euro investor (recomputed: 176 / 3,680 = 4.78%). |
| `/en/portfolio-allocation/` | `/rozlozeni-portfolia/` | portfolio allocation by sector country currency | Long-tail that matches what the page really offers. Currency example rewritten as a 10,000 EUR portfolio (USD 50%, EUR 30%, GBP 20%). |
| `/en/portfolio-vs-benchmark/` | `/vykonnost-portfolia-vs-benchmark/` | portfolio vs benchmark | Product page. Kept apart from the how-to query below. TWR example in euros (10,000 -> 11,000 -> 21,000 -> 19,950, TWR +4.5%). |
| `/en/compare-portfolio-to-index/` | `/porovnani-portfolia-s-indexem/` | how to compare portfolio to S&P 500 index | How-to explainer. All examples recomputed in euros (TWR +14.84% vs index +14.48%; dollar falls 0.92 -> 0.874 EUR, index +4.5% in EUR). |

## Things I was unsure about

- **Slug and query choice** were sanity-checked with only two web searches
  (T212 tracker, TWR benchmark comparison). "Dividend tracker" and "portfolio
  allocation" were not checked against live SERPs; Search Console data after
  indexing should decide whether to retarget them (for example
  "dividend tracker Trading 212").
- **Currency wording.** The product's display currencies are USD, EUR, GBP, CZK
  and PLN (`lib/displayCurrency.js`). The pages say values are converted into
  "the display currency you choose" and name those five. Nothing says CZK is the
  base currency, although the backend converts through CZK internally. The
  Czech pages' "koruny" examples became euro examples; the facts (conversion
  rules, USD for Analytics/IRR, index quoted in own currency) are unchanged.
- **UK-specific topics** (ISA, capital gains for UK residents) are not
  mentioned: nothing in the code verifies support, and the Czech pages make no
  such claim. The tax disclaimer stays as "does not calculate income tax or
  prepare data for a tax return".
- **UI labels** are the English interface strings (the keys of
  `i18n/messages/cs.js`): Dividends received, Upcoming payments, Confirmed /
  Forecasted, Avg cost, Passive income, Currency Exposure, Portfolio
  composition, Cumulative return, Active return. If the English UI copy is
  reworded, the pages need the same edit.
- **Plan names**: "Investor and Pro" is kept where the Czech page says it;
  otherwise "paid plans", exactly as in Czech.
- **Not translated:** the Czech page's remark that Czech readers use "yield on
  cost" as a loanword (dropped, not meaningful in English) and the CZK
  worked examples (replaced by EUR ones).
