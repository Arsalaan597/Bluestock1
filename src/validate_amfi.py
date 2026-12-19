from pathlib import Path

import pandas as pd

DATA_DIR = Path("data/raw")

# Load datasets
fund_master = pd.read_csv(DATA_DIR / "1788499983024-b042c300-01_fund_master.csv")

nav_history = pd.read_csv(DATA_DIR / "1788499983331-4389156d-02_nav_history.csv")

# Get unique AMFI codes from NAV history
nav_codes = nav_history["amfi_code"].unique()

# Check whether every fund master code exists in the NAV history
validation = fund_master["amfi_code"].isin(nav_codes)

# Count valid and invalid codes
print("Total schemes:", len(fund_master))
print("Schemes with NAV history:", validation.sum())
print("Schemes without NAV history:", (~validation).sum())

# Display missing AMFI codes
print("\nMissing AMFI codes: ")
print(fund_master.loc[~validation, "amfi_code"].tolist())
