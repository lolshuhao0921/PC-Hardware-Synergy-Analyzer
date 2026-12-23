
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "candidate_fps_cleaned.csv"

df = pd.read_csv(DATA)

FEATURES = [
    "CpuNumberOfCores",
    "CpuNumberOfThreads",
    "CpuCacheL3",
    "CpuFrequency",
    "CpuTDP",
    "GpuBandwidth",
    "GpuBaseClock",
    "GpuBoostClock",
    "GpuMemoryBus",
    "GpuMemorySize"
]

print("=== TRAINING DATA FEATURE UNITS ===")

for feature in FEATURES:

    if feature not in df.columns:
        print(f"\nMISSING: {feature}")
        continue

    values = pd.to_numeric(
        df[feature],
        errors="coerce"
    )

    print(f"\n{feature}")
    print("Minimum:", values.min())
    print("Median:", values.median())
    print("Maximum:", values.max())
    print("Missing:", values.isna().sum())

# Check a known historical GPU
print("\n=== RTX 2080 Ti TRAINING VALUES ===")

gpu_rows = df[
    df["GpuName"].astype(str).str.contains(
        "RTX 2080 Ti",
        case=False,
        na=False
    )
]

gpu_features = [
    "GpuName",
    "GpuBandwidth",
    "GpuBaseClock",
    "GpuBoostClock",
    "GpuMemoryBus",
    "GpuMemorySize"
]

if not gpu_rows.empty:
    print(
        gpu_rows[gpu_features]
        .drop_duplicates()
        .head(5)
        .to_string(index=False)
    )
else:
    print("RTX 2080 Ti not found.")

# Check a known historical CPU
print("\n=== RYZEN 9 3900X TRAINING VALUES ===")

cpu_rows = df[
    df["CpuName"].astype(str).str.contains(
        "Ryzen 9 3900X",
        case=False,
        na=False
    )
]

cpu_features = [
    "CpuName",
    "CpuNumberOfCores",
    "CpuNumberOfThreads",
    "CpuCacheL3",
    "CpuFrequency",
    "CpuTDP"
]

if not cpu_rows.empty:
    print(
        cpu_rows[cpu_features]
        .drop_duplicates()
        .head(5)
        .to_string(index=False)
    )
else:
    print("Ryzen 9 3900X not found.")

print("\nFeature inspection completed!")
