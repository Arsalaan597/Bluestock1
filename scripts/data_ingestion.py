"""Day 1 Data Ingestion, Exploration, and AMFI Validation Script."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

PROVIDED_PATTERN = re.compile(r"^\d+-[a-f0-9]+-(\d{2}_.+\.csv)$", re.IGNORECASE)


def get_provided_csvs(raw_dir: Path) -> list[Path]:
    """Return the 10 provided raw CSV files sorted by dataset number."""
    matched: list[tuple[str, Path]] = []
    for path in raw_dir.glob("*.csv"):
        m = PROVIDED_PATTERN.match(path.name)
        if m:
            matched.append((m.group(1), path))
    matched.sort(key=lambda item: item[0])
    return [path for _, path in matched]


def load_csv_with_encoding_check(path: Path) -> tuple[pd.DataFrame, list[str]]:
    """Load CSV with UTF-8 first, falling back to latin-1 if needed."""
    anomalies: list[str] = []
    try:
        df = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        anomalies.append("Encoding issue: non-UTF-8 bytes detected (loaded with latin-1 fallback)")
        df = pd.read_csv(path, encoding="latin-1")

    for col in df.select_dtypes(include=["object", "string"]).columns:
        if df[col].dropna().astype(str).str.contains("\ufffd", regex=False).any():
            anomalies.append(f"Encoding issue: replacement char '\\ufffd' in column '{col}'")
    return df, anomalies


def detect_anomalies(df: pd.DataFrame, initial_anomalies: list[str]) -> list[str]:
    """Inspect a DataFrame for nulls, duplicates, unexpected dtypes, and bad dates."""
    anomalies = list(initial_anomalies)

    total_nulls = int(df.isna().sum().sum())
    if total_nulls > 0:
        null_cols = df.isna().sum()
        non_zero = {col: int(cnt) for col, cnt in null_cols.items() if cnt > 0}
        anomalies.append(f"Missing values: {total_nulls} total ({non_zero})")

    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        anomalies.append(f"Duplicate rows: {dup_count}")

    for col in df.columns:
        dtype_str = str(df[col].dtype)
        col_lower = col.lower()
        is_string_like = dtype_str in ("object", "str", "string")

        if any(tok in col_lower for tok in ("date", "month")) and is_string_like:
            non_null = df[col].dropna().astype(str)
            parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
            bad_count = int(parsed.isna().sum())
            if bad_count > 0:
                anomalies.append(
                    f"Date anomaly in '{col}': {bad_count}/{len(non_null)} unparseable values"
                )
            else:
                anomalies.append(f"Unexpected dtype in '{col}': stored as {dtype_str} instead of datetime")
        elif is_string_like:
            sample = df[col].dropna().astype(str).str.replace(",", "", regex=False).str.strip()
            if not sample.empty:
                numeric_parsed = pd.to_numeric(sample, errors="coerce")
                if numeric_parsed.notna().all():
                    anomalies.append(
                        f"Unexpected dtype in '{col}': numeric values stored as {dtype_str}"
                    )

    return anomalies


def inspect_datasets(csv_files: list[Path]) -> tuple[dict[str, pd.DataFrame], dict[str, list[str]]]:
    """Load and inspect all provided CSV datasets."""
    datasets: dict[str, pd.DataFrame] = {}
    all_anomalies: dict[str, list[str]] = {}

    print(f"Found {len(csv_files)} provided CSV datasets in {RAW_DIR}")
    for path in csv_files:
        print("\n" + "=" * 70)
        print(f"DATASET: {path.name}")
        print("=" * 70)

        df, enc_anomalies = load_csv_with_encoding_check(path)
        anomalies = detect_anomalies(df, enc_anomalies)

        print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
        print("\nDtypes:")
        print(df.dtypes)
        print("\nNull Counts:")
        print(df.isna().sum())
        print(f"\nDuplicate Rows: {int(df.duplicated().sum())}")
        print("\nHead (first 5 rows):")
        print(df.head())

        print("\nAnomalies:")
        if anomalies:
            for item in anomalies:
                print(f"  - [FLAG] {item}")
        else:
            print("  - None detected")

        datasets[path.name] = df
        all_anomalies[path.name] = anomalies

    return datasets, all_anomalies


def explore_fund_master(fund_master: pd.DataFrame) -> None:
    """Print unique categorical attributes and AMFI scheme code structure."""
    print("\n" + "=" * 70)
    print("FUND MASTER EXPLORATION")
    print("=" * 70)

    for label, col in [
        ("Unique Fund Houses", "fund_house"),
        ("Unique Categories", "category"),
        ("Unique Sub-Categories", "sub_category"),
        ("Unique Risk Grades", "risk_category"),
    ]:
        values = sorted(fund_master[col].dropna().unique().tolist())
        print(f"\n{label} ({len(values)}):")
        for val in values:
            print(f"  - {val}")

    codes = fund_master["amfi_code"]
    code_strs = codes.dropna().astype(str).str.strip()
    lengths = sorted(code_strs.str.len().unique().tolist())

    print("\nAMFI Scheme Code Structure:")
    print(f"  - Dtype         : {codes.dtype}")
    print(f"  - Total rows    : {len(codes)}")
    print(f"  - Null codes    : {int(codes.isna().sum())}")
    print(f"  - Unique codes  : {int(codes.nunique())}")
    print(f"  - Duplicate codes: {int(codes.duplicated().sum())}")
    print(f"  - Digit lengths : {lengths}")
    print(f"  - Min / Max     : {codes.min()} / {codes.max()}")


def validate_amfi_codes(fund_master: pd.DataFrame, nav_history: pd.DataFrame) -> tuple[int, int, list]:
    """Validate that every AMFI code in fund_master exists in nav_history."""
    print("\n" + "=" * 70)
    print("AMFI CODE VALIDATION (fund_master vs nav_history)")
    print("=" * 70)

    master_codes = fund_master["amfi_code"].dropna().unique()
    nav_codes = set(nav_history["amfi_code"].dropna().unique())

    matched = [code for code in master_codes if code in nav_codes]
    missing = [code for code in master_codes if code not in nav_codes]

    total = len(master_codes)
    matched_count = len(matched)
    coverage = (matched_count / total * 100.0) if total else 0.0

    print(f"Total unique AMFI codes in fund_master : {total}")
    print(f"Matched in nav_history                 : {matched_count}")
    print(f"Missing from nav_history               : {len(missing)}")
    print(f"Coverage                               : {coverage:.2f}%")
    if missing:
        print(f"Missing AMFI codes                     : {missing}")
    else:
        print("Missing AMFI codes                     : None (100% match)")

    return matched_count, total, missing


def print_data_quality_summary(
    datasets: dict[str, pd.DataFrame],
    all_anomalies: dict[str, list[str]],
    matched_count: int,
    total_amfi: int,
    missing_codes: list,
) -> None:
    """Print a concise end-of-run Data Quality Summary."""
    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)
    print(f"Datasets loaded        : {len(datasets)} / 10")
    total_rows = sum(df.shape[0] for df in datasets.values())
    print(f"Total rows across CSVs : {total_rows:,}")
    flagged = {name: items for name, items in all_anomalies.items() if items}
    print(f"Datasets with flags    : {len(flagged)}")
    for name, items in flagged.items():
        print(f"  * {name}: {len(items)} flag(s)")
        for item in items:
            print(f"      - {item}")
    print(
        f"AMFI referential check : {matched_count}/{total_amfi} matched "
        f"({len(missing_codes)} missing)"
    )


def main() -> None:
    """Run Day 1 dataset ingestion, exploration, and validation."""
    csv_files = get_provided_csvs(RAW_DIR)
    if len(csv_files) != 10:
        raise RuntimeError(f"Expected 10 provided CSVs in {RAW_DIR}, found {len(csv_files)}")

    datasets, all_anomalies = inspect_datasets(csv_files)

    fund_master_key = next(name for name in datasets if "01_fund_master" in name)
    nav_history_key = next(name for name in datasets if "02_nav_history" in name)

    fund_master = datasets[fund_master_key]
    nav_history = datasets[nav_history_key]

    explore_fund_master(fund_master)
    matched_count, total_amfi, missing_codes = validate_amfi_codes(fund_master, nav_history)
    print_data_quality_summary(datasets, all_anomalies, matched_count, total_amfi, missing_codes)


if __name__ == "__main__":
    main()
