
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "candidate_fps_cleaned.csv"
DB = BASE / "database" / "hardware.db"
OUTPUT = BASE / "models" / "modern_feature_range_audit.csv"

# Feature: (SQLite column, conversion multiplier)
CPU_FEATURES = {
    "CpuNumberOfCores": ("cores", 1),
    "CpuNumberOfThreads": ("threads", 1),
    "CpuCacheL3": ("cache_l3_mb", 1),
    "CpuFrequency": ("frequency_mhz", 1),
    "CpuTDP": ("tdp_w", 1)
}

GPU_FEATURES = {
    "GpuBandwidth": ("bandwidth_gbs", 1000),
    "GpuBaseClock": ("base_clock_mhz", 1),
    "GpuBoostClock": ("boost_clock_mhz", 1),
    "GpuMemoryBus": ("memory_bus_bits", 1),
    "GpuMemorySize": ("vram_gb", 1000)
}

CPUS = [
    "Ryzen 7 9800X3D",
    "Ryzen 7 7800X3D"
]

GPUS = [
    "GeForce RTX 5090",
    "GeForce RTX 5080"
]

df = pd.read_csv(DATA)

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

results = []


def check_component(table, model, features):

    row = conn.execute(
        f"SELECT * FROM {table} WHERE model = ?",
        (model,)
    ).fetchone()

    if row is None:
        print("Hardware not found:", model)
        return

    print(f"\n=== {model} ===")

    for feature, (column, multiplier) in features.items():

        historical = pd.to_numeric(
            df[feature],
            errors="coerce"
        ).dropna()

        if historical.empty:
            print("No training values:", feature)
            continue

        minimum = historical.min()
        maximum = historical.max()

        original_value = row[column]

        if original_value is None:
            value = None
            status = "MISSING"
        else:
            value = float(original_value) * multiplier

            if minimum <= value <= maximum:
                status = "WITHIN RANGE"
            else:
                status = "OUTSIDE RANGE"

        print(
            f"{feature}: {value} | "
            f"Training: {minimum} to {maximum} "
            f"| {status}"
        )

        results.append({
            "hardware": model,
            "feature": feature,
            "modern_value": value,
            "training_min": minimum,
            "training_max": maximum,
            "status": status
        })


try:
    for cpu in CPUS:
        check_component("cpu", cpu, CPU_FEATURES)

    for gpu in GPUS:
        check_component("gpu", gpu, GPU_FEATURES)

finally:
    conn.close()


report = pd.DataFrame(results)

OUTPUT.parent.mkdir(exist_ok=True)

report.to_csv(OUTPUT, index=False)

print("\n=== VALIDATION SUMMARY ===")

if not report.empty:
    print(report["status"].value_counts())

    outside = report[
        report["status"] == "OUTSIDE RANGE"
    ]

    print("\nFeatures outside training range:")
    print(outside[
        ["hardware", "feature", "modern_value"]
    ].to_string(index=False))

print("\nSaved:", OUTPUT)
print("Feature range audit completed!")
print("Modern FPS predictions remain unvalidated.")
