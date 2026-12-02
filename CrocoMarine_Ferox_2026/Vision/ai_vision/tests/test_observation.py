import unittest

from ai_vision.config import load_config
from ai_vision.observation import NullObserver, build_observer


class ObservationTest(unittest.TestCase):
    def test_mock_source_is_null_observer(self):
        cfg = load_config()
        observer = build_observer(cfg)
        self.assertIsInstance(observer, NullObserver)
        self.assertIsNone(observer.capture())
        self.assertEqual(observer.telemetry(), {})

    def test_unknown_source_raises(self):
        cfg = load_config()
        cfg.observation.source = "teleporter"
        with self.assertRaises(ValueError):
            build_observer(cfg)


if __name__ == "__main__":
    unittest.main()
