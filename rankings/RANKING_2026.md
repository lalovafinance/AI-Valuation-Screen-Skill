# Ranking for 2026

Made on December 24, 2026 with the score of skill version 0.6.2, at prices of December 23, 2026.

**These are companies to study, not proven bargains, and not investment advice.** The ranking has not been shown to find
undervalued companies or predict returns.

1,556 companies were valued, 1,164 had AI data and 305 were ranked. The top 20:

| Rank | Company | Score | Value | AI | Trend | Concerns |
|---|---|---|---|---|---|---|
| 1 | Korro Bio | 97 | 98 | 97 | 95 | loses money; extremely low value; sales more than doubled |
| 2 | SoundHound AI | 95 | 89 | 100 | 98 | loses money |
| 3 | Powerfleet | 93 | 95 | 98 | 82 | loses money |
| 4 | Super Micro Computer | 92 | 98 | 98 | 73 | extremely low value |
| 5 | Byrna Technologies | 91 | 90 | 95 | 88 | its AI is mostly an advertising system |
| 6 | TechTarget | 90 | 99 | 82 | 92 | loses money; extremely low value |
| 7 | Mobileye | 90 | 91 | 100 | 72 | loses money |
| 8 | Upwork | 88 | 91 | 99 | 66 | - |
| 9 | Freshworks | 88 | 82 | 100 | 78 | low value is within model error |
| 10 | Vuzix | 88 | 86 | 98 | 72 | loses money; low value is within model error |
| 11 | UiPath | 87 | 84 | 100 | 71 | low value is within model error |
| 12 | TaskUs | 86 | 88 | 100 | 63 | - |
| 13 | Pegasystems | 85 | 78 | 100 | 72 | low value is within model error |
| 14 | OptimizeRx | 85 | 79 | 95 | 79 | low value is within model error |
| 15 | Pinterest | 85 | 92 | 91 | 62 | - |
| 16 | One Stop Systems | 85 | 69 | 99 | 91 | loses money; low value is within model error |
| 17 | PAR Technology | 84 | 86 | 82 | 84 | loses money; low value is within model error |
| 18 | Yelp | 84 | 98 | 100 | 43 | extremely low value |
| 19 | MARA Holdings | 83 | 93 | 100 | 46 | loses money; its AI work is early, with no material revenue |
| 20 | Sanmina | 83 | 85 | 87 | 72 | low value is within model error |

The parts are explained in [`method.md`](../ai-valuation-screen/references/method.md). An extremely low value usually has a
cause, so look for one first. The notes on Byrna and MARA come from reading their AI sentences.

## How it was made

- **Financials:** the latest 10-K for a fiscal year ending between September 2025 and October 2026, from the SEC's free XBRL
  data. The Compustat file used for the earlier years does not cover them yet.
- **Market value:** the latest share count reported to the SEC times the price, corrected for later stock splits.
- **AI:** Sonnet 5.5 labeled 2,948 sentences from 424 10-Ks with ai-disclosure-classifier 0.6.0. Another 392 companies have AI
  sentences that were not labeled, because they could not reach the top 100 even with a perfect AI score. The top 100 is
  therefore complete; places below it are not.

Prices and company data are not included, because the price source does not allow it.

## Checks

- **SEC data instead of Compustat:** ranking the same companies for 2025 from both sources kept 18 of the top 20 and 93 of
  the top 100.
- **Other weights:** 15 of the top 20 stay with equal weights, 19 with 50/30/20, 17 with 30/50/20 (value, AI, trend) and 12
  without the trend part. The unlabeled companies are missing from this check.
- **Data errors:** companies sometimes tag SEC figures in the wrong unit or with the wrong sign. General rules correct the cases
  found, and were added after a first look at the ranking. The weights and the score were not changed.

## Limits

- **It lags.** The figures come from the last annual report. Byrna's sales fell 46% in the quarter to August 2026, which the
  ranking does not show.
- **It suits some companies poorly.** Korro Bio develops drugs, so its worth depends on trials and not on sales or book value.
- **The AI score measures how much AI use a company reports,** not how much it matters to the business.
- Share counts leave out warrants and convertible securities.
- About 350 companies, mostly newer ones, were left out because no industry code was at hand.
