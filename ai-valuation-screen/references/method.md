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

## Backtests (December 2026)

Compustat-CRSP, pricing years 2016 to 2024, 19,384 company-years. Returns are for the following year, less the
industry-year average.

**With classifier labels.** Sonnet 5.5 with ai-disclosure-classifier 0.6.0 labeled 7,695 sentences from the 1,354 10-Ks
that could reach the AI threshold: at least two AI sentences in Items 1 and 7, making up at least 25% of all. Filings
with more than 15 such sentences were sampled at 15 and scaled up. The settings and the main comparison were fixed
before the results were seen.

| Group | Company-years | Return vs industry | Median return |
|---|---|---|---|
| Matches (AI, low value, not shrinking) | 44 | -8.6% | -14.3% |
| AI, low value | 103 | -4.2% | -7.7% |
| AI, not low value | 392 | +3.7% | +1.9% |
| No AI, low value | 3,839 | +1.6% | +0.8% |
| No AI, not low value | 9,949 | +0.1% | +3.9% |

| Contrast, averaged over years | Difference | t (needed at 5%) | Years |
|---|---|---|---|
| **Matches minus no AI, low value (main)** | -20.1% | -2.20 (3.18) | 4 |
| AI, low value minus no AI, low value | -10.1% | -2.22 (2.78) | 5 |
| AI, low value minus AI, not low value | -11.4% | -1.10 (2.78) | 5 |
| No AI, low value minus no AI, not low value | +1.5% | 0.60 (2.31) | 9 |

No contrast is statistically significant, so the screen has no demonstrated edge, and the main one points the wrong
way. With four other settings the matches trailed in three (lowest 20%: -14.0%; lowest 50%: -12.4%; market value over
$300 million: -15.3%) and led in one (5 AI sentences: +9.3%, only two years). None reached significance.

These figures count repeated sentences once (version 0.4.0). Before that change the main contrast was -19.7%
(t = -2.12), so the conclusion is the same.

**With a keyword proxy** (AI sentences in Items 1 and 7 with a word such as develop, launch, deploy or invest), the
earlier test gave the same answer: matches minus no AI, low value was -10.3% (t = -1.53, 5 years). The proxy and the
labels disagreed on whether AI activity was strong in 460 of the 1,354 filings.

What limits the test: few matches (44), few years, and sentences labeled without their surrounding text.
In a check on 100 evaluation sentences, labels without context matched the judge on 91, against 93 to 97 with context.
Only filings with a known later return were labeled, so losses from AI companies that were delisted are not counted.

## Do AI users improve their fundamentals?

A separate test, with its rules written down first, asked whether strong AI activity in the 10-K for year t goes with
higher R&D intensity or faster labor productivity growth (sales per employee) in year t+1. OLS with industry-year
effects and controls for size, growth, profitability, cash, investment, intangibles and the outcome's past level;
standard errors clustered by firm. Success needed a significant positive effect in both periods.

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

## Check of the 2024 matches

- **AI evidence:** 15 of 16 matches described AI in their own products or operations, judging by up to three sentences
  each. The exception, Akoya Biosciences, was picked for sentences about its partners' AI.
- **Market values** agreed with the source file, and with CRSP shares times price to within about 20%.
- **Precision:** the model's typical error is a factor of 2 to 3 (2.9 for business equipment and software). For 6 of the
  16 the gap was within that error. This is why the screen reports a rank and not a percentage below expected value.
- **Losses:** 10 of the 16 had negative income. The third filter only checks that sales and margins are not falling.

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
