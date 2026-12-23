
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "hardware.db"

if not DB.exists():
    raise FileNotFoundError("hardware.db not found.")

# CPU: model, L3 cache (MB), base clock (MHz)
cpu_data = [
    ("Ryzen 7 9800X3D", 96, 4700),
    ("Ryzen 7 7800X3D", 96, 4200)
]

# GPU: model, bandwidth (GB/s),
# base clock (MHz), boost clock (MHz),
# memory bus width (bits)
gpu_data = [
    ("GeForce RTX 5090", 1792, 2010, 2410, 512),
    ("GeForce RTX 5080", 960, 2300, 2620, 256)
]

conn = sqlite3.connect(DB)

try:
    with conn:
        print("=== UPDATING CPU SPECIFICATIONS ===")

        for model, cache, frequency in cpu_data:

            cursor = conn.execute("""
                UPDATE cpu
                SET cache_l3_mb = ?,
                    frequency_mhz = ?
                WHERE LOWER(TRIM(model)) = LOWER(?)
            """, (cache, frequency, model))

            if cursor.rowcount:
                print("Updated CPU:", model)
            else:
                print("CPU not found:", model)

        print("\n=== UPDATING GPU SPECIFICATIONS ===")

        for model, bandwidth, base_clock, \
            boost_clock, memory_bus in gpu_data:

            cursor = conn.execute("""
                UPDATE gpu
                SET bandwidth_gbs = ?,
                    base_clock_mhz = ?,
                    boost_clock_mhz = ?,
                    memory_bus_bits = ?
                WHERE LOWER(TRIM(model)) = LOWER(?)
            """, (
                bandwidth,
                base_clock,
                boost_clock,
                memory_bus,
                model
            ))

            if cursor.rowcount:
                print("Updated GPU:", model)
            else:
                print("GPU not found:", model)

    print("\n=== CPU VERIFICATION ===")

    rows = conn.execute("""
        SELECT model, cache_l3_mb, frequency_mhz
        FROM cpu
        WHERE cache_l3_mb IS NOT NULL
    """).fetchall()

    for row in rows:
        print(row)

    print("\n=== GPU VERIFICATION ===")

    rows = conn.execute("""
        SELECT model, bandwidth_gbs,
               base_clock_mhz, boost_clock_mhz,
               memory_bus_bits
        FROM gpu
        WHERE bandwidth_gbs IS NOT NULL
    """).fetchall()

    for row in rows:
        print(row)

    print("\nModern hardware specifications updated!")

finally:
    conn.close()
