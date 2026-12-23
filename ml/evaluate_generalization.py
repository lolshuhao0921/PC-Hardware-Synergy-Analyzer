
from pathlib import Path

import pandas as pd
import numpy as np

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "candidate_fps_cleaned.csv"

df = pd.read_csv(DATA)

features = [
    "CpuName",
    "GpuName",
    "GameName",
    "GameResolution",
    "GameSetting"
]

for col in features:
    df[col] = df[col].fillna("Unknown").astype(str).str.strip()

df["FPS"] = pd.to_numeric(df["FPS"], errors="coerce")
df = df.dropna(subset=["FPS"])
df = df[df["FPS"] > 0].reset_index(drop=True)

def evaluate(group_column):

    print(f"\n=== UNSEEN {group_column} TEST ===")

    X = df[features]
    y = df["FPS"]
    groups = df[group_column]

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.2,
        random_state=42
    )

    train_idx, test_idx = next(
        splitter.split(X, y, groups=groups)
    )

    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]

    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    model = Pipeline([
        ("preprocessing", ColumnTransformer([
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                features
            )
        ])),
        ("regressor", RandomForestRegressor(
            n_estimators=150,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ))
    ])

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))

    print("Held-out hardware:")
    print(X_test[group_column].unique())

    print(
        "MAE:",
        round(mean_absolute_error(y_test, predictions), 2)
    )

    print(
        "RMSE:",
        round(np.sqrt(
            mean_squared_error(y_test, predictions)
        ), 2)
    )

    print(
        "R2:",
        round(r2_score(y_test, predictions), 4)
    )

    baseline = np.full(len(y_test), y_train.median())

    print(
        "Baseline MAE:",
        round(mean_absolute_error(y_test, baseline), 2)
    )

# Test CPUs not seen during training
evaluate("CpuName")

# Test GPUs not seen during training
evaluate("GpuName")

print("\nGeneralization evaluation completed!")
