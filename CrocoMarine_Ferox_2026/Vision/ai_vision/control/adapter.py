"""Command sinks and lifecycle tracking.

A sink is the boundary between the AI/GPU computer and the ROV. Sinks are
pluggable: a mock (tests/scenario), a ROS2 DDS sink (publishes the existing
``Vector2`` on ``/Autonomous_to_main``), or a raw TCP sink.

The lifecycle tracker keeps *received*, *accepted*, *sent*, *acknowledged*,
*executing*, *completed* and *failed* as separate states, because sending a
message is not the same as the command being received, accepted or executed.
"""

from __future__ import annotations

import socket
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..config.settings import AppConfig
from .command import AutonomousCommand

# Lifecycle phases
CREATED = "created"
VALIDATED = "validated"
REJECTED = "rejected"
SENT = "sent"
ACKED = "acked"
EXECUTING = "executing"
COMPLETED = "completed"
FAILED = "failed"


class CommandSink(ABC):
    name: str = "sink"

    @abstractmethod
    def send(self, command: AutonomousCommand) -> Dict[str, Any]:
        """Transmit a command. Returns a dict with at least {'phase': ...}."""
        raise NotImplementedError


class MockCommandSink(CommandSink):
    """Records commands; optionally calls a callback to simulate execution."""

    name = "mock"

    def __init__(self, executor: Optional[Callable[[AutonomousCommand], Dict[str, Any]]] = None,
                 fail: bool = False):
        self.sent: List[AutonomousCommand] = []
        self.executor = executor
        self.fail = fail

    def send(self, command: AutonomousCommand) -> Dict[str, Any]:
        if self.fail:
            return {"phase": FAILED, "detail": "mock transport failure"}
        self.sent.append(command)
        detail: Dict[str, Any] = {"phase": SENT, "detail": "recorded"}
        if self.executor is not None:
            detail.update(self.executor(command) or {})
        return detail


class RosVector2Sink(CommandSink):
    """Publish the command on the existing ``/Autonomous_to_main`` topic.

    Imports rclpy lazily so the module loads without ROS installed.
    """

    name = "ros"

    def __init__(self, cfg: AppConfig):
        self.cfg = cfg
        self._node = None
        self._publisher = None
        self._message_type = None

    def available(self) -> bool:
        try:
            import rclpy  # noqa: F401
            from custom_interfaces.msg import Vector2  # noqa: F401
            return True
        except ImportError:
            return False

    def _ensure(self) -> None:
        if self._node is not None:
            return
        import rclpy
        from rclpy.node import Node
        from custom_interfaces.msg import Vector2

        if not rclpy.ok():
            rclpy.init()
        self._node = Node(self.cfg.network.ros_node_name)
        self._message_type = Vector2
        self._publisher = self._node.create_publisher(
            Vector2, self.cfg.network.ros_command_topic, 10)

    def send(self, command: AutonomousCommand) -> Dict[str, Any]:
        try:
            self._ensure()
            fields = command.to_vector2_fields()
            msg = self._message_type()
            msg.x = fields["x"]
            msg.y = fields["y"]
            msg.z = fields["z"]
            msg.gripper_state = fields["gripper_state"]
            self._publisher.publish(msg)
            return {"phase": SENT, "detail": "published to " + self.cfg.network.ros_command_topic,
                    "fields": fields}
        except Exception as exc:  # pragma: no cover - ROS dependent
            return {"phase": FAILED, "detail": f"ros publish failed: {exc}"}

    def close(self) -> None:  # pragma: no cover - ROS dependent
        try:
            if self._node is not None:
                self._node.destroy_node()
                self._node = None
                self._publisher = None
        except Exception:
            pass


class TcpCommandSink(CommandSink):
    """Send the JSON command to a TCP endpoint (for a non-ROS GPU computer)."""

    name = "tcp"

    def __init__(self, host: str, port: int, timeout_s: float = 1.0):
        self.host = host
        self.port = port
        self.timeout_s = timeout_s

    def send(self, command: AutonomousCommand) -> Dict[str, Any]:
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout_s) as sock:
                sock.sendall(command.encode() + b"\n")
                sock.settimeout(self.timeout_s)
                try:
                    reply = sock.recv(4096)
                except socket.timeout:
                    reply = b""
            return {"phase": SENT, "detail": reply.decode("utf-8", "replace").strip()}
        except OSError as exc:
            return {"phase": FAILED, "detail": f"tcp send failed: {exc}"}


@dataclass
class CommandRecord:
    command: AutonomousCommand
    phases: Dict[str, float] = field(default_factory=dict)
    detail: str = ""

    def mark(self, phase: str, now: Optional[float] = None) -> None:
        self.phases[phase] = time.monotonic() if now is None else now

    @property
    def last_phase(self) -> Optional[str]:
        if not self.phases:
            return None
        return max(self.phases, key=lambda p: self.phases[p])

    def to_dict(self) -> Dict[str, Any]:
        return {"command": self.command.to_dict(), "phases": self.phases, "detail": self.detail}


class CommandLifecycle:
    """Tracks every command's phase history."""

    def __init__(self):
        self._records: Dict[str, CommandRecord] = {}

    def record_created(self, command: AutonomousCommand) -> CommandRecord:
        record = CommandRecord(command=command)
        record.mark(CREATED)
        self._records[command.cmd_id] = record
        return record

    def mark(self, cmd_id: str, phase: str, detail: str = "") -> None:
        record = self._records.get(cmd_id)
        if record is None:
            return
        record.mark(phase)
        if detail:
            record.detail = detail

    def get(self, cmd_id: str) -> Optional[CommandRecord]:
        return self._records.get(cmd_id)

    def seen(self, cmd_id: str) -> bool:
        return cmd_id in self._records

    def records(self) -> List[CommandRecord]:
        return list(self._records.values())


def build_sink(cfg: AppConfig) -> CommandSink:
    """Construct the configured sink; default to the mock sink."""
    transport = cfg.network.transport
    if transport == "ros":
        sink = RosVector2Sink(cfg)
        return sink if sink.available() else MockCommandSink()
    if transport == "tcp":
        return TcpCommandSink(cfg.network.tcp_host, cfg.network.tcp_port)
    return MockCommandSink()


__all__ = [
    "CREATED", "VALIDATED", "REJECTED", "SENT", "ACKED", "EXECUTING",
    "COMPLETED", "FAILED",
    "CommandSink", "MockCommandSink", "RosVector2Sink", "TcpCommandSink",
    "CommandRecord", "CommandLifecycle", "build_sink",
]
