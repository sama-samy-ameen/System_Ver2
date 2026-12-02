"""Optional OAK-D / DepthAI depth-estimation tool.

Depth is evidence, not a given: the tool marks a measurement invalid when the
depth pixels in the target region are missing or unreliable, and never invents a
metric distance. A depth provider is any object exposing
``measure(frame, region) -> dict`` with keys such as ``distance_cm``,
``x``/``y``/``z``, ``valid_fraction`` and ``confidence``.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ..config.settings import ToolsConfig
from ..state.snapshot import StateSnapshot
from .base import Tool, ToolResult, failure

TOOL_NAME = "depth"


class OakDepthTool(Tool):
    name = TOOL_NAME
    description = "Estimate distance to the target region from stereo depth."
    argument_schema = {
        "region": "dict with 'bbox' [x,y,w,h] or 'centroid' [x,y] of the target",
    }
    requires = ("depthai",)

    def __init__(self, provider: Optional[Any] = None,
                 cfg: Optional[ToolsConfig] = None,
                 enabled: bool = True,
                 min_valid_fraction: float = 0.5):
        self.cfg = cfg or ToolsConfig()
        self.provider = provider
        self.enabled = enabled
        self.min_valid_fraction = min_valid_fraction

    def available(self) -> bool:
        return bool(self.enabled and self.provider is not None)

    def run(self, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        start = time.monotonic()
        frame = snapshot.frame if snapshot is not None else None
        frame_id = frame.frame_id if frame else None
        state_version = snapshot.version if snapshot else None
        region = kwargs.get("region")

        if not self.available():
            return failure(self.name, "depth_unavailable", frame_id=frame_id,
                           state_version=state_version, started_at=start)

        try:
            raw = self.provider.measure(frame, region) or {}
        except Exception as exc:  # pragma: no cover - provider dependent
            return failure(self.name, f"depth_error: {exc}", frame_id=frame_id,
                           state_version=state_version, started_at=start)

        distance = raw.get("distance_cm")
        valid_fraction = float(raw.get("valid_fraction", 0.0))
        now = time.monotonic()

        warnings = list(raw.get("warnings", []))
        valid = distance is not None and distance > 0 and valid_fraction >= self.min_valid_fraction
        if not valid:
            warnings.append("invalid_depth")

        result: Dict[str, Any] = {
            "valid": valid,
            "distance_cm": distance if valid else None,
            "x": raw.get("x") if valid else None,
            "y": raw.get("y") if valid else None,
            "z": raw.get("z") if valid else None,
            "valid_fraction": valid_fraction,
            "region": region,
        }
        return ToolResult(
            success=True,
            tool_name=self.name,
            result=result,
            frame_id=frame_id,
            input_state_version=state_version,
            started_at=start,
            completed_at=now,
            duration_ms=(now - start) * 1000.0,
            measurement_timestamp=frame.captured_at if frame else now,
            confidence=(raw.get("confidence") if valid else 0.0),
            warnings=warnings,
        )


class OakDepthProvider:
    """DepthAI OAK-D stereo provider.

    Builds (or is given) an OAK-D pipeline with a ``depth`` output, then averages
    the in-range depth pixels inside the target ROI and converts to cm. The
    spatial math mirrors the repository's existing ``HostSpatialsCalc`` (x/y are
    derived from the ROI centre and the socket's horizontal FOV).

    Imports depthai/numpy lazily. Not exercised in the authoring environment (no
    OAK-D / depthai); treat the wiring as unverified until run on hardware.
    """

    #: 20 cm .. 30 m, matching the repo's thresholds (uint16 millimetres).
    THRESH_LOW = 200
    THRESH_HIGH = 30000

    def __init__(self, device: Any, depth_queue: Any, delta: int = 5,
                 hfov_deg: Optional[float] = None):
        self._device = device
        self._depth_queue = depth_queue
        self.delta = int(delta)
        self._hfov_deg = hfov_deg

    @classmethod
    def create(cls, delta: int = 5) -> "OakDepthProvider":  # pragma: no cover - device
        import depthai as dai

        pipeline = dai.Pipeline()
        mono_left = pipeline.create(dai.node.MonoCamera)
        mono_right = pipeline.create(dai.node.MonoCamera)
        stereo = pipeline.create(dai.node.StereoDepth)
        mono_left.setResolution(dai.MonoCameraProperties.SensorResolution.THE_400_P)
        mono_left.setBoardSocket(dai.CameraBoardSocket.LEFT)
        mono_right.setResolution(dai.MonoCameraProperties.SensorResolution.THE_400_P)
        mono_right.setBoardSocket(dai.CameraBoardSocket.RIGHT)
        stereo.initialConfig.setConfidenceThreshold(255)
        stereo.setLeftRightCheck(True)
        stereo.setSubpixel(True)
        mono_left.out.link(stereo.left)
        mono_right.out.link(stereo.right)
        xout = pipeline.create(dai.node.XLinkOut)
        xout.setStreamName("depth")
        stereo.depth.link(xout.input)
        device = dai.Device(pipeline)
        depth_queue = device.getOutputQueue(name="depth", maxSize=4, blocking=False)
        return cls(device, depth_queue, delta=delta)

    def _horizontal_fov_deg(self) -> float:  # pragma: no cover - device
        if self._hfov_deg is not None:
            return self._hfov_deg
        try:
            import depthai as dai
            calib = self._device.readCalibration()
            return float(calib.getFov(dai.CameraBoardSocket.LEFT, useSpec=False))
        except Exception:
            return 71.86  # OAK-D mono FOV fallback

    def measure(self, frame: Any, region: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        import math

        import numpy as np

        depth_msg = self._depth_queue.get()
        depth_mm = depth_msg.getFrame()  # uint16, millimetres
        height, width = depth_mm.shape[:2]

        xmin, ymin, xmax, ymax = self._roi(region, width, height)
        roi = depth_mm[ymin:ymax, xmin:xmax]
        in_range = (roi >= self.THRESH_LOW) & (roi <= self.THRESH_HIGH)
        valid = int(in_range.sum())
        total = int(roi.size) or 1

        if valid == 0:
            return {"distance_cm": None, "valid_fraction": 0.0, "confidence": 0.0}
        values = roi[in_range].astype("float64")
        # Outlier-robust mean (drop points > 3 std from the mean), as in calc.py.
        mean = float(values.mean())
        std = float(values.std()) or 1.0
        kept = values[np.abs(values - mean) / std < 3.0]
        avg_mm = float(kept.mean()) if kept.size else mean

        hfov = math.radians(self._horizontal_fov_deg())
        cx = (xmin + xmax) / 2.0
        cy = (ymin + ymax) / 2.0
        angle_x = math.atan(math.tan(hfov / 2.0) * (cx - width / 2.0) / (width / 2.0))
        angle_y = math.atan(math.tan(hfov / 2.0) * (cy - height / 2.0) / (height / 2.0))
        x_mm = avg_mm * math.tan(angle_x)
        y_mm = -avg_mm * math.tan(angle_y)
        return {
            "distance_cm": round(avg_mm / 10.0, 2),
            "x": round(x_mm / 10.0, 2),
            "y": round(y_mm / 10.0, 2),
            "z": round(avg_mm / 10.0, 2),
            "valid_fraction": round(valid / total, 4),
            "confidence": 0.9,
        }

    def _roi(self, region: Optional[Dict[str, Any]], width: int, height: int):
        d = self.delta
        if region:
            bbox = region.get("bbox")
            if bbox:
                x, y, w, h = bbox
                return (max(0, int(x)), max(0, int(y)),
                        min(width, int(x + w)), min(height, int(y + h)))
            centroid = region.get("centroid")
            if centroid:
                cx = min(max(int(centroid[0]), d), width - d)
                cy = min(max(int(centroid[1]), d), height - d)
                return (cx - d, cy - d, cx + d, cy + d)
        cx, cy = width // 2, height // 2
        return (max(0, cx - d), max(0, cy - d), min(width, cx + d), min(height, cy + d))


def load_depth_provider(cfg: ToolsConfig) -> Optional[Any]:  # pragma: no cover - device
    """Best-effort OAK-D depth provider. Returns ``None`` if depthai is absent or
    no device can be opened, so the depth tool reports itself unavailable."""
    if not cfg.depth_enabled:
        return None
    try:
        import depthai  # noqa: F401
    except ImportError:
        return None
    try:
        return OakDepthProvider.create(delta=cfg.depth_delta)
    except Exception:
        return None


__all__ = ["TOOL_NAME", "OakDepthTool", "OakDepthProvider", "load_depth_provider"]
