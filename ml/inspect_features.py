
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "candidate_fps_cleaned.csv"

# Load dataset
df = pd.read_csv(DATA)

print("=== DATASET INFORMATION ===")
print("Total records:", len(df))
print("Total columns:", len(df.columns))

# Display all available features
print("\n=== ALL DATASET COLUMNS ===")

for i, column in enumerate(df.columns, start=1):
    print(
        f"{i}. {column} "
        f"| Type: {df[column].dtype}"
    )

# Identify numeric columns
print("\n=== NUMERICAL FEATURES ===")

numeric_columns = df.select_dtypes(
    include=["number"]
).columns.tolist()

for column in numeric_columns:
    print(
        f"{column} | "
        f"Missing: {df[column].isna().sum()} | "
        f"Unique: {df[column].nunique()}"
    )

# Identify categorical columns
print("\n=== CATEGORICAL FEATURES ===")

categorical_columns = df.select_dtypes(
    include=["object", "string", "category"]
).columns.tolist()

for column in categorical_columns:
    print(
        f"{column} | "
        f"Unique: {df[column].nunique()}"
    )

# Look for potentially useful hardware features
print("\n=== POSSIBLE HARDWARE FEATURES ===")

keywords = [
    "core", "thread", "clock", "frequency",
    "memory", "bandwidth", "vram",
    "cuda", "cache", "tdp"
]

for column in df.columns:
    if any(
        word in column.lower()
        for word in keywords
    ):
        print(column)

print("\n=== FIRST THREE RECORDS ===")
print(df.head(3).to_string(index=False))

print("\nFeature inspection completed!")
