"""Thread-safe store of the latest snapshot and measurement history."""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional

from .snapshot import FrameRef, Measurement, StateSnapshot


class StateStore:
    """Holds the newest world snapshot and a bounded measurement history.

    ``version`` increments each time a new snapshot is created, so tool results
    produced against an older version can be detected and invalidated.
    """

    def __init__(self, history_limit: int = 200):
        self._lock = threading.RLock()
        self._version = 0
        self._snapshot: Optional[StateSnapshot] = None
        self._history: List[Measurement] = []
        self._history_limit = history_limit

    @property
    def version(self) -> int:
        with self._lock:
            return self._version

    def latest(self) -> Optional[StateSnapshot]:
        with self._lock:
            return self._snapshot

    def new_snapshot(self, frame: Optional[FrameRef] = None,
                     telemetry: Optional[Dict[str, Any]] = None,
                     notes: Optional[Dict[str, Any]] = None) -> StateSnapshot:
        """Create and publish a new snapshot, carrying forward measurements
        that still refer to the same frame id."""
        with self._lock:
            self._version += 1
            carried: Dict[str, Measurement] = {}
            if self._snapshot is not None:
                for name, m in self._snapshot.measurements.items():
                    if frame is not None and m.frame_id == frame.frame_id:
                        carried[name] = m
            snapshot = StateSnapshot(
                version=self._version,
                created_at=time.monotonic(),
                frame=frame,
                telemetry=dict(telemetry or {}),
                measurements=carried,
                notes=dict(notes or {}),
            )
            self._snapshot = snapshot
            return snapshot

    def put_measurement(self, measurement: Measurement,
                        snapshot: Optional[StateSnapshot] = None) -> None:
        with self._lock:
            target = snapshot if snapshot is not None else self._snapshot
            if target is not None:
                target.measurements[measurement.name] = measurement
            self._history.append(measurement)
            if len(self._history) > self._history_limit:
                self._history = self._history[-self._history_limit:]

    def get_measurement(self, name: str) -> Optional[Measurement]:
        with self._lock:
            if self._snapshot is None:
                return None
            return self._snapshot.measurements.get(name)

    def history(self) -> List[Measurement]:
        with self._lock:
            return list(self._history)

    def invalidate_stale(self, now: Optional[float] = None) -> List[str]:
        """Drop measurements that are stale; return the dropped names."""
        now = time.monotonic() if now is None else now
        with self._lock:
            if self._snapshot is None:
                return []
            dropped = [
                name for name, m in self._snapshot.measurements.items()
                if m.staleness(now) == "stale"
            ]
            for name in dropped:
                del self._snapshot.measurements[name]
            return dropped


__all__ = ["StateStore"]
