"""Transport adapters for the AI/GPU computer <-> ROV boundary.

* :mod:`ros_bridge` reuses the existing ROS2 interface. Commands are published as
  ``custom_interfaces/msg/Vector2`` on ``/Autonomous_to_main`` (the topic the
  ``main_node`` already subscribes to). Feedback subscription is optional and its
  message type must be supplied by the caller: the repository does not define a
  single feedback payload, so we do not guess it here.
* :mod:`tcp_server` accepts JSON commands over TCP for deployments where the AI
  computer is not on the DDS network. Every inbound command is re-validated by
  the independent safety supervisor before it can reach a sink.

All ROS imports are lazy, so this package imports cleanly without ROS installed.
"""

from .ros_bridge import RosBridge
from .tcp_server import CommandTcpServer, decode_and_validate

__all__ = ["RosBridge", "CommandTcpServer", "decode_and_validate"]
