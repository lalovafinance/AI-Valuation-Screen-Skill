---
name: ai-valuation-screen
description: Ranks U.S. companies as research ideas by combining a low valuation against industry peers, concrete AI use reported in the 10-K, and sales and margin trend into one score, with a one-page evidence review of any company. The ranking gives companies worth studying, not proven bargains; tests of an earlier version found no link to later stock returns. Use when the user asks to find undervalued or cheap companies based on AI use, wants a ranked list of AI companies to research, asks why a company ranks where it does, wants to compare AI users with their peers on valuation, to turn AI disclosure labels into company data, or to backtest the ranking. Needs annual financials the user supplies (Compustat-style columns) and labels from the ai-disclosure-classifier skill. Do not use to label sentences (use ai-disclosure-classifier), to value one company with a DCF, or to give buy or sell advice.
license: MIT
compatibility: Needs Python 3.9 or later, no packages. The user supplies financial data; none is included.
metadata:
  version: 0.6.3
---

# AI Valuation Screen

Ranks companies that are valued low against industry peers, report concrete AI use, and are not in decline. The result is
a list of research ideas, best first, with the evidence and the concerns for each.

## Critical rules

1. **Offer ideas, not findings.** The ranking has not been shown to find undervalued companies or predict returns: tests of it
   and of an earlier pass/fail version found no link to later returns. Say this in one or two sentences whenever you present a list. Change this only if the user's own backtest, with rules fixed in advance,
   says something else.
2. **Never state that a company is undervalued.** Write "valued low against its peers". A low value can mean mispricing,
   or something the model does not see.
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
| Find, rank or compare companies | Steps 1 to 4 |
| "Does this work?" or a new setting | Step 1, then Backtest |
| One company | Steps 1 to 3, then its review only, with its rank and scores |

## Step 1: Prepare the inputs

**Financials.** `python scripts/valuation_screen.py prepare EXPORT.csv --out financials.csv`. Column names are in
`references/data.md`. Include all companies, not only the ones of interest: they are the valuation peers.

**AI activity.** One row per 10-K: `cik, report_date, filing_date, ai_activity, ai_sentences`. For each 10-K, build and
label the records with the ai-disclosure-classifier skill, then:

`python scripts/valuation_screen.py add-labels labels.jsonl --records records.jsonl --meta records.meta.jsonl --cik CIK --report-date YYYY-MM-DD --filing-date YYYY-MM-DD --out ai_activity.csv --sentences ai_sentences.csv`

`ai_activity` is the expected number of concrete Current sentences outside Item 1A; with `--records`, near-identical
sentences count once. A 10-K with no AI sentence needs a
row with zeros; a company without a row counts as unknown, not as having no AI. If the user has only keyword counts,
they can fill the same columns, but tell them the measure is cruder and call it a proxy in the results.

**Company measures (optional, recommended).** They show what kind of AI each company has. From the same labels, run
`scripts/company_measures.py add` of the ai-disclosure-classifier skill for each 10-K, always with `--filing-date`, then its `panel` command for the
change from the year before. Pass the result to `screen` as `--measures`.

**Prices.** By default the price is the first fiscal year-end after the 10-K was filed. For a current list, ask the
user for a file with `cik, price_date, market_cap` ($ millions) covering the peers too, at least 30 per industry.

## Step 2: Rank the companies

`python scripts/valuation_screen.py screen --financials financials.csv --ai ai_activity.csv --sentences ai_sentences.csv --out ranked.csv`

`--sentences` prints the AI sentences behind each top company; always use it. Add `--measures measures.csv` if the user has it, and `--prices prices.csv`, `--year YYYY` or
`--top N` if needed. The output lists every company valued, ranked ones first.

| Part | Weight | Meaning |
|---|---|---|
| **Value** | 40% | 95 means only 5% of industry peers are valued lower for their fundamentals |
| **AI** | 40% | 0 without concrete current AI use, 50 at an AI activity of 1.5, 75 at 3, near 100 above 10 |
| **Trend** | 20% | place among industry peers in sales growth and margin change |

The parts are multiplied (a weighted geometric mean), so a strong part cannot fully make up for a weak one. A company
with no concrete AI use, no AI data or no prior year is not ranked. Do not change the weights to get a preferred list.

## Step 3: Check the top of the list before showing it

Do this for every list you show, also when the question is about something else, such as what to buy.

The `concerns` column flags problems but does not lower the score. For each company you show:

- **Extremely low value:** look for a cause such as a pending deal, a spin-off, a share-count error or heavy cash burn.
- **Low value within model error:** say "somewhat low", not "low".
- **Loses money, sales fell, sales more than doubled:** always pass these on. Doubled sales usually mean a tiny base or
  an acquisition.
- **AI evidence:** read the sentences the script prints under each company. If they are all about a partner's or
  supplier's AI, take the company out of the list and say so. If you could not read them, say that its AI is unverified. Say so if they describe a minor
  tool.
- **What kind of AI** (with `--measures`): say whether the company sells AI or uses it, and how much of its AI talk is specific.
  Pass on "little of its AI talk is specific" and "its AI is not in what it sells". The second is not a fault: AI in a company's own operations
  can matter too. If the note says `sample` or `few AI sentences`, call the numbers rough. They never change the score or the order.
- **Industry fit:** Fama-French groups are broad. Say if the peers are a poor match.

## Step 4: Present it

Start with the price date, how many companies were valued, how many had AI data and how many were ranked.
Then a table: rank, company, idea score, value, AI and trend scores, concerns. Show 10 to 20 companies. Under it, name any you
took out and why. State the model error once, for example "the model is typically off by a factor of 2.9 for software". Do
not give an expected value or a percentage below it. Do not read much into small differences: places a few points apart
are the same for practical purposes. Then the rule 1 statement.

For each company the user wants reviewed, write one page:

1. **Scores:** rank, idea score and its three parts, market value, model error, price date.
2. **AI evidence:** two or three short quotes from the 10-K, with the item they come from.
3. **Fundamentals:** sales growth, margin and its change, and whether it makes a loss.
4. **Why the market may be right:** the most important section. Give the two or three strongest reasons, such as
   shrinking end markets, debt, dilution, or AI that customers get elsewhere.
5. **What to check next:** specific filings or figures that would settle it.

## Backtest

`python scripts/valuation_screen.py backtest --financials financials.csv --ai ai_activity.csv --market index.csv --out backtest.json`

The key line is **top ranked minus "no AI, cheap"**: does the ranking add anything beyond being cheap? Every 10-K with an AI
sentence outside Item 1A needs labels, or past years are ranked on incomplete data. `match` is the earlier pass/fail
version. Report the average, t-statistic and number of years. The script prints the t-statistic needed at the 5% level, which is about 3 with four
or five years; anything smaller is no evidence. Do not try settings until one works; if several were
tried, report all of them. With fewer than five companies per group in a year, that year is not counted; if no year
counts, say the sample is too small.

## Files

| File | Read it when |
|---|---|
| `references/method.md` | explaining the model, the score or its limits |
| `references/data.md` | preparing or checking input files |
| `scripts/valuation_screen.py` | run it; `-h` lists the options |
