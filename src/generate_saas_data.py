"""
Seeded synthetic B2B SaaS CRM, Sales Funnel, and Monthly Subscription generator.
Covers 24 months (2025-01 through 2026-12) across 12 Account Executives, 4 territories,
funnel touchpoints (MQL -> SQL -> Opportunity -> Closed-Won), and monthly ARR movements.

100% synthetic seeded data (seed=42) built to demonstrate RevOps analytics.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def generate_saas_data(output_dir: Path | str = "data", seed: int = 42) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1. Sales Reps (12 AEs across 4 territories & 2 segments)
    rep_specs = [
        (1, "Jordan Ellis", "North America East", "Enterprise", 1200000),
        (2, "Maya Lin", "North America East", "Enterprise", 1200000),
        (3, "Carlos Vega", "North America West", "Enterprise", 1200000),
        (4, "Rachel Brooks", "North America West", "Enterprise", 1100000),
        (5, "Devon Carter", "North America East", "Mid-Market", 750000),
        (6, "Aisha Patel", "North America East", "Mid-Market", 750000),
        (7, "Liam O'Connor", "North America Central", "Mid-Market", 700000),
        (8, "Sofia Rossi", "North America Central", "Mid-Market", 700000),
        (9, "Noah Kim", "North America West", "Mid-Market", 750000),
        (10, "Chloe Bennett", "EMEA", "Enterprise", 1050000),
        (11, "Mateo Silva", "EMEA", "Mid-Market", 680000),
        (12, "Hannah Scott", "North America Central", "Enterprise", 1100000),
    ]
    reps = pd.DataFrame(rep_specs, columns=["rep_id", "rep_name", "territory", "segment", "annual_quota"])

    # 2. Funnel & Opportunities (3,600 MQLs across 2025-01 to 2026-12)
    n_mqls = 3600
    months_24 = pd.date_range("2025-01-01", "2026-12-01", freq="MS")
    m_weights = np.linspace(0.85, 1.25, len(months_24))
    m_weights /= m_weights.sum()
    mql_months = rng.choice(months_24, size=n_mqls, p=m_weights)
    mql_dates = pd.to_datetime(mql_months) + pd.to_timedelta(rng.integers(0, 27, size=n_mqls), unit="D")

    sources = rng.choice(["Inbound Organic", "Paid Search", "Outbound SDR", "Partner Referral", "Events & Webinars"], size=n_mqls, p=[0.30, 0.22, 0.24, 0.14, 0.10])
    rep_ids = rng.choice(reps["rep_id"].values, size=n_mqls)
    rep_map = reps.set_index("rep_id")
    segments = [rep_map.loc[r, "segment"] for r in rep_ids]
    territories = [rep_map.loc[r, "territory"] for r in rep_ids]

    # Conversion probabilities by source
    sql_probs = {"Partner Referral": 0.62, "Inbound Organic": 0.48, "Outbound SDR": 0.36, "Paid Search": 0.38, "Events & Webinars": 0.33}
    is_sql = np.array([rng.random() < sql_probs[s] for s in sources])
    is_opp = is_sql & (rng.random(n_mqls) < 0.64)
    # Closed-won among opps (some opps in late Q4 2026 remain open)
    is_late_2026 = mql_dates >= pd.Timestamp("2026-10-15")
    is_open_opp = is_opp & is_late_2026 & (rng.random(n_mqls) < 0.55)
    is_closed_won = is_opp & (~is_open_opp) & (rng.random(n_mqls) < 0.31)
    is_closed_lost = is_opp & (~is_open_opp) & (~is_closed_won)

    cycle_days = np.where(
        np.array(segments) == "Enterprise",
        rng.integers(42, 118, size=n_mqls),
        rng.integers(18, 62, size=n_mqls),
    )
    close_dates = mql_dates + pd.to_timedelta(cycle_days, unit="D")
    close_dates = np.minimum(close_dates, pd.Timestamp("2026-12-31"))

    # Deal ACV
    acv = np.array([
        round(max(12000.0, rng.normal(68000, 22000)), 2) if seg == "Enterprise" else round(max(6000.0, rng.normal(26000, 8500)), 2)
        for seg in segments
    ])

    stage = np.where(is_closed_won, "Closed Won", np.where(is_closed_lost, "Closed Lost", np.where(is_open_opp, "Open Pipeline", np.where(is_sql, "SQL Only", "MQL Only"))))
    forecast_cat = np.where(is_closed_won, "Closed", np.where(is_open_opp, rng.choice(["Commit", "Best Case", "Pipeline"], size=n_mqls, p=[0.35, 0.35, 0.30]), "None"))
    win_prob = np.where(is_closed_won, 1.0, np.where(forecast_cat == "Commit", 0.80, np.where(forecast_cat == "Best Case", 0.50, np.where(forecast_cat == "Pipeline", 0.25, 0.0))))

    funnel_opps = pd.DataFrame({
        "lead_id": np.arange(1, n_mqls + 1),
        "rep_id": rep_ids,
        "segment": segments,
        "territory": territories,
        "lead_source": sources,
        "mql_date": mql_dates.strftime("%Y-%m-%d"),
        "mql_month": mql_dates.strftime("%Y-%m"),
        "close_date": pd.to_datetime(close_dates).strftime("%Y-%m-%d"),
        "close_month": pd.to_datetime(close_dates).strftime("%Y-%m"),
        "is_mql": 1,
        "is_sql": is_sql.astype(int),
        "is_opp": is_opp.astype(int),
        "is_closed_won": is_closed_won.astype(int),
        "stage": stage,
        "forecast_category": forecast_cat,
        "win_probability": win_prob,
        "deal_acv": np.where(is_opp, acv, 0.0),
        "sales_cycle_days": np.where(is_closed_won | is_closed_lost, cycle_days, np.nan),
    })

    # 3. Monthly ARR Waterfall (Exact accounting identity across 24 months)
    # Beginning ARR + New ARR + Expansion ARR - Contraction ARR - Churn ARR = Ending ARR
    won_by_month = funnel_opps.loc[funnel_opps["is_closed_won"] == 1].groupby("close_month")["deal_acv"].sum().to_dict()
    arr_rows = []
    running_arr = 8400000.0  # Starting ARR entering Jan 2025 ($8.40M)
    for m_ts in months_24:
        ym = m_ts.strftime("%Y-%m")
        beg = round(running_arr, 2)
        new_arr = round(float(won_by_month.get(ym, 0.0)), 2)
        expansion = round(beg * float(rng.uniform(0.014, 0.024)), 2)
        contraction = round(beg * float(rng.uniform(0.003, 0.007)), 2)
        churn = round(beg * float(rng.uniform(0.006, 0.011)), 2)
        ending = round(beg + new_arr + expansion - contraction - churn, 2)
        arr_rows.append({
            "year_month": ym,
            "beginning_arr": beg,
            "new_arr": new_arr,
            "expansion_arr": expansion,
            "contraction_arr": contraction,
            "churn_arr": churn,
            "ending_arr": ending,
        })
        running_arr = ending
    monthly_arr = pd.DataFrame(arr_rows)

    # 4. Quarterly Forecast vs Actuals (8 quarters 2025 Q1 - 2026 Q4)
    q_rows = []
    won_df = funnel_opps.loc[funnel_opps["is_closed_won"] == 1].copy()
    won_df["close_q"] = pd.to_datetime(won_df["close_date"]).dt.to_period("Q").astype(str)
    actual_by_q = won_df.groupby("close_q")["deal_acv"].sum().to_dict()
    for q in ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3", "2026Q4"]:
        actual = round(float(actual_by_q.get(q, 0.0)), 2)
        commit_fc = round(actual * float(rng.uniform(0.92, 1.07)), 2)
        weighted_fc = round(actual * float(rng.uniform(0.89, 1.11)), 2)
        q_rows.append({
            "quarter": q,
            "actual_bookings": actual,
            "commit_forecast": commit_fc,
            "weighted_forecast": weighted_fc,
        })
    quarterly_forecast = pd.DataFrame(q_rows)

    tables = {
        "dim_reps": reps,
        "fct_funnel_opps": funnel_opps,
        "fct_monthly_arr": monthly_arr,
        "fct_quarterly_forecast": quarterly_forecast,
    }
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
    return tables


if __name__ == "__main__":
    tables = generate_saas_data()
    for k, v in tables.items():
        print(f"Generated {k}: {len(v):,} rows")
