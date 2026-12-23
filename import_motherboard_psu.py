
import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "pc-builder-parts.json"
DB_PATH = BASE_DIR / "database" / "hardware.db"

# Check that files exist
if not JSON_PATH.is_file():
    raise FileNotFoundError("Hardware JSON file not found.")

if not DB_PATH.is_file():
    raise FileNotFoundError("Hardware database not found.")

# Load dataset
with open(JSON_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

motherboards = data.get("motherboard")
psus = data.get("psu")

if not isinstance(motherboards, list):
    raise ValueError("Motherboard data is missing or invalid.")

if not isinstance(psus, list):
    raise ValueError("PSU data is missing or invalid.")

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

try:
    with conn:

        # Import motherboard information
        for board in motherboards:
            model = board.get("model")
            brand = board.get("vendor")

            if not model or not brand:
                continue

            conn.execute("""
                INSERT OR IGNORE INTO motherboard
                (brand, model, socket, ram_type)
                VALUES (?, ?, ?, ?)
            """, (
                brand,
                model,
                board.get("socket"),
                board.get("ram_type")
            ))

        # Import power supply information
        for psu in psus:
            model = psu.get("model")
            brand = psu.get("vendor")

            if not model or not brand:
                continue

            connector_count = psu.get("pcie_5_connectors")

            notes = (
                f"PCIe 5 connector count: {connector_count}; "
                f"Form factor: {psu.get('form_factor', 'Unknown')}; "
                f"{psu.get('notes', '')}"
            )

            conn.execute("""
                INSERT OR IGNORE INTO psu
                (brand, model, wattage_w, connectors_notes)
                VALUES (?, ?, ?, ?)
            """, (
                brand,
                model,
                psu.get("wattage_w"),
                notes
            ))

    # Check all hardware counts
    print("\n=== HARDWARE DATABASE SUMMARY ===")

    for table in ["cpu", "gpu", "motherboard", "psu"]:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table.upper()}: {count} records")

    # Display imported motherboards
    print("\n=== MOTHERBOARD SAMPLE ===")

    rows = conn.execute("""
        SELECT brand, model, socket, ram_type
        FROM motherboard
        ORDER BY model
        LIMIT 10
    """).fetchall()

    for row in rows:
        print(row)

    # Display imported PSUs
    print("\n=== PSU SAMPLE ===")

    rows = conn.execute("""
        SELECT brand, model, wattage_w
        FROM psu
        ORDER BY model
        LIMIT 10
    """).fetchall()

    for row in rows:
        print(row)

    print("\nMotherboard and PSU import completed!")

finally:
    conn.close()
