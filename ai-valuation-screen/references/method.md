# Method and ranking checks

## Timing

| Item | Taken from |
|---|---|
| Fundamentals and AI activity | the 10-K for fiscal year t |
| Price | the end of fiscal year t+1, after that 10-K was filed |
| Return (backtest) | from that price to the end of fiscal year t+2, dividends included |

The price at the end of year t is not used, because the 10-K was not yet public then.

## Valuation gap

Within each industry (Fama-French 12) and pricing year, log market value is regressed on log book equity, log absolute
income, a loss indicator and its interaction with income, and leverage, as in Rhodes-Kropf, Robinson and Viswanathan
(2005), plus sales growth and R&D over assets. The gap is actual minus expected log market value. Finance companies,
negative book equity, market values under $50 million and prices under $1 are left out. Companies without AI data stay
in as peers.

The model's typical error is a factor of 2 to 3 (2.9 for business equipment and software). This is why the screen reports a
rank and not a percentage below expected value.

## Idea score (version 0.6.0)

Written down before any ranking was seen, and not tuned on returns.

| Part | Formula | Weight |
|---|---|---|
| Value | 100 minus the percentile of the valuation gap within industry and year | 40% |
| AI | 100 x (1 - 0.5^(AI activity / 1.5)) | 40% |
| Trend | average percentile, within industry and year, of sales growth and margin change | 20% |

The score is the weighted geometric mean. The share of AI sentences that are concrete, a filter before, no longer counts.

**Ranking for 2024:** 2,649 companies valued, 1,934 with AI data, 440 ranked.

- **Weights matter.** Of the top 20, 15 stay with equal weights, 17 with 50/30/20, 19 with 30/50/20 (value, AI, trend) and
  12 without the trend part. The order is a judgment, not a measurement.
- **Labels matter little.** Relabeling 16 of the top 20 three times kept 20, 19 and 20 of them. This shows the labels are
  stable, not that they are right.
- **AI evidence:** 19 of the 20 described AI in their own products or operations. Akoya Biosciences was ranked on its
  partners' AI and should be taken out. Relabeling does not fix this error, so check whose AI the sentences describe.
- **Concerns:** 15 of the 20 lose money. The list leans toward small, loss-making software and health companies.

## Company measures beside the score (version 0.6.3)

With `--measures`, the screen shows three of the classifier's company measures: the specific, current share of the AI talk
(`substance_share`), the part of current AI that is in what the company sells (`product_share`), and the change in concrete current AI per 10,000
words from the year before (`d_aicur_conc`). A share below 25% or 10% adds a concern. These cutoffs are a judgment. Scores and ranks do not change.

**Why they are not in the score.** The AI part already uses concrete current AI, as a number of sentences. Dividing it by the length of the 10-K
kept 18 of the top 20 and 90 of the top 100 for 2026, and nothing shows that it would rank better.

**Not proven.** The ranking has not been shown to find undervalued companies or predict returns. Tests so far found no link
to later returns.

## Limits

- Prices come only at fiscal year-ends, about nine months after a typical filing.
- Sentences were labeled without their surrounding text. In a check on 100 evaluation sentences, labels without context
  matched the judge on 91, against 93 to 97 with context.
- The gap contains everything the model leaves out: brand, risk, patents, pending deals.
- Current database values may include later restatements.

## References

Fama, E. F., & French, K. R. (1997). Industry costs of equity. Journal of Financial Economics.
Rhodes-Kropf, M., Robinson, D. T., & Viswanathan, S. (2005). Valuation waves and merger activity: The empirical
evidence. Journal of Financial Economics.
