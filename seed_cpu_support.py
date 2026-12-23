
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
    # Add source information to the support table
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(motherboard_cpu_support)"
        )
    }

    with conn:
        if "support_source" not in columns:
            conn.execute("""
                ALTER TABLE motherboard_cpu_support
                ADD COLUMN support_source TEXT
            """)

        if "bios_source" not in columns:
            conn.execute("""
                ALTER TABLE motherboard_cpu_support
                ADD COLUMN bios_source TEXT
            """)

        # Find the existing CPU
        cpu = conn.execute("""
            SELECT cpu_id FROM cpu
            WHERE brand = ? AND model = ?
        """, (
            "AMD",
            "Ryzen 7 9800X3D"
        )).fetchone()

        # Find the existing motherboard
        motherboard = conn.execute("""
            SELECT motherboard_id FROM motherboard
            WHERE brand = ? AND model = ?
        """, (
            "MSI",
            "B650 Tomahawk WiFi"
        )).fetchone()

        if cpu is None:
            raise ValueError("Ryzen 7 9800X3D not found.")

        if motherboard is None:
            raise ValueError("MSI B650 Tomahawk WiFi not found.")

        # Manufacturer confirms CPU support.
        # Minimum BIOS version is reported by
        # independent compatibility references.
        conn.execute("""
            INSERT INTO motherboard_cpu_support
            (
                motherboard_id,
                cpu_id,
                minimum_bios,
                support_source,
                bios_source
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(motherboard_id, cpu_id)
            DO UPDATE SET
                minimum_bios = excluded.minimum_bios,
                support_source = excluded.support_source,
                bios_source = excluded.bios_source
        """, (
            motherboard["motherboard_id"],
            cpu["cpu_id"],
            "7D75v1L",
            "https://www.msi.com/Motherboard/"
            "MAG-B650-TOMAHAWK-WIFI/support",
            "https://compatwiki.com/guides/"
            "msi-mag-b650-tomahawk-wifi/processors"
        ))

    print("CPU support record saved successfully!")

    result = conn.execute("""
        SELECT c.model AS cpu,
               m.model AS motherboard,
               s.minimum_bios
        FROM motherboard_cpu_support s
        JOIN cpu c ON s.cpu_id = c.cpu_id
        JOIN motherboard m
          ON s.motherboard_id = m.motherboard_id
        WHERE s.cpu_id = ?
          AND s.motherboard_id = ?
    """, (
        cpu["cpu_id"],
        motherboard["motherboard_id"]
    )).fetchone()

    print("CPU:", result["cpu"])
    print("Motherboard:", result["motherboard"])
    print("Reported minimum BIOS:", result["minimum_bios"])

finally:
    conn.close()
