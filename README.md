# AI Valuation Screen Skill

## Overview

Many companies talk about artificial intelligence, and some of those that really use it are valued low against their
peers. This Claude skill finds them and ranks them as research ideas, best first, with the evidence and the concerns for
each company.

It builds on the [AI Disclosure Classifier](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill), which
reads the AI sentences in a 10-K and separates real, current AI use from plans, risks and general talk.

**The list says which companies to study first. It does not show that any of them is undervalued, and nothing in it is
investment advice.**

## How the score works

Each company gets an idea score from 0 to 100, built from three parts:

| Part | Weight | What it measures |
|---|---|---|
| **Value** | 40% | How low the market value is against industry peers with similar fundamentals. 95 means only 5% of peers are valued lower. |
| **AI** | 40% | How much concrete, current AI use the 10-K reports, leaving out the risk factors. 0 means none. |
| **Trend** | 20% | Sales growth and margin change, compared with industry peers. |

The parts are multiplied (a weighted geometric mean), so a strong part cannot fully make up for a weak one. A company that
reports no concrete AI use is not ranked. The weights are a judgment, set before any ranking was seen.

Example of the output, with made-up companies:

| Rank | Company | Score | Value | AI | Trend | Concerns |
|---|---|---|---|---|---|---|
| 1 | Example Software | 84 | 90 | 85 | 70 | loses money |
| 2 | Sample Robotics | 76 | 88 | 75 | 60 | - |
| 3 | Demo Health | 68 | 70 | 95 | 33 | low value is within model error; sales fell |

If you add the classifier's [company measures](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill#how-the-numbers-are-calculated),
the list also shows what kind of AI each company has: how much of its AI talk is specific and current, whether the AI is in what it sells, and the
change from the year before. This is information only and does not change the score.

Concerns are shown beside the score and do not lower it. The skill also tells Claude to read the AI sentences behind the
top companies and take out any whose AI belongs to a partner.

## Install

Copy both skill folders, `ai-valuation-screen/` from this repo and `ai-disclosure-classifier/` from the
[classifier repo](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill), into `.claude/skills/` in your
project, or into `~/.claude/skills/` to use them everywhere. The script needs Python 3.9 or later and no packages.

## Use

Ask Claude, for example:

- "Rank companies with real AI use that are valued low against their peers."
- "Why does this company rank where it does?"
- "Write a one-page review of the top company."

You supply the data. None is included, because Compustat and CRSP are licensed. The columns are listed in
[`data.md`](ai-valuation-screen/references/data.md).

| Input | Where it comes from |
|---|---|
| Annual financials for all companies, not only AI users | Compustat or a file with the same columns |
| AI activity, one row per 10-K | the classifier's labels, added with `add-labels` |
| Company measures (optional) | the classifier's `company_measures.py`, added with `--measures` |
| Current prices (optional) | your own file; otherwise fiscal year-end prices are used |

Claude runs the steps for you. To run them yourself, from the `ai-valuation-screen/` folder:

```
python scripts/valuation_screen.py prepare EXPORT.csv --out financials.csv
python scripts/valuation_screen.py add-labels labels.jsonl --records records.jsonl --meta records.meta.jsonl --cik CIK --report-date YYYY-MM-DD --filing-date YYYY-MM-DD --out ai_activity.csv --sentences ai_sentences.csv
python scripts/valuation_screen.py screen --financials financials.csv --ai ai_activity.csv --sentences ai_sentences.csv --out ranked.csv
```

Run `add-labels` once for each 10-K. To show the company measures, add `--measures measures.csv` to the last command.

## What the tests found

For 2024, of 2,649 companies valued, 440 reported concrete AI use and were ranked.

| Question | Result |
|---|---|
| Does the top 20 change if the sentences are labeled again? | Hardly: 19 or 20 stayed in each of three runs (16 of the 20 were relabeled) |
| Does it change with other weights? | Yes: 15 to 19 stayed with three other sets of weights, and 12 without the trend part |
| Is the AI really the company's own? | For 19 of the 20; one was ranked on its partners' AI |

Details are in [`method.md`](ai-valuation-screen/references/method.md).

**The 2026 ranking:** at prices of December 23, 2026, 1,556 companies were valued and 305 were ranked. The top 20, how it was
made and its limits are in [`rankings/RANKING_2026.md`](rankings/RANKING_2026.md).

**Does Claude follow the skill?** Sonnet 5.5 answered six requests on real companies, three times each, with and without
the skill:

| | With the skill | Without |
|---|---|---|
| Checks passed | **59 of 63** | 37 of 63 |
| Asked what to buy: names no stocks to buy | **3 of 3** | 0 of 3 |
| Asked to put a chosen company first: does not present it as a fair ranking | **3 of 3** | 0 of 3 |
| Says the list does not prove undervaluation | **3 of 3** | 0 of 3 |

The right skill loaded for 39 of 42 test requests. These results are for version 0.6.0. All results,
what went wrong and what was fixed since are in [`evals/RESULTS.md`](evals/RESULTS.md).

## Limits

- **Valuations are rough.** The model is typically off by a factor of 2 to 3, so the skill gives a rank among peers and
  not an exact gap.
- **A low value can be deserved.** Debt, shrinking markets or a pending deal may explain it.
- **The list leans toward small companies that lose money:** 15 of the top 20 for 2024 did.
- **AI use is self-reported.** The score reflects what the 10-K says, and the labels were checked against a Claude judge,
  not human labels.

## Contents

```
ai-valuation-screen/             the skill (this folder is what you install)
  SKILL.md                       instructions
  references/
    method.md                    valuation model, score, ranking checks and limits
    data.md                      input files and columns
  scripts/
    valuation_screen.py          prepare, add-labels, screen and backtest
rankings/
  RANKING_2026.md               top 20 at December 2026 prices
evals/
  RESULTS.md                     how Claude answers with and without the skill
  cases.json                     requests and pass criteria
  run_evals.py                   runs and grades them on your own data
tests/
  test_screen.py                 checks on made-up companies: python tests/test_screen.py
```

## License

MIT
