
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent
FILE = BASE_DIR / "data" / "modern_fps_benchmarks.json"

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

records = data.get("records", [])

print("=== ORIGINAL DATASET AUDIT ===")
print("Total records:", len(records))

# Check available record categories
for field in [
    "source",
    "game_type",
    "form_factor",
    "frame_generation"
]:
    counts = Counter(
        str(r.get(field)) for r in records
    )

    print(f"\n{field}:")
    for value, count in counts.items():
        print(f"  {value}: {count}")

# Check available CPU/GPU combinations
pairs = Counter()

for r in records:
    cpu = r.get("cpu")
    gpu = r.get("gpu_name")
    fps = r.get("avg_fps")

    if cpu and gpu and fps is not None:
        pairs[(str(cpu), str(gpu))] += 1

print("\n=== CPU/GPU PAIRINGS ===")
print("Unique pairings:", len(pairs))

for (cpu, gpu), count in pairs.most_common(30):
    print(f"{cpu} + {gpu}: {count} records")

# Check game coverage
games = Counter(
    str(r.get("game"))
    for r in records
    if r.get("game")
)

print("\n=== GAMES ===")
for game, count in games.most_common(20):
    print(f"{game}: {count} records")

# Check measured FPS availability
print("\n=== FPS TARGET COVERAGE ===")
print(
    "Average FPS records:",
    sum(r.get("avg_fps") is not None for r in records)
)
print(
    "1% Low records:",
    sum(r.get("p1_low") is not None for r in records)
)

print("\nAudit completed!")
