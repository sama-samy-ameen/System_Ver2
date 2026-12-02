"""Convert a high-level intent into bounded movement arguments.

Two paths:
  * deterministic (default): a documented, conservative heuristic based on the
    target's image offset and its measured distance. This is the only path that
    runs unless an argument-generation model is explicitly configured.
  * optional model: a caller-supplied ``model_fn(intent, context) -> dict`` whose
    output is validated and clamped; on any failure we fall back to the
    deterministic result.

The heuristic is NOT a validated model of underwater motion. It is a bounded,
explicitly-documented pulse generator; safety limits are enforced downstream by
the safety supervisor regardless of what is produced here.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, Optional

from ..config.settings import AppConfig

INTENT_APPROACH = "APPROACH_TARGET"
INTENT_ALIGN = "ALIGN_TARGET"
INTENT_STOP = "STOP"

# Simple, conservative scaling references (documented, not physical truths).
_DISTANCE_REFERENCE_CM = 100.0
_MIN_PULSE_MS = 200


@dataclass
class MovementArguments:
    forward: float = 0.0
    lateral: float = 0.0
    vertical: float = 0.0
    yaw: float = 0.0
    speed_fraction: float = 0.0
    duration_ms: int = 0
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _clamp(value: float, low: float, high: float) -> float:
    if value is None or math.isnan(value):
        return 0.0
    return max(low, min(high, value))


def deterministic_generate(intent: str, context: Dict[str, Any],
                           cfg: AppConfig) -> MovementArguments:
    max_speed = cfg.safety.max_speed_fraction
    max_duration = cfg.safety.max_duration_ms

    if intent == INTENT_STOP:
        return MovementArguments(reason="stop")

    centroid = context.get("target_centroid_fraction")
    lateral = 0.0
    if centroid:
        lateral = _clamp((float(centroid[0]) - 0.5) * 2.0, -1.0, 1.0)

    heading = context.get("heading_error_deg")
    yaw = _clamp(float(heading) / -45.0, -1.0, 1.0) if heading is not None else 0.0

    distance = context.get("distance_cm")
    d_min = float(context.get("target_distance_cm_min", cfg.parking.target_distance_cm_min))
    d_max = float(context.get("target_distance_cm_max", cfg.parking.target_distance_cm_max))

    if distance is None:
        return MovementArguments(
            lateral=lateral, yaw=yaw, speed_fraction=0.0, duration_ms=0,
            reason="no_valid_distance",
        )

    distance = float(distance)
    if distance > d_max:
        forward, error, reason = 1.0, distance - d_max, "approach"
    elif distance < d_min:
        forward, error, reason = -1.0, d_min - distance, "back_off"
    else:
        forward, error, reason = 0.0, 0.0, "in_range"

    # ``forward`` is a direction; urgency (speed/length of the pulse) scales with
    # how far outside the target band we are. This avoids the double-scaling that
    # makes both magnitude and duration vanish near the boundary.
    ratio = error / _DISTANCE_REFERENCE_CM
    speed = _clamp(0.15 + 0.6 * ratio, 0.0, max_speed)
    duration = int(_clamp(_MIN_PULSE_MS + 1200.0 * ratio, _MIN_PULSE_MS, max_duration))
    moving = forward != 0.0 or abs(lateral) > 0.05 or abs(yaw) > 0.05

    return MovementArguments(
        forward=forward,
        lateral=lateral,
        vertical=0.0,
        yaw=yaw,
        speed_fraction=speed if moving else 0.0,
        duration_ms=duration if moving else 0,
        reason=reason,
    )


class ArgumentGenerator:
    """Deterministic generator with an optional, validated model override."""

    def __init__(self, cfg: AppConfig,
                 model_fn: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None):
        self.cfg = cfg
        self.model_fn = model_fn

    def _validate(self, raw: Dict[str, Any], reason: str) -> MovementArguments:
        max_speed = self.cfg.safety.max_speed_fraction
        max_duration = self.cfg.safety.max_duration_ms
        return MovementArguments(
            forward=_clamp(float(raw.get("forward", 0.0)), -1.0, 1.0),
            lateral=_clamp(float(raw.get("lateral", 0.0)), -1.0, 1.0),
            vertical=_clamp(float(raw.get("vertical", 0.0)), -1.0, 1.0),
            yaw=_clamp(float(raw.get("yaw", 0.0)), -1.0, 1.0),
            speed_fraction=_clamp(float(raw.get("speed_fraction", 0.0)), 0.0, max_speed),
            duration_ms=int(_clamp(float(raw.get("duration_ms", 0)), 0, max_duration)),
            reason=reason,
        )

    def generate(self, intent: str, context: Dict[str, Any]) -> MovementArguments:
        if self.model_fn is not None and intent != INTENT_STOP:
            try:
                raw = self.model_fn(intent, context) or {}
                if isinstance(raw, dict):
                    return self._validate(raw, reason="model_generated")
            except Exception:
                pass  # fall back to deterministic
        return deterministic_generate(intent, context, self.cfg)

    def stop(self) -> MovementArguments:
        return MovementArguments(reason="stop")


__all__ = ["MovementArguments", "ArgumentGenerator", "deterministic_generate",
           "INTENT_APPROACH", "INTENT_ALIGN", "INTENT_STOP"]
