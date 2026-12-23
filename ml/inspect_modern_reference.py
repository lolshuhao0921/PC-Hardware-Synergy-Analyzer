
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FILE = BASE / "data" / "reference_modern_fps.json"

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

rows = data.get("rows", [])

print("=== MODERN BENCHMARK DATA ===")
print("Total records:", len(rows))

cpus = sorted(set(r["cpu"] for r in rows))
gpus = sorted(set(r["gpu"] for r in rows))
games = sorted(set(r["game"] for r in rows))

print("\nCPUs:")
for cpu in cpus:
    print("-", cpu)

print("\nGPUs:")
for gpu in gpus:
    print("-", gpu)

print("\nGames:")
for game in games:
    print("-", game)

print("\n=== FPS AVAILABILITY ===")
print("Average FPS:", sum(
    r.get("avg_fps") is not None for r in rows
))

print("1% Low FPS:", sum(
    r.get("low_1pct_fps") is not None for r in rows
))

print("\n=== RESOLUTIONS ===")
resolutions = sorted(set(
    r.get("resolution", {}).get("id", "Unknown")
    for r in rows
))

for resolution in resolutions:
    print("-", resolution)

print("\n=== CPU/GPU COMBINATIONS ===")
pairs = sorted(set(
    (r["cpu"], r["gpu"]) for r in rows
))

print("Total unique combinations:", len(pairs))

for cpu, gpu in pairs:
    print(f"- {cpu} + {gpu}")

print("\n=== DATA SOURCES ===")
for dataset in data.get("datasets", []):
    print(
        dataset.get("provider"),
        "- Records:",
        dataset.get("row_count"),
        "- Rights:",
        dataset.get("rights",
                    dataset.get("license", {}).get("name"))
    )

print("\nInspection completed!")
