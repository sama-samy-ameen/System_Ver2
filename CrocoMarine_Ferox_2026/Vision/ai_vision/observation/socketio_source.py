"""Observer that consumes JPEG frames from the existing OAK Flask-SocketIO
backend (``Vision/cam streaming/oak/backend``), which emits base64 JPEG frames on
the ``rgbFrame`` event.
"""

from __future__ import annotations

import base64
import threading
import time
from typing import Any, Optional

from ..state.snapshot import FrameRef
from .base import FrameObserver


class SocketIOFrameObserver(FrameObserver):
    name = "socketio"

    def __init__(self, url: str, event: str = "rgbFrame", timeout_s: float = 2.0):
        import socketio  # lazy

        self._timeout_s = float(timeout_s)
        self._lock = threading.Lock()
        self._latest: Optional[Any] = None
        self._has_frame = threading.Event()
        self._sio = socketio.Client()

        @self._sio.on(event)
        def _on_frame(data: Any) -> None:  # noqa: ANN001
            with self._lock:
                self._latest = data
            self._has_frame.set()

        self._sio.connect(url)

    def capture(self) -> Optional[FrameRef]:
        import cv2
        import numpy as np

        if not self._has_frame.wait(self._timeout_s):
            return None
        with self._lock:
            data = self._latest
        if not data:
            return None
        raw = base64.b64decode(data)
        array = np.frombuffer(raw, np.uint8)
        frame = cv2.imdecode(array, cv2.IMREAD_COLOR)
        if frame is None:
            return None
        height, width = frame.shape[:2]
        return FrameRef(
            frame_id=int(time.time() * 1000.0),
            captured_at=time.monotonic(),
            wall_time=time.time(),
            source="socketio",
            width=int(width),
            height=int(height),
            image=frame,
        )

    def close(self) -> None:
        try:
            self._sio.disconnect()
        except Exception:
            pass


__all__ = ["SocketIOFrameObserver"]
