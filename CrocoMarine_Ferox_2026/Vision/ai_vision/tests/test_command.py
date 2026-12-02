import unittest

from ai_vision.control.command import (
    MODE_STOP,
    AutonomousCommand,
    CommandError,
    validate_schema,
)


def _command(**overrides):
    command = AutonomousCommand.create(
        action="APPROACH_TARGET",
        movement={"forward": 1.0, "lateral": 0.5, "speed_fraction": 0.4, "duration_ms": 500},
        frame_id=3, state_version=2, ttl_ms=1000,
    )
    for key, value in overrides.items():
        setattr(command, key, value)
    return command


class CommandTest(unittest.TestCase):
    def test_schema_ok(self):
        validate_schema(_command())

    def test_bad_mode(self):
        with self.assertRaises(CommandError):
            validate_schema(_command(mode="warp"))

    def test_vector2_mapping(self):
        fields = _command().to_vector2_fields()
        self.assertEqual(fields, {"x": 20, "y": 40, "z": 0, "gripper_state": 0})

    def test_vector2_clamped(self):
        fields = _command(forward=5.0, lateral=-5.0, speed_fraction=1.0).to_vector2_fields()
        self.assertEqual(fields["y"], 100)
        self.assertEqual(fields["x"], -100)

    def test_round_trip(self):
        command = _command()
        decoded = AutonomousCommand.decode(command.encode())
        self.assertEqual(decoded.cmd_id, command.cmd_id)
        self.assertEqual(decoded.forward, command.forward)
        self.assertEqual(decoded.frame_id, command.frame_id)

    def test_missing_cmd_id(self):
        with self.assertRaises(CommandError):
            AutonomousCommand.decode({"forward": 1.0})

    def test_expiry(self):
        command = _command(ttl_ms=1000)
        command.issued_at_mono -= 5.0
        self.assertTrue(command.is_expired())

    def test_stop_mode(self):
        stop = AutonomousCommand.create(
            action=MODE_STOP, movement={}, frame_id=None, state_version=1,
            ttl_ms=1000, mode=MODE_STOP)
        validate_schema(stop)
        self.assertEqual(stop.to_vector2_fields()["y"], 0)


if __name__ == "__main__":
    unittest.main()
