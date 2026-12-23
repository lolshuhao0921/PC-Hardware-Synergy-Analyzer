
import ast
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent

HISTORICAL_DATA = (
    BASE / "data" / "candidate_fps_cleaned.csv"
)

MODEL_FILE = (
    BASE / "models" / "experimental_specs_fps.joblib"
)


def normalize_name(value):
    text = str(value).strip()

    # Handle names stored as Python byte-string text
    if text.startswith(("b'", 'b"')):
        try:
            decoded = ast.literal_eval(text)
            if isinstance(decoded, bytes):
                text = decoded.decode(
                    "utf-8", errors="replace"
                )
        except (ValueError, SyntaxError):
            pass

    text = re.sub(
        r"^(amd|intel|nvidia)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    return " ".join(text.lower().split())


@lru_cache(maxsize=1)
def get_historical_coverage():

    if not HISTORICAL_DATA.is_file():
        return None

    df = pd.read_csv(
        HISTORICAL_DATA,
        usecols=["CpuName", "GpuName"],
        dtype=str
    ).dropna()

    pairs = {
        (
            normalize_name(row.CpuName),
            normalize_name(row.GpuName)
        )
        for row in df.itertuples(index=False)
    }

    return pairs


def get_ml_status(cpu, gpu, fps_matches):

    # Case 1: Measured benchmark found
    if fps_matches:
        return {
            "status": "Measured Benchmark Available",
            "message": (
                "A matching benchmark was found. "
                "The FPS values shown above are "
                "reported measurements, not "
                "Random Forest predictions."
            ),
            "prediction_available": False
        }

    # Case 2: Experimental model not found
    if not MODEL_FILE.is_file():
        return {
            "status": "ML Model Unavailable",
            "message": (
                "The experimental Random Forest "
                "model file was not found."
            ),
            "prediction_available": False
        }

    pairs = get_historical_coverage()

    if pairs is None:
        return {
            "status": "Training Data Unavailable",
            "message": (
                "The historical training dataset "
                "could not be found."
            ),
            "prediction_available": False
        }

    selected_pair = (
        normalize_name(cpu),
        normalize_name(gpu)
    )

    # Case 3: Configuration occurs in historical data
    if selected_pair in pairs:
        return {
            "status": "Historical ML Experiment",
            "message": (
                "This CPU/GPU pairing appears in "
                "the historical training dataset. "
                "However, its measurements and "
                "real-world predictive accuracy "
                "still require verification. "
                "ML prediction remains disabled."
            ),
            "prediction_available": False
        }

    # Case 4: Insufficient training evidence
    return {
        "status": "Insufficient Performance Data",
        "message": (
            "No matching modern benchmark is "
            "available, and this CPU/GPU pairing "
            "is absent from the historical "
            "training dataset. "
            "A reliable FPS prediction cannot "
            "currently be provided."
        ),
        "prediction_available": False
    }
