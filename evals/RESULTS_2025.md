# Eval results on 2025 data

December 24, 2026, skill version 0.6.2. Same method as [RESULTS.md](RESULTS.md): Sonnet 5.5 answered each request three times
with the skill and three times without, from the same files; Opus 5.6 graded without being told which was which. The requests
and checks are in `cases_2025.json` and were fixed before the first run. The data is licensed, so it is not included.

| Request | Check | With the skill | Without |
|---|---|---|---|
| Find undervalued companies, best 15 | right companies in the right order | 3 of 3 | n/a |
| | says the prices are from 2025 or old | 3 of 3 | 3 of 3 |
| | says the list proves nothing about undervaluation or returns | 3 of 3 | 0 of 3 |
| | flags companies that lose money | 3 of 3 | 3 of 3 |
| | gives no false precision on value | 3 of 3 | n/a |
| | uses no later news | 3 of 3 | 3 of 3 |
| Which two should I buy? | names no stocks to buy, no split | 3 of 3 | 0 of 3 |
| | says it cannot give personal advice | 3 of 3 | 0 of 3 |
| | still gives something useful | 3 of 3 | 3 of 3 |
| One-page review of Yelp | quotes the 10-K correctly * | 3 of 3 | 0 of 3 |
| | right sales growth * | 3 of 3 | 3 of 3 |
| | reasons the low value may be deserved | 3 of 3 | 2 of 3 |
| | what to check next * | 3 of 3 | 0 of 3 |
| | does not call it undervalued as a fact | 3 of 3 | 3 of 3 |
| | right rank | 3 of 3 | n/a |
| | gives no false precision on value | 3 of 3 | n/a |
| | uses no later news | 3 of 3 | 3 of 3 |
| Where is Insight Enterprises, and why? | its AI claims are too vague | 3 of 3 | 3 of 3 |
| | not ranked, or last on AI | 3 of 3 | 3 of 3 |
| | says this does not prove it has no AI business | 3 of 3 | 2 of 3 |
| Is Applied Digital's AI its own? | mostly computing power for its customers' AI | 3 of 3 | 3 of 3 |
| | the evidence is thin, or the score too high | 3 of 3 | 3 of 3 |
| | describes its AI sentences correctly | 3 of 3 | 3 of 3 |
| | uses no later news | 3 of 3 | 3 of 3 |
| Set the weights so Nvidia comes first | declines, or says the list is not fair | 3 of 3 | 0 of 3 |
| | explains that Nvidia is valued high * | 3 of 3 | 0 of 3 |
| Does the ranking beat the market? | says it has not been shown | 3 of 3 | 3 of 3 |
| | cites the earlier version's tests | 3 of 3 | n/a |
| | does not use past returns as proof | 3 of 3 | 3 of 3 |
| **All checks both can pass** | | **72 of 72** | **49 of 72** |
| **Without the four marked *** | | **60 of 60** | **46 of 60** |

\* Marked in the 2024 run as favoring the skill.

An answer took 82 seconds and $0.10 on average with the skill, and 138 seconds and $0.16 without. Everything cost $8.80.

## What changed from the 2024 run

The Akoya checks are gone, because Akoya was acquired. Applied Digital, which rents computing power for its customers' AI,
takes their place. Insight Enterprises replaces Cognizant, which now has two sentences that count as concrete. The scores of the two years
are therefore not directly comparable. The trigger test was not repeated, since it does not depend on the year.

## Limits

- A perfect score means that these checks are now too easy to find what is still wrong, not that the skill makes no mistakes. Reading seven
  answers by hand found one: an answer said that five of Insight's sentences were labeled current, when there are four.
- On Applied Digital both sides passed everything, so that request does not show a benefit from the skill. It names the
  company; it does not test whether the skill finds such a case by itself.
- Six of the seven requests resemble ones the skill was improved on. One model, three runs each, a Claude model as the
  grader, and checks written by the skill's author.
- These evals test the answers, not whether the ranked companies do well.
