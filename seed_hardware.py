
import sqlite3
from pathlib import Path

# Locate the existing database
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "hardware.db"

if not DB_PATH.is_file():
    raise FileNotFoundError(
        "Database not found. Run setup_hardware.py first."
    )

# Real CPU specifications
cpus = [
    ("AMD", "Ryzen 7 9800X3D", "AM5", 8, 16, 120),
    ("AMD", "Ryzen 7 7800X3D", "AM5", 8, 16, 120)
]

# Real NVIDIA reference GPU specifications
gpus = [
    ("NVIDIA", "GeForce RTX 5090", 32, 575, 1000),
    ("NVIDIA", "GeForce RTX 5080", 16, 360, 850)
]

# Connect to the database
conn = sqlite3.connect(DB_PATH)

try:
    with conn:
        # Insert CPUs without creating duplicates
        conn.executemany("""
            INSERT OR IGNORE INTO cpu
            (brand, model, socket, cores, threads, tdp_w)
            VALUES (?, ?, ?, ?, ?, ?)
        """, cpus)

        # Insert GPUs without creating duplicates
        conn.executemany("""
            INSERT OR IGNORE INTO gpu
            (brand, model, vram_gb, tgp_w, recommended_psu_w)
            VALUES (?, ?, ?, ?, ?)
        """, gpus)

    # Check saved CPU records
    print("\n=== CPU DATABASE ===")
    cpu_rows = conn.execute(
        "SELECT * FROM cpu ORDER BY cpu_id"
    ).fetchall()

    for row in cpu_rows:
        print(row)

    # Check saved GPU records
    print("\n=== GPU DATABASE ===")
    gpu_rows = conn.execute(
        "SELECT * FROM gpu ORDER BY gpu_id"
    ).fetchall()

    for row in gpu_rows:
        print(row)

    print("\nHardware data saved successfully!")

finally:
    conn.close()
