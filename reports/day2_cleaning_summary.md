# Day 2 Data Cleaning Summary

| Output CSV | Raw Rows | Cleaned Rows | Dups Removed | Forward-Filled | Invalid Dropped | Anomalies Flagged | Notes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `fund_master.csv` | 40 | 40 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
| `nav_history.csv` | 46,000 | 46,000 | 0 | 0 | 0 | 0 | All dates valid ISO YYYY-MM-DD; all NAV > 0; 0 duplicates |
| `aum_by_fund_house.csv` | 90 | 90 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
| `monthly_sip_inflows.csv` | 48 | 48 | 0 | 0 | 0 | 0 | Retained 12 expected/valid nulls: {'yoy_growth_pct': 12} |
| `category_inflows.csv` | 144 | 144 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
| `industry_folio_count.csv` | 21 | 21 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
| `scheme_performance.csv` | 40 | 40 | 0 | 0 | 0 | 0 | All return columns numeric; expense_ratio_pct within 0.55%-1.64% |
| `investor_transactions.csv` | 32,778 | 32,778 | 0 | 0 | 0 | 0 | All transaction_type, KYC, dates, and amounts (> 0) validated |
| `portfolio_holdings.csv` | 322 | 322 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
| `benchmark_indices.csv` | 8,050 | 8,050 | 0 | 0 | 0 | 0 | Clean: 0 nulls, 0 duplicates, types standardized |
