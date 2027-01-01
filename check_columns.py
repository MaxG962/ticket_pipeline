
from pathlib import Path
import pandas as pd

raw_dir = Path("data/raw")

files = sorted(raw_dir.glob("*.csv"))

print("CSV files found:", len(files))

for file in files:
    print(file.name)

monthly_file = next(
    file for file in files
    if "targets" not in file.name.lower()
)

df = pd.read_csv(monthly_file)

print("\nSample file:", monthly_file.name)
print("\nColumns:")
print(df.columns.tolist())

print("\nFirst 5 rows:")
print(df.head().to_string(index=False))

print("\nTotal rows:", len(df))
