import time
import unittest

from ai_vision.config.settings import ToolsConfig
from ai_vision.state.snapshot import FrameRef
from ai_vision.tools.red_box import (
    RedBoxTool,
    analyze_regions,
    hsv_pixel_is_red,
    regions_from_hsv_rows,
)

_BG = (0, 0, 30)
_RED = (5, 255, 255)


def _rows(width, height, rects):
    rows = [[_BG] * width for _ in range(height)]
    for (x0, y0, x1, y1) in rects:
        for y in range(y0, y1):
            for x in range(x0, x1):
                rows[y][x] = _RED
    return rows


class RedBoxTest(unittest.TestCase):
    def setUp(self):
        self.cfg = ToolsConfig(min_area_px=1)
        self.w, self.h = 30, 12

    def test_pixel_classification(self):
        self.assertTrue(hsv_pixel_is_red(5, 255, 255, self.cfg.red_hsv_ranges))
        self.assertFalse(hsv_pixel_is_red(60, 255, 255, self.cfg.red_hsv_ranges))

    def test_single_region(self):
        rows = _rows(self.w, self.h, [(10, 3, 20, 9)])
        regions = regions_from_hsv_rows(rows, self.w, self.h, self.cfg)
        self.assertEqual(len(regions), 1)
        self.assertEqual(int(regions[0].area), 60)
        candidates, best, ambiguous, confidence, warnings = analyze_regions(
            regions, self.w, self.h, self.cfg)
        self.assertEqual(len(candidates), 1)
        self.assertIsNotNone(best)
        self.assertFalse(ambiguous)
        self.assertGreater(confidence, 0.0)

    def test_ambiguous_pair(self):
        rows = _rows(self.w, self.h, [(2, 3, 8, 9), (20, 3, 26, 9)])
        regions = regions_from_hsv_rows(rows, self.w, self.h, self.cfg)
        self.assertEqual(len(regions), 2)
        _, _, ambiguous, _, warnings = analyze_regions(regions, self.w, self.h, self.cfg)
        self.assertTrue(ambiguous)
        self.assertIn("ambiguous_candidates", warnings)

    def test_empty(self):
        rows = _rows(self.w, self.h, [])
        regions = regions_from_hsv_rows(rows, self.w, self.h, self.cfg)
        candidates, best, ambiguous, confidence, warnings = analyze_regions(
            regions, self.w, self.h, self.cfg)
        self.assertEqual(candidates, [])
        self.assertIsNone(best)
        self.assertEqual(confidence, 0.0)
        self.assertIn("no_red_detected", warnings)

    def test_tool_run_on_frame(self):
        rows = _rows(self.w, self.h, [(10, 3, 20, 9)])
        frame = FrameRef(frame_id=1, captured_at=time.monotonic(),
                         wall_time=time.time(), image=rows, width=self.w, height=self.h)
        from ai_vision.state.snapshot import StateSnapshot
        snap = StateSnapshot(version=1, created_at=time.monotonic(), frame=frame)
        result = RedBoxTool(self.cfg).run(snap)
        self.assertTrue(result.ok)
        self.assertIsNotNone(result.result["best"])


if __name__ == "__main__":
    unittest.main()
