import unittest

from reporting import build_pdf_report


class PdfReportTests(unittest.TestCase):
    def test_builds_pdf_bytes_for_ideal_calculation(self):
        saved = {
            "result": {
                "batch_kg": 100.0,
                "base_metal_kg": 90.0,
                "master_alloys": [{"name": "Al-100Si", "kg": 10.0}],
                "achieved_wt_pct": {"Si": 10.0},
            },
            "elements": ["Si"],
            "target": {"Si": 10.0},
            "base": {"Si": 0.0},
            "master_alloys": [{"name": "Al-100Si", "composition": {"Si": 100.0}}],
            "batch_kg": 100.0,
            "calculation_basis": "ideal_theoretical",
            "composition_route": "Custom / modified target",
            "alloy_designation": "Custom",
            "alloy_family": "",
            "casting_route": "Not specified",
            "metal_yield_pct": None,
            "element_recovery_pct": {},
            "timestamp": "2026-11-30T12:00:00+05:00",
        }
        payload = build_pdf_report(saved)
        self.assertTrue(payload.startswith(b"%PDF"))
        self.assertGreater(len(payload), 500)


if __name__ == "__main__":
    unittest.main()
