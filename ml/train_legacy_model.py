
import ast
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

# Project paths
BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "candidate_fps_cleaned.csv"
MODELS = BASE / "models"
MODELS.mkdir(exist_ok=True)

# Dataset features
FEATURES = [
    "CpuName",
    "GpuName",
    "GameName",
    "GameResolution",
    "GameSetting"
]

TARGET = "FPS"

# Load dataset
df = pd.read_csv(DATA)

missing = [
    col for col in FEATURES + [TARGET]
    if col not in df.columns
]

if missing:
    raise ValueError(f"Missing columns: {missing}")

# Clean possible byte-string labels
def clean_text(value):
    if pd.isna(value):
        return "Unknown"

    text = str(value).strip()

    if text.startswith(("b'", 'b"')):
        try:
            decoded = ast.literal_eval(text)
            if isinstance(decoded, bytes):
                return decoded.decode(
                    "utf-8", errors="replace"
                )
        except (SyntaxError, ValueError):
            pass

    return text

for column in FEATURES:
    df[column] = df[column].apply(clean_text)

df[TARGET] = pd.to_numeric(
    df[TARGET], errors="coerce"
)

df = df.dropna(subset=[TARGET])
df = df[df[TARGET] > 0]
df = df.drop_duplicates()

# Check dataset structure
pairs = df.groupby(
    ["CpuName", "GpuName"]
).size()

print("\n=== DATASET SUMMARY ===")
print("Records:", len(df))
print("Unique CPU/GPU pairs:", len(pairs))
print("Records per pair (minimum):", pairs.min())
print("Records per pair (maximum):", pairs.max())

# Prepare features and target
X = df[FEATURES]
y = df[TARGET]

# Keep each CPU/GPU pairing entirely in
# either training or testing data
groups = (
    df["CpuName"] + "|" + df["GpuName"]
)

split = GroupShuffleSplit(
    n_splits=1,
    test_size=0.2,
    random_state=42
)

train_idx, test_idx = next(
    split.split(X, y, groups)
)

X_train = X.iloc[train_idx]
X_test = X.iloc[test_idx]
y_train = y.iloc[train_idx]
y_test = y.iloc[test_idx]

print("\nTraining records:", len(X_train))
print("Testing records:", len(X_test))

# Convert categorical features
preprocessor = ColumnTransformer([
    (
        "categorical",
        OneHotEncoder(handle_unknown="ignore"),
        FEATURES
    )
])

# Random Forest model
model = Pipeline([
    ("preprocessing", preprocessor),
    ("regressor", RandomForestRegressor(
        n_estimators=150,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    ))
])

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

# Predict FPS
predicted = model.predict(X_test)

# Evaluate the model
mae = mean_absolute_error(y_test, predicted)
rmse = np.sqrt(
    mean_squared_error(y_test, predicted)
)
r2 = r2_score(y_test, predicted)

# Baseline for comparison
baseline = np.full(
    len(y_test), y_train.median()
)
baseline_mae = mean_absolute_error(
    y_test, baseline
)

print("\n=== MODEL EVALUATION ===")
print(f"MAE: {mae:.2f} FPS")
print(f"RMSE: {rmse:.2f} FPS")
print(f"R2 Score: {r2:.4f}")
print(f"Baseline MAE: {baseline_mae:.2f} FPS")

# Save experimental model
MODEL_PATH = MODELS / "experimental_legacy_fps.joblib"

joblib.dump({
    "model": model,
    "features": FEATURES,
    "status": "experimental_old_hardware_only"
}, MODEL_PATH)

# Save predictions for report analysis
results = X_test.copy()
results["Actual_FPS"] = y_test
results["Predicted_FPS"] = predicted

results.to_csv(
    MODELS / "legacy_test_results.csv",
    index=False
)

print("\nTraining completed!")
print("Model saved:", MODEL_PATH)
print("Experimental model only - not validated")
print("for modern hardware.")
