
import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)
from sklearn.model_selection import GroupShuffleSplit


# 1. Project paths
BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "candidate_fps_cleaned.csv"

MODEL = BASE / "models" / "experimental_specs_fps.joblib"

MODERN = BASE / "data" / "reference_modern_fps.json"

OUTPUT = BASE / "models" / "validation_results.csv"


# 2. Check required files
for file in [DATA, MODEL, MODERN]:
    if not file.is_file():
        raise FileNotFoundError(f"Missing file: {file}")


# 3. Load the existing experimental model
# Only load model files created by your own project.
bundle = joblib.load(MODEL)

original_model = bundle["model"]
features = bundle["features"]
numeric = bundle["numeric_features"]
categorical = bundle["categorical_features"]


# 4. Prepare historical benchmark data
df = pd.read_csv(DATA)

required = features + ["CpuName", "GpuName", "FPS"]

missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

for column in numeric:
    df[column] = pd.to_numeric(
        df[column], errors="coerce"
    )

for column in categorical:
    df[column] = (
        df[column]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

for column in ["CpuName", "GpuName"]:
    df[column] = (
        df[column]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

df["FPS"] = pd.to_numeric(
    df["FPS"], errors="coerce"
)

df = df.dropna(subset=["FPS"])
df = df[df["FPS"] > 0]
df = df.drop_duplicates().reset_index(drop=True)

X = df[features]
y = df["FPS"]

print("=== HISTORICAL DATASET ===")
print("Records:", len(df))
print("Unique CPUs:", df["CpuName"].nunique())
print("Unique GPUs:", df["GpuName"].nunique())


# 5. Repeated unseen-hardware evaluation
results = []

for group_column in ["CpuName", "GpuName"]:

    print(f"\n=== UNSEEN {group_column} VALIDATION ===")

    groups = df[group_column]

    splitter = GroupShuffleSplit(
        n_splits=3,
        test_size=0.2,
        random_state=42
    )

    for split_no, (train_idx, test_idx) in enumerate(
        splitter.split(X, y, groups=groups),
        start=1
    ):

        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        # Verify no hardware model is shared
        train_groups = set(groups.iloc[train_idx])
        test_groups = set(groups.iloc[test_idx])

        assert train_groups.isdisjoint(test_groups)

        # Create a fresh model for each test
        model = clone(original_model)

        model.fit(X_train, y_train)

        predicted = model.predict(X_test)

        mae = mean_absolute_error(
            y_test, predicted
        )

        rmse = np.sqrt(
            mean_squared_error(y_test, predicted)
        )

        r2 = r2_score(
            y_test, predicted
        )

        baseline = np.full(
            len(y_test),
            y_train.median()
        )

        baseline_mae = mean_absolute_error(
            y_test, baseline
        )

        results.append({
            "test": group_column,
            "split": split_no,
            "train_rows": len(train_idx),
            "test_rows": len(test_idx),
            "held_out_models": len(test_groups),
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "baseline_mae": baseline_mae
        })

        print(
            f"Split {split_no}: "
            f"MAE={mae:.2f}, "
            f"RMSE={rmse:.2f}, "
            f"R2={r2:.4f}, "
            f"Baseline MAE={baseline_mae:.2f}"
        )


# 6. Save validation results
result_df = pd.DataFrame(results)

result_df.to_csv(OUTPUT, index=False)

print("\n=== AVERAGE VALIDATION RESULTS ===")

summary = result_df.groupby("test")[
    ["mae", "rmse", "r2", "baseline_mae"]
].agg(["mean", "std"])

print(summary.round(3).to_string())


# 7. Audit overlap with modern benchmarks
with open(MODERN, "r", encoding="utf-8") as file:
    modern_data = json.load(file)

rows = modern_data.get("rows", [])


def normalize(value):
    value = " ".join(str(value).lower().split())

    return re.sub(
        r"^(amd|nvidia|intel)\s+",
        "",
        value
    )


historical_cpus = {
    normalize(name) for name in df["CpuName"]
}

historical_gpus = {
    normalize(name) for name in df["GpuName"]
}

modern_pairs = {
    (
        normalize(row.get("cpu", "")),
        normalize(row.get("gpu", ""))
    )
    for row in rows
    if row.get("cpu") and row.get("gpu")
}

covered_pairs = {
    (cpu, gpu)
    for cpu, gpu in modern_pairs
    if cpu in historical_cpus
    and gpu in historical_gpus
}

print("\n=== MODERN HARDWARE COVERAGE ===")
print("Modern benchmark records:", len(rows))
print("Modern CPU/GPU pairs:", len(modern_pairs))
print(
    "Pairs with both models present in "
    "historical training data:",
    len(covered_pairs)
)

print("\n=== VALIDATION STATUS ===")
print("Historical model evaluation completed.")
print("Modern hardware predictive accuracy is NOT verified.")
print("Benchmark measurement provenance needs review.")
print("Do not enable universal FPS prediction yet.")

print("\nResults saved to:", OUTPUT)
