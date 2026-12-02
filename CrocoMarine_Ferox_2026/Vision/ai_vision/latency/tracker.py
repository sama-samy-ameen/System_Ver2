"""Latency measurement as a first-class concern.

Every stage that costs time is recorded with its duration and an explicit kind:
``measured`` (we timed it), ``estimated`` (a documented guess) or
``unavailable`` (we could not know). The orchestrator gives the Decoder these
numbers so it can weigh information benefit against latency.
"""

from __future__ import annotations

import contextlib
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Optional

MEASURED = "measured"
ESTIMATED = "estimated"
UNAVAILABLE = "unavailable"


@dataclass
class LatencySample:
    name: str
    duration_ms: float
    kind: str = MEASURED
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    label: str = ""


class Span:
    """Context manager that times a block and records it."""

    def __init__(self, tracker: "LatencyTracker", name: str, label: str = ""):
        self._tracker = tracker
        self._name = name
        self._label = label
        self._start = 0.0

    def __enter__(self) -> "Span":
        self._start = time.monotonic()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        end = time.monotonic()
        self._tracker.record(
            self._name,
            (end - self._start) * 1000.0,
            kind=MEASURED,
            started_at=self._start,
            completed_at=end,
            label=self._label,
        )
        return False


class LatencyTracker:
    """Collects latency samples and produces summaries."""

    def __init__(self):
        self._lock = threading.RLock()
        self._samples: List[LatencySample] = []

    def span(self, name: str, label: str = "") -> Span:
        return Span(self, name, label=label)

    def record(self, name: str, duration_ms: float, *, kind: str = MEASURED,
               started_at: Optional[float] = None,
               completed_at: Optional[float] = None,
               label: str = "") -> LatencySample:
        sample = LatencySample(
            name=name,
            duration_ms=float(duration_ms),
            kind=kind,
            started_at=started_at,
            completed_at=completed_at,
            label=label,
        )
        with self._lock:
            self._samples.append(sample)
        return sample

    def samples(self) -> List[LatencySample]:
        with self._lock:
            return list(self._samples)

    def summary(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            grouped: Dict[str, List[LatencySample]] = {}
            for sample in self._samples:
                grouped.setdefault(sample.name, []).append(sample)

        out: Dict[str, Dict[str, Any]] = {}
        for name, items in grouped.items():
            durations = [s.duration_ms for s in items]
            out[name] = {
                "count": len(durations),
                "last_ms": durations[-1],
                "min_ms": min(durations),
                "max_ms": max(durations),
                "avg_ms": sum(durations) / len(durations),
                "kinds": sorted({s.kind for s in items}),
            }
        return out

    def total_ms(self, kind: Optional[str] = None) -> float:
        with self._lock:
            return sum(
                s.duration_ms for s in self._samples
                if kind is None or s.kind == kind
            )

    def as_dict(self) -> Dict[str, Any]:
        return {
            "total_ms": self.total_ms(),
            "by_stage": self.summary(),
        }

    def reset(self) -> None:
        with self._lock:
            self._samples.clear()


__all__ = [
    "LatencySample",
    "LatencyTracker",
    "Span",
    "MEASURED",
    "ESTIMATED",
    "UNAVAILABLE",
]
