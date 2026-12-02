"""Command watchdog and emergency stop.

The watchdog tracks the most recent accepted command and declares a timeout when
none has arrived within the configured window, so a lost link safely stops
autonomous movement. The emergency stop is an independent, thread-safe latch.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Optional


class CommandWatchdog:
    def __init__(self, timeout_ms: int, clock: Callable[[], float] = time.monotonic):
        self.timeout_ms = timeout_ms
        self._clock = clock
        self._last_accepted: Optional[float] = None
        self._last_ack: Optional[float] = None

    def mark_command(self, now: Optional[float] = None) -> None:
        self._last_accepted = self._clock() if now is None else now

    def mark_ack(self, now: Optional[float] = None) -> None:
        self._last_ack = self._clock() if now is None else now

    @property
    def last_accepted(self) -> Optional[float]:
        return self._last_accepted

    def age_ms(self, now: Optional[float] = None) -> Optional[float]:
        if self._last_accepted is None:
            return None
        now = self._clock() if now is None else now
        return max(0.0, (now - self._last_accepted) * 1000.0)

    def is_timed_out(self, now: Optional[float] = None) -> bool:
        age = self.age_ms(now)
        return age is None or age > self.timeout_ms

    def should_safe_stop(self, now: Optional[float] = None) -> bool:
        return self.is_timed_out(now)

    def reset(self) -> None:
        self._last_accepted = None
        self._last_ack = None


class EmergencyStop:
    """Independent, thread-safe emergency-stop latch."""

    def __init__(self):
        self._lock = threading.Lock()
        self._set = False
        self._reason = ""

    def trigger(self, reason: str = "manual") -> None:
        with self._lock:
            self._set = True
            self._reason = reason

    def clear(self) -> None:
        with self._lock:
            self._set = False
            self._reason = ""

    def is_set(self) -> bool:
        with self._lock:
            return self._set

    @property
    def reason(self) -> str:
        with self._lock:
            return self._reason


__all__ = ["CommandWatchdog", "EmergencyStop"]
