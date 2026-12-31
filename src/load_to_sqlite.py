"""Day 2 SQLite Loader for Bluestock Mutual Fund Analytics.

Creates ``bluestock_mf.db`` from ``schema.sql``, populates ``dim_date`` from the
date span across all cleaned datasets, loads all 10 cleaned CSVs from
``data/processed/`` using SQLAlchemy and ``df.to_sql()``, enforces foreign keys,
and verifies row counts. Re-running this script is idempotent.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
DB_PATH = PROJECT_ROOT / "bluestock_mf.db"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def to_date_key(series: pd.Series) -> pd.Series:
    """Convert ISO YYYY-MM-DD strings to integer YYYYMMDD keys."""
    return pd.to_datetime(series).dt.strftime("%Y%m%d").astype(int)


def month_to_date_key(series: pd.Series) -> pd.Series:
    """Convert YYYY-MM strings to first-of-month integer YYYYMM01 keys."""
    return pd.to_datetime(series + "-01").dt.strftime("%Y%m%d").astype(int)


def build_dim_date(dfs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build dim_date covering the full min-to-max date span across fact datasets."""
    date_bounds: list[pd.Timestamp] = []

    for key, col in [
        ("nav_history", "date"),
        ("aum_by_fund_house", "date"),
        ("investor_transactions", "transaction_date"),
        ("portfolio_holdings", "portfolio_date"),
        ("benchmark_indices", "date"),
    ]:
        parsed = pd.to_datetime(dfs[key][col])
        date_bounds.extend([parsed.min(), parsed.max()])

    for key in ("monthly_sip_inflows", "category_inflows", "industry_folio_count"):
        parsed = pd.to_datetime(dfs[key]["month"] + "-01")
        date_bounds.extend([parsed.min(), parsed.max()])

    min_date = min(date_bounds).replace(day=1)
    max_date = max(date_bounds) + pd.offsets.MonthEnd(0)

    dates = pd.date_range(start=min_date, end=max_date, freq="D")
    dim_date = pd.DataFrame({"dt": dates})
    dim_date["date_key"] = dim_date["dt"].dt.strftime("%Y%m%d").astype(int)
    dim_date["date"] = dim_date["dt"].dt.strftime("%Y-%m-%d")
    dim_date["year"] = dim_date["dt"].dt.year
    dim_date["quarter"] = dim_date["dt"].dt.quarter
    dim_date["month"] = dim_date["dt"].dt.month
    dim_date["month_name"] = dim_date["dt"].dt.month_name()
    dim_date["day"] = dim_date["dt"].dt.day
    dim_date["day_of_week"] = dim_date["dt"].dt.day_name()
    dim_date["is_weekend"] = (dim_date["dt"].dt.day_of_week >= 5).astype(int)
    return dim_date.drop(columns=["dt"])


def create_database(db_path: Path, schema_path: Path) -> None:
    """Recreate SQLite database cleanly from schema.sql (idempotent)."""
    if db_path.exists():
        db_path.unlink()
    schema_sql = schema_path.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_sql)


def load_all_tables() -> None:
    """Load all cleaned CSVs into bluestock_mf.db and verify row counts."""
    csv_map = {
        "fund_master": PROCESSED_DIR / "fund_master.csv",
        "nav_history": PROCESSED_DIR / "nav_history.csv",
        "aum_by_fund_house": PROCESSED_DIR / "aum_by_fund_house.csv",
        "monthly_sip_inflows": PROCESSED_DIR / "monthly_sip_inflows.csv",
        "category_inflows": PROCESSED_DIR / "category_inflows.csv",
        "industry_folio_count": PROCESSED_DIR / "industry_folio_count.csv",
        "scheme_performance": PROCESSED_DIR / "scheme_performance.csv",
        "investor_transactions": PROCESSED_DIR / "investor_transactions.csv",
        "portfolio_holdings": PROCESSED_DIR / "portfolio_holdings.csv",
        "benchmark_indices": PROCESSED_DIR / "benchmark_indices.csv",
    }
    dfs = {name: pd.read_csv(path) for name, path in csv_map.items()}

    create_database(DB_PATH, SCHEMA_PATH)

    engine = create_engine(f"sqlite:///{DB_PATH}")

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    dim_date = build_dim_date(dfs)

    nav_df = dfs["nav_history"].copy()
    nav_df["date_key"] = to_date_key(nav_df["date"])

    tx_df = dfs["investor_transactions"].copy()
    tx_df["date_key"] = to_date_key(tx_df["transaction_date"])

    aum_df = dfs["aum_by_fund_house"].copy()
    aum_df["date_key"] = to_date_key(aum_df["date"])

    sip_df = dfs["monthly_sip_inflows"].copy()
    sip_df["date_key"] = month_to_date_key(sip_df["month"])

    cat_df = dfs["category_inflows"].copy()
    cat_df["date_key"] = month_to_date_key(cat_df["month"])

    fol_df = dfs["industry_folio_count"].copy()
    fol_df["date_key"] = month_to_date_key(fol_df["month"])

    hold_df = dfs["portfolio_holdings"].copy()
    hold_df["date_key"] = to_date_key(hold_df["portfolio_date"])

    bench_df = dfs["benchmark_indices"].copy()
    bench_df["date_key"] = to_date_key(bench_df["date"])

    load_plan: list[tuple[str, str, pd.DataFrame]] = [
        ("dim_fund", "fund_master.csv", dfs["fund_master"]),
        ("dim_date", "(generated)", dim_date),
        ("fact_nav", "nav_history.csv", nav_df),
        ("fact_transactions", "investor_transactions.csv", tx_df),
        ("fact_performance", "scheme_performance.csv", dfs["scheme_performance"]),
        ("fact_aum", "aum_by_fund_house.csv", aum_df),
        ("fact_monthly_sip_inflows", "monthly_sip_inflows.csv", sip_df),
        ("fact_category_inflows", "category_inflows.csv", cat_df),
        ("fact_industry_folios", "industry_folio_count.csv", fol_df),
        ("fact_portfolio_holdings", "portfolio_holdings.csv", hold_df),
        ("fact_benchmark_indices", "benchmark_indices.csv", bench_df),
    ]

    with engine.begin() as conn:
        for table_name, _src, frame in load_plan:
            frame.to_sql(
                table_name,
                con=conn,
                if_exists="append",
                index=False,
                chunksize=5000,
            )

        fk_check = conn.execute(text("PRAGMA foreign_key_check;")).fetchall()
        if fk_check:
            raise RuntimeError(f"Foreign key violations detected: {fk_check[:5]}")

        print("\n" + "=" * 72)
        print(f"{'Table':<26} {'Source CSV':<28} {'CSV Rows':>8} {'DB Rows':>8} {'Match'}")
        print("-" * 72)
        all_matched = True
        for table_name, src, frame in load_plan:
            db_count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
            expected = len(frame)
            matched = db_count == expected
            all_matched = all_matched and matched
            print(f"{table_name:<26} {src:<28} {expected:>8,} {db_count:>8,} {'OK' if matched else 'MISMATCH'}")
        print("=" * 72)

        if not all_matched:
            raise RuntimeError("Row count mismatch between CSVs and SQLite tables!")

    engine.dispose()
    logger.info("Successfully loaded and verified %s", DB_PATH)


if __name__ == "__main__":
    load_all_tables()
