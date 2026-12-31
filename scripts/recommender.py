"""Bluestock Mutual Fund Recommender.

Recommends top mutual fund schemes for a given investor risk appetite
(``Low``, ``Moderate``, or ``High``) ranked by risk-adjusted return
(Sharpe ratio, descending).

Usage (CLI):
    python recommender.py --risk Low
    python recommender.py --risk Moderate --top-n 3
    python recommender.py --risk High
    python recommender.py  # interactive prompt fallback

Usage (Import):
    from recommender import recommend_funds
    df = recommend_funds("Moderate", top_n=3)
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "bluestock_mf.db"
DEFAULT_SCORECARD_PATH = BASE_DIR / "data" / "processed" / "fund_scorecard.csv"

RISK_FREE_ANNUAL = 0.065
TRADING_DAYS_PER_YEAR = 252

# Explicit mapping from 3 user-facing risk appetite tiers to the 5 SEBI
# riskometer grades present in ``dim_fund.risk_category`` / ``fact_performance.risk_grade``:
#   - Low             -> ['Low'] (Debt: Liquid, Gilt, Short Duration)
#   - Moderate        -> ['Moderate', 'Moderately High']
#                        (Core Equity: Large Cap, Index/ETF, Flexi Cap, Large & Mid Cap, Value)
#   - High            -> ['High', 'Very High']
#                        (Aggressive Equity: Mid Cap, ELSS, Small Cap)
RISK_PROFILE_MAP: dict[str, list[str]] = {
    "low": ["Low"],
    "moderate": ["Moderate", "Moderately High"],
    "high": ["High", "Very High"],
}

OUTPUT_COLUMNS: list[str] = [
    "rank",
    "amfi_code",
    "scheme_name",
    "fund_house",
    "sub_category",
    "risk_grade",
    "sharpe_ratio",
    "cagr_3yr",
    "expense_ratio_pct",
    "composite_score",
]


def _normalize_risk_appetite(risk_appetite: str) -> str:
    """Validate and normalize risk appetite input to 'low', 'moderate', or 'high'."""
    if not isinstance(risk_appetite, str) or not risk_appetite.strip():
        raise ValueError(
            "Invalid risk appetite: expected a non-empty string. "
            "Valid options are: Low, Moderate, High."
        )
    key = risk_appetite.strip().lower()
    if key not in RISK_PROFILE_MAP:
        raise ValueError(
            f"Invalid risk appetite '{risk_appetite}'. "
            "Valid options are: Low, Moderate, High."
        )
    return key


def _compute_metrics_from_db(db_path: Path) -> pd.DataFrame:
    """Fallback: compute Sharpe ratio and 3Y CAGR directly from bluestock_mf.db."""
    rf_daily = RISK_FREE_ANNUAL / TRADING_DAYS_PER_YEAR
    with sqlite3.connect(db_path) as conn:
        funds = pd.read_sql(
            """
            SELECT f.amfi_code, f.scheme_name, f.fund_house, f.sub_category,
                   f.expense_ratio_pct, f.risk_category AS risk_grade,
                   p.return_3yr_pct
            FROM dim_fund f
            LEFT JOIN fact_performance p ON f.amfi_code = p.amfi_code
            """,
            conn,
        )
        nav = pd.read_sql(
            "SELECT amfi_code, date, nav FROM fact_nav ORDER BY amfi_code, date",
            conn,
        )

    nav["date"] = pd.to_datetime(nav["date"])
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()

    records: list[dict[str, float | int]] = []
    for amfi_code, grp in nav.groupby("amfi_code"):
        rets = grp["daily_return"].dropna()
        excess = rets - rf_daily
        std = rets.std()
        sharpe = (excess.mean() / std) * np.sqrt(TRADING_DAYS_PER_YEAR) if std > 0 else np.nan

        # 3-year CAGR using last 3 years of NAVs when available
        end_date = grp["date"].max()
        start_target = end_date - pd.DateOffset(years=3)
        sub = grp[grp["date"] >= start_target]
        cagr_3yr = np.nan
        if len(sub) >= 2:
            years = (sub["date"].iloc[-1] - sub["date"].iloc[0]).days / 365.25
            if years > 0 and sub["nav"].iloc[0] > 0:
                cagr_3yr = (sub["nav"].iloc[-1] / sub["nav"].iloc[0]) ** (1.0 / years) - 1.0

        records.append(
            {
                "amfi_code": int(amfi_code),
                "sharpe_ratio": float(sharpe),
                "cagr_3yr_calc": float(cagr_3yr) if pd.notna(cagr_3yr) else np.nan,
            }
        )

    metrics = pd.DataFrame(records)
    merged = funds.merge(metrics, on="amfi_code", how="left")
    merged["cagr_3yr"] = merged["cagr_3yr_calc"].fillna(merged["return_3yr_pct"] / 100.0)
    merged["composite_score"] = np.nan
    return merged


def _load_fund_universe(
    db_path: Path = DEFAULT_DB_PATH,
    scorecard_path: Path = DEFAULT_SCORECARD_PATH,
) -> pd.DataFrame:
    """Load fund metadata from SQLite and merge verified Day 3 Sharpe/scores."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at: {db_path}")

    with sqlite3.connect(db_path) as conn:
        dim_fund = pd.read_sql(
            """
            SELECT amfi_code, scheme_name, fund_house, category, sub_category,
                   expense_ratio_pct, risk_category AS risk_grade
            FROM dim_fund
            """,
            conn,
        )

    if scorecard_path.exists():
        scorecard = pd.read_csv(scorecard_path)
        cols = [
            "amfi_code",
            "sharpe_ratio",
            "cagr_3yr",
            "expense_ratio_pct",
            "composite_score",
        ]
        scorecard = scorecard[[c for c in cols if c in scorecard.columns]].copy()
        df = dim_fund.merge(
            scorecard,
            on="amfi_code",
            how="left",
            suffixes=("", "_sc"),
        )
        if "expense_ratio_pct_sc" in df.columns:
            df["expense_ratio_pct"] = df["expense_ratio_pct_sc"].fillna(df["expense_ratio_pct"])
            df = df.drop(columns=["expense_ratio_pct_sc"])
    else:
        df = _compute_metrics_from_db(db_path)

    return df


def recommend_funds(
    risk_appetite: str,
    top_n: int = 3,
    db_path: Path | str = DEFAULT_DB_PATH,
    scorecard_path: Path | str = DEFAULT_SCORECARD_PATH,
) -> pd.DataFrame:
    """Return the top ``top_n`` mutual funds matching ``risk_appetite``.

    Parameters
    ----------
    risk_appetite : str
        One of ``'Low'``, ``'Moderate'``, or ``'High'`` (case-insensitive).
    top_n : int, default 3
        Number of top-ranked schemes to return.
    db_path : Path or str
        Path to ``bluestock_mf.db``.
    scorecard_path : Path or str
        Path to Day 3 ``data/processed/fund_scorecard.csv`` (falls back to live DB calculation if absent).

    Returns
    -------
    pd.DataFrame
        Ranked recommendations with columns:
        ``rank, amfi_code, scheme_name, fund_house, sub_category, risk_grade,
        sharpe_ratio, cagr_3yr, expense_ratio_pct, composite_score``.
    """
    if top_n <= 0:
        raise ValueError("top_n must be a positive integer.")

    norm_key = _normalize_risk_appetite(risk_appetite)
    allowed_grades = RISK_PROFILE_MAP[norm_key]

    df = _load_fund_universe(Path(db_path), Path(scorecard_path))
    filtered = df[df["risk_grade"].isin(allowed_grades)].copy()

    filtered = filtered.sort_values(
        by=["sharpe_ratio", "composite_score", "cagr_3yr"],
        ascending=[False, False, False],
        na_position="last",
    ).head(top_n)

    filtered.insert(0, "rank", range(1, len(filtered) + 1))
    return filtered[OUTPUT_COLUMNS].reset_index(drop=True)


def format_recommendations_table(df: pd.DataFrame) -> str:
    """Format a recommendation DataFrame as a clean console table."""
    display = df.copy()
    display["sharpe_ratio"] = display["sharpe_ratio"].map(
        lambda x: f"{x:.3f}" if pd.notna(x) else "N/A"
    )
    display["cagr_3yr"] = display["cagr_3yr"].map(
        lambda x: f"{x * 100:.2f}%" if pd.notna(x) else "N/A"
    )
    display["expense_ratio_pct"] = display["expense_ratio_pct"].map(
        lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A"
    )
    display["composite_score"] = display["composite_score"].map(
        lambda x: f"{x:.2f}" if pd.notna(x) else "N/A"
    )
    return display.to_string(index=False)


def _parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recommend top Bluestock mutual funds by risk appetite."
    )
    parser.add_argument(
        "--risk",
        "-r",
        type=str,
        default=None,
        help="Investor risk appetite: Low, Moderate, or High (case-insensitive).",
    )
    parser.add_argument(
        "--top-n",
        "-n",
        type=int,
        default=3,
        help="Number of top schemes to display (default: 3).",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> int:
    args = _parse_args(argv)
    risk = args.risk
    if risk is None:
        try:
            risk = input("Enter risk appetite (Low / Moderate / High): ").strip()
        except EOFError:
            print(
                "Error: No risk appetite provided. Pass --risk Low|Moderate|High.",
                file=sys.stderr,
            )
            return 1

    try:
        recs = recommend_funds(risk, top_n=args.top_n)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    norm_key = _normalize_risk_appetite(risk)
    mapped = ", ".join(RISK_PROFILE_MAP[norm_key])
    print(f"\nTop {len(recs)} Funds for '{norm_key.title()}' Risk Appetite (Grades: {mapped})")
    print("-" * 110)
    print(format_recommendations_table(recs))
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
