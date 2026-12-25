"""Generates the formatted multi-tab RevOps_Executive_Model.xlsx workbook using openpyxl."""

from __future__ import annotations

from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd


def export_revops_workbook(
    output_path: Path,
    summary_kpis: dict,
    arr_df: pd.DataFrame,
    rep_df: pd.DataFrame,
    funnel_source_df: pd.DataFrame,
) -> Path:
    wb = openpyxl.Workbook()
    navy_fill = PatternFill("solid", fgColor="1E3A8A")
    sub_fill = PatternFill("solid", fgColor="EFF6FF")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=11, bold=True, color="111827")
    thin = Side(border_style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def style_table(ws, df: pd.DataFrame, start_row: int = 1, money_cols: set[str] | None = None, pct_cols: set[str] | None = None):
        money_cols = money_cols or set()
        pct_cols = pct_cols or set()
        for c_idx, col in enumerate(df.columns, start=1):
            cell = ws.cell(row=start_row, column=c_idx, value=col.replace("_", " ").title())
            cell.fill = navy_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        for r_idx, row in enumerate(df.itertuples(index=False), start=start_row + 1):
            for c_idx, (col, val) in enumerate(zip(df.columns, row), start=1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.border = border
                if col in money_cols:
                    cell.number_format = "$#,##0"
                elif col in pct_cols:
                    cell.number_format = '0.0"%"'
        for c_idx, col in enumerate(df.columns, start=1):
            max_len = max(len(str(col)) + 4, *(len(str(v)) + 2 for v in df[col].head(30)))
            ws.column_dimensions[get_column_letter(c_idx)].width = min(max(max_len, 12), 28)

    # Tab 1: Executive Summary
    ws1 = wb.active
    ws1.title = "Executive Summary"
    ws1["A1"] = "B2B SaaS RevOps Executive KPI Summary (2025-2026 Synthetic Model)"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    ws1["A3"] = "Metric"
    ws1["B3"] = "Verified Value"
    for col in ("A", "B"):
        ws1[f"{col}3"].fill = navy_fill
        ws1[f"{col}3"].font = header_font
    kpi_rows = [
        ("Starting ARR (Jan 2025)", f"${summary_kpis['starting_arr']:,.2f}"),
        ("Ending ARR (Dec 2026)", f"${summary_kpis['ending_arr']:,.2f}"),
        ("2-Year Net ARR Growth", f"{summary_kpis['arr_growth_pct']:.2f}%"),
        ("Average Annualized NRR", f"{summary_kpis['avg_annualized_nrr_pct']:.2f}%"),
        ("Average Annualized GRR", f"{summary_kpis['avg_annualized_grr_pct']:.2f}%"),
        ("Total MQLs", f"{summary_kpis['total_mqls']:,}"),
        ("MQL -> SQL Conversion", f"{summary_kpis['mql_to_sql_pct']:.2f}%"),
        ("SQL -> Opp Conversion", f"{summary_kpis['sql_to_opp_pct']:.2f}%"),
        ("Opp -> Closed-Won Rate", f"{summary_kpis['opp_to_win_pct']:.2f}%"),
        ("Average Won Deal ACV", f"${summary_kpis['avg_won_acv']:,.2f}"),
        ("Average Won Sales Cycle", f"{summary_kpis['avg_won_cycle_days']:.1f} days"),
        ("Avg Commit Forecast Accuracy", f"{summary_kpis['avg_commit_accuracy_pct']:.2f}%"),
    ]
    for idx, (label, val) in enumerate(kpi_rows, start=4):
        ws1[f"A{idx}"] = label
        ws1[f"B{idx}"] = val
        ws1[f"A{idx}"].font = bold_font
        ws1[f"A{idx}"].fill = sub_fill
        ws1[f"A{idx}"].border = border
        ws1[f"B{idx}"].border = border
    ws1.column_dimensions["A"].width = 34
    ws1.column_dimensions["B"].width = 22

    # Tab 2: ARR Bridge
    ws2 = wb.create_sheet("ARR Bridge")
    style_table(
        ws2,
        arr_df[["year_month", "beginning_arr", "new_arr", "expansion_arr", "contraction_arr", "churn_arr", "ending_arr", "annualized_nrr_pct", "annualized_grr_pct"]],
        money_cols={"beginning_arr", "new_arr", "expansion_arr", "contraction_arr", "churn_arr", "ending_arr"},
        pct_cols={"annualized_nrr_pct", "annualized_grr_pct"},
    )

    # Tab 3: Rep Scorecard (2026)
    ws3 = wb.create_sheet("Rep Scorecard 2026")
    style_table(
        ws3,
        rep_df[["rep_name", "territory", "segment", "annual_quota", "opps_2026", "wins_2026", "closed_won_arr_2026", "quota_attainment_pct", "avg_cycle_days"]],
        money_cols={"annual_quota", "closed_won_arr_2026"},
        pct_cols={"quota_attainment_pct"},
    )

    # Tab 4: Funnel by Source
    ws4 = wb.create_sheet("Funnel by Source")
    style_table(
        ws4,
        funnel_source_df,
        money_cols={"won_arr"},
        pct_cols={"mql_to_sql_pct", "win_rate_pct"},
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
