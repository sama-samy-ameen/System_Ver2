"""ROS2 bridge (lazy rclpy import).

The command path reuses :class:`ai_vision.control.adapter.RosVector2Sink`, which
publishes ``Vector2`` on ``/Autonomous_to_main``. This module adds an optional,
caller-typed feedback listener used to keep ``link_ok`` and telemetry fresh.

Nothing here is exercised without ROS installed; :meth:`RosBridge.available`
reports that honestly.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, Optional

from ..config.settings import AppConfig
from ..control.adapter import RosVector2Sink


class RosBridge:
    def __init__(self, cfg: AppConfig,
                 on_feedback: Optional[Callable[[Any], None]] = None):
        self.cfg = cfg
        self.on_feedback = on_feedback
        self._sink = RosVector2Sink(cfg)
        self._node = None
        self._executor = None
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._link_ok = True
        self._last_feedback_mono: Optional[float] = None

    def available(self) -> bool:
        return self._sink.available()

    # -------------------------------------------------------------- commands
    def send_command(self, command) -> Dict[str, Any]:
        result = self._sink.send(command)
        with self._lock:
            self._link_ok = result.get("phase") != "failed"
        return result

    # -------------------------------------------------------------- feedback
    def link_ok(self, timeout_ms: Optional[int] = None) -> bool:
        with self._lock:
            ok = self._link_ok
            last = self._last_feedback_mono
        if timeout_ms is None or last is None:
            return ok
        return ok and (time.monotonic() - last) * 1000.0 <= timeout_ms

    def start_feedback(self, message_type: Any, topic: Optional[str] = None) -> None:
        """Subscribe to the feedback topic. ``message_type`` must be provided by
        the caller because the repo does not define one canonical feedback msg."""
        import rclpy  # noqa: F401
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.node import Node

        if not rclpy.ok():
            rclpy.init()
        self._node = Node(self.cfg.network.ros_node_name + "_fb")
        topic = topic or self.cfg.network.ros_feedback_topic
        self._node.create_subscription(message_type, topic, self._handle_feedback, 10)
        self._executor = SingleThreadedExecutor()
        self._executor.add_node(self._node)
        self._thread = threading.Thread(target=self._executor.spin, daemon=True)
        self._thread.start()

    def _handle_feedback(self, msg: Any) -> None:
        with self._lock:
            self._link_ok = True
            self._last_feedback_mono = time.monotonic()
        if self.on_feedback is not None:
            self.on_feedback(msg)

    def stop(self) -> None:
        if self._executor is not None:
            self._executor.shutdown()
        if self._node is not None:
            self._node.destroy_node()


__all__ = ["RosBridge"]
