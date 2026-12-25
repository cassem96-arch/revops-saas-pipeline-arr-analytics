# B2B SaaS RevOps Pipeline, ARR Waterfall & Quota Analytics

**[Live Interactive RevOps Dashboard (GitHub Pages)](https://cassem96-arch.github.io/revops-saas-pipeline-arr-analytics/)**

I built this repository to show how I run recurring Revenue Operations reporting across SQL, Python, and Excel. It models 24 months of B2B SaaS CRM pipeline and subscription activity across 12 Account Executives and 4 territories, reconciles the monthly ARR bridge down to the penny, evaluates commit vs. weighted forecast accuracy, and outputs a formatted 4-tab executive Excel workbook (`outputs/RevOps_Executive_Model.xlsx`).

> **Data Note:** All accounts, opportunities, funnel touches, and ARR movements are reproducible synthetic data (`seed=42`) generated in `src/generate_saas_data.py`. No real company or customer data is used.

## Headline Results (Verified from `outputs/summary.json`)

| Metric | 2025–2026 Result |
| --- | ---: |
| Starting ARR (Jan 2025) | $8,400,000.00 |
| Ending ARR (Dec 2026) | $24,875,831.56 (+196.14%) |
| ARR Bridge Accounting Diff | $0.00 across all 24 months |
| Average Annualized NRR | 105.99% |
| Average Annualized GRR | 84.33% |
| Funnel Volume | 3,600 MQLs -> 1,568 SQLs -> 997 Opps -> 299 Closed Won |
| Funnel Conversion Rates | 43.56% MQL->SQL · 63.58% SQL->Opp · 29.99% Opp->Win |
| Average Won Deal ACV | $49,653.47 |
| Average Won Sales Cycle | 62.7 days |
| Open Pipeline (Weighted) | $2,721,640.84 ($1,428,864.74 weighted) |
| Commit Forecast Accuracy (8-Qtr Avg) | 95.59% (Weighted: 92.19%) |

## Key Findings

- **Partner Referrals convert fastest at the top of the funnel:** Partner Referral leads convert MQL->SQL at 62.12% with a 32.66% opportunity win rate ($3,176,614.01 won ARR), while Inbound Organic produces the highest total won ARR ($4,259,006.47 across 85 wins).
- **Expansion keeps NRR above 100% despite gross churn:** Average annualized NRR sits at 105.99%, offsetting an 84.33% annualized GRR.
- **2026 top quota attainment:** Chloe Bennett (EMEA Enterprise, 135.85%, $1,426,473.08), Rachel Brooks (North America West Enterprise, 114.87%, $1,263,618.50), and Jordan Ellis (North America East Enterprise, 100.68%, $1,208,142.33) led the team above 100% quota.

## Visuals

![ARR Growth Trajectory](assets/arr_waterfall.png)

![Sales Funnel Conversion](assets/funnel_conversion.png)

![2026 Rep Quota Attainment](assets/rep_quota_attainment.png)

![Annualized NRR and GRR Trend](assets/nrr_grr_trend.png)

## Repository Layout

- `src/generate_saas_data.py` — Seeded synthetic B2B SaaS CRM, funnel, and 24-month ARR generator.
- `sql/revops_models.sql` — DuckDB SQL views for funnel conversion, ARR bridge & NRR/GRR, rep scorecards, and quarterly forecast accuracy.
- `src/export_excel.py` — `openpyxl` script producing `outputs/RevOps_Executive_Model.xlsx` (4 formatted tabs: Executive Summary, ARR Bridge, Rep Scorecard 2026, Funnel by Source).
- `src/run_revops.py` — End-to-end pipeline, chart builder, and GitHub Pages HTML dashboard generator.
- `tests/test_revops.py` — 5 `pytest` tests verifying ARR bridge identity, funnel monotonicity, NRR/GRR bounds, and Excel workbook integrity.

## Run Locally

```bash
pip install -r requirements.txt
python src/run_revops.py
pytest -v
```

## Skills Demonstrated

Revenue Operations Reporting · SQL (DuckDB) · Excel Automation (`openpyxl`) · ARR Waterfall & NRR/GRR Modeling · Funnel & Quota Analytics · Python · `pytest`
