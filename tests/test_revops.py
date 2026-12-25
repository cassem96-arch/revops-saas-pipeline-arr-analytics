"""Automated pytest suite for RevOps SaaS Pipeline & ARR Analytics."""

from pathlib import Path
import duckdb
import openpyxl
import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "outputs" / "revops_warehouse.duckdb"
XLSX_PATH = ROOT / "outputs" / "RevOps_Executive_Model.xlsx"


@pytest.fixture(scope="module")
def con():
    assert DB_PATH.exists(), "Run python src/run_revops.py before pytest"
    c = duckdb.connect(str(DB_PATH), read_only=True)
    yield c
    c.close()


def test_arr_bridge_identity(con):
    max_diff = con.execute("SELECT MAX(ABS(bridge_check_diff)) FROM vw_arr_waterfall").fetchone()[0]
    assert max_diff < 0.01
    # Check month-to-month continuity: ending_arr(t-1) == beginning_arr(t)
    rows = con.execute("SELECT beginning_arr, ending_arr FROM vw_arr_waterfall ORDER BY year_month").fetchall()
    for i in range(1, len(rows)):
        assert abs(rows[i][0] - rows[i - 1][1]) < 0.01


def test_funnel_monotonicity(con):
    mql, sql, opp, won = con.execute("SELECT total_mqls, total_sqls, total_opps, total_closed_won FROM vw_funnel_summary").fetchone()
    assert mql >= sql >= opp >= won > 0


def test_nrr_and_grr_bounds(con):
    df = con.execute("SELECT annualized_nrr_pct, annualized_grr_pct FROM vw_arr_waterfall").fetchdf()
    assert (df["annualized_grr_pct"] <= df["annualized_nrr_pct"]).all()
    assert (df["annualized_grr_pct"] <= 100.0).all()


def test_excel_workbook_integrity():
    assert XLSX_PATH.exists() and XLSX_PATH.stat().st_size > 3000
    wb = openpyxl.load_workbook(XLSX_PATH)
    assert set(wb.sheetnames) == {"Executive Summary", "ARR Bridge", "Rep Scorecard 2026", "Funnel by Source"}
    assert wb["ARR Bridge"].max_row == 25  # header + 24 months
    assert wb["Rep Scorecard 2026"].max_row == 13  # header + 12 reps


def test_artifacts_exist():
    for fname in [
        "assets/arr_waterfall.png",
        "assets/funnel_conversion.png",
        "assets/rep_quota_attainment.png",
        "assets/nrr_grr_trend.png",
        "outputs/summary.json",
        "docs/index.html",
    ]:
        p = ROOT / fname
        assert p.exists() and p.stat().st_size > 500, f"Missing or empty: {fname}"
