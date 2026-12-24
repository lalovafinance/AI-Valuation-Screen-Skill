# Method and first results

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
- **Labels matter little.** Relabeling 16 of the top 20 three times kept 20, 19 and 20 of them.
- **AI evidence:** 19 of the 20 described AI in their own products or operations. Akoya Biosciences was ranked on its
  partners' AI and should be taken out.
- **Concerns:** 15 of the 20 lose money. The list leans toward small, loss-making software and health companies.

**Returns: no edge.** The 20 top-ranked companies of each year were compared with low-valued companies without strong AI
activity, on the data described below. The difference was -0.2% (t = -0.05, 2.45 needed, 7 years, 142 company-years):
positive in 2017 to 2019 and negative in 2020 to 2023. The settings were fixed before this was run, but it is not a clean
test: the same years had been used before, and 10-Ks from before 2024 that could not pass the old filters were never
labeled. A clean test needs fiscal 2025 data and these settings unchanged.

## Backtests of the earlier pass/fail version (December 2026)

A match had strong AI activity (at least 1.5, and 25% of AI sentences), a gap in the lowest 30% of its industry, sales not
falling, and a margin down by at most 2 points.

Compustat-CRSP, pricing years 2016 to 2024, 19,384 company-years. Returns are for the following year, less the
industry-year average.

**With classifier labels.** Sonnet 5.5 with ai-disclosure-classifier 0.6.0 labeled 7,695 sentences from the 1,354 10-Ks
that could reach the AI threshold: at least two AI sentences in Items 1 and 7, making up at least 25% of all. Filings
with more than 15 such sentences were sampled at 15 and scaled up. The settings and the main comparison were fixed
before the results were seen.

| Group | Company-years | Return vs industry | Median return |
|---|---|---|---|
| Matches (AI, low value, not shrinking) | 66 | -10.9% | -14.3% |
| AI, low value | 162 | +1.4% | -3.7% |
| AI, not low value | 584 | +4.2% | +4.5% |
| No AI, low value | 3,780 | +1.5% | +0.8% |
| No AI, not low value | 9,757 | 0.0% | +3.8% |

| Contrast, averaged over years | Difference | t (needed at 5%) | Years |
|---|---|---|---|
| **Matches minus no AI, low value (main)** | -6.7% | -0.52 (2.78) | 5 |
| AI, low value minus no AI, low value | +3.9% | 0.55 (2.45) | 7 |
| AI, low value minus AI, not low value | -2.7% | -0.33 (2.45) | 7 |
| No AI, low value minus no AI, not low value | +1.6% | 0.62 (2.31) | 9 |

No contrast in the table is statistically significant, so the screen has no demonstrated edge, and the main one points
the wrong way. With four other settings the matches trailed in three (lowest 20%: -24.0%; lowest 50%: -2.4%; market
value over $300 million: -13.9%) and led in one (AI activity of 5: +9.3%, only two years). The $300 million result is
significant (t = -3.52, 3.18 needed): there the matches did worse. It is one of several settings tried.

**Changed after the first results.** Two corrections were made once the returns had been seen, so the settings above are
no longer the ones fixed in advance:

| Version | Change | Matches | Main contrast | t (needed at 5%) |
|---|---|---|---|---|
| 0.3.0 | as fixed in advance | 45 | -19.7% | -2.12 (3.18) |
| 0.4.0 | repeated sentences count once | 44 | -20.1% | -2.20 (3.18) |
| 0.5.0 | AI activity of 1.5 instead of 2 | 66 | -6.7% | -0.52 (2.78) |

AI activity adds up probabilities, so two clear sentences at about 0.93 each gave 1.86 and missed a cutoff of 2 that was
meant to admit them. The size of the contrast depends heavily on the cutoff, a sign of how few matches there are. The
conclusion does not change: no version shows an edge.

**With a keyword proxy** (AI sentences in Items 1 and 7 with a word such as develop, launch, deploy or invest), the
earlier test gave the same answer: matches minus no AI, low value was -10.3% (t = -1.53, 5 years). The proxy and the
labels disagreed on whether AI activity was strong in 460 of the 1,354 filings.

What limits the test: few matches (66), few years, and sentences labeled without their surrounding text.
In a check on 100 evaluation sentences, labels without context matched the judge on 91, against 93 to 97 with context.
Only filings with a known later return were labeled, so losses from AI companies that were delisted are not counted.

## Do AI users improve their fundamentals?

A separate test, with its rules written down first, asked whether strong AI activity in the 10-K for year t goes with
higher R&D intensity or faster labor productivity growth (sales per employee) in year t+1. OLS with industry-year
effects and controls for size, growth, profitability, cash, investment, intangibles and the outcome's past level;
standard errors clustered by firm. Success needed a significant positive effect in both periods. These tests used the
original cutoff of 2 and were not rerun, because their rules allowed one run.

| Outcome | 10-Ks for 2015 to 2020 | 10-Ks for 2021 on (held back) | Change before the 10-K (placebo) |
|---|---|---|---|
| R&D / prior-year assets | +0.4 points (p = 0.28) | +0.8 points (p = 0.04) | +0.6 and +1.2 points |
| Productivity growth | +2.4 points (p = 0.19) | +3.7 points (p = 0.10) | +0.3 and +2.8 points |

**Not shown for either outcome.** All four estimates are positive, but neither outcome met the rule. For R&D, AI
companies were already raising spending before the 10-K, so the 10-K may only reflect a trend already under way. With
keyword counts in the model, the labels add nothing statistically significant.

**Fresh check: not confirmed.** The rules were again fixed first, with productivity growth as the one main outcome. Labels
for 392 more 10-Ks, almost all for fiscal 2023, gave a productivity effect of -0.4 points (95% interval -6.1 to +5.4,
p = 0.90; 113 company-years with strong AI activity). R&D was +0.3 points (p = 0.45). With all years combined,
productivity is +2.1 points (p = 0.06) and R&D +0.5 points (p = 0.04), but R&D was already rising before the 10-K
(+0.7 points, p = 0.02). The interval is wide, so a modest effect is neither shown nor ruled out.

## Check of the 2024 matches (earlier version)

The screen gives 21 matches for 2024.

- **AI evidence:** 20 of the 21 described AI in their own products or operations, judging by up to three sentences each.
  The exception, Akoya Biosciences, was picked for sentences about its partners' AI. This error repeats: it matched in
  all four labeling runs. A classifier rule for partners' AI was tested and did not fully remove it, so check whose AI
  the sentences describe.
- **Consistency:** 32 companies near or above the AI cutoff were labeled four times in all. Of the 21 matches, 20 passed
  the AI filter every time and LKQ three times. Two of the 11 others passed once, both with an AI share near 25%. This
  shows the labels are stable, not that they are right.
- **Market values**, checked for 16 of the 21, agreed with the source file, and with CRSP shares
  times price to within about 20%.
- **Precision:** the model's typical error is a factor of 2 to 3 (2.9 for business equipment and software). For 8 of the
  21 the gap was within that error. This is why the screen reports a rank and not a percentage below expected value.
- **Losses:** 13 of the 21 had negative income. The third filter only checks that sales and margins are not falling.

## Limits

- Prices come only at fiscal year-ends, about nine months after a typical filing. A quick reaction would be missed.
- Companies with no later price (acquired or delisted, about 4% to 7% of company-years) are left out of returns.
- Company-years within a year move together, so evidence is counted in years, and there are few.
- The gap contains everything the model leaves out: brand, risk, patents, pending deals.
- Current database values may include later restatements.

## References

Fama, E. F., & French, K. R. (1997). Industry costs of equity. Journal of Financial Economics.
Rhodes-Kropf, M., Robinson, D. T., & Viswanathan, S. (2005). Valuation waves and merger activity: The empirical
evidence. Journal of Financial Economics.
