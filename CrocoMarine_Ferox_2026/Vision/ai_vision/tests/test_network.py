import time
import unittest

from ai_vision.config import load_config
from ai_vision.control.command import MODE_STOP, AutonomousCommand
from ai_vision.network.tcp_server import decode_and_validate
from ai_vision.safety import SafetyContext, SafetyLimits, SafetySupervisor


def _approach():
    return AutonomousCommand.create(
        action="APPROACH_TARGET",
        movement={"forward": 1.0, "speed_fraction": 0.3, "duration_ms": 500},
        frame_id=1, state_version=1, ttl_ms=1000).to_dict()


class NetworkTest(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.supervisor = SafetySupervisor(SafetyLimits(allow_movement=True))

    def test_malformed_rejected(self):
        command, result = decode_and_validate(self.cfg, self.supervisor, "{not json")
        self.assertIsNone(command)
        self.assertFalse(result["accepted"])

    def test_untrusted_context_rejected(self):
        # No trusted context supplied -> unknown state age -> safe stop.
        command, result = decode_and_validate(self.cfg, self.supervisor, _approach())
        self.assertIsNotNone(command)
        self.assertFalse(result["accepted"])

    def test_fresh_context_accepted(self):
        context = SafetyContext(now_mono=time.monotonic(), link_ok=True,
                                state_age_ms=50.0, depth_valid=True, confidence=0.9)
        command, result = decode_and_validate(self.cfg, self.supervisor, _approach(), context)
        self.assertTrue(result["accepted"])

    def test_stop_always_accepted(self):
        stop = AutonomousCommand.create(
            action=MODE_STOP, movement={}, frame_id=None, state_version=1,
            ttl_ms=1000, mode=MODE_STOP).to_dict()
        _, result = decode_and_validate(self.cfg, self.supervisor, stop)
        self.assertTrue(result["accepted"])


if __name__ == "__main__":
    unittest.main()
