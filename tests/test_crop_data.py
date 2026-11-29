"""Lightweight integrity checks for the sourced crop evidence registry."""
import unittest

from crop_data import CROP_EVIDENCE, SOURCE_CATALOG, UNVERIFIED_DIMENSIONS


EXPECTED_CROPS = {
    "wheat", "tomato", "onion", "melon", "grapes", "apricot", "pomegranate"
}


class CropEvidenceTests(unittest.TestCase):
    def test_all_current_crops_have_an_evidence_record(self):
        self.assertEqual(set(CROP_EVIDENCE), EXPECTED_CROPS)

    def test_every_populated_parameter_has_a_known_source(self):
        for crop, record in CROP_EVIDENCE.items():
            for parameter in ("salinity", "kc"):
                value = record.get(parameter)
                if value:
                    self.assertIn(value["source"], SOURCE_CATALOG, crop)
            salinity = record.get("salinity")
            if salinity:
                self.assertGreater(salinity["threshold_ec"], 0)
                self.assertGreater(salinity["slope"], 0)
            kc = record.get("kc")
            if kc:
                self.assertGreater(kc["initial"], 0)
                self.assertGreater(kc["mid"], 0)

    def test_missing_dimensions_are_explicit(self):
        for key in ("frost_thresholds", "heat_limits", "planting_windows",
                    "soil_salinity_by_region", "seasonal_water_mm"):
            self.assertTrue(UNVERIFIED_DIMENSIONS[key])


if __name__ == "__main__":
    unittest.main()
