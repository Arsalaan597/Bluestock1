# Bluestock Mutual Fund Industry & Performance Analytics

An end-to-end financial data analytics capstone project for **Bluestock Fintech**, combining Python ETL pipelines, a normalized SQLite star schema, quantitative risk-adjusted fund scoring (Sharpe, Sortino, OLS Alpha/Beta, 95% Historical VaR/CVaR), a risk-profiled fund recommender, and a 5-page Power BI Desktop dashboard.

---

## Key Headline KPIs & Scope Notes

| Metric | Verified Value | Scope & Source Context |
|---|---|---|
| **Top-10 AMCs AUM** | **₹62.74 Lakh Cr** | Dec 2025 snapshot (`data/processed/aum_by_fund_house.csv`, `1,522` active schemes across top 10 AMCs vs. `~₹81L Cr` full AMFI industry) |
| **Dec 2025 SIP Peak** | **₹31,002 Cr** | `data/processed/monthly_sip_inflows.csv` (`9.35 Cr` active SIP accounts, `₹15.90L Cr` SIP AUM, `+17.17%` YoY) |
| **Industry Folios** | **26.12 Cr** | Dec 2025 (`data/processed/industry_folio_count.csv`): Equity `18.28 Cr`, Debt `3.66 Cr`, Hybrid `1.57 Cr`, Others `2.61 Cr` |
| **Tracked Scheme Universe** | **40 Schemes** | `data/processed/fund_master.csv` (`10` AMCs, `12` sub-categories: `34` Equity, `6` Debt; `46,000` daily NAV rows from Jan 2022–May 2026) |
| **Sampled Retail Transactions** | **₹352.16 Cr** | `32,778` transactions across `5,000` investors (Jan 2024–May 2025); `₹103.25 Cr` net inflow; avg SIP `₹11,018` |
| **FY25 Top Category Flows** | **₹4,51,275 Cr** (Liquid) | `data/processed/category_inflows.csv` (Apr 2024–Mar 2025); Equity led by Sectoral/Thematic (`₹1,03,829 Cr`) & Flexi Cap (`₹63,989 Cr`) |

---

## Repository Structure

```text
bluestock/
├── bluestock_mf_dashboard.Report/        # Power BI PBIR report definition (5 pages)
├── bluestock_mf_dashboard.SemanticModel/ # Power BI semantic model definition
├── dashboard/
│   ├── bluestock_mf_dashboard.pbix       # Power BI Desktop workbook
│   └── Dashboard.pdf                     # Exported 5-page Power BI dashboard PDF
├── data/
│   ├── raw/                              # Raw AMFI NAVs & industry CSV disclosures
│   └── processed/                        # 10 cleaned analytical CSVs
├── notebooks/
│   ├── EDA_Analysis.ipynb                # Industry, SIP, flow, & demographic EDA
│   ├── Performance_Analytics.ipynb       # Composite fund scorecard & benchmark analysis
│   └── Advanced_Analytics.ipynb          # OLS Alpha/Beta, 95% VaR/CVaR, & rolling Sharpe
├── reports/
│   ├── eda_charts/                       # 19 publication-ready PNG charts
│   ├── powerbi/                          # Bluestock theme JSON, logo.webp, & setup guide
│   ├── Final_Report.pdf                  # Executive capstone report (D7)
│   └── Presentation.pptx                 # 12-slide widescreen presentation deck (D7)
├── scripts/
│   ├── data_ingestion.py                 # Raw data consolidation
│   ├── live_nav_fetch.py                 # Live AMFI NAV fetcher
│   └── recommender.py                    # Risk-profiled Sharpe-ranked fund recommender CLI
├── sql/
│   ├── schema.sql                        # SQLite star schema DDL
│   └── queries.sql                       # Analytical SQL queries
├── src/
│   ├── clean_data.py                     # Calendar ffill(), validation, & standardization
│   ├── load_to_sqlite.py                 # Loads processed CSVs into bluestock_mf.db
│   ├── check_relationships.py            # Foreign-key & schema integrity checks
│   ├── explore_fund_master.py            # Scheme universe exploration
│   ├── inspect_data.py                   # Raw dataset profiling
│   ├── live_nav_fetch.py                 # AMFI feed helper
│   └── validate_amfi.py                  # AMFI code validation
├── alpha_beta.csv                        # OLS Alpha/Beta & tracking error (40 schemes)
├── fund_scorecard.csv                    # 5-factor composite fund scorecard (40 schemes)
├── var_cvar_report.csv                   # 95% historical daily VaR & CVaR (40 schemes)
├── data_dictionary.md                    # Column-level schema documentation
├── requirements.txt                      # Python dependencies
└── .gitignore                            # Ignores .venv/, __pycache__/, and *.db
```

---

## Tech Stack & Running the Pipeline

- **Language & Analytics:** Python 3.13 (`pandas`, `numpy`, `scipy`, `matplotlib`, `seaborn`, `plotly`, `SQLAlchemy`)
- **Database:** SQLite (`bluestock_mf.db` generated locally from `sql/schema.sql`; excluded from Git via `*.db`)
- **BI & Reporting:** Power BI Desktop (DAX + Power Query), `reportlab`, `python-pptx`

### Quick Start

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run ETL & build local SQLite star schema (bluestock_mf.db)
python scripts/data_ingestion.py
python src/clean_data.py
python src/load_to_sqlite.py

# 4. Run the risk-profiled fund recommender CLI
python scripts/recommender.py --risk Moderate --top-n 3
```

---

## Power BI Dashboard Overview

Open [`dashboard/bluestock_mf_dashboard.pbix`](dashboard/bluestock_mf_dashboard.pbix) (or view the static export [`dashboard/Dashboard.pdf`](dashboard/Dashboard.pdf)) styled with [`reports/powerbi/bluestock_theme.json`](reports/powerbi/bluestock_theme.json):

1. **Industry Overview:** Top-10 AMCs AUM (`₹62.74L Cr`), Dec 2025 SIP peak (`₹31,002 Cr`), and `26.12 Cr` folios.
2. **Fund Performance:** 40-scheme risk-return scatter, composite scorecard rankings, and expense ratio comparison.
3. **Investor Analytics:** Age, gender, T30 vs. B30 city split, state-level volume, and payment mode breakdown.
4. **SIP & Market Trends:** 48-month SIP inflow trajectory, YoY growth (`+17.17%`), and FY25 category net inflows.
5. **NAV Detail (Drill-Through):** Right-click any scheme to inspect its 2022–2026 daily NAV curve, 95% VaR/CVaR, and stock holdings.

---

## Capstone Deliverables (D7)

- **Executive Report:** [`reports/Final_Report.pdf`](reports/Final_Report.pdf)
- **Presentation Deck:** [`reports/Presentation.pptx`](reports/Presentation.pptx) (12 slides, 16:9 Bluestock branding)
- **Power BI Dashboard:** [`dashboard/bluestock_mf_dashboard.pbix`](dashboard/bluestock_mf_dashboard.pbix) & [`dashboard/Dashboard.pdf`](dashboard/Dashboard.pdf)
