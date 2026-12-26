# Bluestock Mutual Fund Analytics — Data Dictionary

**Database:** `bluestock_mf.db` (SQLite 3, `PRAGMA foreign_keys = ON`)  
**Schema DDL:** `schema.sql`  
**Cleaned CSV Source Directory:** `data/processed/`

---

## Table Overview

| SQLite Table | Role | Source Cleaned CSV | Row Count |
| --- | --- | --- | ---: |
| `dim_fund` | Fund / Scheme Master Dimension | `data/processed/fund_master.csv` | 40 |
| `dim_date` | Calendar Date Dimension | *(Generated from dataset date span)* | 1,612 |
| `fact_nav` | Daily Scheme NAV Fact | `data/processed/nav_history.csv` | 46,000 |
| `fact_transactions` | Investor Transaction Fact | `data/processed/investor_transactions.csv` | 32,778 |
| `fact_performance` | Scheme Performance & Risk Fact | `data/processed/scheme_performance.csv` | 40 |
| `fact_aum` | Fund House AUM Snapshot Fact | `data/processed/aum_by_fund_house.csv` | 90 |
| `fact_monthly_sip_inflows` | Industry Monthly SIP Fact | `data/processed/monthly_sip_inflows.csv` | 48 |
| `fact_category_inflows` | Monthly Category Net Inflow Fact | `data/processed/category_inflows.csv` | 144 |
| `fact_industry_folios` | Industry Folio Count Fact | `data/processed/industry_folio_count.csv` | 21 |
| `fact_portfolio_holdings` | Scheme Stock Holdings Fact | `data/processed/portfolio_holdings.csv` | 322 |
| `fact_benchmark_indices` | Daily Benchmark Index Fact | `data/processed/benchmark_indices.csv` | 8,050 |

---

## 1. `dim_fund`
**Source CSV:** `data/processed/fund_master.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `amfi_code` | `INTEGER` | `PRIMARY KEY` | Unique AMFI scheme identifier | 6-digit integer (e.g., `100016–148568`) |
| `fund_house` | `TEXT` | `NOT NULL` | Asset Management Company (AMC) name | 10 fund houses (e.g., `SBI Mutual Fund`) |
| `scheme_name` | `TEXT` | `NOT NULL` | Full mutual fund scheme name | Unique scheme title |
| `category` | `TEXT` | `NOT NULL` | Broad asset class | `Equity`, `Debt` |
| `sub_category` | `TEXT` | `NOT NULL` | SEBI sub-category (matches `fact_performance.category`) | 12 categories (`Large Cap`, `Small Cap`, etc.) |
| `plan` | `TEXT` | `NOT NULL`, `CHECK` | Plan type | `Direct`, `Regular` |
| `launch_date` | `TEXT` | `NOT NULL` | Scheme inception date (ISO `YYYY-MM-DD`) | Valid ISO date |
| `benchmark` | `TEXT` | `NOT NULL` | Official benchmark index name | 10 benchmark strings (e.g., `NIFTY 100 TRI`) |
| `expense_ratio_pct` | `REAL` | `NOT NULL`, `CHECK >= 0` | Annual Total Expense Ratio (%) | `0.55` – `1.64` |
| `exit_load_pct` | `REAL` | `NOT NULL`, `CHECK >= 0` | Exit load percentage on early redemption | `0.0` – `1.0` |
| `min_sip_amount` | `INTEGER` | `NOT NULL`, `CHECK > 0` | Minimum SIP installment (INR) | `500` |
| `min_lumpsum_amount` | `INTEGER` | `NOT NULL`, `CHECK > 0` | Minimum lumpsum investment (INR) | `1000` – `5000` |
| `fund_manager` | `TEXT` | `NOT NULL` | Primary fund manager name | 29 distinct managers |
| `risk_category` | `TEXT` | `NOT NULL` | Riskometer classification | `Low`, `Moderate`, `Moderately High`, `High`, `Very High` |
| `sebi_category_code` | `TEXT` | `NOT NULL` | Internal/SEBI category code | e.g., `EC01`, `EC03` |

---

## 2. `dim_date`
**Source CSV:** *(Generated from `2022-01-01` to `2026-05-31` covering all fact dates)*

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `date_key` | `INTEGER` | `PRIMARY KEY` | Surrogate integer date key (`YYYYMMDD`) | `20220101` – `20260531` |
| `date` | `TEXT` | `NOT NULL`, `UNIQUE` | ISO calendar date | `YYYY-MM-DD` |
| `year` | `INTEGER` | `NOT NULL` | Calendar year | `2022` – `2026` |
| `quarter` | `INTEGER` | `NOT NULL`, `CHECK 1..4` | Calendar quarter | `1` – `4` |
| `month` | `INTEGER` | `NOT NULL`, `CHECK 1..12` | Calendar month number | `1` – `12` |
| `month_name` | `TEXT` | `NOT NULL` | Full English month name | `January` – `December` |
| `day` | `INTEGER` | `NOT NULL`, `CHECK 1..31` | Day of month | `1` – `31` |
| `day_of_week` | `TEXT` | `NOT NULL` | Full weekday name | `Monday` – `Sunday` |
| `is_weekend` | `INTEGER` | `NOT NULL`, `CHECK IN (0,1)` | Weekend flag | `0` (Weekday), `1` (Sat/Sun) |

---

## 3. `fact_nav`
**Source CSV:** `data/processed/nav_history.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `nav_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate row ID | Positive integer |
| `amfi_code` | `INTEGER` | `NOT NULL`, `FK -> dim_fund(amfi_code)` | Scheme AMFI code | Must exist in `dim_fund` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | Valuation date key | `YYYYMMDD` in `dim_date` |
| `date` | `TEXT` | `NOT NULL` | Valuation date (`YYYY-MM-DD`) | `2022-01-03` – `2026-05-29` |
| `nav` | `REAL` | `NOT NULL`, `CHECK > 0` | Net Asset Value per unit (INR) | `> 0` |
| *(Composite)* | — | `UNIQUE (amfi_code, date_key)` | One NAV per scheme per day | Enforced at DB level |

---

## 4. `fact_transactions`
**Source CSV:** `data/processed/investor_transactions.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `transaction_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate transaction ID | Positive integer |
| `investor_id` | `TEXT` | `NOT NULL` | Anonymized investor ID | `INV000001` – `INV005000` |
| `transaction_date` | `TEXT` | `NOT NULL` | Transaction execution date | `2024-01-01` – `2025-05-30` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | Transaction date key | `YYYYMMDD` in `dim_date` |
| `amfi_code` | `INTEGER` | `NOT NULL`, `FK -> dim_fund(amfi_code)` | Target scheme AMFI code | Must exist in `dim_fund` |
| `transaction_type` | `TEXT` | `NOT NULL`, `CHECK` | Standardized transaction type | `SIP`, `Lumpsum`, `Redemption` |
| `amount_inr` | `INTEGER` | `NOT NULL`, `CHECK > 0` | Transaction amount in INR | `400` – `597,498` |
| `state` | `TEXT` | `NOT NULL` | Investor state | 12 Indian states |
| `city` | `TEXT` | `NOT NULL` | Investor city | 24 Indian cities |
| `city_tier` | `TEXT` | `NOT NULL` | AMFI city classification | `T30`, `B30` |
| `age_group` | `TEXT` | `NOT NULL` | Investor age bracket | `18-25`, `26-35`, `36-45`, `46-55`, `56+` |
| `gender` | `TEXT` | `NOT NULL` | Investor gender | `Male`, `Female` |
| `annual_income_lakh` | `REAL` | `NOT NULL`, `CHECK >= 0` | Reported annual income (INR lakh) | `>= 0` |
| `payment_mode` | `TEXT` | `NOT NULL` | Payment channel | `UPI`, `Net Banking`, `Mandate`, `Cheque` |
| `kyc_status` | `TEXT` | `NOT NULL`, `CHECK` | Investor KYC compliance status | `Verified`, `Pending`, `Rejected` |

---

## 5. `fact_performance`
**Source CSV:** `data/processed/scheme_performance.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `amfi_code` | `INTEGER` | `PRIMARY KEY`, `FK -> dim_fund(amfi_code)` | Scheme AMFI code | Must exist in `dim_fund` |
| `scheme_name` | `TEXT` | `NOT NULL` | Scheme name | Matches `dim_fund.scheme_name` |
| `fund_house` | `TEXT` | `NOT NULL` | Fund house name | 10 fund houses |
| `category` | `TEXT` | `NOT NULL` | Scheme sub-category | 12 categories |
| `plan` | `TEXT` | `NOT NULL`, `CHECK` | Plan type | `Direct`, `Regular` |
| `return_1yr_pct` | `REAL` | — | 1-year annualized return (%) | `4.26` – `24.93` |
| `return_3yr_pct` | `REAL` | — | 3-year annualized return (%) | `5.14` – `23.39` |
| `return_5yr_pct` | `REAL` | — | 5-year annualized return (%) | `5.43` – `23.80` |
| `benchmark_3yr_pct` | `REAL` | — | 3-year benchmark return (%) | `3.96` – `22.16` |
| `alpha` | `REAL` | — | Jensen's Alpha vs. benchmark | Numeric |
| `beta` | `REAL` | — | Portfolio Beta | Numeric |
| `sharpe_ratio` | `REAL` | — | Risk-adjusted return (Sharpe) | Numeric |
| `sortino_ratio` | `REAL` | — | Downside risk-adjusted return | Numeric |
| `std_dev_ann_pct` | `REAL` | — | Annualized standard deviation (%) | Numeric |
| `max_drawdown_pct` | `REAL` | — | Maximum peak-to-trough drawdown (%) | `-33.50` – `-2.23` |
| `aum_crore` | `INTEGER` | `NOT NULL`, `CHECK >= 0` | Scheme AUM (INR crore) | `>= 0` |
| `expense_ratio_pct` | `REAL` | `NOT NULL`, `CHECK >= 0` | Total Expense Ratio (%) | `0.55` – `1.64` (validated `0.1–2.5%`) |
| `morningstar_rating` | `INTEGER` | `CHECK 1..5` | Morningstar star rating | `1` – `5` |
| `risk_grade` | `TEXT` | `NOT NULL` | Risk grade | `Low` to `Very High` |
| `is_anomaly_flagged` | `INTEGER` | `NOT NULL`, `CHECK IN (0,1)` | Cleaning pipeline anomaly flag | `0` (Normal), `1` (Flagged) |

---

## 6. `fact_aum`
**Source CSV:** `data/processed/aum_by_fund_house.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `aum_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate row ID | Positive integer |
| `date` | `TEXT` | `NOT NULL` | Reporting snapshot date | `2022-03-31` – `2025-12-31` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | Reporting date key | `YYYYMMDD` in `dim_date` |
| `fund_house` | `TEXT` | `NOT NULL` | AMC name | 10 fund houses |
| `aum_lakh_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | AUM in INR lakh crore | `>= 0` |
| `aum_crore` | `INTEGER` | `NOT NULL`, `CHECK >= 0` | AUM in INR crore | `>= 0` |
| `num_schemes` | `INTEGER` | `NOT NULL`, `CHECK >= 0` | Active schemes reported | `>= 0` |
| *(Composite)* | — | `UNIQUE (date_key, fund_house)` | One snapshot per AMC per date | Enforced at DB level |

---

## 7. `fact_monthly_sip_inflows`
**Source CSV:** `data/processed/monthly_sip_inflows.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `month` | `TEXT` | `PRIMARY KEY` | Reporting month (`YYYY-MM`) | `2022-01` – `2025-12` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | First-of-month date key (`YYYYMM01`) | `YYYYMM01` in `dim_date` |
| `sip_inflow_crore` | `INTEGER` | `NOT NULL`, `CHECK >= 0` | Monthly industry SIP inflow (INR crore) | `>= 0` |
| `active_sip_accounts_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Active SIP accounts (crore) | `>= 0` |
| `new_sip_accounts_lakh` | `REAL` | `NOT NULL`, `CHECK >= 0` | Newly registered SIPs (lakh) | `>= 0` |
| `sip_aum_lakh_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Total SIP-linked AUM (lakh crore) | `>= 0` |
| `yoy_growth_pct` | `REAL` | — | Year-over-Year SIP inflow growth (%) | `NULL` for first 12 months (`2022-01`..`2022-12`) |

---

## 8. `fact_category_inflows`
**Source CSV:** `data/processed/category_inflows.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `category_inflow_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate row ID | Positive integer |
| `month` | `TEXT` | `NOT NULL` | Reporting month (`YYYY-MM`) | `2024-04` – `2025-03` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | First-of-month date key | `YYYYMM01` in `dim_date` |
| `category` | `TEXT` | `NOT NULL` | Mutual fund category | 12 categories |
| `net_inflow_crore` | `REAL` | `NOT NULL` | Net category inflow (INR crore; negative = outflow) | Real number |
| *(Composite)* | — | `UNIQUE (month, category)` | One record per category per month | Enforced at DB level |

---

## 9. `fact_industry_folios`
**Source CSV:** `data/processed/industry_folio_count.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `month` | `TEXT` | `PRIMARY KEY` | Reporting month (`YYYY-MM`) | `2022-01` – `2025-12` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | First-of-month date key | `YYYYMM01` in `dim_date` |
| `total_folios_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Total industry folios (crore) | `>= 0` |
| `equity_folios_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Equity scheme folios (crore) | `>= 0` |
| `debt_folios_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Debt scheme folios (crore) | `>= 0` |
| `hybrid_folios_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Hybrid scheme folios (crore) | `>= 0` |
| `others_folios_crore` | `REAL` | `NOT NULL`, `CHECK >= 0` | Other scheme folios (crore) | `>= 0` |

---

## 10. `fact_portfolio_holdings`
**Source CSV:** `data/processed/portfolio_holdings.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `holding_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate row ID | Positive integer |
| `amfi_code` | `INTEGER` | `NOT NULL`, `FK -> dim_fund(amfi_code)` | Scheme AMFI code | 34 equity/hybrid schemes |
| `stock_symbol` | `TEXT` | `NOT NULL` | NSE/BSE ticker symbol | 30 stocks |
| `stock_name` | `TEXT` | `NOT NULL` | Company name | 30 companies |
| `sector` | `TEXT` | `NOT NULL` | Industry sector | 14 sectors |
| `weight_pct` | `REAL` | `NOT NULL`, `CHECK > 0` | Portfolio allocation weight (%) | `0.99` – `38.18` |
| `market_value_cr` | `REAL` | `NOT NULL`, `CHECK >= 0` | Holding market value (INR crore) | `>= 0` |
| `current_price_inr` | `REAL` | `NOT NULL`, `CHECK > 0` | Stock reference price (INR) | `> 0` |
| `portfolio_date` | `TEXT` | `NOT NULL` | Portfolio disclosure date | `2025-12-31` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | Disclosure date key | `20251231` |
| *(Composite)* | — | `UNIQUE (amfi_code, stock_symbol, portfolio_date)` | One holding per stock per scheme/date | Enforced at DB level |

---

## 11. `fact_benchmark_indices`
**Source CSV:** `data/processed/benchmark_indices.csv`

| Column | SQLite Type | Constraints | Business Definition | Allowed Values / Range |
| --- | --- | --- | --- | --- |
| `benchmark_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Surrogate row ID | Positive integer |
| `date` | `TEXT` | `NOT NULL` | Trading date (`YYYY-MM-DD`) | `2022-01-03` – `2026-05-29` |
| `date_key` | `INTEGER` | `NOT NULL`, `FK -> dim_date(date_key)` | Trading date key | `YYYYMMDD` in `dim_date` |
| `index_name` | `TEXT` | `NOT NULL` | Benchmark index identifier | `NIFTY50`, `NIFTY100`, `NIFTY_MIDCAP150`, `BSE_SMALLCAP`, `NIFTY500`, `CRISIL_LIQUID`, `CRISIL_GILT` |
| `close_value` | `REAL` | `NOT NULL`, `CHECK > 0` | Daily closing index level | `> 0` |
| *(Composite)* | — | `UNIQUE (date_key, index_name)` | One close per index per day | Enforced at DB level |
