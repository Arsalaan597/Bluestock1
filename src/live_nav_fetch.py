"""Fetch live mutual fund NAV history from api.mfapi.in into data/raw/."""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
BASE_URL = "https://api.mfapi.in/mf"
REQUEST_TIMEOUT = 15
MAX_RETRIES = 3

SCHEMES: list[tuple[str, str, str]] = [
    ("119551", "SBI Mutual Fund", "amfi_119551_aditya_birla_banking_psu_debt_nav.csv"),
    ("120503", "ICICI Prudential Mutual Fund", "amfi_120503_axis_elss_tax_saver_nav.csv"),
    ("118632", "Nippon India Mutual Fund", "nippon_large_cap_nav.csv"),
    ("119092", "Axis Mutual Fund", "amfi_119092_hdfc_money_market_nav.csv"),
    ("120841", "Kotak Mahindra Mutual Fund", "amfi_120841_quant_mid_cap_nav.csv"),
    ("125497", "SBI Mutual Fund", "sbi_small_cap_nav.csv"),
    ("119018", "HDFC Mutual Fund", "hdfc_large_cap_nav.csv"),
]


def fetch_with_retry(url: str, timeout: int = REQUEST_TIMEOUT, retries: int = MAX_RETRIES) -> dict:
    """GET JSON from url with timeout and retry backoff."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last_error = exc
            if attempt < retries:
                wait_seconds = attempt * 1.5
                print(f"  [RETRY {attempt}/{retries}] Request failed ({exc}); retrying in {wait_seconds:.1f}s...")
                time.sleep(wait_seconds)
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts: {last_error}") from last_error


def fetch_nav(scheme_code: str, expected_fund_house: str, filename: str) -> dict:
    """Fetch, validate metadata, parse, sort, and save NAV history for one scheme."""
    url = f"{BASE_URL}/{scheme_code}"
    print(f"\n{'=' * 60}")
    print(f"Fetching scheme {scheme_code} -> {filename}")

    payload = fetch_with_retry(url)
    meta = payload.get("meta", {})
    records = payload.get("data", [])

    actual_scheme_code = str(meta.get("scheme_code", ""))
    actual_fund_house = str(meta.get("fund_house", ""))
    actual_scheme_name = str(meta.get("scheme_name", ""))
    actual_category = str(meta.get("scheme_category", ""))

    print(f"  Fund House     : {actual_fund_house}")
    print(f"  Scheme Name    : {actual_scheme_name}")
    print(f"  Scheme Category: {actual_category}")
    print(f"  Scheme Code    : {actual_scheme_code}")

    warnings: list[str] = []
    if actual_scheme_code != str(scheme_code):
        msg = f"Scheme code mismatch: expected {scheme_code}, got {actual_scheme_code}"
        warnings.append(msg)
        print(f"  [WARNING] {msg}")

    if actual_fund_house != expected_fund_house:
        msg = f"Fund house mismatch: expected '{expected_fund_house}', got '{actual_fund_house}'"
        warnings.append(msg)
        print(f"  [WARNING] {msg}")

    if not records:
        raise ValueError(f"No NAV records returned for scheme {scheme_code}")

    nav_df = pd.DataFrame(records)
    nav_df["date"] = pd.to_datetime(nav_df["date"], format="%d-%m-%Y", errors="coerce")
    nav_df["nav"] = pd.to_numeric(nav_df["nav"], errors="coerce")
    nav_df = nav_df.dropna(subset=["date", "nav"]).sort_values("date").reset_index(drop=True)
    nav_df["date"] = nav_df["date"].dt.strftime("%Y-%m-%d")
    nav_df["scheme_code"] = actual_scheme_code
    nav_df["scheme_name"] = actual_scheme_name
    nav_df = nav_df[["scheme_code", "scheme_name", "date", "nav"]]

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    filepath = RAW_DIR / filename
    nav_df.to_csv(filepath, index=False)

    latest_date = nav_df["date"].iloc[-1] if not nav_df.empty else "N/A"
    size_bytes = filepath.stat().st_size
    print(f"  Saved {len(nav_df)} rows (latest: {latest_date}) -> {filepath} ({size_bytes} bytes)")

    return {
        "scheme_code": scheme_code,
        "fund_house": actual_fund_house,
        "scheme_name": actual_scheme_name,
        "rows": len(nav_df),
        "latest_date": latest_date,
        "filepath": str(filepath),
        "size_bytes": size_bytes,
        "warnings": warnings,
    }


def main() -> None:
    """Fetch all configured schemes and print a concise summary."""
    results = []
    for scheme_code, expected_fund_house, filename in SCHEMES:
        results.append(fetch_nav(scheme_code, expected_fund_house, filename))

    print(f"\n{'=' * 60}")
    print(f"Completed {len(results)} scheme fetches into {RAW_DIR}")
    mismatches = [r for r in results if r["warnings"]]
    if mismatches:
        print(f"Warnings reported for {len(mismatches)} scheme(s):")
        for item in mismatches:
            print(f"  - {item['scheme_code']}: {'; '.join(item['warnings'])}")


if __name__ == "__main__":
    main()
