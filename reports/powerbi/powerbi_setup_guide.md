# Power BI Desktop Setup Guide — Bluestock Mutual Fund Analytics

This guide provides the exact CSV imports, star-schema relationships, verified DAX measures, theme setup, and KPI reconciliation notes for building the Day 6 Power BI Desktop dashboard.

---

## 1. Apply the Bluestock Brand Theme

1. Open **Power BI Desktop**.
2. Go to **View** → **Themes** dropdown → **Browse for themes**.
3. Select [`bluestock_theme.json`](bluestock_theme.json).

Brand palette applied by the theme:
- **Indigo (Primary):** `#414BEA` (primary series, table headers, card callouts)
- **Orange (Accent):** `#F05537` (accent series, negative/outflow highlights)
- **Ink (Dark Text):** `#222222` (titles, axis labels, table values)
- **Mist (Secondary/Borders):** `#D9E2FF` (visual borders, gridlines)
- **Paper (Background):** `#F6F5F5` (page canvas & alternate table rows)
- **Supporting Colors:** `#012970`, `#6F42C1`, `#198754`, `#6C757D`

---

## 2. CSVs to Import into Power BI Desktop

Import all **10 cleaned CSVs** from `data/processed/` plus the **3 analytics output CSVs** from the repository root (**13 CSVs total**):

| # | File Path | Recommended Power BI Table Name | Rows | Role |
|---:|---|---|---:|---|
| 1 | `data/processed/fund_master.csv` | `fund_master` | 40 | Dimension (Schemes) |
| 2 | `data/processed/nav_history.csv` | `nav_history` | 46,000 | Fact (Daily NAVs) |
| 3 | `data/processed/aum_by_fund_house.csv` | `aum_by_fund_house` | 90 | Fact (AMC AUM Snapshots) |
| 4 | `data/processed/monthly_sip_inflows.csv` | `monthly_sip_inflows` | 48 | Fact (Industry Monthly SIP) |
| 5 | `data/processed/category_inflows.csv` | `category_inflows` | 144 | Fact (Monthly Category Flows) |
| 6 | `data/processed/industry_folio_count.csv` | `industry_folio_count` | 21 | Fact (Industry Folios) |
| 7 | `data/processed/scheme_performance.csv` | `scheme_performance` | 40 | Fact / Extension (Reported Perf) |
| 8 | `data/processed/investor_transactions.csv` | `investor_transactions` | 32,778 | Fact (Investor Transactions) |
| 9 | `data/processed/portfolio_holdings.csv` | `portfolio_holdings` | 322 | Fact (Stock Holdings) |
| 10 | `data/processed/benchmark_indices.csv` | `benchmark_indices` | 8,050 | Fact (Benchmark Indices) |
| 11 | `fund_scorecard.csv` | `fund_scorecard` | 40 | Analytics (NAV-Derived Scorecard) |
| 12 | `alpha_beta.csv` | `alpha_beta` | 40 | Analytics (Regression Alpha/Beta) |
| 13 | `var_cvar_report.csv` | `var_cvar_report` | 40 | Analytics (95% VaR / CVaR) |

### Create a Shared `DimDate` Table (Calculated Table)

In Power BI Desktop (**Modeling** → **New Table**), create a unified date dimension covering `2022-01-01` through `2026-05-31`:

```dax
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2022, 1, 1 ), DATE ( 2026, 5, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & FORMAT ( [Date], "Q" ),
    "MonthNum", MONTH ( [Date] ),
    "MonthName", FORMAT ( [Date], "MMM" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "DateKey", VALUE ( FORMAT ( [Date], "YYYYMMDD" ) )
)
```

Mark `DimDate` as a **Date Table** (**Table tools** → **Mark as date table** → select `DimDate[Date]`).

### Prepare Monthly Date Columns in Power Query (M)

Three monthly tables use `month` (`YYYY-MM` text) instead of a full `date` column:
- `monthly_sip_inflows`
- `category_inflows`
- `industry_folio_count`

In **Power Query Editor** (**Add Column** → **Custom Column**), add a `date` column (typed as **Date**) to each of those three tables:

```powerquery
Date.FromText([month] & "-01")
```

---

## 3. Data Model Keys & Relationships

### Primary Keys & Foreign Keys

| Table | Primary Key | Foreign Key (`amfi_code`) | Foreign Key (`date`) | Relationship to `fund_master` | Relationship to `DimDate` |
|---|---|---|---|---|---|
| `fund_master` | `amfi_code` | — | — | — | — |
| `DimDate` | `Date` | — | — | — | — |
| `nav_history` | (`amfi_code`, `date`) | `amfi_code` | `date` | Many-to-One (`* : 1`) | Many-to-One (`* : 1`) |
| `investor_transactions` | *(Row grain)* | `amfi_code` | `transaction_date` | Many-to-One (`* : 1`) | Many-to-One (`* : 1`) |
| `portfolio_holdings` | (`amfi_code`, `stock_symbol`, `portfolio_date`) | `amfi_code` | `portfolio_date` | Many-to-One (`* : 1`) | Many-to-One (`* : 1`) |
| `scheme_performance` | `amfi_code` | `amfi_code` | — | One-to-One (`1 : 1`) | — |
| `fund_scorecard` | `amfi_code` | `amfi_code` | — | One-to-One (`1 : 1`) | — |
| `alpha_beta` | `amfi_code` | `amfi_code` | — | One-to-One (`1 : 1`) | — |
| `var_cvar_report` | `amfi_code` | `amfi_code` | — | One-to-One (`1 : 1`) | — |
| `aum_by_fund_house` | (`date`, `fund_house`) | — | `date` | — *(or bridge on `fund_house`)* | Many-to-One (`* : 1`) |
| `benchmark_indices` | (`date`, `index_name`) | — | `date` | — | Many-to-One (`* : 1`) |
| `monthly_sip_inflows` | `month` | — | `date` *(from `month`)* | — | Many-to-One (`* : 1`) |
| `category_inflows` | (`month`, `category`) | — | `date` *(from `month`)* | — | Many-to-One (`* : 1`) |
| `industry_folio_count` | `month` | — | `date` *(from `month`)* | — | Many-to-One (`* : 1`) |

> **Tip:** Set all `fund_master` and `DimDate` relationships to **Single** cross-filter direction (from dimension to fact). Avoid bi-directional filtering to prevent ambiguous paths.

---

## 4. Verified Copy-Paste DAX Measures

Create a dedicated `_Measures` table (**Home** → **Enter Data** → name it `_Measures`) and paste the measures below.

### 4.1 Industry & Fund Overview KPIs

```dax
Total AUM (Latest Date, L Cr) =
VAR LatestDate = MAX ( aum_by_fund_house[date] )
RETURN
    CALCULATE (
        SUM ( aum_by_fund_house[aum_lakh_crore] ),
        aum_by_fund_house[date] = LatestDate
    )
```

```dax
Total AUM (Latest Date, Cr) =
VAR LatestDate = MAX ( aum_by_fund_house[date] )
RETURN
    CALCULATE (
        SUM ( aum_by_fund_house[aum_crore] ),
        aum_by_fund_house[date] = LatestDate
    )
```

```dax
SIP Inflow (Dec 2025 Peak, Cr) =
CALCULATE (
    SUM ( monthly_sip_inflows[sip_inflow_crore] ),
    monthly_sip_inflows[month] = "2025-12"
)
```

```dax
Latest Monthly SIP Inflow (Cr) =
VAR LatestMonth = MAX ( monthly_sip_inflows[month] )
RETURN
    CALCULATE (
        SUM ( monthly_sip_inflows[sip_inflow_crore] ),
        monthly_sip_inflows[month] = LatestMonth
    )
```

```dax
Latest Folios (Cr) =
VAR LatestMonth = MAX ( industry_folio_count[month] )
RETURN
    CALCULATE (
        SUM ( industry_folio_count[total_folios_crore] ),
        industry_folio_count[month] = LatestMonth
    )
```

```dax
Scheme Count =
DISTINCTCOUNT ( fund_master[amfi_code] )
```

```dax
Industry Schemes (Latest AMC Snapshot) =
VAR LatestDate = MAX ( aum_by_fund_house[date] )
RETURN
    CALCULATE (
        SUM ( aum_by_fund_house[num_schemes] ),
        aum_by_fund_house[date] = LatestDate
    )
```

### 4.2 Investor Transactions KPIs (`investor_transactions`)

```dax
Total Transaction Amount (INR) =
SUM ( investor_transactions[amount_inr] )
```

```dax
Total Transaction Amount (Cr) =
DIVIDE ( [Total Transaction Amount (INR)], 10000000, 0 )
```

```dax
Avg SIP Amount (INR) =
CALCULATE (
    AVERAGE ( investor_transactions[amount_inr] ),
    investor_transactions[transaction_type] = "SIP"
)
```

```dax
Gross Inflow (INR) =
CALCULATE (
    SUM ( investor_transactions[amount_inr] ),
    investor_transactions[transaction_type] IN { "SIP", "Lumpsum" }
)
```

```dax
Total Redemptions (INR) =
CALCULATE (
    SUM ( investor_transactions[amount_inr] ),
    investor_transactions[transaction_type] = "Redemption"
)
```

```dax
Net Inflow (INR) =
[Gross Inflow (INR)] - [Total Redemptions (INR)]
```

```dax
Net Inflow (Cr) =
DIVIDE ( [Net Inflow (INR)], 10000000, 0 )
```

### 4.3 Performance & Risk KPIs (`scheme_performance` & `fund_scorecard`)

> **Formatting Note:** `scheme_performance` stores percentages as whole numbers (e.g., `12.36` = `12.36%`), whereas `fund_scorecard` stores them as decimals (e.g., `0.3399` = `33.99%`). Both sets of measures are provided below—use the one matching your visual's source table.

```dax
-- From scheme_performance (pre-reported figures, divide by 100 for Power BI % format)
Avg 3Y Return (%) =
DIVIDE ( AVERAGE ( scheme_performance[return_3yr_pct] ), 100, 0 )
```

```dax
Avg Annualized StdDev (%) =
DIVIDE ( AVERAGE ( scheme_performance[std_dev_ann_pct] ), 100, 0 )
```

```dax
Avg Sharpe Ratio (Reported) =
AVERAGE ( scheme_performance[sharpe_ratio] )
```

```dax
Avg Max Drawdown (%) =
DIVIDE ( AVERAGE ( scheme_performance[max_drawdown_pct] ), 100, 0 )
```

```dax
-- From fund_scorecard (computed from daily nav_history.csv; already decimal)
Scorecard 3Y CAGR (%) =
AVERAGE ( fund_scorecard[cagr_3yr] )
```

```dax
Scorecard Sharpe Ratio =
AVERAGE ( fund_scorecard[sharpe_ratio] )
```

```dax
Scorecard Max Drawdown (%) =
AVERAGE ( fund_scorecard[max_drawdown] )
```

```dax
-- Dynamic Return over selected date range from nav_history
NAV Period Return (%) =
VAR MinDate = MIN ( nav_history[date] )
VAR MaxDate = MAX ( nav_history[date] )
VAR StartNAV =
    CALCULATE ( AVERAGE ( nav_history[nav] ), nav_history[date] = MinDate )
VAR EndNAV =
    CALCULATE ( AVERAGE ( nav_history[nav] ), nav_history[date] = MaxDate )
RETURN
    DIVIDE ( EndNAV - StartNAV, StartNAV, BLANK () )
```

---

## 5. KPI Target vs. Actual CSV Value Reconciliation

When presenting the dashboard, note these exact differences between high-level industry headline figures in the assignment brief and the actual numbers in the project CSVs:

| KPI | Assignment Brief / Industry Headline | Exact CSV Value | Source File & Explanation |
|---|---|---|---|
| **Total AUM** | ~₹81 Lakh Cr (AMFI full industry) | **₹62.74 Lakh Cr** (`6,274,000` Cr) | `data/processed/aum_by_fund_house.csv` (`2025-12-31`) covers the **top 10 AMCs** only, not all 40+ AMFI fund houses. *(Note: `scheme_performance.csv` sums to `1,043,664` Cr = ₹10.44 L Cr across the 40 tracked schemes.)* |
| **SIP Inflow (Dec 2025 Peak)** | ₹31,002 Cr | **₹31,002 Cr** | `data/processed/monthly_sip_inflows.csv` (`month = 2025-12`). Exact match (`active_sip_accounts_crore = 9.35`, `sip_aum_lakh_crore = 15.90` L Cr, `yoy_growth_pct = 17.17%`). |
| **Latest Folios** | ~26.12 Cr | **26.12 Cr** | `data/processed/industry_folio_count.csv` (`month = 2025-12`): Equity `18.28` Cr, Debt `3.66` Cr, Hybrid `1.57` Cr, Others `2.61` Cr. |
| **Scheme Count** | 40 tracked schemes | **40 schemes** (`fund_master.csv`) / **1,522 AMC schemes** (`aum_by_fund_house.csv`) | `fund_master.csv` tracks **40 curated schemes** across 10 AMCs and 12 sub-categories; `aum_by_fund_house.csv` (`2025-12-31`) reports **1,522** total active schemes across those 10 AMCs. |
| **Transactions** | Sampled retail flow | **₹352.16 Cr** total (`₹3,521,580,430`) | `data/processed/investor_transactions.csv` (32,778 rows, `2024-01-01` to `2025-05-30`). Avg SIP = **₹11,018.13**; Net Inflow (`SIP + Lumpsum - Redemption`) = **₹103.25 Cr** (`₹1,032,529,448`). |
| **Performance & Risk** | Scheme-level metrics | **Reported (`scheme_performance.csv`) vs. Computed (`fund_scorecard.csv`)** | `scheme_performance.csv` avg: 3Y Return **14.09%**, StdDev **14.96%**, Sharpe **1.36**, Max Drawdown **-19.20%**. `fund_scorecard.csv` (computed from `nav_history.csv`) avg: 3Y CAGR **16.41%**, Sharpe **0.54**, Max Drawdown **-17.87%**. |
