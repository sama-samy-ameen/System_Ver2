"""Parking verification for "park beside the red box".

Reaching the target's vicinity (distance in range) is distinguished from being
safely parked beside it (distance in range *and* aligned *and* heading
acceptable). The Decoder must not declare success merely because a movement
command was issued; success is decided here, from fresh evidence, using
configurable tolerances -- there is no universal physical threshold.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from ..config.settings import AppConfig, ParkingConfig


@dataclass
class ParkingCriteria:
    target_distance_cm_min: float = 30.0
    target_distance_cm_max: float = 120.0
    max_lateral_offset_fraction: float = 0.35
    max_heading_error_deg: float = 25.0
    require_depth: bool = True

    @classmethod
    def from_config(cls, cfg: ParkingConfig) -> "ParkingCriteria":
        return cls(
            target_distance_cm_min=cfg.target_distance_cm_min,
            target_distance_cm_max=cfg.target_distance_cm_max,
            max_lateral_offset_fraction=cfg.max_lateral_offset_fraction,
            max_heading_error_deg=cfg.max_heading_error_deg,
            require_depth=cfg.require_depth,
        )

    @classmethod
    def from_app_config(cls, cfg: AppConfig) -> "ParkingCriteria":
        return cls.from_config(cfg.parking)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ParkingVerdict:
    success: bool
    in_vicinity: bool
    subgoals: Dict[str, bool] = field(default_factory=dict)
    reasons: List[str] = field(default_factory=list)
    distance_cm: Optional[float] = None
    lateral_offset_fraction: Optional[float] = None
    heading_error_deg: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_parking(detection: Optional[Dict[str, Any]],
                     depth: Optional[Dict[str, Any]],
                     criteria: ParkingCriteria,
                     heading_error_deg: Optional[float] = None) -> ParkingVerdict:
    reasons: List[str] = []
    subgoals: Dict[str, bool] = {}

    best = (detection or {}).get("best")
    target_visible = best is not None
    subgoals["target_visible"] = target_visible
    if not target_visible:
        reasons.append("target_not_visible")

    distance: Optional[float] = None
    if depth:
        distance = depth.get("distance_cm")
    depth_valid = distance is not None and distance > 0

    distance_in_range = bool(
        depth_valid
        and criteria.target_distance_cm_min <= distance <= criteria.target_distance_cm_max
    )
    subgoals["distance_in_range"] = distance_in_range
    if criteria.require_depth and not depth_valid:
        reasons.append("no_valid_depth")
    elif not distance_in_range:
        reasons.append("distance_out_of_range")

    lateral: Optional[float] = None
    lateral_ok = False
    if best is not None:
        centroid_fraction = best.get("centroid_fraction")
        if centroid_fraction:
            lateral = float(centroid_fraction[0]) - 0.5
            lateral_ok = abs(lateral) <= criteria.max_lateral_offset_fraction
    subgoals["lateral_aligned"] = lateral_ok
    if best is not None and not lateral_ok:
        reasons.append("lateral_offset_too_large")

    heading_ok = True
    if heading_error_deg is not None:
        heading_ok = abs(heading_error_deg) <= criteria.max_heading_error_deg
    subgoals["heading_ok"] = heading_ok
    if not heading_ok:
        reasons.append("heading_error_too_large")

    in_vicinity = target_visible and distance_in_range
    success = target_visible and distance_in_range and lateral_ok and heading_ok

    return ParkingVerdict(
        success=success,
        in_vicinity=in_vicinity,
        subgoals=subgoals,
        reasons=reasons,
        distance_cm=distance,
        lateral_offset_fraction=lateral,
        heading_error_deg=heading_error_deg,
    )


__all__ = ["ParkingCriteria", "ParkingVerdict", "evaluate_parking"]
