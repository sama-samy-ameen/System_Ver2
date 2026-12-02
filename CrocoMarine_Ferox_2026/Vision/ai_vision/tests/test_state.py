import time
import unittest

from ai_vision.state.snapshot import FRESH, STALE, FrameRef, Measurement, freshness
from ai_vision.state.store import StateStore


def _frame(frame_id):
    return FrameRef(frame_id=frame_id, captured_at=time.monotonic(),
                    wall_time=time.time(), source="test")


def _measurement(name, frame_id, version, ts=None, stale_after_ms=1000.0):
    now = time.monotonic()
    return Measurement(
        name=name, value={}, frame_id=frame_id, state_version=version,
        measurement_timestamp=now if ts is None else ts, created_at=now,
        stale_after_ms=stale_after_ms)


class StateStoreTest(unittest.TestCase):
    def test_version_increments(self):
        store = StateStore()
        first = store.new_snapshot(_frame(1), {"a": 1})
        second = store.new_snapshot(_frame(1), {"a": 2})
        self.assertEqual(second.version, first.version + 1)
        self.assertIs(store.latest(), second)

    def test_carry_forward_only_same_frame(self):
        store = StateStore()
        snap = store.new_snapshot(_frame(7), {})
        store.put_measurement(_measurement("red_box_opencv", 7, snap.version))
        carried = store.new_snapshot(_frame(7), {})
        self.assertIn("red_box_opencv", carried.measurements)
        dropped = store.new_snapshot(_frame(8), {})
        self.assertNotIn("red_box_opencv", dropped.measurements)

    def test_invalidate_stale(self):
        store = StateStore()
        snap = store.new_snapshot(_frame(1), {})
        store.put_measurement(_measurement(
            "depth", 1, snap.version,
            ts=time.monotonic() - 10.0, stale_after_ms=100.0))
        dropped = store.invalidate_stale()
        self.assertEqual(dropped, ["depth"])
        self.assertIsNone(store.get_measurement("depth"))

    def test_freshness(self):
        self.assertEqual(freshness(10, 100), FRESH)
        self.assertEqual(freshness(1000, 100), STALE)
        self.assertEqual(freshness(None, 100), STALE)


if __name__ == "__main__":
    unittest.main()
