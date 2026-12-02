import os
import tempfile
import unittest

from ai_vision.config import AppConfig, ConfigError, load_config


class ConfigTest(unittest.TestCase):
    def test_defaults_are_mock_safe(self):
        cfg = load_config()
        self.assertIsInstance(cfg, AppConfig)
        self.assertTrue(cfg.model.use_mock)
        self.assertFalse(cfg.safety.allow_movement)
        self.assertEqual(cfg.network.transport, "mock")
        self.assertEqual(cfg.network.ros_command_topic, "/Autonomous_to_main")

    def test_shipped_json_matches_dataclasses(self):
        # Would raise ConfigError if the JSON has a key absent from the dataclass.
        cfg = load_config()
        self.assertEqual(cfg.model.repo_id, "StrandsAgents/strands-decider-2B-qwen3.5-v1-2610")
        self.assertEqual(cfg.tools.sampling_backend, "segment_anything")

    def test_env_override(self):
        os.environ["AI_VISION__SAFETY__ALLOW_MOVEMENT"] = "true"
        os.environ["AI_VISION__TIMING__LOOP_HZ"] = "10"
        try:
            cfg = load_config()
        finally:
            del os.environ["AI_VISION__SAFETY__ALLOW_MOVEMENT"]
            del os.environ["AI_VISION__TIMING__LOOP_HZ"]
        self.assertTrue(cfg.safety.allow_movement)
        self.assertEqual(cfg.timing.loop_hz, 10.0)

    def test_env_override_list(self):
        os.environ["AI_VISION__TOOLS__RED_HSV_RANGES"] = "[[0,5,100,50]]"
        try:
            cfg = load_config()
        finally:
            del os.environ["AI_VISION__TOOLS__RED_HSV_RANGES"]
        self.assertEqual(cfg.tools.red_hsv_ranges, [[0, 5, 100, 50]])

    def test_unknown_json_key_rejected(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write('{"safety": {"nope": 1}}')
            path = handle.name
        try:
            with self.assertRaises(ConfigError):
                load_config(path)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
