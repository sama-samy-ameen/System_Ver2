import time
import unittest

from ai_vision.control.command import MODE_STOP, AutonomousCommand
from ai_vision.safety import SafetyContext, SafetyLimits, SafetySupervisor


def _command(**overrides):
    command = AutonomousCommand.create(
        action="APPROACH_TARGET",
        movement={"forward": 1.0, "speed_fraction": 0.3, "duration_ms": 500},
        frame_id=1, state_version=1, ttl_ms=1000,
    )
    for key, value in overrides.items():
        setattr(command, key, value)
    return command


def _context(**overrides):
    base = dict(now_mono=time.monotonic(), manual_override=False, link_ok=True,
                state_age_ms=100.0, depth_valid=True, confidence=0.9)
    base.update(overrides)
    return SafetyContext(**base)


class SafetyTest(unittest.TestCase):
    def test_movement_disabled_by_default(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=False))
        decision = supervisor.evaluate(_command(), _context())
        self.assertFalse(decision.accepted)
        self.assertIn("movement_disabled", decision.reasons)

    def test_stop_allowed_even_when_movement_disabled(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=False))
        stop = AutonomousCommand.create(
            action=MODE_STOP, movement={}, frame_id=None, state_version=1,
            ttl_ms=1000, mode=MODE_STOP)
        decision = supervisor.evaluate(stop, _context())
        self.assertTrue(decision.accepted)

    def test_accepts_valid_command_when_enabled(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=True))
        self.assertTrue(supervisor.evaluate(_command(), _context()).accepted)

    def test_rejects_limits(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=True))
        cases = [
            (_command(issued_at_mono=time.monotonic() - 10.0), _context(), "expired"),
            (_command(ttl_ms=5000), _context(), "ttl_out_of_range"),
            (_command(duration_ms=2000), _context(), "duration_out_of_range"),
            (_command(speed_fraction=0.9), _context(), "speed_out_of_range"),
            (_command(forward=2.0), _context(), "forward_out_of_range"),
            (_command(), _context(confidence=0.1), "low_confidence"),
            (_command(), _context(depth_valid=False), "no_valid_depth"),
        ]
        for command, context, reason in cases:
            decision = supervisor.evaluate(command, context)
            self.assertFalse(decision.accepted, reason)
            self.assertIn(reason, decision.reasons)

    def test_stale_and_unknown_state_demand_safe_stop(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=True))
        stale = supervisor.evaluate(_command(), _context(state_age_ms=1000.0))
        self.assertIn("stale_state", stale.reasons)
        self.assertTrue(stale.safe_stop)
        unknown = supervisor.evaluate(_command(), _context(state_age_ms=None))
        self.assertIn("state_age_unknown", unknown.reasons)
        self.assertTrue(unknown.safe_stop)

    def test_manual_override(self):
        supervisor = SafetySupervisor(SafetyLimits(allow_movement=True))
        decision = supervisor.evaluate(_command(), _context(manual_override=True))
        self.assertIn("manual_override", decision.reasons)


if __name__ == "__main__":
    unittest.main()
