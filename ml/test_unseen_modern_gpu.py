
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "reference_modern_fps.json"
OUTPUT = BASE / "models" / "unseen_modern_gpu_results.csv"

with open(DATA, "r", encoding="utf-8") as f:
    catalog = json.load(f)

records = []

for row in catalog.get("rows", []):
    if row.get("dataset_id") != "techspot-review-3017":
        continue

    resolution = row.get("resolution") or {}

    if not isinstance(resolution, dict):
        continue

    if row.get("avg_fps") is None:
        continue

    if row.get("low_1pct_fps") is None:
        continue

    records.append({
        "cpu": row["cpu"],
        "gpu": row["gpu"],
        "game": row["game"],
        "resolution": resolution["id"],
        "preset": row["preset_id"],
        "avg_fps": float(row["avg_fps"]),
        "low_1pct_fps": float(row["low_1pct_fps"])
    })

df = pd.DataFrame(records)

if df.empty:
    raise ValueError("No usable benchmark records.")

features = [
    "cpu", "gpu", "game",
    "resolution", "preset"
]

targets = ["avg_fps", "low_1pct_fps"]

results = []

print("=== UNSEEN GPU VALIDATION ===")

# Leave one GPU model out at a time
for held_out_gpu in sorted(df["gpu"].unique()):

    train = df[df["gpu"] != held_out_gpu]
    test = df[df["gpu"] == held_out_gpu]

    if train.empty or test.empty:
        continue

    model = Pipeline([
        ("preprocessing", ColumnTransformer([
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                features
            )
        ])),
        ("random_forest", RandomForestRegressor(
            n_estimators=150,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ))
    ])

    model.fit(train[features], train[targets])

    predictions = model.predict(test[features])

    print("\nHeld-out GPU:", held_out_gpu)
    print("Testing records:", len(test))

    for i, target in enumerate(targets):
        actual = test[target].to_numpy()
        predicted = predictions[:, i]

        mae = mean_absolute_error(actual, predicted)

        baseline = np.full(
            len(actual),
            train[target].median()
        )
        baseline_mae = mean_absolute_error(
            actual, baseline
        )

        r2 = (
            r2_score(actual, predicted)
            if len(actual) >= 2
            else float("nan")
        )

        print(
            f"{target}: MAE={mae:.2f}, "
            f"R2={r2:.4f}, "
            f"Baseline MAE={baseline_mae:.2f}"
        )

        results.append({
            "held_out_gpu": held_out_gpu,
            "target": target,
            "test_records": len(test),
            "mae": mae,
            "r2": r2,
            "baseline_mae": baseline_mae
        })

report = pd.DataFrame(results)
report.to_csv(OUTPUT, index=False)

print("\n=== COMPLETED ===")
print("Results saved:", OUTPUT)
print("Modern GPU generalization is experimental.")
