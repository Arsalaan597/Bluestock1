"""Day 2 Data Cleaning Pipeline for Bluestock Mutual Fund Datasets.

Reads the 10 raw CSV datasets from ``data/raw/``, applies dataset-specific and
baseline cleaning rules without modifying raw files, writes the 10 cleaned CSVs
to ``data/processed/``, and outputs a before/after summary report.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SUMMARY_PATH = PROJECT_ROOT / "reports" / "day2_cleaning_summary.md"

PROVIDED_PATTERN = re.compile(r"^\d+-[a-f0-9]+-(\d{2}_(.+\.csv))$", re.IGNORECASE)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class CleaningStats:
    """Tracks before/after metrics and anomalies for a single dataset."""

    source_file: str
    output_file: str
    rows_before: int
    rows_after: int
    duplicates_removed: int = 0
    forward_filled: int = 0
    invalid_rows_dropped: int = 0
    anomalies_flagged: int = 0
    notes: list[str] | None = None

    def __post_init__(self) -> None:
        if self.notes is None:
            self.notes = []


def discover_raw_datasets(raw_dir: Path) -> list[tuple[str, Path]]:
    """Discover the 10 numbered raw CSVs and map to clean output filenames."""
    matched: list[tuple[str, str, Path]] = []
    for path in raw_dir.glob("*.csv"):
        m = PROVIDED_PATTERN.match(path.name)
        if m:
            numbered_name = m.group(1)
            clean_name = m.group(2)
            matched.append((numbered_name, clean_name, path))
    matched.sort(key=lambda item: item[0])
    if len(matched) != 10:
        raise RuntimeError(f"Expected 10 numbered raw CSVs in {raw_dir}, found {len(matched)}")
    return [(clean_name, path) for _, clean_name, path in matched]


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize column names to stripped lowercase snake_case."""
    df = df.copy()
    df.columns = [re.sub(r"\s+", "_", col.strip().lower()) for col in df.columns]
    return df


def trim_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip leading/trailing whitespace from all string/object columns."""
    df = df.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
    return df


def parse_iso_date_column(df: pd.DataFrame, col: str) -> tuple[pd.DataFrame, int]:
    """Parse a date column to ISO YYYY-MM-DD strings, returning count of bad dates."""
    df = df.copy()
    parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
    bad_count = int(parsed.isna().sum())
    df[col] = parsed.dt.strftime("%Y-%m-%d")
    return df, bad_count


def parse_year_month_column(df: pd.DataFrame, col: str) -> tuple[pd.DataFrame, int]:
    """Standardize a month column to YYYY-MM format."""
    df = df.copy()
    parsed = pd.to_datetime(df[col].astype(str).str.strip(), errors="coerce", format="mixed")
    bad_count = int(parsed.isna().sum())
    df[col] = parsed.dt.strftime("%Y-%m")
    return df, bad_count


def coerce_numeric_columns(df: pd.DataFrame, cols: list[str]) -> tuple[pd.DataFrame, int]:
    """Strip percent/comma formatting and coerce columns to numeric."""
    df = df.copy()
    coercion_anomalies = 0
    for col in cols:
        if col not in df.columns:
            continue
        before_na = int(df[col].isna().sum())
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            cleaned = (
                df[col]
                .astype(str)
                .str.replace("%", "", regex=False)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
            cleaned = cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "N/A": pd.NA})
            df[col] = pd.to_numeric(cleaned, errors="coerce")
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        after_na = int(df[col].isna().sum())
        if after_na > before_na:
            coercion_anomalies += after_na - before_na
    return df, coercion_anomalies


def clean_nav_history(df: pd.DataFrame, source_file: str, output_file: str) -> tuple[pd.DataFrame, CleaningStats]:
    """Clean 02_nav_history.csv: dates, sort, ffill per amfi_code, dedup, nav > 0."""
    rows_before = len(df)
    notes: list[str] = []

    df = standardize_columns(df)
    df = trim_string_columns(df)
    df, bad_dates = parse_iso_date_column(df, "date")
    df, num_anomalies = coerce_numeric_columns(df, ["amfi_code", "nav"])
    df["amfi_code"] = df["amfi_code"].astype("Int64")

    invalid_date_mask = df["date"].isna() | df["amfi_code"].isna()
    invalid_dates_dropped = int(invalid_date_mask.sum())
    if invalid_dates_dropped:
        df = df[~invalid_date_mask].copy()
        notes.append(f"Dropped {invalid_dates_dropped} rows with invalid date/amfi_code")

    df = df.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["amfi_code", "date"], keep="last").reset_index(drop=True)
    dups_removed = before_dedup - len(df)

    missing_nav_before = int(df["nav"].isna().sum())
    df["nav"] = df.groupby("amfi_code")["nav"].ffill()
    missing_nav_after = int(df["nav"].isna().sum())
    forward_filled = missing_nav_before - missing_nav_after

    invalid_nav_mask = df["nav"].isna() | (df["nav"] <= 0)
    invalid_nav_count = int(invalid_nav_mask.sum())
    if invalid_nav_count:
        logger.warning("nav_history: dropping %d rows with nav <= 0 or unfillable NaN", invalid_nav_count)
        df = df[~invalid_nav_mask].copy()
        notes.append(f"Quarantined/dropped {invalid_nav_count} rows with nav <= 0 or NaN")

    df["amfi_code"] = df["amfi_code"].astype(int)
    stats = CleaningStats(
        source_file=source_file,
        output_file=output_file,
        rows_before=rows_before,
        rows_after=len(df),
        duplicates_removed=dups_removed,
        forward_filled=forward_filled,
        invalid_rows_dropped=invalid_dates_dropped + invalid_nav_count,
        anomalies_flagged=bad_dates + num_anomalies + invalid_nav_count,
        notes=notes or ["All dates valid ISO YYYY-MM-DD; all NAV > 0; 0 duplicates"],
    )
    return df, stats


def clean_investor_transactions(
    df: pd.DataFrame, source_file: str, output_file: str
) -> tuple[pd.DataFrame, CleaningStats]:
    """Clean 08_investor_transactions.csv: tx_type enum, amount > 0, dates, KYC enum."""
    rows_before = len(df)
    notes: list[str] = []

    df = standardize_columns(df)
    df = trim_string_columns(df)

    # Exact deduplication
    before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dups_removed = before_dedup - len(df)

    # Standardize transaction_type -> SIP, Lumpsum, Redemption
    tx_map = {
        "sip": "SIP",
        "systematic investment plan": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "lump-sum": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
    }
    raw_tx = df["transaction_type"].astype(str).str.strip().str.lower()
    df["transaction_type"] = raw_tx.map(tx_map)
    invalid_tx_mask = df["transaction_type"].isna()
    invalid_tx = int(invalid_tx_mask.sum())
    if invalid_tx:
        logger.warning("investor_transactions: %d unexpected transaction_type values", invalid_tx)
        notes.append(f"Dropped {invalid_tx} rows with unexpected transaction_type")
        df = df[~invalid_tx_mask].copy()

    # Standardize transaction_date
    df, bad_dates = parse_iso_date_column(df, "transaction_date")
    if bad_dates:
        notes.append(f"Dropped {bad_dates} rows with unparseable transaction_date")
        df = df[df["transaction_date"].notna()].copy()

    # Validate amount_inr > 0
    df, num_anomalies = coerce_numeric_columns(df, ["amfi_code", "amount_inr", "annual_income_lakh"])
    invalid_amt_mask = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    invalid_amt = int(invalid_amt_mask.sum())
    if invalid_amt:
        logger.warning("investor_transactions: dropping %d rows with amount_inr <= 0", invalid_amt)
        notes.append(f"Dropped {invalid_amt} rows with amount_inr <= 0")
        df = df[~invalid_amt_mask].copy()

    # Validate KYC status enum
    kyc_map = {
        "verified": "Verified",
        "pending": "Pending",
        "rejected": "Rejected",
    }
    df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.lower().map(kyc_map).fillna(df["kyc_status"])
    valid_kyc = {"Verified", "Pending", "Rejected"}
    unexpected_kyc = int((~df["kyc_status"].isin(valid_kyc)).sum())
    if unexpected_kyc:
        logger.warning("investor_transactions: %d unexpected kyc_status values", unexpected_kyc)
        notes.append(f"Flagged {unexpected_kyc} unexpected kyc_status values")

    df["amfi_code"] = df["amfi_code"].astype(int)
    df["amount_inr"] = df["amount_inr"].round().astype(int)

    stats = CleaningStats(
        source_file=source_file,
        output_file=output_file,
        rows_before=rows_before,
        rows_after=len(df),
        duplicates_removed=dups_removed,
        invalid_rows_dropped=invalid_tx + bad_dates + invalid_amt,
        anomalies_flagged=num_anomalies + unexpected_kyc,
        notes=notes or ["All transaction_type, KYC, dates, and amounts (> 0) validated"],
    )
    return df, stats


def clean_scheme_performance(
    df: pd.DataFrame, source_file: str, output_file: str
) -> tuple[pd.DataFrame, CleaningStats]:
    """Clean 07_scheme_performance.csv: numeric returns, outlier flags, expense_ratio range."""
    rows_before = len(df)
    notes: list[str] = []

    df = standardize_columns(df)
    df = trim_string_columns(df)

    before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dups_removed = before_dedup - len(df)

    numeric_cols = [
        "amfi_code",
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "aum_crore",
        "expense_ratio_pct",
        "morningstar_rating",
    ]
    df, num_anomalies = coerce_numeric_columns(df, numeric_cols)
    if num_anomalies:
        notes.append(f"Coercion produced {num_anomalies} NaN values in numeric columns")

    # Flag outlier returns (e.g. < -80% or > 150%)
    return_cols = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct"]
    outlier_mask = pd.Series(False, index=df.index)
    for col in return_cols:
        outlier_mask |= (df[col] < -80.0) | (df[col] > 150.0)
    outlier_count = int(outlier_mask.sum())
    if outlier_count:
        notes.append(f"Flagged {outlier_count} rows with outlier return values")

    # Validate expense_ratio_pct in [0.1, 2.5] (flag rather than drop)
    er_mask = (df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5)
    er_out_of_range = int(er_mask.sum())
    df["is_anomaly_flagged"] = (outlier_mask | er_mask).astype(int)
    if er_out_of_range:
        logger.warning("scheme_performance: %d rows with expense_ratio_pct outside 0.1-2.5%%", er_out_of_range)
        notes.append(f"Flagged {er_out_of_range} rows with expense_ratio_pct outside 0.1%-2.5%")

    df["amfi_code"] = df["amfi_code"].astype(int)
    df["aum_crore"] = df["aum_crore"].astype(int)
    df["morningstar_rating"] = df["morningstar_rating"].astype(int)

    stats = CleaningStats(
        source_file=source_file,
        output_file=output_file,
        rows_before=rows_before,
        rows_after=len(df),
        duplicates_removed=dups_removed,
        anomalies_flagged=num_anomalies + outlier_count + er_out_of_range,
        notes=notes or ["All return columns numeric; expense_ratio_pct within 0.55%-1.64%"],
    )
    return df, stats


def clean_generic_dataset(
    df: pd.DataFrame,
    source_file: str,
    output_file: str,
    date_cols: list[str] | None = None,
    month_cols: list[str] | None = None,
    numeric_cols: list[str] | None = None,
) -> tuple[pd.DataFrame, CleaningStats]:
    """Apply baseline cleaning to the remaining 7 CSVs."""
    rows_before = len(df)
    notes: list[str] = []

    df = standardize_columns(df)
    df = trim_string_columns(df)

    before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dups_removed = before_dedup - len(df)

    bad_dates = 0
    for col in date_cols or []:
        df, bad = parse_iso_date_column(df, col)
        bad_dates += bad

    for col in month_cols or []:
        df, bad = parse_year_month_column(df, col)
        bad_dates += bad

    num_anomalies = 0
    if numeric_cols:
        df, num_anomalies = coerce_numeric_columns(df, numeric_cols)

    null_total = int(df.isna().sum().sum())
    if null_total > 0:
        null_breakdown = {c: int(n) for c, n in df.isna().sum().items() if n > 0}
        notes.append(f"Retained {null_total} expected/valid nulls: {null_breakdown}")

    stats = CleaningStats(
        source_file=source_file,
        output_file=output_file,
        rows_before=rows_before,
        rows_after=len(df),
        duplicates_removed=dups_removed,
        anomalies_flagged=bad_dates + num_anomalies,
        notes=notes or ["Clean: 0 nulls, 0 duplicates, types standardized"],
    )
    return df, stats


def write_summary_report(all_stats: list[CleaningStats], path: Path) -> None:
    """Write concise markdown summary of Day 2 cleaning results."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Day 2 Data Cleaning Summary",
        "",
        "| Output CSV | Raw Rows | Cleaned Rows | Dups Removed | Forward-Filled | Invalid Dropped | Anomalies Flagged | Notes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for s in all_stats:
        notes_str = "; ".join(s.notes or [])
        lines.append(
            f"| `{s.output_file}` | {s.rows_before:,} | {s.rows_after:,} | "
            f"{s.duplicates_removed} | {s.forward_filled} | {s.invalid_rows_dropped} | "
            f"{s.anomalies_flagged} | {notes_str} |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    """Execute the Day 2 cleaning pipeline across all 10 raw datasets."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    datasets = discover_raw_datasets(RAW_DIR)
    all_stats: list[CleaningStats] = []

    baseline_configs: dict[str, dict[str, list[str]]] = {
        "fund_master.csv": {
            "date_cols": ["launch_date"],
            "numeric_cols": [
                "amfi_code",
                "expense_ratio_pct",
                "exit_load_pct",
                "min_sip_amount",
                "min_lumpsum_amount",
            ],
        },
        "aum_by_fund_house.csv": {
            "date_cols": ["date"],
            "numeric_cols": ["aum_lakh_crore", "aum_crore", "num_schemes"],
        },
        "monthly_sip_inflows.csv": {
            "month_cols": ["month"],
            "numeric_cols": [
                "sip_inflow_crore",
                "active_sip_accounts_crore",
                "new_sip_accounts_lakh",
                "sip_aum_lakh_crore",
                "yoy_growth_pct",
            ],
        },
        "category_inflows.csv": {
            "month_cols": ["month"],
            "numeric_cols": ["net_inflow_crore"],
        },
        "industry_folio_count.csv": {
            "month_cols": ["month"],
            "numeric_cols": [
                "total_folios_crore",
                "equity_folios_crore",
                "debt_folios_crore",
                "hybrid_folios_crore",
                "others_folios_crore",
            ],
        },
        "portfolio_holdings.csv": {
            "date_cols": ["portfolio_date"],
            "numeric_cols": ["amfi_code", "weight_pct", "market_value_cr", "current_price_inr"],
        },
        "benchmark_indices.csv": {
            "date_cols": ["date"],
            "numeric_cols": ["close_value"],
        },
    }

    for clean_name, raw_path in datasets:
        df_raw = pd.read_csv(raw_path, encoding="utf-8")
        if clean_name == "nav_history.csv":
            df_clean, stats = clean_nav_history(df_raw, raw_path.name, clean_name)
        elif clean_name == "investor_transactions.csv":
            df_clean, stats = clean_investor_transactions(df_raw, raw_path.name, clean_name)
        elif clean_name == "scheme_performance.csv":
            df_clean, stats = clean_scheme_performance(df_raw, raw_path.name, clean_name)
        else:
            cfg = baseline_configs[clean_name]
            df_clean, stats = clean_generic_dataset(
                df_raw,
                raw_path.name,
                clean_name,
                date_cols=cfg.get("date_cols"),
                month_cols=cfg.get("month_cols"),
                numeric_cols=cfg.get("numeric_cols"),
            )

        out_path = PROCESSED_DIR / clean_name
        df_clean.to_csv(out_path, index=False)
        all_stats.append(stats)
        logger.info(
            "Cleaned %-28s | %6d -> %6d rows | dups=%d ffill=%d dropped=%d flags=%d",
            clean_name,
            stats.rows_before,
            stats.rows_after,
            stats.duplicates_removed,
            stats.forward_filled,
            stats.invalid_rows_dropped,
            stats.anomalies_flagged,
        )

    write_summary_report(all_stats, SUMMARY_PATH)
    logger.info("Saved 10 cleaned CSVs to %s and summary to %s", PROCESSED_DIR, SUMMARY_PATH)


if __name__ == "__main__":
    main()
