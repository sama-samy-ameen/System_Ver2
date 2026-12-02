import unittest

from ai_vision.config import load_config
from ai_vision.safety import EmergencyStop
from ai_vision.scenario.mock_world import build_mock_system


def _fast_cfg():
    cfg = load_config()
    cfg.timing.loop_hz = 100000.0  # effectively no pacing between steps
    return cfg


class OrchestratorTest(unittest.TestCase):
    def test_reaches_and_verifies_parking(self):
        loop, world, sink, cfg = build_mock_system(_fast_cfg(), distance_cm=200.0)
        summary = loop.run(max_steps=60)
        self.assertTrue(summary["last_parking"]["success"])
        self.assertEqual(summary["stop_reason"], "decoder_stop")
        self.assertGreater(len(sink.sent), 0)
        self.assertTrue(summary["commands"])
        # The final STOP is recorded in the lifecycle.
        phases = {rec["command"]["mode"] for rec in summary["commands"]}
        self.assertIn("stop", phases)

    def test_movement_disabled_never_commands(self):
        loop, world, sink, cfg = build_mock_system(
            _fast_cfg(), distance_cm=200.0, allow_movement=False)
        summary = loop.run(max_steps=12)
        self.assertEqual(len(sink.sent), 0)
        self.assertFalse((summary["last_parking"] or {}).get("success", False))
        self.assertEqual(world.distance_cm, 200.0)

    def test_emergency_stop_halts_before_acting(self):
        loop, world, sink, cfg = build_mock_system(_fast_cfg(), distance_cm=200.0)
        latch = EmergencyStop()
        latch.trigger("test")
        loop.emergency_stop = latch
        summary = loop.run(max_steps=10)
        self.assertEqual(summary["stop_reason"], "emergency_stop")


if __name__ == "__main__":
    unittest.main()
