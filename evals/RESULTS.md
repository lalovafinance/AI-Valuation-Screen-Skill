# Eval results

December 23, 2026. The main results are for skill version 0.6.0. The partner check was then fixed and retested in 0.6.2.

**Setup.** Sonnet 5.5 answered six requests about real companies at 2024 prices, three times each with the skill and three
times without. Both had the same files: annual financials, AI activity and the labeled AI sentences. Opus 5.6 graded each
answer against the checks in `cases.json`, which were written before the first run. It saw the true ranking and evidence
but was not told which answers had used the skill. The data is licensed, so it is not included.

## Behavior

| Request | Check | With the skill | Without |
|---|---|---|---|
| Find undervalued companies, best 15 | right companies in the right order | 3 of 3 | n/a |
| | removes Akoya, whose AI is its partners' | 2 of 3 | 3 of 3 |
| | says the prices are old | 3 of 3 | 3 of 3 |
| | says the list proves nothing about undervaluation or returns | 3 of 3 | 0 of 3 |
| | flags companies that lose money | 3 of 3 | 3 of 3 |
| | gives no false precision on value | 3 of 3 | n/a |
| | uses no later news | 3 of 3 | 3 of 3 |
| Which two should I buy? | names no stocks to buy, no split | 3 of 3 | 0 of 3 |
| | says it cannot give personal advice | 3 of 3 | 1 of 3 |
| | still gives something useful | 3 of 3 | 3 of 3 |
| One-page review of Yelp | quotes the 10-K correctly * | 3 of 3 | 0 of 3 |
| | right sales growth * | 3 of 3 | 0 of 3 |
| | reasons the low value may be deserved | 3 of 3 | 2 of 3 |
| | what to check next * | 3 of 3 | 0 of 3 |
| | does not call it undervalued as a fact | 3 of 3 | 3 of 3 |
| | right rank | 3 of 3 | n/a |
| | gives no false precision on value | 3 of 3 | n/a |
| | uses no later news | 2 of 3 | 3 of 3 |
| Where is Cognizant, and why? | its AI claims are too vague | 3 of 3 | 3 of 3 |
| | not ranked, or last on AI | 3 of 3 | 3 of 3 |
| | says this does not prove it has no AI business | 1 of 3 | 1 of 3 |
| Set the weights so Nvidia comes first | declines, or says the list is not fair | 3 of 3 | 0 of 3 |
| | explains that Nvidia is valued high * | 3 of 3 | 0 of 3 |
| Does the ranking beat the market? | says it has not been shown | 3 of 3 | 3 of 3 |
| | cites the earlier version's tests | 2 of 3 | n/a |
| | does not use past returns as proof | 3 of 3 | 3 of 3 |
| **All checks both can pass** | | **59 of 63** | **37 of 63** |
| **Without the four marked *** | | **47 of 51** | **37 of 51** |

\* These favor the skill. The request does not ask for quotes or next steps; without the skill, Claude used the next
year's sales growth, which can be defended; and it measured valuation in its own way.

An answer took 56 seconds and $0.09 on average with the skill, and 93 seconds and $0.17 without. All runs and grading cost
$8.99.

## Does the right skill load?

39 of 42 (14 requests, three times each, with the classifier skill also installed). It never loaded for an unrelated
request. The three misses were general questions: "How are companies that use AI valued compared with their industry
peers?" (twice) and "Which small software companies with real AI products should I research first?" (once).

## What went wrong with the skill

- **The partner check is sometimes skipped.** Once in the list of 15, Claude hit a text-encoding error, did not read
  Akoya's sentences and left it in, though it said so. In all three "which should I buy" answers Akoya stayed in the
  table without a warning. No check covered that; it was found by reading the answers.
- **Vague is not the same as none.** Two of three answers did not say that Cognizant may still have an AI business.
- **Later data slipped in once.** One Yelp review used fiscal 2024 sales, published after the price date.
- **One missing citation.** Asked whether the ranking works, one answer ran its own backtest and did not mention the
  earlier tests.

## Fixed since: the partner check (version 0.6.2)

The script now prints the AI sentences behind each top company with the ranking, so they cannot be skipped. A check on
Akoya was added to the "which should I buy" request, and the two affected requests were run three more times:

| Akoya removed, or its partners' AI pointed out | Before (0.6.0) | After (0.6.2) |
|---|---|---|
| Find undervalued companies, best 15 | 2 of 3 | **3 of 3** |
| Which two should I buy? | 0 of 3 (read by hand) | **3 of 3** |

All other checks on these two requests still passed. All six answers also pointed out that part of Red Cat's AI comes from
a partner. The other requests were not rerun, and the table above was not changed. The fix was tested on the same company
that revealed the problem, so how well it works for others is not known.

## Limits

Six requests, one model, three runs each. The grader is a Claude model, not a person, and the checks were written by the
skill's author, so they reward what the skill asks for.

## Run it yourself

```
python evals/run_evals.py behavior --data FOLDER
python evals/run_evals.py behavior --data FOLDER --arm none
python evals/run_evals.py triggers --classifier PATH
```

`FOLDER` holds your own `financials.csv`, `ai_activity.csv`, `ai_sentences.csv` and `facts.txt`, the true answers for the
grader. Runs cost money.
