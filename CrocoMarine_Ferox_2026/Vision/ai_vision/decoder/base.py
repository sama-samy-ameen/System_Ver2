"""Decoder abstraction: typed decision questions with candidate options.

Strands Decider is a *decision* model (noul / choice / score), not a
function-calling LLM. The application therefore presents it with a typed
question over a fixed set of permitted actions and maps the winning option to an
application function. This module defines the boundary both the mock and the
real adapter implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .options import PERMITTED_ACTIONS, InvalidAction


class DecoderError(RuntimeError):
    """Raised when the decoder cannot produce a decision."""


@dataclass
class DecoderState:
    """Everything the Decoder is allowed to condition its decision on."""

    text: str
    allowed_actions: List[str]
    tool_catalog: List[Dict[str, Any]] = field(default_factory=list)
    state_version: int = 0
    frame_id: Optional[int] = None
    telemetry: Dict[str, Any] = field(default_factory=dict)
    measurements: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    #: Optional image payloads (e.g. base64 strings) for vision-capable decoders.
    images: List[Any] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Decision:
    action: str
    confidence: float
    rationale: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)
    valid: bool = True


class DecoderAdapter(ABC):
    name: str = "decoder"

    @abstractmethod
    def decide(self, state: DecoderState) -> Decision:
        raise NotImplementedError


def validate_decision(decision: Decision,
                      allowed: Optional[List[str]] = None) -> Decision:
    """Reject or mark invalid any decision outside the permitted action set."""
    permitted = set(allowed) if allowed is not None else set(PERMITTED_ACTIONS)
    if decision.action not in permitted:
        decision.valid = False
    try:
        decision.confidence = max(0.0, min(1.0, float(decision.confidence)))
    except (TypeError, ValueError) as exc:
        raise InvalidAction(str(decision.action)) from exc
    return decision


__all__ = [
    "DecoderError",
    "DecoderState",
    "Decision",
    "DecoderAdapter",
    "validate_decision",
]
