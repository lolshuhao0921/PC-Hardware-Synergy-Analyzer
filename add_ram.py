
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "hardware.db"

if not DB.is_file():
    raise FileNotFoundError("hardware.db not found.")

conn = sqlite3.connect(DB)

try:
    with conn:
        # Create RAM table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ram (
                ram_id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                model TEXT NOT NULL UNIQUE,
                ram_type TEXT NOT NULL,
                capacity_gb INTEGER NOT NULL,
                modules INTEGER NOT NULL,
                speed_mt INTEGER NOT NULL
            )
        """)

        # Generic RAM configurations for initial testing
        ram_data = [
            ("Custom", "DDR4 8GB (1x8GB) 3200MT/s",
             "DDR4", 8, 1, 3200),

            ("Custom", "DDR4 16GB (2x8GB) 3200MT/s",
             "DDR4", 16, 2, 3200),

            ("Custom", "DDR4 32GB (2x16GB) 3200MT/s",
             "DDR4", 32, 2, 3200),

            ("Custom", "DDR5 16GB (2x8GB) 4800MT/s",
             "DDR5", 16, 2, 4800),

            ("Custom", "DDR5 32GB (2x16GB) 5600MT/s",
             "DDR5", 32, 2, 5600),

            ("Custom", "DDR5 32GB (2x16GB) 6000MT/s",
             "DDR5", 32, 2, 6000),

            ("Custom", "DDR5 64GB (2x32GB) 6000MT/s",
             "DDR5", 64, 2, 6000)
        ]

        conn.executemany("""
            INSERT OR IGNORE INTO ram
            (brand, model, ram_type,
             capacity_gb, modules, speed_mt)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ram_data)

    count = conn.execute(
        "SELECT COUNT(*) FROM ram"
    ).fetchone()[0]

    print("RAM database created successfully!")
    print("Total RAM configurations:", count)

finally:
    conn.close()
