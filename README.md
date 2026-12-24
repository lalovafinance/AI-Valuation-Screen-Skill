# AI Valuation Screen Skill

A Claude skill that ranks companies as research ideas. The score combines a low valuation against industry peers, concrete
AI use reported in the 10-K, and the trend in sales and margins. It builds on the
[AI Disclosure Classifier](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill), which labels the sentences.

The list says which companies to study first. It does **not** show that any of them is undervalued, and nothing in it is
investment advice.

**Status:** version 0.6.0, a prototype. Valuations are rough: the model is typically off by a factor of 2 to 3, so the
skill reports each company's rank among its peers, not an exact gap.

## What the tests found

These tests used an earlier version that picked companies with pass/fail filters. The ranking itself has not been tested
against returns. The rules were set before the results were seen, using labels for 1,746 10-Ks. Two later corrections to how AI activity is
counted changed the return figures but not the conclusion.

| Question | Result |
|---|---|
| Do low-valued companies with real AI use earn higher returns than other low-valued companies? | Not shown; on average they earned less |
| Does real AI use lead to faster productivity growth? | Not shown; early signs did not hold up in a fresh sample |
| Does real AI use lead to more R&D? | Not shown; R&D was already rising before the 10-K |

The samples are small, so modest effects are not ruled out. Details are in
[`method.md`](ai-valuation-screen/references/method.md).

## Use

Copy `ai-valuation-screen/` into `.claude/skills/` and ask, for example, "Rank companies with real AI use that are
valued low against their peers." You supply the financial data; [`data.md`](ai-valuation-screen/references/data.md) lists the
columns. No company data is included, because Compustat and CRSP are licensed.

`python tests/test_screen.py` checks the script on made-up companies.

## License

MIT
