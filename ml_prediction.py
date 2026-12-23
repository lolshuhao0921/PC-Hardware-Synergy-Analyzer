
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

BASE = Path(__file__).resolve().parent

MODEL_FILE = (
    BASE / "models" / "experimental_modern_fps.joblib"
)

DATA_FILE = (
    BASE / "data" / "reference_modern_fps.json"
)


def normalize_name(name):
    text = " ".join(str(name).lower().split())
    return re.sub(r"^(amd|nvidia|intel)\s+", "", text)


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            "Experimental modern Random Forest model missing."
        )

    # Load only the model created by your own project.
    return joblib.load(MODEL_FILE)


@lru_cache(maxsize=1)
def load_training_catalogue():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def predict_experimental(cpu, gpu, game, resolution, preset):

    catalog = load_training_catalogue()

    # Only demonstrate the model on configurations
    # represented in its original training catalogue.
    matching_row = None

    for row in catalog.get("rows", []):
        if row.get("dataset_id") != "techspot-review-3017":
            continue

        res = row.get("resolution") or {}
        res_id = res.get("id", "") if isinstance(res, dict) else ""

        if (
            normalize_name(row.get("cpu", "")) == normalize_name(cpu)
            and normalize_name(row.get("gpu", "")) == normalize_name(gpu)
            and row.get("game") == game
            and res_id == resolution
            and row.get("preset_id") == preset
        ):
            matching_row = row
            break

    if matching_row is None:
        return None

    bundle = load_model()
    model = bundle["model"]
    features = bundle["features"]

    inputs = pd.DataFrame([{
        "cpu": matching_row["cpu"],
        "gpu": matching_row["gpu"],
        "game": game,
        "resolution": resolution,
        "preset": preset
    }])

    prediction = model.predict(inputs[features])[0]

    avg = float(prediction[0])
    low = float(prediction[1])

    if not (
        math.isfinite(avg)
        and math.isfinite(low)
        and avg > 0
        and 0 < low <= avg
    ):
        return None

    return {
        "avg_fps": round(avg, 1),
        "low_fps": round(low, 1),
        "model": "Random Forest Regressor",
        "status": "Experimental - in-sample demonstration"
    }
