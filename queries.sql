-- ============================================================================
-- Bluestock Mutual Fund Analytics - 10 Analytical SQLite Queries
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1: Top 5 Funds by AUM (Assets Under Management)
-- Joins fact_performance with dim_fund to rank schemes by AUM in crore INR.
-- ----------------------------------------------------------------------------
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.sub_category,
    f.plan,
    p.aum_crore,
    p.expense_ratio_pct,
    p.morningstar_rating
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- ----------------------------------------------------------------------------
-- Query 2: Average NAV per Month (Per Fund, with Year-Month Label)
-- Joins fact_nav with dim_fund and dim_date to compute monthly average NAV.
-- ----------------------------------------------------------------------------
SELECT
    d.year,
    d.month,
    d.month_name,
    f.amfi_code,
    f.scheme_name,
    ROUND(AVG(n.nav), 4) AS avg_nav,
    ROUND(MIN(n.nav), 4) AS min_nav,
    ROUND(MAX(n.nav), 4) AS max_nav,
    COUNT(*) AS trading_days
FROM fact_nav n
JOIN dim_fund f ON n.amfi_code = f.amfi_code
JOIN dim_date d ON n.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name, f.amfi_code, f.scheme_name
ORDER BY d.year DESC, d.month DESC, f.amfi_code
LIMIT 20;

-- ----------------------------------------------------------------------------
-- Query 3: SIP YoY Growth (Industry Monthly & Annual SIP Inflows)
-- Uses fact_monthly_sip_inflows joined with dim_date to show YoY growth %.
-- ----------------------------------------------------------------------------
SELECT
    s.month,
    d.year,
    d.month_name,
    s.sip_inflow_crore,
    s.active_sip_accounts_crore,
    s.sip_aum_lakh_crore,
    s.yoy_growth_pct
FROM fact_monthly_sip_inflows s
JOIN dim_date d ON s.date_key = d.date_key
WHERE s.yoy_growth_pct IS NOT NULL
ORDER BY s.month;

-- ----------------------------------------------------------------------------
-- Query 4: Transactions Summary by State (Count + Total Amount INR)
-- Aggregates investor transaction volume, total amount, and average ticket size.
-- ----------------------------------------------------------------------------
SELECT
    t.state,
    COUNT(*) AS transaction_count,
    SUM(t.amount_inr) AS total_amount_inr,
    ROUND(SUM(t.amount_inr) / 10000000.0, 2) AS total_amount_crore,
    ROUND(AVG(t.amount_inr), 2) AS avg_ticket_inr
FROM fact_transactions t
GROUP BY t.state
ORDER BY total_amount_inr DESC;

-- ----------------------------------------------------------------------------
-- Query 5: Funds with Expense Ratio < 1%
-- Identifies cost-efficient schemes from dim_fund and fact_performance.
-- ----------------------------------------------------------------------------
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.sub_category,
    f.plan,
    f.expense_ratio_pct,
    p.return_3yr_pct,
    p.aum_crore
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
WHERE f.expense_ratio_pct < 1.0
ORDER BY f.expense_ratio_pct ASC, p.return_3yr_pct DESC;

-- ----------------------------------------------------------------------------
-- Query 6: Top-Performing Schemes by 3-Year Return & Alpha vs. Expense Ratio
-- Evaluates risk-adjusted outperformance relative to scheme cost.
-- ----------------------------------------------------------------------------
SELECT
    f.amfi_code,
    f.scheme_name,
    f.sub_category,
    f.plan,
    p.return_3yr_pct,
    p.benchmark_3yr_pct,
    p.alpha,
    p.sharpe_ratio,
    p.expense_ratio_pct,
    ROUND(p.return_3yr_pct / NULLIF(p.expense_ratio_pct, 0), 2) AS return_per_expense_unit
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
ORDER BY p.return_3yr_pct DESC, p.alpha DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Query 7: Monthly Net Inflow (SIP + Lumpsum - Redemption)
-- Computes net investor cashflows per month using conditional aggregation.
-- ----------------------------------------------------------------------------
SELECT
    d.year || '-' || printf('%02d', d.month) AS year_month,
    SUM(CASE WHEN t.transaction_type = 'SIP' THEN t.amount_inr ELSE 0 END) AS sip_inr,
    SUM(CASE WHEN t.transaction_type = 'Lumpsum' THEN t.amount_inr ELSE 0 END) AS lumpsum_inr,
    SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END) AS redemption_inr,
    SUM(
        CASE
            WHEN t.transaction_type IN ('SIP', 'Lumpsum') THEN t.amount_inr
            WHEN t.transaction_type = 'Redemption' THEN -t.amount_inr
            ELSE 0
        END
    ) AS net_inflow_inr
FROM fact_transactions t
JOIN dim_date d ON t.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- ----------------------------------------------------------------------------
-- Query 8: KYC Status Breakdown of Transaction Volume and Amount
-- Examines compliance status impact across investor transaction types.
-- ----------------------------------------------------------------------------
SELECT
    t.kyc_status,
    t.transaction_type,
    COUNT(*) AS tx_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total_tx,
    SUM(t.amount_inr) AS total_amount_inr,
    ROUND(AVG(t.amount_inr), 2) AS avg_amount_inr
FROM fact_transactions t
GROUP BY t.kyc_status, t.transaction_type
ORDER BY t.kyc_status, total_amount_inr DESC;

-- ----------------------------------------------------------------------------
-- Query 9: Fund House AUM Share at Latest Reporting Date
-- Calculates each AMC's percentage share of total industry AUM.
-- ----------------------------------------------------------------------------
WITH latest_aum_date AS (
    SELECT MAX(date_key) AS max_date_key FROM fact_aum
)
SELECT
    a.date,
    a.fund_house,
    a.num_schemes,
    a.aum_crore,
    a.aum_lakh_crore,
    ROUND(100.0 * a.aum_crore / SUM(a.aum_crore) OVER (), 2) AS aum_share_pct
FROM fact_aum a
JOIN latest_aum_date l ON a.date_key = l.max_date_key
ORDER BY a.aum_crore DESC;

-- ----------------------------------------------------------------------------
-- Query 10: Highest NAV Volatility & Max Drawdown Funds
-- Combines realized NAV standard deviation from fact_nav with max drawdown.
-- ----------------------------------------------------------------------------
SELECT
    f.amfi_code,
    f.scheme_name,
    f.sub_category,
    p.std_dev_ann_pct,
    p.max_drawdown_pct,
    ROUND(MIN(n.nav), 4) AS min_nav,
    ROUND(MAX(n.nav), 4) AS max_nav,
    ROUND((MAX(n.nav) - MIN(n.nav)) / NULLIF(MIN(n.nav), 0) * 100.0, 2) AS nav_range_pct
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
JOIN fact_nav n ON f.amfi_code = n.amfi_code
GROUP BY f.amfi_code, f.scheme_name, f.sub_category, p.std_dev_ann_pct, p.max_drawdown_pct
ORDER BY p.max_drawdown_pct ASC, p.std_dev_ann_pct DESC
LIMIT 10;
