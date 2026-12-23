
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

# 1. Project paths
BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "candidate_fps_cleaned.csv"
MODELS = BASE / "models"

MODELS.mkdir(exist_ok=True)

# 2. Load dataset
df = pd.read_csv(DATA)

NUMERIC_CANDIDATES = [
    "CpuNumberOfCores",
    "CpuNumberOfThreads",
    "CpuBaseClock",
    "CpuCacheL3",
    "CpuFrequency",
    "CpuTDP",
    "GpuBandwidth",
    "GpuBaseClock",
    "GpuBoostClock",
    "GpuMemoryBus",
    "GpuMemorySize"
]

CATEGORICAL = [
    "GameName",
    "GameResolution",
    "GameSetting"
]

REQUIRED = [
    "CpuName", "GpuName", "FPS"
] + CATEGORICAL

missing = [c for c in REQUIRED if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

# 3. Clean CPU/GPU labels
for col in ["CpuName", "GpuName"] + CATEGORICAL:
    df[col] = (
        df[col]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

# 4. Select usable numerical features
NUMERIC = []

for col in NUMERIC_CANDIDATES:
    if col not in df.columns:
        continue

    values = pd.to_numeric(df[col], errors="coerce")

    coverage = values.notna().mean()
    unique_values = values.nunique(dropna=True)

    if coverage >= 0.5 and unique_values > 1:
        df[col] = values
        NUMERIC.append(col)
        print(f"Using: {col} ({coverage:.1%} available)")
    else:
        print(f"Skipping: {col} (insufficient data)")

if len(NUMERIC) < 3:
    raise ValueError(
        "Too few usable numerical specifications. "
        "Inspect missing values and column formats."
    )

# 5. Clean target FPS
df["FPS"] = pd.to_numeric(df["FPS"], errors="coerce")

df = df.dropna(subset=["FPS"])
df = df[df["FPS"] > 0]
df = df.drop_duplicates().reset_index(drop=True)

FEATURES = NUMERIC + CATEGORICAL

X = df[FEATURES]
y = df["FPS"]

print("\n=== DATASET SUMMARY ===")
print("Records:", len(df))
print("Numerical features:", len(NUMERIC))
print("Unique CPUs:", df["CpuName"].nunique())
print("Unique GPUs:", df["GpuName"].nunique())

# 6. Build preprocessing and Random Forest
def build_model():

    preprocessing = ColumnTransformer([
        (
            "numeric",
            SimpleImputer(strategy="median"),
            NUMERIC
        ),
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            CATEGORICAL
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

# 7. Evaluate on unseen hardware
def evaluate(group_column):

    print(f"\n=== UNSEEN {group_column} TEST ===")

    groups = df[group_column]

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.2,
        random_state=42
    )

    train_idx, test_idx = next(
        splitter.split(X, y, groups)
    )

    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]
    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    model = build_model()

    print("Training model...")
    model.fit(X_train, y_train)

    predicted = model.predict(X_test)

    mae = mean_absolute_error(y_test, predicted)
    rmse = np.sqrt(
        mean_squared_error(y_test, predicted)
    )
    r2 = r2_score(y_test, predicted)

    baseline = np.full(
        len(y_test), y_train.median()
    )

    baseline_mae = mean_absolute_error(
        y_test, baseline
    )

    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Held-out models:", groups.iloc[test_idx].nunique())

    print(f"MAE: {mae:.2f} FPS")
    print(f"RMSE: {rmse:.2f} FPS")
    print(f"R2: {r2:.4f}")
    print(f"Baseline MAE: {baseline_mae:.2f} FPS")

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "baseline_mae": float(baseline_mae)
    }

# 8. Two generalization experiments
cpu_results = evaluate("CpuName")
gpu_results = evaluate("GpuName")

# 9. Train final experimental model using all
# historical records AFTER evaluation
print("\nTraining experimental full-data model...")

final_model = build_model()
final_model.fit(X, y)

# 10. Save model and metadata
OUTPUT = MODELS / "experimental_specs_fps.joblib"

joblib.dump({
    "model": final_model,
    "features": FEATURES,
    "numeric_features": NUMERIC,
    "categorical_features": CATEGORICAL,
    "cpu_test": cpu_results,
    "gpu_test": gpu_results,
    "supported_cpus": sorted(df["CpuName"].unique().tolist()),
    "supported_gpus": sorted(df["GpuName"].unique().tolist()),
    "status": "experimental_historical_data_only"
}, OUTPUT)

print("\n=== COMPLETED ===")
print("Saved model:", OUTPUT)
print("This model is experimental.")
print("Not validated for RTX 50-series hardware.")
