
import sqlite3
from pathlib import Path

# Locate the main project folder
BASE_DIR = Path(__file__).resolve().parent

# Create the database directory if it does not exist
DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "hardware.db"

# Connect to SQLite
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

cursor = conn.cursor()

# 1. CPU information
cursor.execute("""
CREATE TABLE IF NOT EXISTS cpu (
    cpu_id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    model TEXT NOT NULL UNIQUE,
    socket TEXT,
    cores INTEGER,
    threads INTEGER,
    tdp_w INTEGER
)
""")

# 2. GPU information
cursor.execute("""
CREATE TABLE IF NOT EXISTS gpu (
    gpu_id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    model TEXT NOT NULL UNIQUE,
    vram_gb REAL,
    tgp_w INTEGER,
    recommended_psu_w INTEGER
)
""")

# 3. Motherboard information
cursor.execute("""
CREATE TABLE IF NOT EXISTS motherboard (
    motherboard_id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    model TEXT NOT NULL UNIQUE,
    socket TEXT,
    ram_type TEXT
)
""")

# 4. PSU information
cursor.execute("""
CREATE TABLE IF NOT EXISTS psu (
    psu_id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    model TEXT NOT NULL UNIQUE,
    wattage_w INTEGER,
    connectors_notes TEXT
)
""")

# 5. Exact CPU and motherboard support
cursor.execute("""
CREATE TABLE IF NOT EXISTS motherboard_cpu_support (
    motherboard_id INTEGER NOT NULL,
    cpu_id INTEGER NOT NULL,
    minimum_bios TEXT,
    PRIMARY KEY (motherboard_id, cpu_id),
    FOREIGN KEY (motherboard_id)
        REFERENCES motherboard(motherboard_id),
    FOREIGN KEY (cpu_id)
        REFERENCES cpu(cpu_id)
)
""")

# 6. Measured benchmark records
cursor.execute("""
CREATE TABLE IF NOT EXISTS benchmark (
    benchmark_id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_id INTEGER NOT NULL,
    gpu_id INTEGER NOT NULL,
    game TEXT NOT NULL,
    resolution TEXT NOT NULL,
    graphics_setting TEXT,
    avg_fps REAL,
    low_1pct_fps REAL,
    source TEXT,
    FOREIGN KEY (cpu_id) REFERENCES cpu(cpu_id),
    FOREIGN KEY (gpu_id) REFERENCES gpu(gpu_id)
)
""")

# Save the database schema
conn.commit()

print("Database created successfully!")
print("Location:", DB_PATH)

# Display all created tables
cursor.execute("""
SELECT name FROM sqlite_master
WHERE type = 'table'
AND name NOT LIKE 'sqlite_%'
ORDER BY name
""")

print("\nCreated tables:")
for table in cursor.fetchall():
    print("-", table[0])

conn.close()
