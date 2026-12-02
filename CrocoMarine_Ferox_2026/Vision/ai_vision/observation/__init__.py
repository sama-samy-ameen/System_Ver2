"""Frame observers: adapters that feed the loop with observations.

Each observer implements ``capture() -> FrameRef | None`` and ``telemetry() ->
dict``. Heavy dependencies (cv2, numpy, socketio, rclpy, cv_bridge) are imported
lazily inside the concrete observers, so importing this package is cheap.
"""

from __future__ import annotations

from .base import FrameObserver, NullObserver
from .opencv_source import OpenCvObserver
from .ros_image_source import RosImageObserver
from .socketio_source import SocketIOFrameObserver

__all__ = [
    "FrameObserver",
    "NullObserver",
    "OpenCvObserver",
    "SocketIOFrameObserver",
    "RosImageObserver",
    "build_observer",
]


def build_observer(cfg):
    """Construct the observer configured by ``cfg.observation.source``."""
    source = cfg.observation.source
    if source == "mock":
        return NullObserver()
    if source == "opencv":
        return OpenCvObserver(
            url=cfg.observation.opencv_url or None,
            index=cfg.observation.opencv_index,
        )
    if source == "socketio":
        return SocketIOFrameObserver(
            url=cfg.observation.socketio_url,
            event=cfg.observation.socketio_event,
            timeout_s=cfg.observation.frame_timeout_s,
        )
    if source == "ros":
        return RosImageObserver(
            topic=cfg.observation.ros_image_topic,
            timeout_s=cfg.observation.frame_timeout_s,
        )
    raise ValueError(f"unknown observation.source: {source!r}")
