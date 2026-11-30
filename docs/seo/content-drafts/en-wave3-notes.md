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

## Added 2026-11-30: methodology and TWR vs XIRR (S11, second part)

| EN path | Czech sibling | Target query | Why |
|---|---|---|---|
| `/en/how-portfyl-calculates-returns/` | `/metodika-vypoctu/` | how portfolio return is calculated TWR XIRR | The generic "how is portfolio return calculated" intent is crowded by finance explainers and broker help pages (Trading 212 Learn, justETF, CFI), so a tool-specific page will not outrank them on the generic phrase. Its job is trust and a stable link target for the other English pages, with TWR and XIRR in title and description. Slug and query are a judgement call after two standard searches, no volume data. |
| `/en/twr-vs-xirr/` | `/twr-vs-xirr/` | TWR vs XIRR | The head term itself. Results are mostly explainers and forum posts (stocks.cafe, Marcellus help docs, justETF, Trading 212 Learn). The angle here is one deposit-timing example where TWR is equal and XIRR differs, plus the exact method used in the product. |

Notes and doubts:

- **Currency in the methodology page.** The Czech page explains conversion via
  the koruna. The English page states plainly that the internal reference
  currency is the Czech koruna: the earlier EN pages could leave it out, but
  here it is part of the mechanism and hiding it would make the conversion
  formula wrong. Worth a product decision whether to keep saying it. The worked
  example is euro-based (an account in EUR shown in EUR). Every Czech number is
  the euro number times 25 (rates 23 and 22 CZK become 0.92 and 0.88 EUR per
  USD, same percentages), recomputed by hand: TWR -1.17%, total gain -28.52 EUR
  = -1.55% of buys, FX -1.96%, XIRR -3.68% (152 days), weights 67.03% / 32.97%.
  The sentence that the koruna route equals the same-day USD/EUR rate is a
  mathematical consequence of the formula, not a separate code claim.
- **Export-supplied rate.** Kept as in Czech: the broker export's own rate is
  used only when the account is in koruna (Trading 212, IBKR); other accounts
  get the daily closing rate. The English text says "for example ... kept in
  koruna" and "otherwise the daily closing rate".
- **TWR vs XIRR example** is the Czech one in euros (amounts divided by ten):
  A 11,000 -> 21,000 -> 18,900, B 9,000 -> 19,000 -> 20,900, TWR -1.0% for
  both, XIRR -7.28% and +6.02% (re-solved numerically, 182 and 365 days).
- **Known limits kept as in Czech:** Analytics calculates in dollars and XIRR
  converts at today's rate.
- Not re-run against the backend in this task: product claims come from the
  Czech pages' verification tables (2026-11-30); the worked-example arithmetic
  was recomputed here.
