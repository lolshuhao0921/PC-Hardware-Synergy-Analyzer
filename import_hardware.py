
import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "pc-builder-parts.json"
DB_PATH = BASE_DIR / "database" / "hardware.db"

if not JSON_PATH.is_file():
    raise FileNotFoundError("Hardware JSON file not found.")

if not DB_PATH.is_file():
    raise FileNotFoundError("Run setup_hardware.py first.")

# Read downloaded hardware specifications
with open(JSON_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if not isinstance(data.get("cpu"), list):
    raise ValueError("CPU dataset format is invalid.")

if not isinstance(data.get("gpu"), list):
    raise ValueError("GPU dataset format is invalid.")

conn = sqlite3.connect(DB_PATH)

try:
    with conn:
        # Import CPU specifications
        for cpu in data["cpu"]:
            if not cpu.get("model"):
                continue

            conn.execute("""
                INSERT OR IGNORE INTO cpu
                (brand, model, socket, cores, threads, tdp_w)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                cpu.get("vendor", "Unknown"),
                cpu["model"],
                cpu.get("socket"),
                cpu.get("cores"),
                cpu.get("threads"),
                cpu.get("tdp_w")
            ))

        # Import GPU specifications
        for gpu in data["gpu"]:
            if not gpu.get("model"):
                continue

            model = gpu["model"]
            brand = gpu.get("vendor", "Unknown")

            # Standardize NVIDIA model naming
            if model.startswith("RTX "):
                model = "GeForce " + model
                brand = "NVIDIA"

            conn.execute("""
                INSERT OR IGNORE INTO gpu
                (brand, model, vram_gb, tgp_w,
                 recommended_psu_w)
                VALUES (?, ?, ?, ?, ?)
            """, (
                brand,
                model,
                gpu.get("vram_gb"),
                gpu.get("tgp_w"),
                gpu.get("psu_min_w")
            ))

    cpu_count = conn.execute(
        "SELECT COUNT(*) FROM cpu"
    ).fetchone()[0]

    gpu_count = conn.execute(
        "SELECT COUNT(*) FROM gpu"
    ).fetchone()[0]

    print("Hardware import completed!")
    print("Total CPUs:", cpu_count)
    print("Total GPUs:", gpu_count)

    print("\nSample CPUs:")
    for row in conn.execute(
        "SELECT model FROM cpu ORDER BY model LIMIT 10"
    ):
        print("-", row[0])

    print("\nSample GPUs:")
    for row in conn.execute(
        "SELECT model FROM gpu ORDER BY model LIMIT 10"
    ):
        print("-", row[0])

finally:
    conn.close()
