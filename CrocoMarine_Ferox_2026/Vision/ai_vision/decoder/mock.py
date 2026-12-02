"""A deterministic, offline decoder used for unit tests and the mock scenario.

It obeys the same typed-decision contract as the real adapter: it returns a
:class:`Decision` whose ``action`` is one of the permitted options. It can be
scripted (a fixed list of decisions) or driven by a policy callable.
"""

from __future__ import annotations

from typing import Callable, Iterable, List, Optional

from .base import Decision, DecoderAdapter, DecoderState
from . import options as act


def _meas(measurements: dict, name: str) -> Optional[dict]:
    value = measurements.get(name)
    if isinstance(value, dict) and value.get("stale"):
        return None
    return value


class MockDecoder(DecoderAdapter):
    name = "mock_decoder"

    def __init__(self,
                 script: Optional[Iterable[Decision]] = None,
                 policy: Optional[Callable[[DecoderState], Decision]] = None,
                 default_confidence: float = 0.9):
        self._script: List[Decision] = list(script or [])
        self._index = 0
        self._policy = policy
        self.default_confidence = default_confidence
        self.calls = 0

    def decide(self, state: DecoderState) -> Decision:
        self.calls += 1
        if self._index < len(self._script):
            decision = self._script[self._index]
            self._index += 1
            return decision
        if self._policy is not None:
            return self._policy(state)
        return self.default_policy(state)

    def default_policy(self, state: DecoderState) -> Decision:
        allowed = set(state.allowed_actions)
        m = state.measurements

        if state.frame_id is None and act.REQUEST_NEW_FRAME in allowed:
            return self._d(act.REQUEST_NEW_FRAME, "no frame yet")

        parking = _meas(m, "parking")
        if parking is not None and parking.get("success") and act.PROPOSE_STOP in allowed:
            return self._d(act.PROPOSE_STOP, "parking verified", 0.95)

        red = _meas(m, "red_box_opencv")
        if red is None:
            if act.RUN_OPENCV in allowed:
                return self._d(act.RUN_OPENCV, "no red-box detection for this frame")

        seg = _meas(m, "segmentation")
        if red is not None and red.get("ambiguous") and seg is None \
                and act.RUN_SEGMENTATION in allowed:
            return self._d(act.RUN_SEGMENTATION, "candidates are ambiguous")

        depth = _meas(m, "depth")
        if act.ESTIMATE_DEPTH in allowed and (depth is None or not depth.get("valid")):
            return self._d(act.ESTIMATE_DEPTH, "need a valid distance")

        red = _meas(m, "red_box_opencv")
        if red is not None and red.get("best") is None:
            if act.REQUEST_MORE_EVIDENCE in allowed:
                return self._d(act.REQUEST_MORE_EVIDENCE, "no target found", 0.4)

        if parking is None and act.VERIFY_PARKING in allowed:
            return self._d(act.VERIFY_PARKING, "time to check parking")

        if act.GENERATE_MOVEMENT_ARGUMENTS in allowed:
            return self._d(act.GENERATE_MOVEMENT_ARGUMENTS, "approach the target")

        return self._d(act.PROPOSE_STOP, "no permitted action", 0.3)

    def _d(self, action: str, rationale: str, confidence: Optional[float] = None) -> Decision:
        return Decision(
            action=action,
            confidence=self.default_confidence if confidence is None else confidence,
            rationale=rationale,
            raw={"source": "mock_decoder"},
        )


__all__ = ["MockDecoder"]
