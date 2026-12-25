-- RevOps SaaS Pipeline, ARR Waterfall, NRR/GRR & Rep Attainment Models (DuckDB)

CREATE OR REPLACE TABLE dim_reps AS
SELECT * FROM read_csv_auto('data/dim_reps.csv', HEADER=TRUE);

CREATE OR REPLACE TABLE fct_funnel_opps AS
SELECT * FROM read_csv_auto('data/fct_funnel_opps.csv', HEADER=TRUE);

CREATE OR REPLACE TABLE fct_monthly_arr AS
SELECT * FROM read_csv_auto('data/fct_monthly_arr.csv', HEADER=TRUE);

CREATE OR REPLACE TABLE fct_quarterly_forecast AS
SELECT * FROM read_csv_auto('data/fct_quarterly_forecast.csv', HEADER=TRUE);

CREATE OR REPLACE VIEW vw_funnel_summary AS
SELECT
    SUM(is_mql) AS total_mqls,
    SUM(is_sql) AS total_sqls,
    SUM(is_opp) AS total_opps,
    SUM(is_closed_won) AS total_closed_won,
    ROUND(100.0 * SUM(is_sql) / NULLIF(SUM(is_mql), 0), 2) AS mql_to_sql_pct,
    ROUND(100.0 * SUM(is_opp) / NULLIF(SUM(is_sql), 0), 2) AS sql_to_opp_pct,
    ROUND(100.0 * SUM(is_closed_won) / NULLIF(SUM(is_opp), 0), 2) AS opp_to_win_pct,
    ROUND(100.0 * SUM(is_closed_won) / NULLIF(SUM(is_mql), 0), 2) AS overall_mql_to_win_pct,
    ROUND(AVG(CASE WHEN is_closed_won = 1 THEN sales_cycle_days END), 1) AS avg_won_cycle_days,
    ROUND(AVG(CASE WHEN is_closed_won = 1 THEN deal_acv END), 2) AS avg_won_acv,
    ROUND(SUM(CASE WHEN is_closed_won = 1 THEN deal_acv ELSE 0 END), 2) AS total_new_bookings,
    ROUND(SUM(CASE WHEN stage = 'Open Pipeline' THEN deal_acv ELSE 0 END), 2) AS open_pipeline_arr,
    ROUND(SUM(CASE WHEN stage = 'Open Pipeline' THEN deal_acv * win_probability ELSE 0 END), 2) AS weighted_open_pipeline
FROM fct_funnel_opps;

CREATE OR REPLACE VIEW vw_funnel_by_source AS
SELECT
    lead_source,
    SUM(is_mql) AS mqls,
    SUM(is_sql) AS sqls,
    SUM(is_opp) AS opps,
    SUM(is_closed_won) AS wins,
    ROUND(100.0 * SUM(is_sql) / NULLIF(SUM(is_mql), 0), 2) AS mql_to_sql_pct,
    ROUND(100.0 * SUM(is_closed_won) / NULLIF(SUM(is_opp), 0), 2) AS win_rate_pct,
    ROUND(SUM(CASE WHEN is_closed_won = 1 THEN deal_acv ELSE 0 END), 2) AS won_arr
FROM fct_funnel_opps
GROUP BY lead_source
ORDER BY won_arr DESC;

CREATE OR REPLACE VIEW vw_arr_waterfall AS
SELECT
    year_month,
    beginning_arr,
    new_arr,
    expansion_arr,
    contraction_arr,
    churn_arr,
    ending_arr,
    ROUND((beginning_arr + new_arr + expansion_arr - contraction_arr - churn_arr) - ending_arr, 4) AS bridge_check_diff,
    ROUND(100.0 * (beginning_arr + expansion_arr - contraction_arr - churn_arr) / NULLIF(beginning_arr, 0), 2) AS monthly_nrr_pct,
    ROUND(100.0 * (beginning_arr - contraction_arr - churn_arr) / NULLIF(beginning_arr, 0), 2) AS monthly_grr_pct,
    ROUND(100.0 * POWER((beginning_arr + expansion_arr - contraction_arr - churn_arr) / NULLIF(beginning_arr, 0), 12), 2) AS annualized_nrr_pct,
    ROUND(100.0 * POWER((beginning_arr - contraction_arr - churn_arr) / NULLIF(beginning_arr, 0), 12), 2) AS annualized_grr_pct
FROM fct_monthly_arr
ORDER BY year_month;

CREATE OR REPLACE VIEW vw_rep_scorecard AS
WITH rep_2026 AS (
    SELECT
        rep_id,
        SUM(is_opp) AS opps_2026,
        SUM(is_closed_won) AS wins_2026,
        ROUND(SUM(CASE WHEN is_closed_won = 1 THEN deal_acv ELSE 0 END), 2) AS closed_won_arr_2026,
        ROUND(AVG(CASE WHEN is_closed_won = 1 THEN sales_cycle_days END), 1) AS avg_cycle_days
    FROM fct_funnel_opps
    WHERE close_month LIKE '2026-%'
    GROUP BY rep_id
)
SELECT
    r.rep_id,
    r.rep_name,
    r.territory,
    r.segment,
    r.annual_quota,
    COALESCE(s.opps_2026, 0) AS opps_2026,
    COALESCE(s.wins_2026, 0) AS wins_2026,
    COALESCE(s.closed_won_arr_2026, 0.0) AS closed_won_arr_2026,
    ROUND(100.0 * COALESCE(s.closed_won_arr_2026, 0.0) / NULLIF(r.annual_quota, 0), 2) AS quota_attainment_pct,
    COALESCE(s.avg_cycle_days, 0.0) AS avg_cycle_days
FROM dim_reps r
LEFT JOIN rep_2026 s ON r.rep_id = s.rep_id
ORDER BY quota_attainment_pct DESC;

CREATE OR REPLACE VIEW vw_forecast_accuracy AS
SELECT
    quarter,
    actual_bookings,
    commit_forecast,
    weighted_forecast,
    ROUND(100.0 * (1.0 - ABS(actual_bookings - commit_forecast) / NULLIF(actual_bookings, 0)), 2) AS commit_accuracy_pct,
    ROUND(100.0 * (1.0 - ABS(actual_bookings - weighted_forecast) / NULLIF(actual_bookings, 0)), 2) AS weighted_accuracy_pct
FROM fct_quarterly_forecast
ORDER BY quarter;
