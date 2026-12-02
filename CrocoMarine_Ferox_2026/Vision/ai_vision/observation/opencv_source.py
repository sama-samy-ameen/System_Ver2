"""Local / RTSP camera observer backed by OpenCV."""

from __future__ import annotations

import time
from typing import Optional

from ..state.snapshot import FrameRef
from .base import FrameObserver


class OpenCvObserver(FrameObserver):
    name = "opencv"

    def __init__(self, url: Optional[str] = None, index: int = 0):
        import cv2  # lazy

        self._cv2 = cv2
        source = url if url else int(index)
        self._cap = cv2.VideoCapture(source)
        if not self._cap.isOpened():
            raise RuntimeError(f"OpenCV could not open camera source: {source!r}")
        self._frame_id = 0

    def capture(self) -> Optional[FrameRef]:
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return None
        self._frame_id += 1
        height, width = frame.shape[:2]
        return FrameRef(
            frame_id=self._frame_id,
            captured_at=time.monotonic(),
            wall_time=time.time(),
            source="opencv",
            width=int(width),
            height=int(height),
            image=frame,
        )

    def close(self) -> None:
        self._cap.release()


__all__ = ["OpenCvObserver"]
