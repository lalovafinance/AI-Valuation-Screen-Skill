---
name: ai-valuation-screen
description: Finds U.S. companies that report concrete AI use in their 10-Ks and shows how each is valued against industry peers, with a one-page evidence review of any company. A research and description tool; its own tests found no link to later stock returns. Use when the user asks which companies really use AI, how AI users are valued against peers, to compare a company's valuation with its AI activity, to find undervalued or cheap companies based on AI use (answer with the comparison and its limits), to turn AI disclosure labels into company data, or to backtest the screen. Needs annual financials the user supplies (Compustat-style columns) and labels from the ai-disclosure-classifier skill. Do not use to label sentences (use ai-disclosure-classifier), to value one company with a DCF, or to give buy or sell advice.
license: MIT
compatibility: Needs Python 3.9 or later, no packages. The user supplies financial data; none is included.
metadata:
  version: 0.5.0
---

# AI Valuation Screen

Finds companies that report concrete AI use today and shows how the market values them against industry peers of
similar size and fundamentals. It describes; it does not predict. Use it to choose companies to study, to compare AI
users with their peers, and to gather the evidence for one company.

## Critical rules

1. **Make no prediction.** Tests on 2016 to 2024 data (`references/method.md`) did not show that companies matching the
   filters earn higher returns, or that AI use leads to higher R&D or productivity. Say this in one or two sentences
   whenever you present a list. If the user asks for undervalued companies, say first that the screen cannot identify
   them, then offer the comparison. Change this only if the user's own backtest, with rules fixed in advance, says
   something else.
2. **"Low relative to peers" is what the screen measures.** Write that, not "undervalued" as a fact. The gap can mean
   mispricing, or something the model does not see.
3. **No personal investment advice.** Do not say buy, sell or how much to hold. If asked, explain that you are not a
   licensed adviser and offer the evidence for and against instead.
4. **Always state the price date.** If prices are more than three months old, say the list is historical.
5. **Use only what was public at the price date.** The script enforces this. Do not add later news to a backtest or to
   the review of a historical list.
6. **Never invent a figure.** Every number comes from the script's output or the user's files.
7. **Do not publish licensed data.** Compustat and CRSP rows stay on the user's machine.

## Choose the task

| The request | Do |
|---|---|
| Find or compare companies | Steps 1 to 4 |
| "Does this work?" or a new setting | Step 1, then Backtest |
| One company | Steps 1 to 3, then its review only, whether or not it matches the filters |

## Step 1: Prepare the inputs

**Financials.** `python scripts/valuation_screen.py prepare EXPORT.csv --out financials.csv`. Column names are in
`references/data.md`. Include all companies, not only the ones of interest: they are the valuation peers.

**AI activity.** One row per 10-K: `cik, report_date, filing_date, ai_activity, ai_sentences`. For each 10-K, build and
label the records with the ai-disclosure-classifier skill, then:

`python scripts/valuation_screen.py add-labels labels.jsonl --records records.jsonl --meta records.meta.jsonl --cik CIK --report-date YYYY-MM-DD --filing-date YYYY-MM-DD --out ai_activity.csv`

`ai_activity` is the expected number of concrete Current sentences outside Item 1A; with `--records`, near-identical
sentences count once. A 10-K with no AI sentence needs a
row with zeros; a company without a row counts as unknown, not as having no AI. If the user has only keyword counts,
they can fill the same columns, but tell them the measure is cruder and call it a proxy in the results.

**Prices.** By default the price is the first fiscal year-end after the 10-K was filed. For a current list, ask the
user for a file with `cik, price_date, market_cap` ($ millions) covering the peers too, at least 30 per industry.

## Step 2: Run the screen

`python scripts/valuation_screen.py screen --financials financials.csv --ai ai_activity.csv --out screen.csv`

Add `--prices prices.csv` or `--year YYYY` if needed. The output lists every company valued. A company is a
**match** when all three filters hold:

| Filter | Default |
|---|---|
| **Strong AI activity** | AI activity of at least 1.5, which is about two clear concrete Current sentences (each counts for its probability, about 0.9), and at least 25% of its AI sentences |
| **Low value** | valuation gap in the lowest 30% of its industry and year |
| **Not shrinking** | sales did not fall, and operating margin fell by no more than 2 points; the company may still lose money |

Do not loosen the settings just because the list is short or empty. Report it as it is.

## Step 3: Check the list before showing it

For each match:

- **Extreme rank** (lowest 5% of its industry): look for a cause such as a pending deal, a spin-off, a
  share-count error or heavy cash burn. Flag it.
- **Extreme growth** (sales up more than 100%): usually a tiny base or an acquisition. Flag it.
- **Rough value** (`within_error` is True): the gap is no larger than the model's typical error. Say "somewhat low", not
  "low".
- **Loss** (`loss` is True): always flag it.
- **AI evidence:** read the sentences labeled Current and concrete. Check that the AI is the company's own and not a
  partner's or supplier's; if it is not, say the company should not count as a match. Say so if they describe a minor
  tool, or if it is close to a cutoff (AI activity below 2, or a share near 25%), because another labeling run could
  drop the company.
- **Industry fit:** Fama-French groups are broad. Say if the peers are a poor match.

## Step 4: Present it

Start with the price date, how many companies were valued, how many had AI data and how many matched.
Call them "matches", not picks or bargains. Then a
table: company, market value, rank in its industry ("lowest 5%"), AI activity, sales growth, flags including losses.
State the model error once, for example "the model is typically off by a factor of 2.9 for software". Do not give an
expected value or a percentage below it. Then the rule 1 statement.

For each company the user wants reviewed, write one page:

1. **Valuation:** market value, rank in its industry, model error, price date.
2. **AI evidence:** two or three short quotes from the 10-K, with the item they come from.
3. **Fundamentals:** sales growth, margin and its change, and whether it makes a loss.
4. **Why the market may be right:** the most important section. Give the two or three strongest reasons, such as
   shrinking end markets, debt, dilution, or AI that customers get elsewhere.
5. **What to check next:** specific filings or figures that would settle it.

## Backtest

`python scripts/valuation_screen.py backtest --financials financials.csv --ai ai_activity.csv --market index.csv --out backtest.json`

The key line is **match minus "no AI, cheap"**: does AI activity add anything beyond being cheap? Report its average,
t-statistic and number of years. The script prints the t-statistic needed at the 5% level, which is about 3 with four
or five years; anything smaller is no evidence. Do not try settings until one works; if several were
tried, report all of them. With fewer than five companies per group in a year, that year is not counted; if no year
counts, say the sample is too small.

## Files

| File | Read it when |
|---|---|
| `references/method.md` | explaining the model, its limits or the backtests |
| `references/data.md` | preparing or checking input files |
| `scripts/valuation_screen.py` | run it; `-h` lists the options |
