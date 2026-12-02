import unittest

from ai_vision.config import load_config
from ai_vision.control.adapter import MockCommandSink
from ai_vision.decoder.mock import MockDecoder
from ai_vision.factory import build_system
from ai_vision.observation import NullObserver
from ai_vision.scenario.mock_world import MockDepthProvider, MockWorld


class FactoryTest(unittest.TestCase):
    def test_default_mock_system_builds_and_runs(self):
        system = build_system(load_config())
        self.assertIsInstance(system.decoder, MockDecoder)
        self.assertIsInstance(system.observer, NullObserver)
        summary = system.run(max_steps=3)
        self.assertEqual(summary["steps"], 3)
        self.assertFalse((summary.get("last_parking") or {}).get("success", False))
        system.close()

    def test_full_loop_via_factory_reaches_parking(self):
        cfg = load_config()
        cfg.timing.loop_hz = 100000.0
        cfg.safety.allow_movement = True
        cfg.tools.min_area_px = 4  # synthetic frames are tiny
        world = MockWorld(distance_cm=200.0)
        system = build_system(
            cfg,
            observer=world,
            sink=MockCommandSink(executor=world.apply_command),
            depth_provider=MockDepthProvider(world),
        )
        summary = system.run(max_steps=60)
        self.assertTrue(summary["last_parking"]["success"])
        self.assertEqual(summary["stop_reason"], "decoder_stop")
        system.close()


if __name__ == "__main__":
    unittest.main()
