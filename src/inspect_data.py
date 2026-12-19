from pathlib import Path

import pandas as pd

# Define the raw data directory
DATA_DIR = Path("data/raw")

# Find all CSV files
csv_files = list(DATA_DIR.glob("*.csv"))

print(f"Total CSV files found: {len(csv_files)}")

# Inspect each CSV file
for file in csv_files:
    try:
        print("\n" + "=" * 60)
        print(f"FILE: {file.name}")
        print("=" * 60)

        # Load CSV file
        df = pd.read_csv(file)

        # Basic information
        print(f"\nRows: {df.shape[0]}")
        print(f"Columns: {df.shape[1]} ")

        # Column names
        print("\nColumn Names:")
        print(df.columns.tolist())

        # Data types
        print("\nData Types:")
        print(df.dtypes)

        # Missing values
        print("\nMissing Values:")
        print(df.isnull().sum())

        # Duplicate records
        print(f"\nDuplicate Rows: {df.duplicated().sum()}")

        # First five records
        print("\nFirst 5 Records:")
        print(df.head())

    except Exception as e:
        print(f"ERROR: {e}")
