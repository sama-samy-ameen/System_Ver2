"""Tool abstraction and the structured result envelope.

Every tool returns a :class:`ToolResult` (never prose). The envelope carries the
fields the Decoder and the orchestrator need: success, frame id, state version,
timing, measurement timestamp, confidence, error and warnings.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..state.snapshot import Measurement, StateSnapshot


@dataclass
class ToolResult:
    success: bool
    tool_name: str
    result: Dict[str, Any] = field(default_factory=dict)
    frame_id: Optional[int] = None
    input_state_version: Optional[int] = None
    started_at: float = 0.0
    completed_at: float = 0.0
    duration_ms: float = 0.0
    measurement_timestamp: Optional[float] = None
    confidence: Optional[float] = None
    error: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    latency_kind: str = "measured"

    @property
    def ok(self) -> bool:
        return self.success and self.error is None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ToolResult":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})

    def to_measurement(self, stale_after_ms: float = 1000.0) -> Measurement:
        return Measurement(
            name=self.tool_name,
            value=self.result,
            frame_id=self.frame_id,
            state_version=self.input_state_version or 0,
            measurement_timestamp=self.measurement_timestamp or self.completed_at,
            created_at=self.completed_at or time.monotonic(),
            confidence=self.confidence,
            stale_after_ms=stale_after_ms,
            latency_kind=self.latency_kind,
        )


def failure(tool_name: str, error: str, *, frame_id: Optional[int] = None,
            state_version: Optional[int] = None,
            warnings: Optional[List[str]] = None,
            started_at: Optional[float] = None) -> ToolResult:
    """Build a failed :class:`ToolResult` with timing filled in."""
    now = time.monotonic()
    start = now if started_at is None else started_at
    return ToolResult(
        success=False,
        tool_name=tool_name,
        frame_id=frame_id,
        input_state_version=state_version,
        started_at=start,
        completed_at=now,
        duration_ms=max(0.0, (now - start) * 1000.0),
        error=error,
        warnings=list(warnings or []),
    )


class Tool(ABC):
    """A perception / localization / state function callable by the Decoder."""

    name: str = "tool"
    description: str = ""
    #: JSON-schema-ish description of accepted arguments (for the Decoder).
    argument_schema: Dict[str, Any] = {}
    #: Dependencies that must be present for :meth:`available` to be True.
    requires: Tuple[str, ...] = ()

    def available(self) -> bool:
        return True

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "available": self.available(),
            "requires": list(self.requires),
            "arguments": self.argument_schema,
        }

    @abstractmethod
    def run(self, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        raise NotImplementedError


class ToolRegistry:
    """Names tools and dispatches calls, guarding against invalid requests."""

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not tool.name or tool.name == "tool":
            raise ValueError("tool must define a unique name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def names(self) -> List[str]:
        return sorted(self._tools)

    def available_names(self) -> List[str]:
        return sorted(n for n, t in self._tools.items() if t.available())

    def describe_all(self) -> List[Dict[str, Any]]:
        return [self._tools[n].describe() for n in self.names()]

    def run(self, name: str, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        tool = self._tools.get(name)
        if tool is None:
            return failure(name, "unknown_tool")
        if not tool.available():
            return failure(
                name, "tool_unavailable",
                frame_id=getattr(snapshot.frame, "frame_id", None) if snapshot else None,
                state_version=getattr(snapshot, "version", None),
                warnings=[f"requires: {', '.join(tool.requires)}" if tool.requires else ""],
            )
        try:
            return tool.run(snapshot, **kwargs)
        except Exception as exc:  # pragma: no cover - defensive
            return failure(
                name, f"tool_error: {exc}",
                frame_id=getattr(snapshot.frame, "frame_id", None) if snapshot else None,
                state_version=getattr(snapshot, "version", None),
            )


__all__ = ["ToolResult", "Tool", "ToolRegistry", "failure"]
