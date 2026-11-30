import json
import math
import unittest
from pathlib import Path


class AlloyDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "data" / "aluminium_cast_alloys.json"
        cls.database = json.loads(path.read_text(encoding="utf-8"))

    def test_database_has_unique_designations(self):
        designations = [item["designation"] for item in self.database["alloys"]]
        self.assertEqual(len(designations), len(set(designations)))
        self.assertGreaterEqual(len(designations), 9)

    def test_every_grade_has_a_valid_source(self):
        sources = {item["source_id"]: item for item in self.database["data_sources"]}
        for alloy in self.database["alloys"]:
            self.assertIn(alloy["chemistry_source"], sources)
            self.assertTrue(sources[alloy["chemistry_source"]]["url"].startswith("https://"))
            self.assertIn("chemistry_status", alloy)

    def test_chemistry_ranges_are_finite_and_ordered(self):
        for alloy in self.database["alloys"]:
            for element, limits in alloy["elements"].items():
                self.assertTrue(math.isfinite(float(limits["min"])), (alloy["designation"], element))
                self.assertTrue(math.isfinite(float(limits["max"])), (alloy["designation"], element))
                self.assertGreaterEqual(float(limits["min"]), 0)
                self.assertLessEqual(float(limits["max"]), 100)
                self.assertLessEqual(float(limits["min"]), float(limits["max"]))

    def test_new_addendum_grades_are_present(self):
        designations = {item["designation"] for item in self.database["alloys"]}
        self.assertTrue({"G356.0", "527.0", "727.0"}.issubset(designations))

    def test_cerium_is_not_mislabeled_as_chromium(self):
        grades = {item["designation"]: item for item in self.database["alloys"]}
        self.assertEqual(grades["527.0"]["elements"]["Ce"], {"min": 7.2, "max": 8.8})
        self.assertEqual(grades["727.0"]["elements"]["Ce"], {"min": 3.5, "max": 4.0})


if __name__ == "__main__":
    unittest.main()
