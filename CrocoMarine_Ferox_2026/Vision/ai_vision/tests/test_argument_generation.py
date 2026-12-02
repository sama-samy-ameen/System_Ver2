import unittest

from ai_vision.argument_generation import INTENT_APPROACH, ArgumentGenerator
from ai_vision.config import load_config


class ArgumentGenerationTest(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.gen = ArgumentGenerator(self.cfg)
        self.band = {"target_distance_cm_min": 30.0, "target_distance_cm_max": 120.0}

    def test_approach(self):
        args = self.gen.generate(INTENT_APPROACH, dict(self.band, distance_cm=200.0))
        self.assertEqual(args.forward, 1.0)
        self.assertGreater(args.speed_fraction, 0.0)
        self.assertLessEqual(args.speed_fraction, self.cfg.safety.max_speed_fraction)
        self.assertGreater(args.duration_ms, 0)
        self.assertLessEqual(args.duration_ms, self.cfg.safety.max_duration_ms)
        self.assertEqual(args.reason, "approach")

    def test_in_range_no_movement(self):
        args = self.gen.generate(INTENT_APPROACH, dict(self.band, distance_cm=80.0))
        self.assertEqual(args.forward, 0.0)
        self.assertEqual(args.duration_ms, 0)

    def test_back_off(self):
        args = self.gen.generate(INTENT_APPROACH, dict(self.band, distance_cm=10.0))
        self.assertEqual(args.forward, -1.0)
        self.assertEqual(args.reason, "back_off")

    def test_no_distance(self):
        args = self.gen.generate(INTENT_APPROACH, dict(self.band, distance_cm=None))
        self.assertEqual(args.duration_ms, 0)
        self.assertEqual(args.reason, "no_valid_distance")

    def test_lateral_from_centroid(self):
        args = self.gen.generate(INTENT_APPROACH,
                                 dict(self.band, distance_cm=200.0,
                                      target_centroid_fraction=[0.9, 0.5]))
        self.assertGreater(args.lateral, 0.0)
        self.assertLessEqual(args.lateral, 1.0)


if __name__ == "__main__":
    unittest.main()
