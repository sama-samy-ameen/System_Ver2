"""Observer base class and a no-frame observer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from ..state.snapshot import FrameRef


class FrameObserver(ABC):
    name: str = "observer"

    @abstractmethod
    def capture(self) -> Optional[FrameRef]:
        """Return the newest frame, or ``None`` if none is available yet."""
        raise NotImplementedError

    def telemetry(self) -> Dict[str, Any]:
        """Optional telemetry (e.g. heading) merged into the state snapshot."""
        return {}

    def available(self) -> bool:
        return True

    def close(self) -> None:
        pass


class NullObserver(FrameObserver):
    """Returns no frames; useful for dry runs and as a factory default."""

    name = "null"

    def capture(self) -> Optional[FrameRef]:
        return None


__all__ = ["FrameObserver", "NullObserver"]
