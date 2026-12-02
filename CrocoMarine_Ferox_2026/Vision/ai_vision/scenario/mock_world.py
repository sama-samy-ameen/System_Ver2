"""A deterministic, offline mock world for the red-box approach-and-park task.

No camera, no depthai, no ROS, no model: it renders tiny synthetic HSV frames
(list-of-rows) that the pure-Python red detector can analyse, simulates a simple
(and explicitly non-physical) vehicle motion model, and exposes a depth provider.

The motion model is NOT a validated model of underwater motion. It exists only to
exercise the decision loop. Nothing here commands real thrusters.
"""

from __future__ import annotations

import copy
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..config.settings import AppConfig, load_config
from ..control.adapter import MockCommandSink
from ..decoder.mock import MockDecoder
from ..orchestrator.loop import AutonomousLoop
from ..safety import SafetySupervisor
from ..argument_generation import ArgumentGenerator
from ..state.snapshot import FrameRef
from ..state.store import StateStore
from ..tools import build_default_registry

# Documented mock constants (not physical truths).
_NOMINAL_CM_PER_S = 60.0
_NOMINAL_LATERAL_PER_S = 0.6
_BACKGROUND_HSV = (0, 0, 30)      # not red (low saturation)
_BOX_HSV = (5, 255, 255)          # inside the [0,10,120,70] red range
_REFERENCE_DISTANCE_CM = 100.0


@dataclass
class Box:
    cx_fraction: float
    half_px: int
    hue: int = _BOX_HSV[0]


class MockWorld:
    def __init__(self, *, distance_cm: float = 200.0, lateral: float = 0.0,
                 width: int = 64, height: int = 48, distractor: bool = False,
                 depth_valid_fraction: float = 1.0, seed: int = 0):
        self.distance_cm = float(distance_cm)
        self.lateral = float(lateral)          # target offset, -0.5..0.5
        self.width = width
        self.height = height
        self.distractor = distractor
        self.depth_valid_fraction = depth_valid_fraction
        self.random = random.Random(seed)
        self.frame_counter = 0
        self.last_capture_wall = time.time()
        self.commands: List[Dict[str, Any]] = []

    # ------------------------------------------------------------ observer API
    def capture(self) -> FrameRef:
        return FrameRef(
            frame_id=self.frame_counter,
            captured_at=time.monotonic(),
            wall_time=time.time(),
            source="mock_world",
            width=self.width,
            height=self.height,
            image=self.render_hsv(),
        )

    def telemetry(self) -> Dict[str, Any]:
        return {
            "heading_error_deg": round(-self.lateral * 90.0, 2),
            "lateral": round(self.lateral, 4),
            "sim_distance_cm": round(self.distance_cm, 2),
        }

    # ------------------------------------------------------------- rendering
    def boxes(self) -> List[Box]:
        main_half = int(_clamp(
            round(14.0 * _REFERENCE_DISTANCE_CM / max(1.0, self.distance_cm)),
            7, self.width // 3))
        boxes = [Box(cx_fraction=_clamp(self.lateral + 0.5, -0.1, 1.1), half_px=main_half)]
        if self.distractor:
            boxes.append(Box(cx_fraction=_clamp(self.lateral + 0.5 + 0.18, -0.1, 1.1),
                             half_px=main_half))
        return boxes

    def render_hsv(self) -> List[List[Tuple[int, int, int]]]:
        rows = [[_BACKGROUND_HSV] * self.width for _ in range(self.height)]
        cy = self.height // 2
        for box in self.boxes():
            cx = int(box.cx_fraction * self.width)
            half = box.half_px
            for y in range(max(0, cy - half), min(self.height, cy + half)):
                row = rows[y]
                for x in range(max(0, cx - half), min(self.width, cx + half)):
                    row[x] = (box.hue, 255, 255)
        return rows

    # ------------------------------------------------------------- movement
    def apply_command(self, command) -> Dict[str, Any]:
        speed = float(getattr(command, "speed_fraction", 0.0))
        duration_s = float(getattr(command, "duration_ms", 0)) / 1000.0
        forward = float(getattr(command, "forward", 0.0))
        lateral = float(getattr(command, "lateral", 0.0))

        delta_cm = forward * speed * _NOMINAL_CM_PER_S * duration_s
        self.distance_cm = _clamp(self.distance_cm - delta_cm, 5.0, 2000.0)
        self.lateral = _clamp(self.lateral - lateral * speed * _NOMINAL_LATERAL_PER_S * duration_s,
                              -0.45, 0.45)
        self.frame_counter += 1
        record = {
            "action": getattr(command, "action", ""),
            "forward": forward,
            "lateral": lateral,
            "distance_cm": round(self.distance_cm, 2),
            "target_lateral": round(self.lateral, 4),
        }
        self.commands.append(record)
        return {"phase": "completed", "detail": f"distance={self.distance_cm:.1f}cm",
                "world": record}


class MockDepthProvider:
    """Depth provider bound to a MockWorld (optionally noisy/invalid)."""

    def __init__(self, world: MockWorld, noise_cm: float = 0.0):
        self.world = world
        self.noise_cm = noise_cm
        self.random = random.Random(1234)

    def measure(self, frame, region) -> Dict[str, Any]:
        noise = self.random.uniform(-self.noise_cm, self.noise_cm) if self.noise_cm else 0.0
        distance = max(0.0, self.world.distance_cm + noise)
        return {
            "distance_cm": round(distance, 2),
            "valid_fraction": self.world.depth_valid_fraction,
            "x": 0.0,
            "y": 0.0,
            "z": round(distance, 2),
            "confidence": 0.9,
        }


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def build_mock_system(cfg: Optional[AppConfig] = None, *,
                      world: Optional[MockWorld] = None,
                      decoder: Optional[Any] = None,
                      distance_cm: float = 200.0,
                      lateral: float = 0.0,
                      distractor: bool = False,
                      depth_noise_cm: float = 0.0,
                      allow_movement: bool = True):
    """Assemble a fully offline loop. ``allow_movement`` enables SIMULATED motion
    only (the sink is a mock); it does not touch hardware."""
    cfg = copy.deepcopy(cfg) if cfg is not None else load_config()
    cfg.model.use_mock = True
    cfg.network.transport = "mock"
    cfg.safety.allow_movement = allow_movement
    # The synthetic frames are tiny, so the production min-area threshold would
    # reject every candidate. Keep the real default everywhere else.
    cfg.tools.min_area_px = min(cfg.tools.min_area_px, 4)

    world = world or MockWorld(distance_cm=distance_cm, lateral=lateral, distractor=distractor)
    store = StateStore()
    registry = build_default_registry(cfg, depth_provider=MockDepthProvider(world, depth_noise_cm))
    supervisor = SafetySupervisor(cfg)
    argument_generator = ArgumentGenerator(cfg)
    decoder = decoder or MockDecoder()
    sink = MockCommandSink(executor=world.apply_command)

    loop = AutonomousLoop(
        cfg,
        decoder=decoder,
        registry=registry,
        store=store,
        supervisor=supervisor,
        argument_generator=argument_generator,
        sink=sink,
        observer=world,
    )
    return loop, world, sink, cfg


__all__ = ["MockWorld", "MockDepthProvider", "Box", "build_mock_system"]
