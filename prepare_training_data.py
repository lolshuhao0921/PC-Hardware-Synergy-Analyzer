
import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "modern_fps_benchmarks.json"
OUTPUT_PATH = BASE_DIR / "data" / "cleaned_fps.csv"

# 1. Load dataset
with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data.get("records", [])

cleaned = []

# 2. Select measured desktop gaming benchmarks
for record in records:

    if record.get("source") != "official":
        continue

    if record.get("synthetic") is True:
        continue

    if record.get("game_type") != "game":
        continue

    if record.get("form_factor") != "Desktop":
        continue

    if record.get("frame_generation") is not False:
        continue

    cpu = record.get("cpu")
    gpu = record.get("gpu_name")
    game = record.get("game")

    avg_fps = record.get("avg_fps")
    low_fps = record.get("p1_low")

    if not cpu or not gpu or not game:
        continue

    if avg_fps is None:
        continue

    cleaned.append({
        "cpu": cpu,
        "gpu": gpu,
        "game": game,
        "resolution": record.get("resolution"),
        "graphics_setting": record.get("graphics_preset"),
        "upscaling": record.get("upscaling") or "Off",
        "avg_fps": avg_fps,
        "low_1pct_fps": low_fps,
        "benchmark_date": record.get("date"),
        "source_file": record.get("source_file"),
        "os": record.get("os")
    })

# 3. Convert to a DataFrame
df = pd.DataFrame(cleaned)

if df.empty:
    raise ValueError(
        "No usable records found. Check the dataset format."
    )

# 4. Clean numeric FPS columns
df["avg_fps"] = pd.to_numeric(
    df["avg_fps"], errors="coerce"
)

df["low_1pct_fps"] = pd.to_numeric(
    df["low_1pct_fps"], errors="coerce"
)

df = df.dropna(subset=["avg_fps"])

df = df[df["avg_fps"] > 0]

# Remove exact duplicate records
df = df.drop_duplicates()

# 5. Save cleaned dataset
df.to_csv(OUTPUT_PATH, index=False)

# 6. Display inspection results
print("=== DATA PREPARATION COMPLETED ===")

print("Total records:", len(df))
print("Unique CPUs:", df["cpu"].nunique())
print("Unique GPUs:", df["gpu"].nunique())
print("Unique games:", df["game"].nunique())

print("CPU/GPU combinations:",
      df[["cpu", "gpu"]].drop_duplicates().shape[0])

print("Records with 1% low:",
      df["low_1pct_fps"].notna().sum())

print("\n=== MODERN GPU COVERAGE ===")

modern = df[
    df["gpu"].str.contains("RTX 50", case=False, na=False)
]

print(modern["gpu"].value_counts())

print("\n=== SAMPLE DATA ===")
print(df.head().to_string(index=False))

print("\nSaved to:", OUTPUT_PATH)
