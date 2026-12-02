# ai_vision — Decoder-centered, latency-aware ROV vision & autonomy

`ai_vision` is a self-contained Python package that turns the ROV's existing
perception/transport pieces into a closed, query-driven autonomy loop for the
task *"find the red box, approach it, and park beside it"*.

The **Decider is the brain**: instead of a hand-coded pipeline that always runs
every stage, the orchestrator asks a *decision model* what to do next, executes
exactly that one tool/function, feeds the structured result back, and repeats —
weighing **information benefit against latency**.

> Safety: this package is **mock-only by default**. The master movement switch
> (`safety.allow_movement`) is `False`, so the independent safety supervisor
> rejects every movement command until a human explicitly enables it. Nothing
> here has been validated on hardware. Software safeguards do **not** replace
> hardware protections or commissioning.

---

## 1. Architecture

```
            ┌──────────────────────── AI / GPU computer ────────────────────────┐
            │                                                                    │
 camera ───▶│  Observer ──▶ StateStore ──▶ DecoderState ──▶ ┌───────────────┐     │
 (OAK/TCP)  │                   │                          │  DECODER       │     │
            │                   │  typed choice over       │ (Strands       │     │
            │                   │  permitted actions        │  Decider /     │     │
            │                   ▼                          │  MockDecoder)  │     │
            │             ToolRegistry ◀──── one action ────└───────────────┘     │
            │             (red_box, segmentation, depth, vlm)                     │
            │                   │ structured ToolResult                          │
            │                   ▼                                                 │
            │           ArgumentGenerator ──▶ AutonomousCommand                   │
            │                   │                                                 │
            │                   ▼                                                 │
            │        SafetySupervisor (+ Watchdog / EmergencyStop)                │
            │                   │ accepted                                        │
            │                   ▼                                                 │
            │            CommandSink ──▶ ROS2 /Autonomous_to_main (Vector2)        │
            └───────────────────────────┬────────────────────────────────────────┘
                                        │ DDS
            ┌───────────────────────────▼────────────────────────────────────────┐
            │ Pi: main_node (Motion+PID) ──▶ /main_to_pico ──▶ Pico ──▶ thrusters  │
            └────────────────────────────────────────────────────────────────────┘
```

### Module map

| Module | Responsibility |
|---|---|
| `config/` | Typed dataclasses + JSON + env overrides |
| `state/` | Timestamped `StateSnapshot`, `Measurement`, staleness, thread-safe `StateStore` |
| `latency/` | `LatencyTracker` (measured / estimated / unavailable) |
| `tools/` | Evidence providers: `red_box.py` (pure-Python core + OpenCV path), `segmentation.py`, `depth.py`, `vlm.py` |
| `decoder/` | `DecoderState`/`Decision` contract, `MockDecoder`, real `StrandsDeciderAdapter`, GPU/cache diagnostics (`model_loader.py`) |
| `argument_generation/` | Intent → bounded movement arguments (deterministic, optionally model-assisted) |
| `control/` | Versioned `AutonomousCommand`, `CommandSink`s, lifecycle tracking |
| `safety/` | Independent `SafetySupervisor`, `CommandWatchdog`, `EmergencyStop` |
| `orchestrator/` | `loop.py` (the iterative loop), `parking.py` (parking verification) |
| `scenario/` | Fully offline `MockWorld` + `run_mock.py` |
| `observation/` | Frame sources: `NullObserver`, `OpenCvObserver`, `SocketIOFrameObserver` (existing OAK backend), `RosImageObserver` |
| `network/` | `RosBridge` (reuse DDS) + optional TCP ingress |
| `factory.py` / `run.py` | Production `build_system` assembler + live CLI runner |

---

## 2. The decision model

- **Checkpoint:** `StrandsAgents/strands-decider-2B-qwen3.5-v1-2610`
  (LoRA over `Qwen/Qwen3.5-2B-Base`, Apache-2.0, public — no token). The repo id
  also resolves under the `amazon/` org.
- **What it is:** a *typed-decision* "system one" model. It answers **typed
  questions** — `noul` (yes/no), `choice` (one-of-N), `score` (ordered scale) —
  each with a **calibrated confidence**. It is **not** a function-calling LLM.
- **How the app uses it:** the orchestrator frames the next step as a `choice`
  question over the *permitted action set* (`decoder/options.py`) and maps the
  winning option to one application function. Outputs outside that set are
  rejected, never executed (`validate_decision`).
- **Adapter:** `decoder/strands_decider.py` supports dependency injection
  (`model=` / `decision_fn=`) for offline tests and resolves the release call
  surface (`.ask()` / `.decide()`) at runtime.

### Cache & GPU evidence

`decoder/model_loader.py` is the single place that knows about the HF cache,
device selection and GPU verification. It reports honestly:

- `detect_gpu()` → `GpuInfo` (torch/cuda versions, device names, mps).
- `is_cached(cfg)` → best-effort cache probe; **never downloads**.
- `load_model(cfg, allow_download=False)` → refuses to download unless allowed;
  with `model.require_gpu=True` it raises if no CUDA device is present.
- `verify_inference_device(model)` → confirms the loaded model is actually on CUDA.

> **Not verified here.** The authoring environment has **no GPU, no torch, no
> `strands-decider`**, and the 2B weights are not downloaded. The load/inference
> path therefore cannot be exercised in this repo snapshot. `use_mock=True` is the
> default so the rest of the system runs without the model. Run the real path on
> the GPU computer per §7.

---

## 3. Command schema & transport

`control/command.py` defines a versioned, provenance-carrying command
(`SCHEMA_VERSION = 1`): `cmd_id`, `mode` (`auto`/`manual`/`stop`), `action`,
`forward`/`lateral`/`vertical`/`yaw`, `speed_fraction`, `duration_ms`, `ttl_ms`,
`frame_id`, `state_version`, `note`.

Adapter to the existing interface (`to_vector2_fields`):

| Command | `Vector2` field |
|---|---|
| forward | `y` |
| lateral | `x` |
| vertical | `z` |
| — | `gripper_state = 0` |

> The axis semantics of `custom_interfaces/msg/Vector2` are **not defined** in the
> repository (`main_node.Autonomous_callback` only stores the message). The
> mapping above is a **documented convention to confirm during hardware review**.

Transports (`control/adapter.py`):

- `MockCommandSink` — records / simulates (used by the scenario & tests).
- `RosVector2Sink` — publishes `Vector2` on `/Autonomous_to_main` (config
  `network.transport=ros`). Lazy `rclpy` import.
- `TcpCommandSink` — JSON over TCP (config `network.transport=tcp`).
- `network/CommandTcpServer` — the *receiving* side; re-validates every inbound
  command with the safety supervisor before forwarding to a sink.

Lifecycle phases are tracked separately: **created → validated/rejected → sent →
acked → executing → completed/failed**, because sending ≠ received ≠ accepted ≠
executed.

---

## 4. Safety

`SafetySupervisor` is independent of the model and **rejects rather than clamps**.
Rejections include: `movement_disabled`, `manual_override`, `link_down`,
`expired`, `ttl_out_of_range`, `duration_out_of_range`, `speed_out_of_range`,
`<axis>_out_of_range`, `low_confidence`, `no_valid_depth`, `stale_state`,
`state_age_unknown`. A `PROPOSE_STOP` / `mode=stop` command is always accepted
(the safe action). `CommandWatchdog` demands a safe stop if no command is
accepted within `command_timeout_ms`; `EmergencyStop` is an independent latch.

### Known safety gaps (must be closed before hardware)

- ~~`kill_motors()` no-op~~ — the GUI button now toggles an emergency-neutral
  latch that commands zero thrust every cycle. Still software-only: a hardware
  kill path remains required.
- ~~`Autonomous_axis` unused~~ — now consumed in `Main._compute_thruster_speeds`
  via `Motion.auto_motion`, gated by the `AutoMotionButton` and a **command
  freshness timeout** (`AUTONOMOUS_COMMAND_TIMEOUT_S`). When the button is held
  but no fresh command arrived, thrusters are held neutral. Existing manual
  behaviour is unchanged when the button is not held.
- The Pico failsafe/ESC behaviour on signal loss is still **unverified**.
- Physical thruster mapping/direction is still **unverified**.
- `Motion.auto_motion` had called a nonexistent `calculating_speeds` and never
  set `max_speed`; both are fixed, but the mixing path has never run on hardware.

---

## 5. Latency & staleness

- `LatencyTracker` wraps every decoder call, tool call, argument generation and
  sink send with a `measured` span; missing data is `estimated`/`unavailable`.
- Every `Measurement` carries `measurement_timestamp`, `stale_after_ms` and its
  `state_version`; `StateStore.invalidate_stale()` drops stale evidence and a new
  frame id drops measurements from the previous frame.
- The Decoder sees per-measurement `stale`/`age_ms` flags and can choose
  `REQUEST_NEW_FRAME` / `REQUEST_MORE_EVIDENCE` instead of acting on old data.

---

## 6. Running the mock scenario (offline)

No camera, ROS, GPU, model download or thrusters required.

```bash
cd Vision
python3 -m ai_vision.scenario.run_mock --verbose
# or: python3 ai_vision/scenario/run_mock.py --verbose
```

Options: `--distance-cm`, `--lateral`, `--distractor`, `--depth-noise-cm`,
`--no-movement`, `--max-steps`, `--json`.

Example (abridged) run of the default case:

```
=== ai_vision mock scenario (SIMULATED movement, no hardware) ===
movement gate: ENABLED (simulated)
start: distance=200cm lateral=+0.00 distractor=False
  [01] action=RUN_OPENCV ...
  [02] action=ESTIMATE_DEPTH ...
  [03] action=VERIFY_PARKING ...
  [04] action=GENERATE_MOVEMENT_ARGUMENTS ... cmd=approach
  ...
  [35] action=VERIFY_PARKING notes=['parking_verified']
  [36] action=PROPOSE_STOP notes=['decoder_stop']

steps=36 stop_reason=decoder_stop
final distance=119.7cm lateral=+0.013
parking success=True in_vicinity=True subgoals={...} reasons=[]
commands issued: 9
```

With `--no-movement` the gate stays closed: the loop still reasons and evaluates
parking, but issues **zero** commands and the ROV never moves.

### 6b. Live runner & observation sources

`factory.build_system(cfg)` assembles the whole system from config (decoder, real
tool backends, sink, observer), and `run.py` drives it:

```bash
cd Vision
python3 -m ai_vision.run --steps 5                     # dry run (mock, no frames)
python3 -m ai_vision.run --camera opencv --transport ros --allow-movement
python3 -m ai_vision.run --decider-url http://127.0.0.1:8000 --camera socketio
```

`Ctrl-C` triggers an emergency stop. Frame sources (`cfg.observation.source`):

| source | module | needs |
|---|---|---|
| `mock` | `NullObserver` | nothing (no frames) |
| `opencv` | `OpenCvObserver` | `opencv-python` (device index or `rtsp://`/file URL) |
| `socketio` | `SocketIOFrameObserver` | `python-socketio` + the existing OAK backend on :7000 |
| `ros` | `RosImageObserver` | `rclpy`, `sensor_msgs`, `cv_bridge` |

Real tool backends are loaded lazily and only when enabled: SAM/SAM2
(`tools.sam_enabled`, `sam_checkpoint`), OAK-D stereo depth (`tools.depth_enabled`
→ `OakDepthProvider`), and an optional HF VLM (`tools.vlm_enabled`,
`vlm_model_id`). Each loader returns `None` when its dependency or device is
missing, so the corresponding tool reports itself unavailable instead of crashing.

---

## 7. Running on the GPU computer

```bash
pip install "torch" "transformers" "huggingface_hub" "strands-decider"
# images: pip install "strands-decider[vision]"

export AI_VISION__MODEL__USE_MOCK=false
export AI_VISION__MODEL__REQUIRE_GPU=true
export HF_HOME=/path/to/shared/cache        # optional; reused if pre-populated

python3 -c "from ai_vision.decoder import detect_gpu; print(detect_gpu())"
python3 -c "from ai_vision.config import load_config; from ai_vision.decoder import is_cached; print(is_cached(load_config()))"
```

Then run the loop with the real decoder. The simplest path is to point the
adapter at a running `strands-decider serve` instance (the documented, stable
JSON surface) — no in-process weights needed:

```bash
# on the GPU computer
strands-decider serve StrandsAgents/strands-decider-2B-qwen3.5-v1-2610 --port 8000

# run the loop against it
cd Vision
python3 -m ai_vision.run --decider-url http://127.0.0.1:8000 --camera socketio --steps 50
```

`StrandsDeciderAdapter` prefers HTTP (`model.decider_url`) and otherwise falls
back to an in-process `.ask()` / `.decide()` call on `StrandsDeciderModel.load`.
Both send a `choice` question with a `criteria` map of the permitted actions.

---

## 8. Pi / ROS endpoint

The command path reuses the existing topic. Autonomous execution on the Pi is now
implemented in `main/main/main_node.py`:

- `Autonomous_callback` stores the message **and its receive time**.
- `Main._compute_thruster_speeds()` arbitrates: emergency latch → autonomous
  (AutoMotionButton held **and** command younger than `AUTONOMOUS_COMMAND_TIMEOUT_S`)
  → manual joystick. A stale/absent command while the button is held means neutral.
- `Motion.auto_motion(vector, max_speed, pid_yaw, pid_pitch)` maps `Vector2`
  (`x`→slide, `y`→forward, `z`→up) to the 8-thruster mixing matrix.
- `kill_motors()` (GUI button) toggles the emergency-neutral latch.

`AUTONOMY_ENABLED` and `AUTONOMOUS_COMMAND_TIMEOUT_S` are module constants in
`main_node.py`. The axis→thruster directions have **not** been verified on
hardware — confirm on the bench (no props) before enabling.

```bash
export AI_VISION__NETWORK__TRANSPORT=ros   # publish Vector2 on /Autonomous_to_main
```

For a non-DDS AI computer, run the TCP ingress on the ROV side instead:

```python
from ai_vision.config import load_config
from ai_vision.network import CommandTcpServer
from ai_vision.control import build_sink
from ai_vision.safety import SafetySupervisor
cfg = load_config()
CommandTcpServer(cfg, build_sink(cfg), SafetySupervisor(cfg)).start()
```

---

## 9. Tests

Standard-library `unittest` (no pytest / cv2 / numpy / torch / rclpy needed):

```bash
cd Vision
python3 -m unittest discover -s ai_vision/tests -p 'test_*.py'
```

Covers: config (defaults/env/JSON), state staleness & carry-forward, latency,
pure-Python red-box detection (single/ambiguous/empty), decoder policy &
`validate_decision`, Strands Decider HTTP request shape & answer parsing, command
schema/round-trip/`Vector2` mapping, safety accept/reject matrix, parking
verdicts, argument generation, watchdog/estop, tool backend loaders, observation
sources, network ingress validation, the production factory, and full
mock-orchestrator runs (success, movement-disabled, emergency-stop).

---

## 10. Status

**Implemented (offline-tested where possible):** config, state, latency, tools
(pure red-box + OpenCV path, SAM/SAM2 backend, OAK-D depth provider, HF VLM
backend), decoder contract + mock + real adapter (**HTTP `/v1/systemone` and
in-process**), argument generation, command schema + sinks + lifecycle, safety +
watchdog + estop, orchestrator loop, parking verification, mock scenario, TCP
ingress, ROS2 sink lifecycle, OpenCV/SocketIO/ROS frame observers, the production
`build_system` factory + `run.py` live runner, and the Pi-side autonomous
arbitration (`Motion.auto_motion` fixed, AutoMotionButton gating, command freshness
timeout, real kill switch).

**Mocked only:** the vehicle motion model (`scenario/mock_world.py` — explicitly
non-physical), the mock depth provider, and the decoder during offline runs.

**Implemented but NOT verified (needs the target device):** real model inference &
GPU placement, OpenCV runtime, DepthAI/OAK device & depth synchronisation, ROS2
DDS at runtime, the SocketIO backend link, SAM/VLM loading, and all physical
thruster directions/mapping.

---

## 11. Hardware commissioning checklist

1. Confirm `Vector2` axis semantics and thruster directions on the bench (no props).
2. Confirm the `AutoMotionButton` bit and that manual control is unaffected.
3. Implement/verify a hardware kill path (the current one is software-only).
4. Confirm Pico failsafe on serial link loss and ESC behaviour.
5. Tune `AUTONOMOUS_COMMAND_TIMEOUT_S` and the safety limits.
6. Enable `safety.allow_movement` / `AUTONOMY_ENABLED` only after 1–5, starting
   at low `max_speed_fraction` and short `max_duration_ms`, with a spotter and E-stop.
