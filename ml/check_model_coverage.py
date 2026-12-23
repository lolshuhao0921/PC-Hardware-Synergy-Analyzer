
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "candidate_fps_cleaned.csv"

df = pd.read_csv(DATA)

print("=== MODEL DATASET COVERAGE ===")
print("Total records:", len(df))

# 1. Resolution coverage
print("\n=== SUPPORTED RESOLUTIONS ===")

if "GameResolution" in df.columns:
    print(df["GameResolution"].value_counts(dropna=False))
else:
    print("No resolution column found.")

# 2. Graphics settings
print("\n=== GRAPHICS SETTINGS ===")

if "GameSetting" in df.columns:
    print(df["GameSetting"].value_counts(dropna=False))
else:
    print("No graphics settings column found.")

# 3. Game coverage
print("\n=== AVAILABLE GAMES ===")

if "GameName" in df.columns:
    print(df["GameName"].value_counts())

# 4. Modern hardware coverage
print("\n=== MODERN HARDWARE CHECK ===")

for column, keyword in [
    ("CpuName", "9800X3D"),
    ("CpuName", "7800X3D"),
    ("GpuName", "RTX 5090"),
    ("GpuName", "RTX 5080"),
    ("GpuName", "RTX 4080")
]:
    matches = df[column].astype(str).str.contains(
        keyword, case=False, regex=False, na=False
    ).sum()

    print(f"{keyword}: {matches} records")

# 5. Check for 1% low measurements
print("\n=== 1% LOW FPS CHECK ===")

low_columns = [
    c for c in df.columns
    if "low" in c.lower()
    and ("fps" in c.lower() or "1" in c.lower())
]

if low_columns:
    print("Possible 1% low columns:", low_columns)
else:
    print("No obvious 1% low FPS column found.")

# 6. CPU/GPU pairing coverage
print("\n=== HARDWARE COMBINATIONS ===")

pairs = df.groupby(
    ["CpuName", "GpuName"]
).size()

print("Unique combinations:", len(pairs))
print("Minimum records per pair:", pairs.min())
print("Maximum records per pair:", pairs.max())

print("\nCoverage inspection completed!")
