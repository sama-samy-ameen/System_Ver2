import time
import unittest

from ai_vision.safety import CommandWatchdog, EmergencyStop


class WatchdogTest(unittest.TestCase):
    def test_timed_out_without_command(self):
        self.assertTrue(CommandWatchdog(timeout_ms=100).is_timed_out())

    def test_fresh_command_not_timed_out(self):
        now = time.monotonic()
        watchdog = CommandWatchdog(timeout_ms=100)
        watchdog.mark_command(now)
        self.assertFalse(watchdog.should_safe_stop(now + 0.05))
        self.assertTrue(watchdog.should_safe_stop(now + 0.2))

    def test_reset(self):
        watchdog = CommandWatchdog(timeout_ms=100)
        watchdog.mark_command()
        watchdog.reset()
        self.assertIsNone(watchdog.last_accepted)


class EmergencyStopTest(unittest.TestCase):
    def test_latch(self):
        latch = EmergencyStop()
        self.assertFalse(latch.is_set())
        latch.trigger("test")
        self.assertTrue(latch.is_set())
        self.assertEqual(latch.reason, "test")
        latch.clear()
        self.assertFalse(latch.is_set())


if __name__ == "__main__":
    unittest.main()
