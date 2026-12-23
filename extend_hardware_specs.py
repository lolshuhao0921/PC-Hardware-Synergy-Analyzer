
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "hardware.db"

BACKUP = BASE / "database" / "hardware_before_specs.db"

if not DB.exists():
    raise FileNotFoundError("hardware.db not found.")

conn = sqlite3.connect(DB)

try:
    # Back up the database before changing its structure
    if not BACKUP.exists():
        backup_conn = sqlite3.connect(BACKUP)
        try:
            conn.backup(backup_conn)
            print("Database backup created!")
        finally:
            backup_conn.close()

    # New columns for CPU specifications
    cpu_columns = {
        "cache_l3_mb": "REAL",
        "frequency_mhz": "REAL"
    }

    # New columns for GPU specifications
    gpu_columns = {
        "bandwidth_gbs": "REAL",
        "base_clock_mhz": "REAL",
        "boost_clock_mhz": "REAL",
        "memory_bus_bits": "INTEGER"
    }

    def add_columns(table, columns):

        existing = {
            row[1]
            for row in conn.execute(
                f"PRAGMA table_info({table})"
            )
        }

        for column, datatype in columns.items():

            if column not in existing:

                conn.execute(
                    f"ALTER TABLE {table} "
                    f"ADD COLUMN {column} {datatype}"
                )

                print(f"Added: {table}.{column}")

            else:
                print(f"Already exists: {table}.{column}")

    # Add new specification fields
    with conn:
        add_columns("cpu", cpu_columns)
        add_columns("gpu", gpu_columns)

    print("\n=== CPU COLUMNS ===")

    for row in conn.execute("PRAGMA table_info(cpu)"):
        print("-", row[1])

    print("\n=== GPU COLUMNS ===")

    for row in conn.execute("PRAGMA table_info(gpu)"):
        print("-", row[1])

    print("\nHardware database updated successfully!")
    print("Existing hardware records were preserved.")
    print("New specification values are empty for now.")

finally:
    conn.close()
