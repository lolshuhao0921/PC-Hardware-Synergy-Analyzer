
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "reference_modern_fps.json"
MODELS = BASE / "models"

MODELS.mkdir(exist_ok=True)

# Load modern benchmark catalogue
with open(DATA, "r", encoding="utf-8") as f:
    catalog = json.load(f)

records = []

for row in catalog.get("rows", []):

    # Keep one benchmark provider and methodology
    if row.get("dataset_id") != "techspot-review-3017":
        continue

    resolution = row.get("resolution") or {}

    avg = row.get("avg_fps")
    low = row.get("low_1pct_fps")

    if avg is None or low is None:
        continue

    if not isinstance(resolution, dict):
        continue

    records.append({
        "cpu": row["cpu"],
        "gpu": row["gpu"],
        "game": row["game"],
        "resolution": resolution["id"],
        "preset": row["preset_id"],
        "avg_fps": float(avg),
        "low_1pct_fps": float(low)
    })

df = pd.DataFrame(records)

if df.empty:
    raise ValueError("No matching modern benchmarks found.")

FEATURES = [
    "cpu", "gpu", "game",
    "resolution", "preset"
]

TARGETS = ["avg_fps", "low_1pct_fps"]

print("\n=== MODERN DATASET ===")
print("Records:", len(df))
print("Unique CPUs:", df["cpu"].nunique())
print("Unique GPUs:", df["gpu"].nunique())
print("Games:", df["game"].nunique())

X = df[FEATURES]
y = df[TARGETS]

# Group all CPU/GPU results from the same
# game, resolution and preset together.
# This prevents the same benchmark chart
# from appearing in both train and test.
groups = (
    df["game"] + "|" +
    df["resolution"] + "|" +
    df["preset"]
)

def build_model():
    preprocessing = ColumnTransformer([
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            FEATURES
        )
    ])

    return Pipeline([
        ("preprocessing", preprocessing),
        ("random_forest", RandomForestRegressor(
            n_estimators=150,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ))
    ])

splitter = GroupShuffleSplit(
    n_splits=5,
    test_size=0.25,
    random_state=42
)

results = []

for split_no, (train_idx, test_idx) in enumerate(
    splitter.split(X, y, groups=groups), start=1
):

    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]

    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    model = build_model()
    model.fit(X_train, y_train)

    predicted = model.predict(X_test)

    for i, target in enumerate(TARGETS):

        actual = y_test[target].to_numpy()
        estimate = predicted[:, i]

        mae = mean_absolute_error(actual, estimate)
        rmse = np.sqrt(
            mean_squared_error(actual, estimate)
        )
        r2 = r2_score(actual, estimate)

        baseline = np.full(
            len(actual),
            y_train[target].median()
        )

        baseline_mae = mean_absolute_error(
            actual, baseline
        )

        print(
            f"Split {split_no} | {target} | "
            f"MAE={mae:.2f} | "
            f"RMSE={rmse:.2f} | "
            f"R2={r2:.4f}"
        )

        results.append({
            "split": split_no,
            "target": target,
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "baseline_mae": baseline_mae
        })

# Save evaluation results
report = pd.DataFrame(results)

report.to_csv(
    MODELS / "modern_experiment_validation.csv",
    index=False
)

print("\n=== AVERAGE RESULTS ===")
print(
    report.groupby("target")[
        ["mae", "rmse", "r2", "baseline_mae"]
    ].agg(["mean", "std"]).round(3).to_string()
)

# Train experimental model on all 192 rows
# only after evaluation has completed
final_model = build_model()
final_model.fit(X, y)

joblib.dump({
    "model": final_model,
    "features": FEATURES,
    "targets": TARGETS,
    "source": "TechSpot CPU/GPU Scaling 2025",
    "status": "experimental_limited_hardware",
    "supported_cpus": sorted(df["cpu"].unique()),
    "supported_gpus": sorted(df["gpu"].unique()),
    "supported_games": sorted(df["game"].unique())
}, MODELS / "experimental_modern_fps.joblib")

print("\n=== COMPLETED ===")
print("Modern experimental model trained.")
print("Validation results saved.")
print("Model is NOT approved for universal predictions.")
