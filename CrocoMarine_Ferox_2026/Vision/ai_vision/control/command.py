"""Versioned autonomous movement command.

The control schema is explicit and versioned. It is intentionally richer than
the existing ``custom_interfaces/msg/Vector2`` so the AI computer can carry
provenance (frame id, state version, TTL, command id). A single adapter method
maps it onto the existing interface; see :meth:`AutonomousCommand.to_vector2_fields`.

NOTE: the existing Vector2 axis semantics are not defined anywhere in the repo
(``main_node.Autonomous_callback`` only stores the message). The forward/lateral/
vertical -> y/x/z mapping below is therefore a documented convention to be
confirmed during hardware review, not an established fact.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional

SCHEMA_VERSION = 1
SUPPORTED_SCHEMA_VERSIONS = {1}

MODE_AUTO = "auto"
MODE_MANUAL = "manual"
MODE_STOP = "stop"
VALID_MODES = {MODE_AUTO, MODE_MANUAL, MODE_STOP}

# Guard the int8 transport used by Vector2.
_VECTOR2_LIMIT = 100


class CommandError(ValueError):
    """Raised when a command is malformed or uses an unsupported schema."""


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass
class AutonomousCommand:
    cmd_id: str
    mode: str = MODE_AUTO
    action: str = ""
    forward: float = 0.0
    lateral: float = 0.0
    vertical: float = 0.0
    yaw: float = 0.0
    speed_fraction: float = 0.0
    duration_ms: int = 0
    ttl_ms: int = 0
    issued_at_wall: float = 0.0
    issued_at_mono: float = 0.0
    frame_id: Optional[int] = None
    state_version: int = 0
    note: str = ""
    schema_version: int = SCHEMA_VERSION

    # ------------------------------------------------------------- lifecycle
    def age_ms(self, now: Optional[float] = None) -> float:
        now = time.monotonic() if now is None else now
        return max(0.0, (now - self.issued_at_mono) * 1000.0)

    def expires_at(self) -> float:
        return self.issued_at_mono + (self.ttl_ms / 1000.0)

    def is_expired(self, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        return now > self.expires_at()

    # ------------------------------------------------------------- transfer
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def encode(self) -> bytes:
        return json.dumps(self.to_dict(), separators=(",", ":")).encode("utf-8")

    @classmethod
    def decode(cls, data: Any) -> "AutonomousCommand":
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError as exc:
                raise CommandError(f"invalid JSON command: {exc}") from exc
        if not isinstance(data, dict):
            raise CommandError("command must be a JSON object")
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AutonomousCommand":
        if "cmd_id" not in data:
            raise CommandError("command is missing cmd_id")
        frame_id = data.get("frame_id")
        return cls(
            cmd_id=str(data["cmd_id"]),
            mode=str(data.get("mode", MODE_AUTO)),
            action=str(data.get("action", "")),
            forward=_as_float(data.get("forward", 0.0)),
            lateral=_as_float(data.get("lateral", 0.0)),
            vertical=_as_float(data.get("vertical", 0.0)),
            yaw=_as_float(data.get("yaw", 0.0)),
            speed_fraction=_as_float(data.get("speed_fraction", 0.0)),
            duration_ms=_as_int(data.get("duration_ms", 0)),
            ttl_ms=_as_int(data.get("ttl_ms", 0)),
            issued_at_wall=_as_float(data.get("issued_at_wall", time.time())),
            issued_at_mono=_as_float(data.get("issued_at_mono", time.monotonic())),
            frame_id=None if frame_id is None else _as_int(frame_id),
            state_version=_as_int(data.get("state_version", 0)),
            note=str(data.get("note", "")),
            schema_version=_as_int(data.get("schema_version", SCHEMA_VERSION)),
        )

    # ------------------------------------------------------------- factory
    @classmethod
    def create(cls, *, action: str, movement: Dict[str, Any], frame_id: Optional[int],
               state_version: int, ttl_ms: int, note: str = "",
               mode: str = MODE_AUTO) -> "AutonomousCommand":
        now_wall = time.time()
        now_mono = time.monotonic()
        return cls(
            cmd_id=str(uuid.uuid4()),
            mode=mode,
            action=action,
            forward=_as_float(movement.get("forward", 0.0)),
            lateral=_as_float(movement.get("lateral", 0.0)),
            vertical=_as_float(movement.get("vertical", 0.0)),
            yaw=_as_float(movement.get("yaw", 0.0)),
            speed_fraction=_as_float(movement.get("speed_fraction", 0.0)),
            duration_ms=_as_int(movement.get("duration_ms", 0)),
            ttl_ms=_as_int(ttl_ms),
            issued_at_wall=now_wall,
            issued_at_mono=now_mono,
            frame_id=frame_id,
            state_version=state_version,
            note=note,
        )

    # --------------------------------------------------- legacy transport
    def to_vector2_fields(self, scale: int = 100) -> Dict[str, int]:
        """Map onto custom_interfaces/msg/Vector2 (int8 x,y,z + uint8 gripper)."""
        def axis(value: float) -> int:
            scaled = int(round(value * self.speed_fraction * scale))
            return max(-_VECTOR2_LIMIT, min(_VECTOR2_LIMIT, scaled))
        return {
            "x": axis(self.lateral),   # convention: lateral -> x
            "y": axis(self.forward),   # convention: forward -> y
            "z": axis(self.vertical),  # convention: vertical -> z
            "gripper_state": 0,
        }


def validate_schema(command: AutonomousCommand) -> None:
    """Validate structure only (numeric ranges are enforced by the supervisor)."""
    if command.schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        raise CommandError(f"unsupported schema_version: {command.schema_version}")
    if command.mode not in VALID_MODES:
        raise CommandError(f"invalid mode: {command.mode!r}")
    if not command.cmd_id:
        raise CommandError("cmd_id must not be empty")


__all__ = [
    "AutonomousCommand",
    "CommandError",
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "MODE_AUTO",
    "MODE_MANUAL",
    "MODE_STOP",
    "VALID_MODES",
    "validate_schema",
]
