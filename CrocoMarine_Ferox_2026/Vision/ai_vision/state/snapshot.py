"""Timestamped state snapshots and measurement records.

Every observation carries a monotonic timestamp, a frame id and the state
version it belongs to, so the Decoder can tell whether a measurement still
refers to the current world and whether it is fresh enough to act on.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

FRESH = "fresh"
AGING = "aging"
STALE = "stale"


def freshness(age_ms: Optional[float], stale_after_ms: float) -> str:
    """Classify an age in milliseconds into fresh / aging / stale."""
    if age_ms is None:
        return STALE
    if age_ms <= stale_after_ms:
        return FRESH
    if age_ms <= stale_after_ms * 1.5:
        return AGING
    return STALE


@dataclass
class FrameRef:
    """A reference to a captured frame (image payload optional)."""

    frame_id: int
    captured_at: float          # time.monotonic()
    wall_time: float            # time.time()
    source: str = "unknown"
    width: int = 0
    height: int = 0
    image: Any = field(default=None, repr=False, compare=False)
    depth: Any = field(default=None, repr=False, compare=False)
    depth_frame_id: Optional[int] = None

    def age_ms(self, now: Optional[float] = None) -> float:
        now = time.monotonic() if now is None else now
        return max(0.0, (now - self.captured_at) * 1000.0)


@dataclass
class Measurement:
    """A structured tool result associated with a frame and state version."""

    name: str
    value: Dict[str, Any]
    frame_id: Optional[int]
    state_version: int
    measurement_timestamp: float   # when the measurement describes the world
    created_at: float              # when it was produced
    confidence: Optional[float] = None
    stale_after_ms: float = 1000.0
    latency_kind: str = "measured"

    def age_ms(self, now: Optional[float] = None) -> float:
        now = time.monotonic() if now is None else now
        return max(0.0, (now - self.measurement_timestamp) * 1000.0)

    def staleness(self, now: Optional[float] = None) -> str:
        return freshness(self.age_ms(now), self.stale_after_ms)


@dataclass
class StateSnapshot:
    """An immutable-ish view of the world at one decision instant."""

    version: int
    created_at: float
    frame: Optional[FrameRef] = None
    telemetry: Dict[str, Any] = field(default_factory=dict)
    measurements: Dict[str, Measurement] = field(default_factory=dict)
    notes: Dict[str, Any] = field(default_factory=dict)

    def measurement(self, name: str) -> Optional[Measurement]:
        return self.measurements.get(name)

    def frame_age_ms(self, now: Optional[float] = None) -> Optional[float]:
        return None if self.frame is None else self.frame.age_ms(now)


__all__ = [
    "FRESH",
    "AGING",
    "STALE",
    "freshness",
    "FrameRef",
    "Measurement",
    "StateSnapshot",
]
