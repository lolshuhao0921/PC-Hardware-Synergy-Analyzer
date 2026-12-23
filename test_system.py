
import sqlite3
import unittest
from pathlib import Path

from app import app
from compatibility import analyze_build
from build_summary import summarize_build
from fps_service import find_fps

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "hardware.db"


class TestPCAnalyzer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not DB.exists():
            raise FileNotFoundError("hardware.db not found")

        cls.conn = sqlite3.connect(DB)
        cls.conn.row_factory = sqlite3.Row

        app.config["TESTING"] = True
        cls.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def get_component(self, table, model):

        row = self.conn.execute(
            f"SELECT * FROM {table} WHERE model = ?",
            (model,)
        ).fetchone()

        self.assertIsNotNone(
            row,
            f"{model} not found in {table} table"
        )

        return dict(row)

    def selected_build(
        self,
        ram_model="DDR5 32GB (2x16GB) 6000MT/s",
        storage_model="NVMe PCIe 4.0 SSD 1TB"
    ):

        models = {
            "cpu": "Ryzen 7 9800X3D",
            "gpu": "GeForce RTX 5090",
            "motherboard": "B650 Tomahawk WiFi",
            "psu": "Toughpower GT 850W",
            "ram": ram_model,
            "storage": storage_model
        }

        return {
            table: self.get_component(table, model)
            for table, model in models.items()
        }

    # TEST 1: Homepage loads
    def test_01_homepage(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    # TEST 2: DDR4 incompatible with DDR5 motherboard
    def test_02_ddr4_incompatible(self):

        selected = self.selected_build(
            ram_model="DDR4 16GB (2x8GB) 3200MT/s"
        )

        result = analyze_build(selected, self.conn)

        self.assertEqual(
            result["ram"]["status"],
            "Incompatible"
        )

        summary = summarize_build(result)

        self.assertTrue(summary["blocked"])

        self.assertEqual(
            summary["status"],
            "Incompatible"
        )

    # TEST 3: DDR5 type matches
    def test_03_ddr5_match(self):

        selected = self.selected_build()
        result = analyze_build(selected, self.conn)

        self.assertEqual(
            result["ram"]["status"],
            "Preliminary type match"
        )

    # TEST 4: PCIe 4.0 storage
    def test_04_pcie4_storage(self):

        selected = self.selected_build()
        result = analyze_build(selected, self.conn)

        self.assertEqual(
            result["storage"]["status"],
            "Preliminary interface match"
        )

    # TEST 5: PCIe 5.0 on PCIe 4.0 motherboard
    def test_05_pcie5_speed_limit(self):

        selected = self.selected_build(
            storage_model="NVMe PCIe 5.0 SSD 2TB"
        )

        result = analyze_build(selected, self.conn)

        self.assertEqual(
            result["storage"]["status"],
            "Preliminary match - speed limited"
        )

    # TEST 6: PSU warning
    def test_06_psu_warning(self):

        selected = self.selected_build()
        result = analyze_build(selected, self.conn)

        self.assertEqual(
            result["psu"]["status"],
            "Warning"
        )

    # TEST 7: Unknown benchmark
    def test_07_missing_benchmark(self):

        matches = find_fps(
            "Ryzen 7 9800X3D",
            "GeForce RTX 5090",
            "Game Not In Dataset",
            "1080p",
            "medium"
        )

        self.assertEqual(matches, [])

    # TEST 8: Full Flask form submission
    def test_08_analyze_pc(self):

        selected = self.selected_build()

        form_data = {
            f"{table}_id": str(
                record[f"{table}_id"]
            )
            for table, record in selected.items()
        }

        form_data.update({
            "game": "Rainbow Six Siege X",
            "resolution": "1080p",
            "preset_id": "medium"
        })

        response = self.client.post(
            "/",
            data=form_data
        )

        self.assertEqual(response.status_code, 200)

        html = response.get_data(as_text=True)

        
        # Check which website sections are missing
        expected_sections = [
            "Overall PC Compatibility",
            "Gaming Performance Results",
            "RAM Compatibility Analysis",
            "Storage Compatibility Analysis"
        ]

        missing_sections = [
            section
            for section in expected_sections
            if section not in html
        ]

        print("\n=== WEBSITE SECTION CHECK ===")

        for section in expected_sections:
            if section in html:
                print("PASS:", section)
            else:
                print("FAIL:", section)

        self.assertFalse(
            missing_sections,
            f"Missing sections: {missing_sections}"
        )



if __name__ == "__main__":
    unittest.main(verbosity=2)
