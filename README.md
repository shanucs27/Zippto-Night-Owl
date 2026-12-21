# Zippto Night Owl | Decision intelligence

**Should Zippto expand 00:00–04:00 IST grocery delivery and waive delivery fees?**

A reproducible SQL + Python analysis of the India AI Open Round 2 dataset, with an interactive Streamlit dashboard and CFO memo. The study takes all 16 weeks (3 Aug–22 Nov 2026) and treats 28 Sep as the launch. INR throughout.

## Decision in three numbers

| Metric | Finding |
|---|---:|
| Night contribution per delivered order | **−₹21.52** |
| Night repeat rate | **85.72%** |
| Free-delivery frequency lift (ITT) | **+14.85%** |
| Free-delivery variable contribution effect per assigned customer | **−₹12.48** |

The overnight operation is loss-making after fixed costs; free delivery boosts frequency but erodes variable contribution. Recommendation: stop blanket waivers, test targeted incentives and consolidate loss-making store hours before expanding. The repeat rate is descriptive, not causal evidence of retention.

## Deliverables

- [Report and one-page CFO memo](report/Zippto_Night_Owl_Report.pdf)
- [All 12 executed SQL queries](sql/answers.sql)
- [Answer table (answers and SQL together)](results/answer_table.csv)
- [Full cleaning audit](results/audit_counts.csv) and [reconciliation](results/cleaning_audit.csv)
- [Unit economics by city/hour](results/economics_hour.csv), [city/band](results/economics_city.csv)
- [Experiment estimates and CIs](results/experiment.csv), [randomization checks](results/randomization.csv), [covariate-adjusted sensitivity](results/experiment_adjusted.csv)
- [Weekly novelty](results/novelty.csv), [novelty test](results/novelty_test.csv), [forecast](results/forecast.csv), [day spillover](results/day_spillover.csv)
- [Step-by-step deployment and submission](DEPLOYMENT.md)
- [Interview walkthrough in Hinglish](WALKTHROUGH.md)

## Project architecture

```
Official ZIP (not stored in public repo)
    -> pipeline.py (pandas validation, cleaning, calendar/cost logic)
    -> local SQLite tables + sql/answers.sql
    -> results/*.csv (answers, experiments, forecasts)
    -> data/*.parquet (pseudonymous dashboard extract)
    -> app.py (Streamlit + Plotly)
    -> report/build_report.py (PDF)
```

The local database `results/analysis.sqlite` is intentionally gitignored. The public dashboard uses a prepared compact extract containing a pseudonymous customer key for repeat counts, week/hour, city/store and financial fields. It omits order IDs, original customer IDs, exact timestamps, riders, and promo codes. Only publish the extract if competition terms permit derived data on GitHub. No raw CSVs, passwords or paid API keys are needed.

## Quick start (Python 3.12 recommended)

Windows PowerShell, from this project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL shown in the terminal. All precomputed outputs are included, so running the pipeline is not necessary for the demo. It **is** necessary to independently verify the analysis.

### Reproduce from the official dataset

Download the official dataset from the competition or use the supplied original archive. Keep it outside the repo.

```powershell
.\.venv\Scripts\python.exe pipeline.py --zip "..\1797833337810-zippto_night_owl_v1.1.zip"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_project.py
.\.venv\Scripts\python.exe tests/test_dashboard.py
.\.venv\Scripts\python.exe report/build_report.py
```

For Mac/Linux use `python3 -m venv .venv` and `.venv/bin/python`. The pipeline also checks duplicate consistency, dimension keys, row-count reconciliation, refund conservation, time window, cost allocation and fee compliance. Input SHA-256 in `results/metadata.json` lets you verify dataset identity.

The exact SQL statements execute against local SQLite. To inspect manually, use DB Browser for SQLite or:

```python
import sqlite3
import pandas as pd
with sqlite3.connect("results/analysis.sqlite") as con:
    print(pd.read_sql_query("SELECT COUNT(*) FROM orders", con))
```

## Methodology choices

- **Cleaning:** city mapping and IST normalization precede ID deduplication; remove test rows; exclude cancelled orders; refund events use suffix-stripped parent ID, and inherit original order city/time. Never count refund events as orders.
- **Time:** launch starts 2026-09-28 00:00 IST, end exclusive 2026-11-23. Refunds logged later are linked to parent orders. Midnight to 04:00 is half-open.
- **Net GMV** = gross GMV less positive linked refunds. **AOV** = gross GMV/orders. On-time = actual minutes ≤ promised minutes.
- **Contribution:** literal cost sheet revenue 22% × (GMV − discount) + delivery fee. Subtract rider cost for actual IST order hour, ₹7 packaging, and ₹2,300 per enabled store per night. Build all 896 store-nights regardless of orders. Separately show sensitivity from subtracting 22% of refunds; do not silently change benchmark formula.
- **Experiments:** analysis on all 42,000 assigned users; user-level mean or clustered ratio-of-sums CIs, Welch tests. 50/50 balance and baseline checks; modest signup-age imbalance adjusted by HC2 robust regression. Fixed store costs are shared and full-CM/order is descriptive, not causal.
- **Dashboard:** filters apply to Performance, Unit economics and Ask the data. Full-population experiment and answers stay fixed. Repeat is within the selected window, not an average of group rates. Store drill-down and CSV export. Empty store-night cost allocated by city assignment shares for group filter; no idle store-nights in observed sample.
- **Bonus:** observational daytime spillover plus randomized day-frequency check; four-week drift forecast with rolling-origin holdout and explicitly heuristic ranges; deterministic ask-the-data question router (no LLM).

## Validation

Six independent reconciliation unit tests and all six Streamlit pages were executed successfully. Night filter yielded 29,343 orders and −₹21.52 per order. The dashboard still needs visual testing in your own web browser and a public deployment / incognito check. No official answer-key access was available.

## Data and AI disclosure

Source: [India AI Open Zippto v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip). This is a competition analysis, not Zippto production data or an official company report. AI helped build this implementation and draft the report; review the actual code, rerun the analysis, and disclose AI assistance. The initial exact-duplicate approach (1,133) understated duplicated order IDs; normalized key dedup correctly finds 3,702. Do not attest to unaided work, or submit if rules do not permit this degree of assistance.
