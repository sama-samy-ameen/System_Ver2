"""Observer that subscribes to a ROS2 ``sensor_msgs/Image`` topic.

For deployments that publish the camera on the DDS network. rclpy and cv_bridge
are imported lazily.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Optional

from ..state.snapshot import FrameRef
from .base import FrameObserver


class RosImageObserver(FrameObserver):
    name = "ros"

    def __init__(self, topic: str, node_name: str = "ai_vision_observer",
                 timeout_s: float = 2.0):
        import rclpy
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.node import Node
        from sensor_msgs.msg import Image

        self._timeout_s = float(timeout_s)
        self._lock = threading.Lock()
        self._latest: Optional[Any] = None
        self._has_frame = threading.Event()
        self._frame_id = 0
        self._cv_bridge = None

        if not rclpy.ok():
            rclpy.init()
        self._node = Node(node_name)
        self._node.create_subscription(Image, topic, self._on_image, 10)
        self._executor = SingleThreadedExecutor()
        self._executor.add_node(self._node)
        self._thread = threading.Thread(target=self._executor.spin, daemon=True)
        self._thread.start()

    def _on_image(self, msg: Any) -> None:
        with self._lock:
            self._latest = msg
        self._has_frame.set()

    def capture(self) -> Optional[FrameRef]:
        from cv_bridge import CvBridge

        if not self._has_frame.wait(self._timeout_s):
            return None
        with self._lock:
            msg = self._latest
        if msg is None:
            return None
        if self._cv_bridge is None:
            self._cv_bridge = CvBridge()
        frame = self._cv_bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        self._frame_id += 1
        height, width = frame.shape[:2]
        return FrameRef(
            frame_id=self._frame_id,
            captured_at=time.monotonic(),
            wall_time=time.time(),
            source="ros",
            width=int(width),
            height=int(height),
            image=frame,
        )

    def close(self) -> None:
        try:
            self._executor.shutdown()
        except Exception:
            pass


__all__ = ["RosImageObserver"]
