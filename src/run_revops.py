"""Runs the RevOps DuckDB pipeline, exports Excel model, builds 4 charts and GitHub Pages dashboard."""

from __future__ import annotations

import json
import os
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

from generate_saas_data import generate_saas_data
from export_excel import export_revops_workbook

ROOT = Path(__file__).resolve().parent.parent


def build_all() -> dict:
    data_dir = ROOT / "data"
    assets_dir = ROOT / "assets"
    outputs_dir = ROOT / "outputs"
    docs_dir = ROOT / "docs"
    for d in (data_dir, assets_dir, outputs_dir, docs_dir):
        d.mkdir(parents=True, exist_ok=True)

    generate_saas_data(data_dir, seed=42)
    db_path = outputs_dir / "revops_warehouse.duckdb"
    if db_path.exists():
        db_path.unlink()

    con = duckdb.connect(str(db_path))
    prev_cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        con.execute((ROOT / "sql" / "revops_models.sql").read_text())
        funnel = con.execute("SELECT * FROM vw_funnel_summary").fetchdf().iloc[0].to_dict()
        by_source = con.execute("SELECT * FROM vw_funnel_by_source").fetchdf()
        arr_df = con.execute("SELECT * FROM vw_arr_waterfall").fetchdf()
        rep_df = con.execute("SELECT * FROM vw_rep_scorecard").fetchdf()
        fc_df = con.execute("SELECT * FROM vw_forecast_accuracy").fetchdf()
    finally:
        os.chdir(prev_cwd)
        con.close()

    starting_arr = float(arr_df.iloc[0]["beginning_arr"])
    ending_arr = float(arr_df.iloc[-1]["ending_arr"])
    arr_growth_pct = round(100.0 * (ending_arr - starting_arr) / starting_arr, 2)
    avg_nrr = round(float(arr_df["annualized_nrr_pct"].mean()), 2)
    avg_grr = round(float(arr_df["annualized_grr_pct"].mean()), 2)
    avg_commit_acc = round(float(fc_df["commit_accuracy_pct"].mean()), 2)
    avg_weighted_acc = round(float(fc_df["weighted_accuracy_pct"].mean()), 2)

    kpis = {
        "starting_arr": starting_arr,
        "ending_arr": ending_arr,
        "arr_growth_pct": arr_growth_pct,
        "avg_annualized_nrr_pct": avg_nrr,
        "avg_annualized_grr_pct": avg_grr,
        "avg_commit_accuracy_pct": avg_commit_acc,
        "avg_weighted_accuracy_pct": avg_weighted_acc,
        "total_mqls": int(funnel["total_mqls"]),
        "total_sqls": int(funnel["total_sqls"]),
        "total_opps": int(funnel["total_opps"]),
        "total_closed_won": int(funnel["total_closed_won"]),
        "mql_to_sql_pct": float(funnel["mql_to_sql_pct"]),
        "sql_to_opp_pct": float(funnel["sql_to_opp_pct"]),
        "opp_to_win_pct": float(funnel["opp_to_win_pct"]),
        "overall_mql_to_win_pct": float(funnel["overall_mql_to_win_pct"]),
        "avg_won_cycle_days": float(funnel["avg_won_cycle_days"]),
        "avg_won_acv": float(funnel["avg_won_acv"]),
        "total_new_bookings": float(funnel["total_new_bookings"]),
        "open_pipeline_arr": float(funnel["open_pipeline_arr"]),
        "weighted_open_pipeline": float(funnel["weighted_open_pipeline"]),
    }

    export_revops_workbook(outputs_dir / "RevOps_Executive_Model.xlsx", kpis, arr_df, rep_df, by_source)

    plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "axes.edgecolor": "#D1D5DB", "axes.grid": True, "grid.color": "#F3F4F6", "font.size": 10})

    # Chart 1: Ending ARR Growth & Monthly Net New Components
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=150)
    x = range(len(arr_df))
    ax.plot(x, arr_df["ending_arr"] / 1e6, color="#1D4ED8", marker="o", linewidth=2.5, label="Ending ARR ($M)")
    ax.fill_between(x, arr_df["ending_arr"] / 1e6, alpha=0.10, color="#1D4ED8")
    ax.set_ylabel("Ending ARR ($ Millions)", fontweight="bold")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.1f}M"))
    ax.set_xticks(list(x)[::2])
    ax.set_xticklabels(arr_df["year_month"].iloc[::2], rotation=40, ha="right")
    ax.set_title(f"SaaS Ending ARR Trajectory: ${starting_arr/1e6:.2f}M -> ${ending_arr/1e6:.2f}M (+{arr_growth_pct:.1f}%)", fontweight="bold", pad=12)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(assets_dir / "arr_waterfall.png")
    plt.close(fig)

    # Chart 2: Sales Funnel Conversion
    stages = ["MQL", "SQL", "Opportunity", "Closed Won"]
    counts = [kpis["total_mqls"], kpis["total_sqls"], kpis["total_opps"], kpis["total_closed_won"]]
    fig, ax = plt.subplots(figsize=(8.6, 4.3), dpi=150)
    bars = ax.barh(stages[::-1], counts[::-1], color=["#16A34A", "#0D9488", "#2563EB", "#1E3A8A"], height=0.55)
    ax.set_xlabel("Record Count (2025-2026)", fontweight="bold")
    ax.set_title("B2B SaaS Funnel Conversion (MQL -> SQL -> Opp -> Closed Won)", fontweight="bold", pad=12)
    ax.set_xlim(0, max(counts) * 1.25)
    for bar, cnt in zip(bars, counts[::-1]):
        ax.text(bar.get_width() + max(counts) * 0.015, bar.get_y() + bar.get_height()/2, f"{cnt:,} ({100*cnt/counts[0]:.1f}% of MQL)", va="center", fontsize=9, fontweight="bold")
    fig.tight_layout()
    fig.savefig(assets_dir / "funnel_conversion.png")
    plt.close(fig)

    # Chart 3: 2026 Rep Quota Attainment
    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)
    rs = rep_df.sort_values("quota_attainment_pct", ascending=True)
    colors = ["#16A34A" if v >= 100 else ("#2563EB" if v >= 80 else "#D97706") for v in rs["quota_attainment_pct"]]
    bars = ax.barh(rs["rep_name"], rs["quota_attainment_pct"], color=colors, height=0.6)
    ax.axvline(100, color="#DC2626", linestyle="--", linewidth=1.5, label="100% Quota Target")
    ax.set_xlabel("2026 Quota Attainment (%)", fontweight="bold")
    ax.set_title("2026 Account Executive Quota Attainment", fontweight="bold", pad=12)
    ax.set_xlim(0, max(125, rs["quota_attainment_pct"].max() * 1.18))
    for bar, (_, row) in zip(bars, rs.iterrows()):
        ax.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height()/2, f"{row['quota_attainment_pct']:.1f}% (${row['closed_won_arr_2026']/1000:,.0f}K)", va="center", fontsize=8.5)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(assets_dir / "rep_quota_attainment.png")
    plt.close(fig)

    # Chart 4: Annualized NRR vs GRR Trend
    fig, ax = plt.subplots(figsize=(9.6, 4.3), dpi=150)
    x = range(len(arr_df))
    ax.plot(x, arr_df["annualized_nrr_pct"], color="#0F766E", marker="o", linewidth=2, markersize=4, label=f"Annualized NRR (Avg {avg_nrr:.1f}%)")
    ax.plot(x, arr_df["annualized_grr_pct"], color="#D97706", marker="s", linewidth=2, markersize=4, label=f"Annualized GRR (Avg {avg_grr:.1f}%)")
    ax.axhline(100, color="#6B7280", linestyle=":", linewidth=1.2)
    ax.set_xticks(list(x)[::2])
    ax.set_xticklabels(arr_df["year_month"].iloc[::2], rotation=40, ha="right")
    ax.set_ylabel("Retention Rate (%)", fontweight="bold")
    ax.set_title("Monthly Annualized Net & Gross Revenue Retention (NRR / GRR)", fontweight="bold", pad=12)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(assets_dir / "nrr_grr_trend.png")
    plt.close(fig)

    summary = {
        "kpis": kpis,
        "arr_waterfall": arr_df.to_dict(orient="records"),
        "reps_2026": rep_df.to_dict(orient="records"),
        "funnel_by_source": by_source.to_dict(orient="records"),
        "forecast_accuracy": fc_df.to_dict(orient="records"),
    }
    (outputs_dir / "summary.json").write_text(json.dumps(summary, indent=2))

    template = (ROOT / "src" / "dashboard_template.html").read_text()
    (docs_dir / "index.html").write_text(template.replace("__PAYLOAD_JSON__", json.dumps(summary)))
    return summary


if __name__ == "__main__":
    res = build_all()
    print(json.dumps(res["kpis"], indent=2))
