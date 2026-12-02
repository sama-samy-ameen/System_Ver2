"""The iterative, Decoder-centered decision loop.

One iteration:
  1. capture a fresh observation + telemetry, publish a state snapshot
  2. build the Decoder's view (tool catalog + measurement summaries)
  3. ask the Decoder to choose one permitted action
  4. execute exactly that tool/function
  5. record its structured result + measured latency
  6. repeat; when the Decoder proposes movement, generate bounded arguments,
     pass them through the independent safety supervisor, then transmit; track
     receipt/acceptance/execution separately
  7. verify parking from fresh evidence; never declare success from the mere
     fact that a command was sent
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol

from ..argument_generation import INTENT_APPROACH, ArgumentGenerator
from ..config.settings import AppConfig
from ..control.adapter import (
    FAILED,
    REJECTED,
    SENT,
    VALIDATED,
    CommandLifecycle,
    CommandSink,
)
from ..control.command import MODE_STOP, AutonomousCommand
from ..decoder.base import Decision, DecoderAdapter, DecoderError, DecoderState, validate_decision
from ..decoder import options as act
from ..latency import LatencyTracker
from ..safety import CommandWatchdog, EmergencyStop, SafetyContext, SafetySupervisor
from ..state.snapshot import FrameRef, Measurement, StateSnapshot
from ..state.store import StateStore
from ..tools import ToolRegistry
from .parking import ParkingCriteria, evaluate_parking


class Observer(Protocol):
    def capture(self) -> Optional[FrameRef]: ...
    def telemetry(self) -> Dict[str, Any]: ...


@dataclass
class StepOutcome:
    step: int
    frame_id: Optional[int]
    decision_action: Optional[str]
    decision_confidence: Optional[float]
    decision_valid: bool
    executed_action: Optional[str]
    tool_result: Optional[Dict[str, Any]] = None
    command: Optional[Dict[str, Any]] = None
    safety: Optional[Dict[str, Any]] = None
    sink: Optional[Dict[str, Any]] = None
    parking: Optional[Dict[str, Any]] = None
    stop: bool = False
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AutonomousLoop:
    def __init__(self, cfg: AppConfig, *,
                 decoder: DecoderAdapter,
                 registry: ToolRegistry,
                 store: StateStore,
                 supervisor: SafetySupervisor,
                 argument_generator: ArgumentGenerator,
                 sink: CommandSink,
                 watchdog: Optional[CommandWatchdog] = None,
                 observer: Optional[Observer] = None,
                 parking_criteria: Optional[ParkingCriteria] = None,
                 tracker: Optional[LatencyTracker] = None,
                 emergency_stop: Optional[EmergencyStop] = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep):
        self.cfg = cfg
        self.decoder = decoder
        self.registry = registry
        self.store = store
        self.supervisor = supervisor
        self.argument_generator = argument_generator
        self.sink = sink
        self.watchdog = watchdog or CommandWatchdog(cfg.safety.command_timeout_ms)
        self.observer = observer
        self.criteria = parking_criteria or ParkingCriteria.from_app_config(cfg)
        self.tracker = tracker or LatencyTracker()
        self.emergency_stop = emergency_stop
        self.lifecycle = CommandLifecycle()
        self._clock = clock
        self._sleep = sleeper
        self.manual_override = False
        self.link_ok = True
        self.last_parking: Optional[Dict[str, Any]] = None
        self._step_index = 0

    # ------------------------------------------------------------------ view
    def allowed_actions(self) -> List[str]:
        allowed = [act.REQUEST_NEW_FRAME, act.RUN_OPENCV, act.GENERATE_MOVEMENT_ARGUMENTS,
                   act.REQUEST_MORE_EVIDENCE, act.PROPOSE_STOP, act.VERIFY_PARKING]
        if self.registry.get("segmentation") and self.registry.get("segmentation").available():
            allowed.append(act.RUN_SEGMENTATION)
        if self.registry.get("depth") and self.registry.get("depth").available():
            allowed.append(act.ESTIMATE_DEPTH)
        return allowed

    def _measurements_for_decoder(self, snapshot: StateSnapshot, now: float) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for name, m in snapshot.measurements.items():
            value = dict(m.value) if isinstance(m.value, dict) else {"value": m.value}
            value["stale"] = m.staleness(now) == "stale"
            value["age_ms"] = round(m.age_ms(now), 1)
            out[name] = value
        return out

    def _build_decoder_state(self, snapshot: StateSnapshot, now: float) -> DecoderState:
        frame = snapshot.frame
        age = None if frame is None else round(frame.age_ms(now), 1)
        text = (f"frame_id={None if frame is None else frame.frame_id} "
                f"frame_age_ms={age} telemetry={snapshot.telemetry} "
                f"measurements={sorted(snapshot.measurements)}")
        return DecoderState(
            text=text,
            allowed_actions=self.allowed_actions(),
            tool_catalog=self.registry.describe_all(),
            state_version=snapshot.version,
            frame_id=None if frame is None else frame.frame_id,
            telemetry=dict(snapshot.telemetry),
            measurements=self._measurements_for_decoder(snapshot, now),
        )

    # ------------------------------------------------------------------ step
    def step(self) -> StepOutcome:
        now = self._clock()
        self._step_index += 1

        frame = self.observer.capture() if self.observer else None
        telemetry = self.observer.telemetry() if self.observer else {}
        snapshot = self.store.new_snapshot(frame, telemetry)
        self.store.invalidate_stale(now)

        state = self._build_decoder_state(snapshot, now)
        outcome = StepOutcome(
            step=self._step_index,
            frame_id=state.frame_id,
            decision_action=None,
            decision_confidence=None,
            decision_valid=False,
            executed_action=None,
        )

        try:
            with self.tracker.span("decoder.decide"):
                decision = self.decoder.decide(state)
        except DecoderError as exc:
            outcome.notes.append(f"decoder_error: {exc}")
            return outcome  # safe: do nothing

        decision = validate_decision(decision, state.allowed_actions)
        outcome.decision_action = decision.action
        outcome.decision_confidence = decision.confidence
        outcome.decision_valid = decision.valid
        if not decision.valid:
            outcome.notes.append("invalid_decision")
            return outcome

        action = decision.action
        outcome.executed_action = action

        if action == act.REQUEST_NEW_FRAME:
            outcome.notes.append("requested_new_frame")

        elif action == act.REQUEST_MORE_EVIDENCE:
            outcome.notes.append("requested_more_evidence")

        elif action == act.RUN_OPENCV:
            self._run_tool("red_box_opencv", snapshot, self.cfg.timing.stale_frame_ms, outcome)

        elif action == act.RUN_SEGMENTATION:
            prompt = self._region_prompt(snapshot)
            self._run_tool("segmentation", snapshot, self.cfg.timing.stale_frame_ms,
                           outcome, prompt=prompt)

        elif action == act.ESTIMATE_DEPTH:
            region = self._region_prompt(snapshot)
            self._run_tool("depth", snapshot, self.cfg.timing.stale_depth_ms,
                           outcome, region=region)

        elif action == act.VERIFY_PARKING:
            verdict = self._verify_parking(snapshot, now)
            outcome.parking = verdict
            self.last_parking = verdict
            if verdict.get("success"):
                outcome.notes.append("parking_verified")

        elif action == act.GENERATE_MOVEMENT_ARGUMENTS:
            self._generate_and_send(snapshot, decision, now, outcome)

        elif action == act.PROPOSE_STOP:
            self._send_stop(now, "decoder_stop")
            outcome.stop = True
            outcome.notes.append("decoder_stop")

        return outcome

    # ------------------------------------------------------------- helpers
    def _region_prompt(self, snapshot: StateSnapshot) -> Dict[str, Any]:
        red = self.store.get_measurement("red_box_opencv")
        best = red.value.get("best") if red and isinstance(red.value, dict) else None
        if not best:
            return {}
        return {"bbox": best.get("bbox"), "centroid": best.get("centroid")}

    def _run_tool(self, name: str, snapshot: StateSnapshot, stale_ms: float,
                  outcome: StepOutcome, **kwargs: Any) -> None:
        with self.tracker.span(f"tool.{name}"):
            result = self.registry.run(name, snapshot, **kwargs)
        outcome.tool_result = result.to_dict()
        if result.ok:
            self.store.put_measurement(result.to_measurement(stale_ms))
        else:
            outcome.notes.append(f"{name}:{result.error}")

    def _verify_parking(self, snapshot: StateSnapshot, now: float) -> Dict[str, Any]:
        red = self.store.get_measurement("red_box_opencv")
        depth = self.store.get_measurement("depth")
        detection = red.value if red and isinstance(red.value, dict) else None
        depth_value = depth.value if depth and isinstance(depth.value, dict) else None
        heading = snapshot.telemetry.get("heading_error_deg")
        verdict = evaluate_parking(detection, depth_value, self.criteria, heading_error_deg=heading)
        value = verdict.to_dict()
        frame = snapshot.frame
        measurement = Measurement(
            name="parking",
            value=value,
            frame_id=None if frame is None else frame.frame_id,
            state_version=snapshot.version,
            measurement_timestamp=frame.captured_at if frame else now,
            created_at=now,
            confidence=1.0 if verdict.success else 0.0,
            stale_after_ms=self.cfg.timing.stale_frame_ms,
        )
        self.store.put_measurement(measurement)
        return value

    def _generate_and_send(self, snapshot: StateSnapshot, decision: Decision,
                           now: float, outcome: StepOutcome) -> None:
        red = self.store.get_measurement("red_box_opencv")
        depth = self.store.get_measurement("depth")
        best = red.value.get("best") if red and isinstance(red.value, dict) else None
        depth_value = depth.value if depth and isinstance(depth.value, dict) else None

        context = {
            "target_centroid_fraction": best.get("centroid_fraction") if best else None,
            "distance_cm": depth_value.get("distance_cm") if depth_value else None,
            "target_distance_cm_min": self.criteria.target_distance_cm_min,
            "target_distance_cm_max": self.criteria.target_distance_cm_max,
            "heading_error_deg": snapshot.telemetry.get("heading_error_deg"),
        }
        with self.tracker.span("argument_generation"):
            args = self.argument_generator.generate(INTENT_APPROACH, context)

        if args.duration_ms <= 0 and abs(args.lateral) < 0.05 and abs(args.yaw) < 0.05:
            outcome.notes.append("no_movement_required")
            return

        ttl = min(self.cfg.safety.max_ttl_ms, max(300, args.duration_ms + 400))
        command = AutonomousCommand.create(
            action=INTENT_APPROACH,
            movement=args.to_dict(),
            frame_id=None if snapshot.frame is None else snapshot.frame.frame_id,
            state_version=snapshot.version,
            ttl_ms=ttl,
            note=args.reason,
        )
        self.lifecycle.record_created(command)
        outcome.command = command.to_dict()

        confidence = min(decision.confidence, (red.confidence if red and red.confidence else 1.0))
        depth_valid = bool(depth_value and depth_value.get("valid"))
        context_safety = SafetyContext(
            now_mono=now,
            manual_override=self.manual_override,
            link_ok=self.link_ok,
            state_age_ms=snapshot.frame_age_ms(now),
            depth_valid=depth_valid,
            confidence=confidence,
        )
        safety = self.supervisor.evaluate(command, context_safety)
        outcome.safety = safety.to_dict()

        if not safety.accepted:
            self.lifecycle.mark(command.cmd_id, REJECTED, ";".join(safety.reasons))
            outcome.notes.append("command_rejected:" + ",".join(safety.reasons))
            if safety.safe_stop:
                self._send_stop(now, "safe_stop")
                outcome.stop = True
                outcome.notes.append("safe_stop")
            return

        self.watchdog.mark_command(now)
        self.lifecycle.mark(command.cmd_id, VALIDATED)
        with self.tracker.span("sink.send"):
            detail = self.sink.send(command)
        phase = detail.get("phase", SENT)
        self.lifecycle.mark(command.cmd_id, phase, detail.get("detail", ""))
        outcome.sink = detail
        if phase == FAILED:
            outcome.notes.append("send_failed")

    def _send_stop(self, now: float, reason: str) -> None:
        command = AutonomousCommand.create(
            action=MODE_STOP,
            movement={"reason": reason},
            frame_id=None,
            state_version=self.store.version,
            ttl_ms=self.cfg.safety.max_ttl_ms,
            note=reason,
            mode=MODE_STOP,
        )
        self.lifecycle.record_created(command)
        self.lifecycle.mark(command.cmd_id, VALIDATED)
        detail = self.sink.send(command)
        self.lifecycle.mark(command.cmd_id, detail.get("phase", SENT), detail.get("detail", ""))

    # ------------------------------------------------------------------ run
    def run(self, max_steps: Optional[int] = None,
            on_step: Optional[Callable[[StepOutcome], None]] = None) -> Dict[str, Any]:
        max_steps = max_steps or self.cfg.timing.max_loop_steps
        outcomes: List[StepOutcome] = []
        stop_reason: Optional[str] = None

        for _ in range(max_steps):
            now = self._clock()
            if self.emergency_stop is not None and self.emergency_stop.is_set():
                self._send_stop(now, "emergency_stop")
                stop_reason = "emergency_stop"
                break
            if self.watchdog.last_accepted is not None and self.watchdog.should_safe_stop(now):
                self._send_stop(now, "watchdog_timeout")
                stop_reason = "watchdog_timeout"
                break

            outcome = self.step()
            outcomes.append(outcome)
            if on_step is not None:
                on_step(outcome)
            if outcome.stop:
                stop_reason = outcome.notes[-1] if outcome.notes else "stop"
                break
            self._sleep(1.0 / max(0.1, self.cfg.timing.loop_hz))

        return {
            "steps": len(outcomes),
            "stop_reason": stop_reason,
            "last_parking": self.last_parking,
            "latency": self.tracker.as_dict(),
            "outcomes": [o.to_dict() for o in outcomes],
            "commands": [r.to_dict() for r in self.lifecycle.records()],
        }


__all__ = ["AutonomousLoop", "StepOutcome", "Observer"]
