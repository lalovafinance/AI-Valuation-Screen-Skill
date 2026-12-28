# Input files

All files are CSV with a header row. Dates may be YYYY-MM-DD, M/D/YYYY or Excel serial numbers.

## Financials: one row per company and fiscal year

Names follow Compustat annual (upper or lower case). Amounts are in $ millions, shares in millions.

| Column | Meaning |
|---|---|
| gvkey, cik, conm | company id, SEC id, name (`tic`, the ticker, is optional) |
| datadate, fyear | fiscal year-end date and fiscal year |
| sic | industry code |
| at, ceq, dltt, dlc | total assets, common equity, long-term debt, debt due within a year |
| sale, oibdp, ib, xrd | sales, operating income before depreciation, income before extraordinary items, R&D |
| csho, prcc_f | shares outstanding, price at fiscal year-end |
| ajex, dvpsx_f | split adjustment factor and dividends per share (optional, but needed for correct returns) |

If `indfmt`, `consol` and `datafmt` are present, only INDL, C and STD rows are used. If a company has several rows for a
date, the primary share class is kept. Missing R&D and missing debt are treated as zero.

## AI activity: one row per 10-K

| Column | Meaning |
|---|---|
| cik | SEC id |
| report_date | fiscal year-end the 10-K covers; must be within 10 days of `datadate` |
| filing_date | the day it was filed; decides which price is allowed |
| ai_activity | expected number of concrete Current sentences outside Item 1A |
| ai_sentences | all AI sentences except NotAI |

`add-labels` writes these rows from classifier output. With `--meta` it also stops if any record has no label.

## AI sentences, for the evidence check

`cik, filing_date, label, concrete, sentence`: the labeled sentences outside Item 1A. `add-labels` writes them with
`--records` and `--sentences`, and `screen --sentences` prints them under each top company.

## Company measures, optional

Output of `company_measures.py` (its `add` or `panel` command) from the ai-disclosure-classifier skill. `screen --measures` uses `cik,
report_date, filing_date, substance_share, product_share, note` and, from `panel`, `d_aicur_conc`. A row counts only if it is for the same
10-K: report date within 10 days, and the same filing date if one is given.

## Prices, for a current screen

`cik, price_date, market_cap` with market value in $ millions. Only each company's latest fiscal year is used, and a
10-K filed after the price date, or more than 550 days before it, is not used.

## Market index, for the backtest

`DATE, vwretd`: month-end date and monthly market return as a decimal. It must reach the last return month, or later
returns get no market comparison. The industry comparison does not need it.
