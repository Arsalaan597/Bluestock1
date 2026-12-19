from pathlib import Path

import pandas as pd

# Define data directory
DATA_DIR = Path("data/raw")

# Load fund master dataset
df = pd.read_csv(DATA_DIR / "1788499983024-b042c300-01_fund_master.csv")

# Explore unique values
print("Unique fund Houses:")
print(df["fund_house"].unique())

print("\nUnique Categories:")
print(df["category"].unique())

print("\nUnique Sub-Categories:")
print(df["sub_category"].unique())

print("\nUnique Risk Grades:")
print(df["risk_category"].unique())
