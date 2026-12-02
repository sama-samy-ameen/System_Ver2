import unittest

from ai_vision.orchestrator.parking import ParkingCriteria, evaluate_parking


class ParkingTest(unittest.TestCase):
    def setUp(self):
        self.criteria = ParkingCriteria(
            target_distance_cm_min=30.0, target_distance_cm_max=120.0,
            max_lateral_offset_fraction=0.35, max_heading_error_deg=25.0)
        self.detection = {"best": {"centroid_fraction": [0.5, 0.5]}}

    def test_success(self):
        verdict = evaluate_parking(self.detection, {"distance_cm": 80.0, "valid": True},
                                   self.criteria, heading_error_deg=0.0)
        self.assertTrue(verdict.success)
        self.assertTrue(verdict.in_vicinity)

    def test_out_of_range(self):
        verdict = evaluate_parking(self.detection, {"distance_cm": 200.0, "valid": True},
                                   self.criteria, heading_error_deg=0.0)
        self.assertFalse(verdict.success)
        self.assertIn("distance_out_of_range", verdict.reasons)

    def test_no_target(self):
        verdict = evaluate_parking(None, {"distance_cm": 80.0, "valid": True},
                                   self.criteria, heading_error_deg=0.0)
        self.assertFalse(verdict.success)
        self.assertIn("target_not_visible", verdict.reasons)

    def test_lateral_offset(self):
        detection = {"best": {"centroid_fraction": [0.95, 0.5]}}
        verdict = evaluate_parking(detection, {"distance_cm": 80.0, "valid": True},
                                   self.criteria, heading_error_deg=0.0)
        self.assertFalse(verdict.success)
        self.assertIn("lateral_offset_too_large", verdict.reasons)

    def test_missing_depth(self):
        verdict = evaluate_parking(self.detection, None, self.criteria, heading_error_deg=0.0)
        self.assertFalse(verdict.success)
        self.assertIn("no_valid_depth", verdict.reasons)


if __name__ == "__main__":
    unittest.main()
