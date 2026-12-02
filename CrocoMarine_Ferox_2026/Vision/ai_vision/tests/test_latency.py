import unittest

from ai_vision.latency import LatencyTracker, MEASURED


class LatencyTest(unittest.TestCase):
    def test_span_records(self):
        tracker = LatencyTracker()
        with tracker.span("tool.red_box"):
            pass
        samples = tracker.samples()
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0].name, "tool.red_box")
        self.assertEqual(samples[0].kind, MEASURED)
        self.assertGreaterEqual(samples[0].duration_ms, 0.0)

    def test_summary_and_total(self):
        tracker = LatencyTracker()
        tracker.record("decoder.decide", 5.0)
        tracker.record("decoder.decide", 15.0)
        summary = tracker.summary()
        self.assertEqual(summary["decoder.decide"]["count"], 2)
        self.assertEqual(summary["decoder.decide"]["min_ms"], 5.0)
        self.assertEqual(summary["decoder.decide"]["max_ms"], 15.0)
        self.assertEqual(tracker.total_ms(), 20.0)

    def test_reset(self):
        tracker = LatencyTracker()
        tracker.record("x", 1.0)
        tracker.reset()
        self.assertEqual(tracker.samples(), [])


if __name__ == "__main__":
    unittest.main()
