
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "hardware.db"

if not DB.is_file():
    raise FileNotFoundError("hardware.db not found.")

conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys = ON")

try:
    with conn:

        # 1. Storage catalogue
        conn.execute("""
            CREATE TABLE IF NOT EXISTS storage (
                storage_id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                model TEXT NOT NULL UNIQUE,
                drive_type TEXT NOT NULL,
                interface TEXT NOT NULL,
                form_factor TEXT NOT NULL,
                capacity_gb INTEGER NOT NULL,
                pcie_gen INTEGER
            )
        """)

        # 2. Verified motherboard interface support
        conn.execute("""
            CREATE TABLE IF NOT EXISTS
            motherboard_storage_support (
                motherboard_id INTEGER NOT NULL,
                interface TEXT NOT NULL,
                slots INTEGER NOT NULL,
                max_pcie_gen INTEGER,
                source_url TEXT,
                PRIMARY KEY (motherboard_id, interface),
                FOREIGN KEY (motherboard_id)
                    REFERENCES motherboard(motherboard_id)
            )
        """)

        # 3. Generic storage configurations
        storage_data = [
            ("Generic", "NVMe PCIe 3.0 SSD 500GB",
             "SSD", "NVME_M2", "M2_2280", 500, 3),

            ("Generic", "NVMe PCIe 4.0 SSD 1TB",
             "SSD", "NVME_M2", "M2_2280", 1000, 4),

            ("Generic", "NVMe PCIe 4.0 SSD 2TB",
             "SSD", "NVME_M2", "M2_2280", 2000, 4),

            ("Generic", "NVMe PCIe 5.0 SSD 2TB",
             "SSD", "NVME_M2", "M2_2280", 2000, 5),

            ("Generic", "SATA SSD 500GB",
             "SSD", "SATA", "2.5-inch", 500, None),

            ("Generic", "SATA SSD 1TB",
             "SSD", "SATA", "2.5-inch", 1000, None),

            ("Generic", "SATA HDD 1TB",
             "HDD", "SATA", "3.5-inch", 1000, None),

            ("Generic", "SATA HDD 2TB",
             "HDD", "SATA", "3.5-inch", 2000, None)
        ]

        conn.executemany("""
            INSERT OR IGNORE INTO storage
            (brand, model, drive_type, interface,
             form_factor, capacity_gb, pcie_gen)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, storage_data)

        # 4. Find the MSI motherboard
        board = conn.execute("""
            SELECT motherboard_id
            FROM motherboard
            WHERE LOWER(brand) = 'msi'
              AND LOWER(model) = 'b650 tomahawk wifi'
        """).fetchone()

        if board:
            board_id = board[0]

            source = (
                "https://sg.msi.com/Motherboard/"
                "MAG-B650-TOMAHAWK-WIFI/Specification"
            )

            support_data = [
                (board_id, "NVME_M2", 3, 4, source),
                (board_id, "SATA", 6, None, source)
            ]

            conn.executemany("""
                INSERT INTO motherboard_storage_support
                (motherboard_id, interface, slots,
                 max_pcie_gen, source_url)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(motherboard_id, interface)
                DO UPDATE SET
                    slots = excluded.slots,
                    max_pcie_gen = excluded.max_pcie_gen,
                    source_url = excluded.source_url
            """, support_data)
        else:
            print(
                "Warning: MSI B650 Tomahawk WiFi "
                "not found. Support records skipped."
            )

    count = conn.execute(
        "SELECT COUNT(*) FROM storage"
    ).fetchone()[0]

    print("Storage database created successfully!")
    print("Total storage configurations:", count)

finally:
    conn.close()
