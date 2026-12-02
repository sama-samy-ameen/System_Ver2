"""OpenCV red-object detection tool.

The geometric core (mask -> connected components -> candidates -> confidence)
is written in pure Python so it can be unit-tested offline with tiny synthetic
frames. The production path uses OpenCV (HSV threshold + contours) when cv2 and
numpy are importable; otherwise the pure path is used for ``list``-of-rows
images (as produced by the mock world).

Red wrapping the hue circle is handled by a list of HSV ranges.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..config.settings import ToolsConfig
from ..state.snapshot import StateSnapshot
from .base import Tool, ToolResult, failure

TOOL_NAME = "red_box_opencv"

# Reference target area fraction used to scale the confidence heuristic.
_REFERENCE_AREA_FRACTION = 0.15
_MIN_MEANINGFUL_AREA_FRACTION = 0.002


@dataclass
class Region:
    x: int
    y: int
    w: int
    h: int
    area: float
    cx: float
    cy: float
    fill_ratio: float


def hsv_pixel_is_red(h: int, s: int, v: int,
                     ranges: Sequence[Sequence[int]]) -> bool:
    """True if an HSV pixel falls in any of the red ranges [hl,hh,smin,vmin]."""
    for rng in ranges:
        hl, hh, smin, vmin = rng
        if hl <= h <= hh and s >= smin and v >= vmin:
            return True
    return False


def connected_components(mask: List[List[int]], width: int, height: int,
                         min_area: float = 1.0) -> List[Region]:
    """4-connected components of a binary mask (list of rows of 0/1)."""
    visited = [[False] * width for _ in range(height)]
    regions: List[Region] = []
    for sy in range(height):
        row = mask[sy]
        for sx in range(width):
            if not row[sx] or visited[sy][sx]:
                continue
            stack = [(sx, sy)]
            visited[sy][sx] = True
            area = 0
            min_x = max_x = sx
            min_y = max_y = sy
            sum_x = 0
            sum_y = 0
            while stack:
                x, y = stack.pop()
                area += 1
                sum_x += x
                sum_y += y
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < width and 0 <= ny < height \
                            and mask[ny][nx] and not visited[ny][nx]:
                        visited[ny][nx] = True
                        stack.append((nx, ny))
            if area >= min_area:
                w = max_x - min_x + 1
                h = max_y - min_y + 1
                regions.append(Region(
                    x=min_x, y=min_y, w=w, h=h,
                    area=float(area),
                    cx=sum_x / area, cy=sum_y / area,
                    fill_ratio=area / float(w * h),
                ))
    return regions


def regions_from_hsv_rows(rows: List[List[Sequence[int]]], width: int, height: int,
                          cfg: ToolsConfig) -> List[Region]:
    """Pure-Python detection over a list-of-rows of (h, s, v) tuples."""
    mask: List[List[int]] = []
    for row in rows:
        mask.append([1 if hsv_pixel_is_red(p[0], p[1], p[2], cfg.red_hsv_ranges)
                     else 0 for p in row])
    return connected_components(mask, width, height, cfg.min_area_px)


def _confidence_from_region(region: Region, width: int, height: int) -> float:
    area_fraction = region.area / float(max(1, width * height))
    score = 0.2 \
        + 0.6 * min(1.0, area_fraction / _REFERENCE_AREA_FRACTION) \
        + 0.2 * region.fill_ratio
    return max(0.0, min(1.0, score))


def _candidate_from_region(region: Region, width: int, height: int) -> Dict[str, Any]:
    return {
        "bbox": [region.x, region.y, region.w, region.h],
        "centroid": [round(region.cx, 2), round(region.cy, 2)],
        "area_px": int(region.area),
        "area_fraction": round(region.area / float(max(1, width * height)), 5),
        "fill_ratio": round(region.fill_ratio, 4),
        "centroid_fraction": [round(region.cx / width, 4), round(region.cy / height, 4)],
    }


def analyze_regions(regions: List[Region], width: int, height: int,
                    cfg: ToolsConfig) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]],
                                               bool, float, List[str]]:
    """Turn regions into candidates, the best candidate, ambiguity and confidence."""
    warnings: List[str] = []
    regions = sorted(regions, key=lambda r: r.area, reverse=True)[:cfg.max_regions]
    candidates = [_candidate_from_region(r, width, height) for r in regions]

    if not candidates:
        warnings.append("no_red_detected")
        return [], None, False, 0.0, warnings

    best_region = regions[0]
    confidence = _confidence_from_region(best_region, width, height)

    ambiguous = False
    if len(regions) >= 2:
        ratio = regions[1].area / max(1.0, regions[0].area)
        if ratio >= cfg.ambiguity_area_ratio:
            ambiguous = True
            confidence *= 0.6
            warnings.append("ambiguous_candidates")

    area_fraction = best_region.area / float(max(1, width * height))
    if area_fraction < _MIN_MEANINGFUL_AREA_FRACTION:
        confidence *= 0.5
        warnings.append("target_very_small")

    for candidate in candidates:
        candidate["confidence"] = round(
            _confidence_from_region(
                next(r for r in regions if [r.x, r.y, r.w, r.h] == candidate["bbox"]),
                width, height,
            ), 4)
    return candidates, candidates[0], ambiguous, confidence, warnings


def _regions_opencv(image: Any, cfg: ToolsConfig) -> Tuple[List[Region], int, int]:
    """OpenCV path. Imports cv2/numpy lazily; raises RuntimeError if absent."""
    try:
        import cv2
        import numpy as np
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("opencv_unavailable") from exc

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = None
    for hl, hh, smin, vmin in cfg.red_hsv_ranges:
        lower = np.array([hl, smin, vmin], dtype=np.uint8)
        upper = np.array([hh, 255, 255], dtype=np.uint8)
        current = cv2.inRange(hsv, lower, upper)
        mask = current if mask is None else cv2.bitwise_or(mask, current)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    height, width = image.shape[:2]
    regions: List[Region] = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < cfg.min_area_px:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        moments = cv2.moments(contour)
        if moments["m00"] == 0:
            cx, cy = x + w / 2.0, y + h / 2.0
        else:
            cx = moments["m10"] / moments["m00"]
            cy = moments["m01"] / moments["m00"]
        regions.append(Region(
            x=int(x), y=int(y), w=int(w), h=int(h),
            area=float(area), cx=cx, cy=cy,
            fill_ratio=area / float(max(1, w * h)),
        ))
    return regions, int(width), int(height)


class RedBoxTool(Tool):
    name = TOOL_NAME
    description = "Detect red candidate regions in a frame (HSV thresholds + contours)."
    argument_schema = {
        "image": "optional BGR ndarray; defaults to snapshot frame image",
        "hsv_rows": "optional list-of-rows of (h,s,v) for offline/pure use",
    }
    requires = ("opencv",)

    def __init__(self, cfg: Optional[ToolsConfig] = None,
                 opencv_available: Optional[bool] = None):
        self.cfg = cfg or ToolsConfig()
        self._opencv_available = opencv_available

    def available(self) -> bool:
        # The pure-Python path works without OpenCV (e.g. on the mock world), so
        # this tool is considered available by default. ``opencv_available`` is a
        # test/deployment hook to force the OpenCV-dependent failure path.
        if self._opencv_available is not None:
            return self._opencv_available
        return True

    def run(self, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        start = time.monotonic()
        frame = snapshot.frame if snapshot is not None else None
        frame_id = frame.frame_id if frame else None
        state_version = snapshot.version if snapshot else None

        hsv_rows = kwargs.get("hsv_rows")
        image = kwargs.get("image")
        if image is None and frame is not None:
            image = frame.image

        try:
            if hsv_rows is not None:
                height = len(hsv_rows)
                width = len(hsv_rows[0]) if height else 0
                regions = regions_from_hsv_rows(hsv_rows, width, height, self.cfg)
            elif isinstance(image, list) and image and isinstance(image[0], list):
                height = len(image)
                width = len(image[0])
                regions = regions_from_hsv_rows(image, width, height, self.cfg)
            elif image is not None:
                regions, width, height = _regions_opencv(image, self.cfg)
            else:
                return failure(self.name, "no_image", frame_id=frame_id,
                               state_version=state_version, started_at=start)
        except RuntimeError as exc:
            return failure(self.name, str(exc), frame_id=frame_id,
                           state_version=state_version, started_at=start)

        candidates, best, ambiguous, confidence, warnings = analyze_regions(
            regions, width, height, self.cfg,
        )
        now = time.monotonic()
        return ToolResult(
            success=True,
            tool_name=self.name,
            result={
                "candidates": candidates,
                "best": best,
                "ambiguous": ambiguous,
                "image_size": [width, height],
            },
            frame_id=frame_id,
            input_state_version=state_version,
            started_at=start,
            completed_at=now,
            duration_ms=(now - start) * 1000.0,
            measurement_timestamp=frame.captured_at if frame else now,
            confidence=round(confidence, 4),
            warnings=warnings,
        )


__all__ = [
    "TOOL_NAME",
    "Region",
    "RedBoxTool",
    "hsv_pixel_is_red",
    "connected_components",
    "regions_from_hsv_rows",
    "analyze_regions",
]
