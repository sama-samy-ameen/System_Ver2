import unittest

from ai_vision.config import load_config
from ai_vision.tools.depth import OakDepthProvider, load_depth_provider
from ai_vision.tools.segmentation import load_sam_backend
from ai_vision.tools.vlm import load_vlm_backend


class BackendLoaderTest(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()

    def test_sam_disabled_returns_none(self):
        self.assertIsNone(load_sam_backend(self.cfg.tools))

    def test_sam_enabled_without_checkpoint_returns_none(self):
        self.cfg.tools.sam_enabled = True
        self.assertIsNone(load_sam_backend(self.cfg.tools))

    def test_depth_provider_absent_without_device(self):
        # depthai is not installed in the offline environment (or no device).
        self.assertIsNone(load_depth_provider(self.cfg.tools))

    def test_vlm_disabled_returns_none(self):
        self.assertIsNone(load_vlm_backend(self.cfg.tools))

    def test_depth_roi_selection(self):
        provider = OakDepthProvider(device=None, depth_queue=None, delta=5)
        self.assertEqual(provider._roi(None, 100, 80), (45, 35, 55, 45))
        self.assertEqual(provider._roi({"centroid": [10, 10]}, 100, 80), (5, 5, 15, 15))
        self.assertEqual(provider._roi({"bbox": [0, 0, 20, 10]}, 100, 80), (0, 0, 20, 10))


if __name__ == "__main__":
    unittest.main()
