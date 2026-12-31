-- ============================================================================
-- Bluestock Mutual Fund Analytics - SQLite Star Schema
-- ============================================================================
PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- Dimension Tables
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS dim_fund (
    amfi_code           INTEGER PRIMARY KEY,
    fund_house          TEXT NOT NULL,
    scheme_name         TEXT NOT NULL,
    category            TEXT NOT NULL,
    sub_category        TEXT NOT NULL,
    plan                TEXT NOT NULL CHECK (plan IN ('Direct', 'Regular')),
    launch_date         TEXT NOT NULL,
    benchmark           TEXT NOT NULL,
    expense_ratio_pct   REAL NOT NULL CHECK (expense_ratio_pct >= 0),
    exit_load_pct       REAL NOT NULL CHECK (exit_load_pct >= 0),
    min_sip_amount      INTEGER NOT NULL CHECK (min_sip_amount > 0),
    min_lumpsum_amount  INTEGER NOT NULL CHECK (min_lumpsum_amount > 0),
    fund_manager        TEXT NOT NULL,
    risk_category       TEXT NOT NULL,
    sebi_category_code  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key            INTEGER PRIMARY KEY, -- YYYYMMDD
    date                TEXT NOT NULL UNIQUE, -- ISO YYYY-MM-DD
    year                INTEGER NOT NULL,
    quarter             INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month               INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name          TEXT NOT NULL,
    day                 INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week         TEXT NOT NULL,
    is_weekend          INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

-- ----------------------------------------------------------------------------
-- Core Fact Tables
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS fact_nav (
    nav_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code           INTEGER NOT NULL,
    date_key            INTEGER NOT NULL,
    date                TEXT NOT NULL,
    nav                 REAL NOT NULL CHECK (nav > 0),
    UNIQUE (amfi_code, date_key),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_transactions (
    transaction_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id         TEXT NOT NULL,
    transaction_date    TEXT NOT NULL,
    date_key            INTEGER NOT NULL,
    amfi_code           INTEGER NOT NULL,
    transaction_type    TEXT NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          INTEGER NOT NULL CHECK (amount_inr > 0),
    state               TEXT NOT NULL,
    city                TEXT NOT NULL,
    city_tier           TEXT NOT NULL,
    age_group           TEXT NOT NULL,
    gender              TEXT NOT NULL,
    annual_income_lakh  REAL NOT NULL CHECK (annual_income_lakh >= 0),
    payment_mode        TEXT NOT NULL,
    kyc_status          TEXT NOT NULL CHECK (kyc_status IN ('Verified', 'Pending', 'Rejected')),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_performance (
    amfi_code           INTEGER PRIMARY KEY,
    scheme_name         TEXT NOT NULL,
    fund_house          TEXT NOT NULL,
    category            TEXT NOT NULL,
    plan                TEXT NOT NULL CHECK (plan IN ('Direct', 'Regular')),
    return_1yr_pct      REAL,
    return_3yr_pct      REAL,
    return_5yr_pct      REAL,
    benchmark_3yr_pct   REAL,
    alpha               REAL,
    beta                REAL,
    sharpe_ratio        REAL,
    sortino_ratio       REAL,
    std_dev_ann_pct     REAL,
    max_drawdown_pct    REAL,
    aum_crore           INTEGER NOT NULL CHECK (aum_crore >= 0),
    expense_ratio_pct   REAL NOT NULL CHECK (expense_ratio_pct >= 0),
    morningstar_rating  INTEGER CHECK (morningstar_rating BETWEEN 1 AND 5),
    risk_grade          TEXT NOT NULL,
    is_anomaly_flagged  INTEGER NOT NULL DEFAULT 0 CHECK (is_anomaly_flagged IN (0, 1)),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code)
);

CREATE TABLE IF NOT EXISTS fact_aum (
    aum_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date                TEXT NOT NULL,
    date_key            INTEGER NOT NULL,
    fund_house          TEXT NOT NULL,
    aum_lakh_crore      REAL NOT NULL CHECK (aum_lakh_crore >= 0),
    aum_crore           INTEGER NOT NULL CHECK (aum_crore >= 0),
    num_schemes         INTEGER NOT NULL CHECK (num_schemes >= 0),
    UNIQUE (date_key, fund_house),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

-- ----------------------------------------------------------------------------
-- Supporting Fact Tables (Remaining Cleaned Datasets)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS fact_monthly_sip_inflows (
    month                       TEXT PRIMARY KEY, -- YYYY-MM
    date_key                    INTEGER NOT NULL, -- First day of month YYYYMM01
    sip_inflow_crore            INTEGER NOT NULL CHECK (sip_inflow_crore >= 0),
    active_sip_accounts_crore   REAL NOT NULL CHECK (active_sip_accounts_crore >= 0),
    new_sip_accounts_lakh       REAL NOT NULL CHECK (new_sip_accounts_lakh >= 0),
    sip_aum_lakh_crore          REAL NOT NULL CHECK (sip_aum_lakh_crore >= 0),
    yoy_growth_pct              REAL,
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_category_inflows (
    category_inflow_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    month               TEXT NOT NULL, -- YYYY-MM
    date_key            INTEGER NOT NULL,
    category            TEXT NOT NULL,
    net_inflow_crore    REAL NOT NULL,
    UNIQUE (month, category),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_industry_folios (
    month               TEXT PRIMARY KEY, -- YYYY-MM
    date_key            INTEGER NOT NULL,
    total_folios_crore  REAL NOT NULL CHECK (total_folios_crore >= 0),
    equity_folios_crore REAL NOT NULL CHECK (equity_folios_crore >= 0),
    debt_folios_crore   REAL NOT NULL CHECK (debt_folios_crore >= 0),
    hybrid_folios_crore REAL NOT NULL CHECK (hybrid_folios_crore >= 0),
    others_folios_crore REAL NOT NULL CHECK (others_folios_crore >= 0),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_portfolio_holdings (
    holding_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code           INTEGER NOT NULL,
    stock_symbol        TEXT NOT NULL,
    stock_name          TEXT NOT NULL,
    sector              TEXT NOT NULL,
    weight_pct          REAL NOT NULL CHECK (weight_pct > 0),
    market_value_cr     REAL NOT NULL CHECK (market_value_cr >= 0),
    current_price_inr   REAL NOT NULL CHECK (current_price_inr > 0),
    portfolio_date      TEXT NOT NULL,
    date_key            INTEGER NOT NULL,
    UNIQUE (amfi_code, stock_symbol, portfolio_date),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_benchmark_indices (
    benchmark_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    date                TEXT NOT NULL,
    date_key            INTEGER NOT NULL,
    index_name          TEXT NOT NULL,
    close_value         REAL NOT NULL CHECK (close_value > 0),
    UNIQUE (date_key, index_name),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

-- ----------------------------------------------------------------------------
-- Indexes on Join and Filter Columns
-- ----------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_dim_fund_house ON dim_fund (fund_house);
CREATE INDEX IF NOT EXISTS idx_dim_fund_category ON dim_fund (category, sub_category);
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month ON dim_date (year, month);

CREATE INDEX IF NOT EXISTS idx_fact_nav_amfi ON fact_nav (amfi_code);
CREATE INDEX IF NOT EXISTS idx_fact_nav_date_key ON fact_nav (date_key);
CREATE INDEX IF NOT EXISTS idx_fact_nav_date ON fact_nav (date);

CREATE INDEX IF NOT EXISTS idx_fact_tx_amfi ON fact_transactions (amfi_code);
CREATE INDEX IF NOT EXISTS idx_fact_tx_date_key ON fact_transactions (date_key);
CREATE INDEX IF NOT EXISTS idx_fact_tx_state ON fact_transactions (state);
CREATE INDEX IF NOT EXISTS idx_fact_tx_type_kyc ON fact_transactions (transaction_type, kyc_status);

CREATE INDEX IF NOT EXISTS idx_fact_perf_aum ON fact_performance (aum_crore DESC);
CREATE INDEX IF NOT EXISTS idx_fact_perf_expense ON fact_performance (expense_ratio_pct);

CREATE INDEX IF NOT EXISTS idx_fact_aum_date_key ON fact_aum (date_key);
CREATE INDEX IF NOT EXISTS idx_fact_aum_fund_house ON fact_aum (fund_house);

CREATE INDEX IF NOT EXISTS idx_fact_holdings_amfi ON fact_portfolio_holdings (amfi_code);
CREATE INDEX IF NOT EXISTS idx_fact_holdings_sector ON fact_portfolio_holdings (sector);
CREATE INDEX IF NOT EXISTS idx_fact_bench_index_date ON fact_benchmark_indices (index_name, date_key);
