"""Independent safety supervisor.

The Decoder is not a safety mechanism. This layer validates every candidate
command against schema rules and hard limits, independent of any model output,
and can demand a safe stop. It is deliberately strict and rejects rather than
clamps, so that a malformed or stale command can never cause motion.

Software safeguards do not guarantee underwater physical safety; the hardware
protections and the commissioning checklist must still be completed.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import List, Optional, Union

from ..config.settings import AppConfig, SafetyConfig
from ..control.command import (
    CommandError,
    MODE_AUTO,
    MODE_STOP,
    AutonomousCommand,
    validate_schema,
)


@dataclass
class SafetyLimits:
    max_speed_fraction: float = 0.4
    max_duration_ms: int = 1500
    max_ttl_ms: int = 2000
    min_confidence: float = 0.55
    require_depth: bool = True
    max_state_age_ms: int = 500
    command_timeout_ms: int = 1200
    allow_movement: bool = False

    @classmethod
    def from_config(cls, cfg: SafetyConfig) -> "SafetyLimits":
        return cls(
            max_speed_fraction=cfg.max_speed_fraction,
            max_duration_ms=cfg.max_duration_ms,
            max_ttl_ms=cfg.max_ttl_ms,
            min_confidence=cfg.min_confidence,
            require_depth=cfg.require_depth,
            max_state_age_ms=cfg.max_state_age_ms,
            command_timeout_ms=cfg.command_timeout_ms,
            allow_movement=cfg.allow_movement,
        )


@dataclass
class SafetyContext:
    now_mono: float
    manual_override: bool = False
    link_ok: bool = True
    state_age_ms: Optional[float] = None
    depth_valid: bool = False
    confidence: float = 1.0


@dataclass
class SafetyDecision:
    accepted: bool
    reasons: List[str] = field(default_factory=list)
    safe_stop: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


class SafetySupervisor:
    def __init__(self, limits: Union[SafetyLimits, AppConfig]):
        if isinstance(limits, AppConfig):
            self.limits = SafetyLimits.from_config(limits.safety)
        else:
            self.limits = limits

    def evaluate(self, command: AutonomousCommand,
                 context: SafetyContext) -> SafetyDecision:
        reasons: List[str] = []
        safe_stop = False

        try:
            validate_schema(command)
        except CommandError as exc:
            return SafetyDecision(False, [f"schema: {exc}"], False)

        # A stop is always permitted: it is the safe action. It bypasses the
        # movement gate and the movement limits, but a lost link still raises
        # the safe-stop flag.
        if command.mode == MODE_STOP:
            return SafetyDecision(True, [], safe_stop=not context.link_ok)

        if not self.limits.allow_movement:
            reasons.append("movement_disabled")
        if context.manual_override:
            reasons.append("manual_override")
        if not context.link_ok:
            reasons.append("link_down")
            safe_stop = True

        if command.is_expired(context.now_mono):
            reasons.append("expired")
        if command.ttl_ms <= 0 or command.ttl_ms > self.limits.max_ttl_ms:
            reasons.append("ttl_out_of_range")
        if command.duration_ms < 0 or command.duration_ms > self.limits.max_duration_ms:
            reasons.append("duration_out_of_range")
        if command.speed_fraction < 0 or command.speed_fraction > self.limits.max_speed_fraction:
            reasons.append("speed_out_of_range")
        for axis, value in (("forward", command.forward), ("lateral", command.lateral),
                            ("vertical", command.vertical), ("yaw", command.yaw)):
            if abs(value) > 1.0:
                reasons.append(f"{axis}_out_of_range")

        if context.confidence < self.limits.min_confidence:
            reasons.append("low_confidence")
        if self.limits.require_depth and not context.depth_valid:
            reasons.append("no_valid_depth")

        if context.state_age_ms is None:
            reasons.append("state_age_unknown")
            safe_stop = True
        elif context.state_age_ms > self.limits.max_state_age_ms:
            reasons.append("stale_state")
            safe_stop = True

        # A pure stop is always permitted (it is the safe action).
        if command.mode == MODE_STOP and not reasons:
            return SafetyDecision(True, [], safe_stop)

        return SafetyDecision(accepted=not reasons, reasons=reasons, safe_stop=safe_stop)


__all__ = ["SafetyLimits", "SafetyContext", "SafetyDecision", "SafetySupervisor"]
