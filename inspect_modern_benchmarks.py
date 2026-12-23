
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "modern_fps_benchmarks.json"

if not DATA_PATH.exists():
    raise FileNotFoundError(
        "Dataset not found. Download it into the data folder."
    )

# Load the benchmark dataset
with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data.get("records", [])

print("=== DATASET INFORMATION ===")
print("Total records:", len(records))
print("Source:", data.get("_source", {}).get("url"))
print("License:", data.get("_license", {}).get("name"))

# Keep game benchmarks with measured average FPS
usable = []

for record in records:
    if record.get("synthetic") is True:
        continue

    if record.get("game_type") != "game":
        continue

    if record.get("form_factor") != "Desktop":
        continue

    if record.get("frame_generation") is True:
        continue

    cpu = record.get("cpu")
    gpu = record.get("gpu_name")
    avg_fps = record.get("avg_fps")
    low_fps = record.get("p1_low")

    if not cpu or not gpu or avg_fps is None:
        continue

    usable.append({
        "cpu": cpu,
        "gpu": gpu,
        "game": record.get("game"),
        "resolution": record.get("resolution"),
        "setting": record.get("graphics_preset"),
        "upscaling": record.get("upscaling"),
        "avg_fps": avg_fps,
        "low_fps": low_fps,
        "source": record.get("source")
    })

print("\n=== USABLE GAME BENCHMARKS ===")
print("Records:", len(usable))

with_low = sum(
    1 for row in usable if row["low_fps"] is not None
)

print("Records with 1% low:", with_low)

cpu_counts = Counter(row["cpu"] for row in usable)
gpu_counts = Counter(row["gpu"] for row in usable)

print("\nUnique CPUs:", len(cpu_counts))
print("Unique GPUs:", len(gpu_counts))

print("\n=== CPU COVERAGE ===")
for name, count in cpu_counts.most_common(15):
    print(f"{name}: {count} records")

print("\n=== GPU COVERAGE ===")
for name, count in gpu_counts.most_common(20):
    print(f"{name}: {count} records")

print("\n=== MODERN HARDWARE CHECK ===")

modern_gpus = [
    name for name in gpu_counts
    if "RTX 50" in name.upper()
]

modern_cpus = [
    name for name in cpu_counts
    if "9800X3D" in name.upper()
    or "7800X3D" in name.upper()
    or "9700X" in name.upper()
]

print("Modern RTX 50-series GPUs:")
for name in modern_gpus:
    print("-", name)

print("\nSelected Ryzen CPUs:")
for name in modern_cpus:
    print("-", name)

print("\n=== FIRST 5 BENCHMARKS ===")
for row in usable[:5]:
    print(row)

print("\nDataset inspection completed!")
