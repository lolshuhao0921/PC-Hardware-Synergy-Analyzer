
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

# Locate the project directory
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "cleaned_fps.csv"
MODEL_DIR = BASE_DIR / "models"

MODEL_DIR.mkdir(exist_ok=True)

# Input features for Random Forest
features = [
    "cpu",
    "gpu",
    "game",
    "resolution",
    "graphics_setting",
    "upscaling"
]

target = "avg_fps"

# Step 1: Check the dataset
if not DATA_PATH.exists():
    raise FileNotFoundError(
        "cleaned_fps.csv not found. "
        "Run prepare_training_data.py first."
    )

df = pd.read_csv(DATA_PATH)

required = features + [target]

missing = [
    col for col in required
    if col not in df.columns
]

if missing:
    raise ValueError(
        f"Missing dataset columns: {missing}"
    )

# Step 2: Clean missing values
for col in features:
    df[col] = (
        df[col]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

df[target] = pd.to_numeric(
    df[target], errors="coerce"
)

df = df.dropna(subset=[target])
df = df[df[target] > 0]

df = df.drop_duplicates(
    subset=features + [target]
).reset_index(drop=True)

# Step 3: Check dataset coverage
pair_count = df[
    ["cpu", "gpu"]
].drop_duplicates().shape[0]

print("\n=== DATASET CHECK ===")
print("Records:", len(df))
print("Unique CPUs:", df["cpu"].nunique())
print("Unique GPUs:", df["gpu"].nunique())
print("CPU/GPU combinations:", pair_count)
print("Games:", df["game"].nunique())

# Minimum screening criteria for this first experiment
if (
    len(df) < 100
    or pair_count < 6
    or df["cpu"].nunique() < 2
    or df["gpu"].nunique() < 2
):
    raise ValueError(
        "Insufficient diverse benchmark data "
        "for this training experiment. "
        "Collect more measured CPU/GPU pairings."
    )

# Step 4: Prepare input and output
X = df[features]
y = df[target]

# Keep the same CPU/GPU pair out of both sets
groups = df["cpu"] + " | " + df["gpu"]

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

print("\nTraining records:", len(X_train))
print("Testing records:", len(X_test))

# Step 5: Encode categorical data
preprocessor = ColumnTransformer([
    (
        "categorical",
        OneHotEncoder(handle_unknown="ignore"),
        features
    )
])

# Step 6: Create Random Forest
model = Pipeline([
    ("preprocessing", preprocessor),
    ("random_forest", RandomForestRegressor(
        n_estimators=200,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    ))
])

# Step 7: Train model
print("\nTraining Random Forest...")
model.fit(X_train, y_train)

# Step 8: Predict test data
predictions = model.predict(X_test)

# Step 9: Evaluate
mae = mean_absolute_error(
    y_test, predictions
)

rmse = np.sqrt(
    mean_squared_error(y_test, predictions)
)

r2 = (
    r2_score(y_test, predictions)
    if len(y_test) >= 2
    else float("nan")
)

# Simple baseline: predict training median FPS
baseline = np.full(
    len(y_test),
    y_train.median()
)

baseline_mae = mean_absolute_error(
    y_test, baseline
)

print("\n=== RANDOM FOREST RESULTS ===")
print(f"MAE: {mae:.2f} FPS")
print(f"RMSE: {rmse:.2f} FPS")
print(f"R2 Score: {r2:.4f}")
print(f"Baseline MAE: {baseline_mae:.2f} FPS")

# Step 10: Save test results for analysis
results = X_test.copy()
results["actual_fps"] = y_test
results["predicted_fps"] = predictions

results.to_csv(
    MODEL_DIR / "fps_test_results.csv",
    index=False
)

# Save the model only as a research prototype
joblib.dump(
    {
        "model": model,
        "features": features,
        "status": "experimental",
        "mae": mae,
        "rmse": rmse,
        "r2": r2
    },
    MODEL_DIR / "random_forest_fps.joblib"
)

print("\nModel training completed!")
print("Experimental model saved.")
print("Do not deploy until validated.")
