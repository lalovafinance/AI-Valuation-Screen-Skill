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

Four companies from the top 20 of the [2026 ranking](rankings/RANKING_2026.md), at prices of December 23, 2026:

| Rank | Company | Score | Value | AI | Trend | Specific | Sold | Concerns |
|---|---|---|---|---|---|---|---|---|
| 2 | SoundHound AI | 95 | 89 | 100 | 98 | ~41% | ~79% | loses money |
| 5 | Byrna Technologies | 91 | 90 | 95 | 88 | 91% | 0% | its AI is mostly an advertising system; its AI is not in what it sells |
| 6 | TechTarget | 90 | 99 | 82 | 92 | ~18% | ~65% | loses money; extremely low value; little of its AI talk is specific |
| 13 | Pegasystems | 85 | 78 | 100 | 72 | ~68% | ~97% | low value is within model error |

`~` marks estimates from 15 of the company's AI sentences.

**Why the last columns matter.** Byrna and Pegasystems have almost the same AI score, 95 and 100, but their AI is very different:

- **Pegasystems** sells it: its software uses AI to design applications and automate decisions for its customers.
- **Byrna** makes less-lethal launchers. Nearly all the AI in its 10-K is a system that creates and places its own advertising.
- **TechTarget** has some AI products, but much of its AI talk is general, such as remarks on AI as a topic its readers follow.

The score alone does not show this.

**Specific** and **Sold** show what kind of AI a company has. They appear if you add the classifier's
[company measures](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill#how-the-numbers-are-calculated), and they do not change
the score:

- **Specific:** how much of the company's AI talk is concrete and current. Below 25%, the list adds the concern "little of its AI
  talk is specific".
- **Sold:** how much of its current AI is in what it sells, instead of AI it uses, builds or invests in. Below 10%, the list adds "its AI is not
  in what it sells". That is not a fault, since AI in a company's own operations can matter too.

The script also shows the change in specific, current AI talk from the year before.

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

**The 2026 ranking:** at prices of December 23, 2026, 1,556 companies were valued and 305 were ranked. The top 20, with
how specific each company's AI talk is and whether its AI is in what it sells, is in
[`rankings/RANKING_2026.md`](rankings/RANKING_2026.md), along with how it was made and its limits.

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
