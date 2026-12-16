# Market Dashboards

Live financial dashboards, rebuilt every trading day from public data.

| Dashboard | Status |
|---|---|
| Fixed-Income Market Sentiment Index | Live |
| AI Debt Health (equity-implied credit + SEC balance sheets) | Live |
| Company Overview (SEC filings) | Planned |
| Most & Least Attractive Stocks (CAPM, Fama-French, DCF) | Planned |

## Layout

```
Project Work.xlsx        Model workbook: indicator spec, scoring formulas, fund-flow inputs
pipeline/                Python data pipeline
  common/sources.py      Data fetchers (FRED, Yahoo Finance, NY Fed, TreasuryDirect) with a local cache
  common/scoring.py      Shared 0-100 z-score scoring
  common/sec.py          SEC EDGAR client (XBRL company facts, debt filings); contact from env SEC_USER_AGENT
  common/fundamentals.py Quarterly debt / cash / EBITDA / capex from XBRL facts
  common/credit_model.py CreditGrades equity-implied credit spread
  fixed_income_sentiment.py
  ai_debt_health.py
data/raw/                Cached source data (kept in git so history keeps growing)
data/processed/          Score history CSVs
site/                    The website (static HTML/CSS/JS, deployed to GitHub Pages)
.github/workflows/       Weekday auto-update and deploy job
```

## How it updates

A GitHub Actions job runs every weekday at 22:30 UTC, after the U.S. market close. It runs the pipeline,
commits the refreshed data, and redeploys the site. There are no weekend updates.

## Run locally

```powershell
py -m pip install -r pipeline/requirements.txt
py pipeline/fixed_income_sentiment.py --force    # also updates Project Work.xlsx (close it first)
py pipeline/ai_debt_health.py --force             # needs SEC_USER_AGENT set (your own contact, per SEC policy)
py pipeline/backtest_fixed_income.py              # re-run the 2013-2026 backtest (site page + workbook sheet)
py -m http.server 8765 --directory site          # then open http://127.0.0.1:8765
```

Run `git pull` before running locally, so you have the latest data the daily job committed.

For education and illustration only, not investment advice.
