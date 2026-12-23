
import sqlite3
from pathlib import Path
import joblib

BASE = Path(__file__).resolve().parent.parent

DB = BASE / "database" / "hardware.db"
MODEL = BASE / "models" / "experimental_specs_fps.joblib"

if not DB.exists():
    raise FileNotFoundError("Hardware database not found.")

if not MODEL.exists():
    raise FileNotFoundError("Random Forest model not found.")

# Load your own previously trained model
bundle = joblib.load(MODEL)

numeric_features = bundle["numeric_features"]
categorical_features = bundle["categorical_features"]

print("=== RANDOM FOREST REQUIRED FEATURES ===")

for feature in numeric_features:
    print("NUMERIC:", feature)

for feature in categorical_features:
    print("CATEGORICAL:", feature)

# Inspect SQLite database
conn = sqlite3.connect(DB)

try:
    print("\n=== CPU DATABASE COLUMNS ===")

    cpu_columns = [
        row[1]
        for row in conn.execute("PRAGMA table_info(cpu)")
    ]

    for col in cpu_columns:
        print("-", col)

    print("\n=== GPU DATABASE COLUMNS ===")

    gpu_columns = [
        row[1]
        for row in conn.execute("PRAGMA table_info(gpu)")
    ]

    for col in gpu_columns:
        print("-", col)

    # Possible mappings between training and SQLite fields
    mappings = {
        "CpuNumberOfCores": ("cpu", "cores"),
        "CpuNumberOfThreads": ("cpu", "threads"),
        "CpuTDP": ("cpu", "tdp_w"),
        "GpuMemorySize": ("gpu", "vram_gb")
    }

    print("\n=== FEATURE AVAILABILITY ===")

    for feature in numeric_features:

        mapping = mappings.get(feature)

        if mapping is None:
            print("MISSING MAPPING:", feature)
            continue

        table, column = mapping

        available = (
            column in cpu_columns
            if table == "cpu"
            else column in gpu_columns
        )

        if available:
            print(
                f"POSSIBLE: {feature} "
                f"<- {table}.{column}"
            )
        else:
            print("MISSING COLUMN:", feature)

    print("\nIMPORTANT:")
    print("Possible mappings still require unit checks.")
    print("VRAM GB and training memory units may differ.")
    print("Modern FPS predictions remain unvalidated.")

finally:
    conn.close()

print("\nHardware feature inspection completed!")
