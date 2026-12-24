# AI Valuation Screen Skill

A Claude skill that finds companies reporting concrete AI use in their 10-Ks and shows how each is valued against
industry peers. It builds on the
[AI Disclosure Classifier](https://github.com/lalovafinance/AI-Disclosure-Classifier-Skill), which labels the sentences.

It is a research tool for choosing companies to study and gathering the evidence on each. It is **not** a way to find
undervalued stocks, and nothing in it is investment advice.

**Status:** version 0.5.0, a prototype. Valuations are rough: the model is typically off by a factor of 2 to 3, so the
skill reports each company's rank among its peers, not an exact gap.

## What the tests found

The rules were set before the results were seen, using labels for 1,746 10-Ks. Two later corrections to how AI activity is
counted changed the return figures but not the conclusion.

| Question | Result |
|---|---|
| Do low-valued companies with real AI use earn higher returns than other low-valued companies? | Not shown; on average they earned less |
| Does real AI use lead to faster productivity growth? | Not shown; early signs did not hold up in a fresh sample |
| Does real AI use lead to more R&D? | Not shown; R&D was already rising before the 10-K |

The samples are small, so modest effects are not ruled out. Details are in
[`method.md`](ai-valuation-screen/references/method.md).

## Use

Copy `ai-valuation-screen/` into `.claude/skills/` and ask, for example, "Which companies report real AI use, and how
are they valued against their peers?" You supply the financial data; [`data.md`](ai-valuation-screen/references/data.md) lists the
columns. No company data is included, because Compustat and CRSP are licensed.

`python tests/test_screen.py` checks the script on made-up companies.

## License

MIT
