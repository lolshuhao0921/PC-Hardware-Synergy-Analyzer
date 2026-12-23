
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "hardware.db"

if not DB_PATH.is_file():
    raise FileNotFoundError("Hardware database not found.")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")

try:
    with conn:
        # GPU power requirements table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gpu_power_requirement (
                gpu_id INTEGER PRIMARY KEY,
                connector_type TEXT NOT NULL,
                min_native_cable_w INTEGER,
                reference_cable_w INTEGER,
                source_url TEXT NOT NULL,
                FOREIGN KEY (gpu_id)
                    REFERENCES gpu(gpu_id)
            )
        """)

        # PSU power connector specifications table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS psu_connector_spec (
                psu_id INTEGER PRIMARY KEY,
                connector_type TEXT NOT NULL,
                native_connector_count INTEGER,
                native_cable_w INTEGER,
                reference_sku TEXT,
                source_url TEXT NOT NULL,
                FOREIGN KEY (psu_id)
                    REFERENCES psu(psu_id)
            )
        """)

        # Find RTX 5090 reference GPU
        gpu = conn.execute("""
            SELECT gpu_id FROM gpu
            WHERE brand = ?
              AND model = ?
        """, (
            "NVIDIA", "GeForce RTX 5090"
        )).fetchone()

        # Find Thermaltake PSU
        psu = conn.execute("""
            SELECT psu_id FROM psu
            WHERE brand = ?
              AND model = ?
        """, (
            "Thermaltake", "Toughpower GT 850W"
        )).fetchone()

        if gpu is None or psu is None:
            raise ValueError(
                "Required hardware not found. "
                "Check the exact names in your database."
            )

        # NVIDIA reference specifications.
        # Setup guidance allows 450W minimum cable;
        # reference connector listing includes 600W.
        conn.execute("""
            INSERT OR REPLACE INTO gpu_power_requirement
            (gpu_id, connector_type,
             min_native_cable_w,
             reference_cable_w, source_url)
            VALUES (?, ?, ?, ?, ?)
        """, (
            gpu["gpu_id"],
            "pcie_16pin",
            450,
            600,
            "https://www.nvidia.com/en-us/geforce/"
            "graphics-cards/50-series/rtx-5090/"
        ))

        # Official Thermaltake PSU specification.
        # Exact SKU must be confirmed before treating
        # this as verified for a user's actual PSU.
        conn.execute("""
            INSERT OR REPLACE INTO psu_connector_spec
            (psu_id, connector_type,
             native_connector_count,
             native_cable_w, reference_sku, source_url)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            psu["psu_id"],
            "pcie_16pin",
            1,
            450,
            "PS-TPT-0850FNFAGU-3",
            "https://thermaltakeusa.com/products/"
            "toughpower-gt-850w-atx-3-1-us-"
            "ps-tpt-0850fnfagu-3"
        ))

    print("Power specification tables created!")
    print("RTX 5090 reference requirements saved.")
    print("Thermaltake PSU reference specifications saved.")

finally:
    conn.close()
