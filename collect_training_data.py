
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent

RAW = BASE / "data" / "modern_fps_benchmarks.json"
EXTRA = BASE / "data" / "verified_benchmarks" / "training_candidates.csv"
OUTPUT = BASE / "data" / "training_master.csv"

COLUMNS = [
    "cpu", "gpu", "game", "resolution",
    "graphics_setting", "upscaling",
    "frame_generation", "avg_fps",
    "low_1pct_fps", "source_url",
    "benchmark_date"
]

# Create supplementary data folder if missing
EXTRA.parent.mkdir(parents=True, exist_ok=True)

if not EXTRA.exists():
    pd.DataFrame(columns=COLUMNS).to_csv(
        EXTRA, index=False
    )

# Load existing published benchmark records
if not RAW.exists():
    raise FileNotFoundError(
        "modern_fps_benchmarks.json was not found."
    )

with open(RAW, "r", encoding="utf-8") as f:
    raw = json.load(f)

records = []

for r in raw.get("records", []):

    if r.get("synthetic") is True:
        continue

    if r.get("game_type") != "game":
        continue

    if r.get("form_factor") != "Desktop":
        continue

    if r.get("frame_generation") is not False:
        continue

    if r.get("source") != "official":
        continue

    if not all([
        r.get("cpu"),
        r.get("gpu_name"),
        r.get("game")
    ]):
        continue

    if r.get("avg_fps") is None:
        continue

    records.append({
        "cpu": r.get("cpu"),
        "gpu": r.get("gpu_name"),
        "game": r.get("game"),
        "resolution": r.get("resolution"),
        "graphics_setting": r.get("graphics_preset"),
        "upscaling": r.get("upscaling") or "Off",
        "frame_generation": False,
        "avg_fps": r.get("avg_fps"),
        "low_1pct_fps": r.get("p1_low"),
        "source_url": (
            r.get("source_url")
            or "https://opengpubenchmarks.com/benchmarks/"
        ),
        "benchmark_date": r.get("date")
    })

existing = pd.DataFrame(records, columns=COLUMNS)

# Load additional benchmark candidates
extra = pd.read_csv(EXTRA)

missing = [
    col for col in COLUMNS
    if col not in extra.columns
]

if missing:
    raise ValueError(
        f"Supplementary CSV missing columns: {missing}"
    )

# Keep only supplementary records with a source
extra = extra.dropna(
    subset=["cpu", "gpu", "game",
            "avg_fps", "source_url"]
)

extra = extra[
    extra["source_url"].astype(str).str.startswith(
        ("https://", "http://")
    )
]

# Only native, non-frame-generated comparisons
extra = extra[
    extra["frame_generation"].astype(str)
    .str.lower().isin(["false", "off", "0", "no"])
]

# Combine sources
df = pd.concat(
    [existing, extra[COLUMNS]],
    ignore_index=True
)

# Clean FPS values
for col in ["avg_fps", "low_1pct_fps"]:
    df[col] = pd.to_numeric(
        df[col], errors="coerce"
    )

df = df.dropna(subset=["avg_fps"])
df = df[df["avg_fps"] > 0]

# Missing 1% lows are allowed
invalid_low = (
    (df["low_1pct_fps"] <= 0)
    | (df["low_1pct_fps"] > df["avg_fps"])
)

df.loc[invalid_low, "low_1pct_fps"] = float("nan")

# Remove exact duplicate rows, not separate runs
df = df.drop_duplicates()

df.to_csv(OUTPUT, index=False)

# Print coverage summary
pairs = df[["cpu", "gpu"]].drop_duplicates()

print("\n=== TRAINING DATA SUMMARY ===")
print("Total records:", len(df))
print("Unique CPUs:", df["cpu"].nunique())
print("Unique GPUs:", df["gpu"].nunique())
print("Unique CPU/GPU combinations:", len(pairs))
print("Unique games:", df["game"].nunique())

print(
    "Records with 1% lows:",
    df["low_1pct_fps"].notna().sum()
)

print("\n=== HARDWARE PAIRINGS ===")

for _, row in pairs.iterrows():
    print(f"- {row['cpu']} + {row['gpu']}")

print("\nSaved:", OUTPUT)
print("Dataset collection completed!")
print("Source accuracy still requires verification.")
