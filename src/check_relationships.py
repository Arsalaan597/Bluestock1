from pathlib import Path

import pandas as pd

DATA_DIR = Path("data/raw")

fund_master = pd.read_csv(DATA_DIR / "1788499983024-b042c300-01_fund_master.csv")

nav_history = pd.read_csv(DATA_DIR / "1788499983331-4389156d-02_nav_history.csv")

scheme_performance = pd.read_csv(
    DATA_DIR / "1788499985420-bb134abf-07_scheme_performance.csv"
)
