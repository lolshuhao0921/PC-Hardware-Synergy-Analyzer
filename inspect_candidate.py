
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent
FILE = BASE / "data" / "candidate_fps.csv"

if not FILE.exists():
    raise FileNotFoundError(
        "Place candidate_fps.csv inside the data folder."
    )

df = pd.read_csv(FILE)

print("=== CANDIDATE DATASET ===")
print("Rows:", len(df))
print("Columns:", len(df.columns))
print("\nColumn names:")
print(df.columns.tolist())

# Detect common CPU and GPU column names
names = {
    col.lower().replace("_", ""): col
    for col in df.columns
}

cpu_col = names.get("cpuname") or names.get("cpu")
gpu_col = names.get("gpuname") or names.get("gpu")

if cpu_col and gpu_col:
    pairs = df[[cpu_col, gpu_col]].dropna()

    print("\n=== HARDWARE COVERAGE ===")
    print("Unique CPUs:", pairs[cpu_col].nunique())
    print("Unique GPUs:", pairs[gpu_col].nunique())
    print("Unique pairings:", len(pairs.drop_duplicates()))

    print("\nRTX 50-series records:")
    print(
        pairs[gpu_col].astype(str)
        .str.contains("RTX 50", case=False)
        .sum()
    )

    print("\nRyzen 9000-series records:")
    print(
        pairs[cpu_col].astype(str)
        .str.contains(
            "9800X3D|9950X3D|9700X|9600X",
            case=False,
            regex=True
        ).sum()
    )

    print("\nSample CPUs:")
    print(pairs[cpu_col].drop_duplicates().head(15))

    print("\nSample GPUs:")
    print(pairs[gpu_col].drop_duplicates().head(15))
else:
    print("\nCPU/GPU columns not automatically recognized.")

print("\nInspection completed!")
