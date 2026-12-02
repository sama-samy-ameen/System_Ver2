"""Typed configuration with JSON + environment overrides.

Precedence (lowest to highest):
  1. dataclass defaults
  2. JSON config file (``config/default_config.json`` unless overridden)
  3. environment variables

Environment override scheme:
  * ``AI_VISION_CONFIG``      -> path to a JSON config file
  * ``AI_VISION__<SECTION>__<FIELD>`` -> overrides one field, e.g.
    ``AI_VISION__SAFETY__ALLOW_MOVEMENT=true``
  * A few explicit conveniences: ``AI_VISION_MOCK``, ``HF_HOME`` (model cache).
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import Any, Dict, List, Optional

CONFIG_ENV = "AI_VISION_CONFIG"
PREFIX = "AI_VISION__"


class ConfigError(ValueError):
    """Raised when configuration is missing or malformed."""


def default_config_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "default_config.json")


@dataclass
class ModelConfig:
    #: Primary candidate, verified to exist on Hugging Face.
    repo_id: str = "StrandsAgents/strands-decider-2B-qwen3.5-v1-2610"
    #: Optional pinned revision/commit; None means the repository default.
    revision: Optional[str] = None
    #: "auto" | "cuda" | "mps" | "cpu"
    device: str = "auto"
    #: Hugging Face cache directory. None -> library default / HF_HOME.
    cache_dir: Optional[str] = None
    #: Keep the Qwen3.5 vision tower so image inputs are accepted.
    enable_vision: bool = True
    #: When True the application uses MockDecoder and never loads the 2B model.
    use_mock: bool = True
    #: Whether the model must stay on GPU (refuse to silently run on CPU).
    require_gpu: bool = False
    #: Seconds to wait for model load before giving up.
    load_timeout_s: int = 600
    #: Optional Strands Decider HTTP server, e.g. "http://127.0.0.1:8000".
    #: When set, the adapter POSTs to "<decider_url>/v1/systemone" instead of
    #: loading the model in-process (the documented, stable call surface).
    decider_url: Optional[str] = None
    #: HTTP timeout for a single decision request.
    decider_timeout_s: float = 30.0


@dataclass
class ToolsConfig:
    # HSV red ranges as [hue_low, hue_high, sat_min, val_min] quadruples.
    # Two ranges because red wraps around the hue circle.
    red_hsv_ranges: List[List[int]] = field(default_factory=lambda: [
        [0, 10, 120, 70],
        [170, 180, 120, 70],
    ])
    #: Minimum connected-component area in pixels to be a candidate.
    min_area_px: int = 300
    #: Maximum candidates returned.
    max_regions: int = 5
    #: If the 2nd largest region's area is >= this fraction of the largest,
    #: the scene is flagged ambiguous.
    ambiguity_area_ratio: float = 0.6

    sam_enabled: bool = False
    sampling_backend: str = "segment_anything"  # segment_anything | sam2 | custom
    sam_checkpoint: Optional[str] = None
    #: segment_anything registry key: vit_h | vit_l | vit_b
    sam_model_type: str = "vit_b"
    #: sam2 config name (e.g. "sam2.1_hiera_l.yaml") when sampling_backend="sam2"
    sam_config: Optional[str] = None

    depth_enabled: bool = True
    #: OAK-D stereo ROI half-size (pixels) used to average depth around the target.
    depth_delta: int = 5
    vlm_enabled: bool = False
    #: Hugging Face image-text-to-text model id for the optional VLM tool.
    vlm_model_id: Optional[str] = None


@dataclass
class SafetyConfig:
    #: Fraction of the joystick max-speed scale that autonomous commands may use.
    max_speed_fraction: float = 0.4
    #: Hard cap on a single movement command duration.
    max_duration_ms: int = 1500
    #: Hard cap on command time-to-live.
    max_ttl_ms: int = 2000
    #: Minimum decoder/tool confidence required to execute movement.
    min_confidence: float = 0.55
    #: Require a valid depth measurement before moving.
    require_depth: bool = True
    #: Maximum age of the state snapshot used to justify a command.
    max_state_age_ms: int = 500
    #: If no command is accepted within this window, safe-stop.
    command_timeout_ms: int = 1200
    #: MASTER MOVEMENT SWITCH. Mock-only until explicitly enabled for hardware.
    allow_movement: bool = False


@dataclass
class TimingConfig:
    #: Target decision-loop rate (Hz). Used to pace the orchestrator.
    loop_hz: float = 4.0
    stale_frame_ms: int = 800
    stale_depth_ms: int = 500
    #: Safety bound on orchestrator iterations.
    max_loop_steps: int = 60


@dataclass
class NetworkConfig:
    #: "mock" (no network) | "ros" (ROS2 DDS) | "tcp"
    transport: str = "mock"
    ros_command_topic: str = "/Autonomous_to_main"
    ros_feedback_topic: str = "/ROV_feedback_to_station"
    ros_node_name: str = "ai_vision_link"
    tcp_host: str = "0.0.0.0"
    tcp_port: int = 8765


@dataclass
class ObservationConfig:
    """Where frames (and optional telemetry) come from on the AI computer."""

    #: "mock" (no frames) | "opencv" | "socketio" (existing OAK backend) | "ros"
    source: str = "mock"
    #: cv2.VideoCapture source when ``source="opencv"`` (device index).
    opencv_index: int = 0
    #: Overrides ``opencv_index`` when set (rtsp:// URL or file path).
    opencv_url: str = ""
    #: Existing Flask-SocketIO OAK backend base URL.
    socketio_url: str = "http://127.0.0.1:7000"
    socketio_event: str = "rgbFrame"
    #: ROS2 image topic when ``source="ros"``.
    ros_image_topic: str = "/oak/rgb/image_raw"
    #: Seconds to wait for the first frame before failing.
    frame_timeout_s: float = 2.0


@dataclass
class ParkingConfig:
    target_distance_cm_min: float = 30.0
    target_distance_cm_max: float = 120.0
    #: Lateral offset of the target in the image, as a fraction of half-width.
    max_lateral_offset_fraction: float = 0.35
    max_heading_error_deg: float = 25.0
    require_depth: bool = True


@dataclass
class AppConfig:
    model: ModelConfig = field(default_factory=ModelConfig)
    tools: ToolsConfig = field(default_factory=ToolsConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    timing: TimingConfig = field(default_factory=TimingConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    observation: ObservationConfig = field(default_factory=ObservationConfig)
    parking: ParkingConfig = field(default_factory=ParkingConfig)
    log_level: str = "INFO"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _coerce(value: Any, current: Any) -> Any:
    """Coerce a JSON/env value toward the type of ``current``."""
    if isinstance(current, bool):
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        return bool(value)
    if isinstance(current, int) and not isinstance(current, bool):
        return int(value)
    if isinstance(current, float):
        return float(value)
    if isinstance(current, list):
        if isinstance(value, str):
            # Allow JSON lists or comma-separated scalars in env vars.
            value = value.strip()
            if value.startswith("["):
                return json.loads(value)
            return [v.strip() for v in value.split(",") if v.strip()]
        return value
    return value


def _apply_section(obj: Any, data: Dict[str, Any], path: str = "") -> None:
    valid = {f.name: f for f in fields(obj)}
    for key, value in data.items():
        if key not in valid:
            raise ConfigError(f"unknown config key: {path}{key}")
        current = getattr(obj, key)
        if is_dataclass(current) and isinstance(value, dict):
            _apply_section(current, value, f"{path}{key}.")
        else:
            setattr(obj, key, _coerce(value, current))


def _apply_env_overrides(cfg: AppConfig) -> None:
    sections = {f.name: f for f in fields(cfg)}
    for env_key, raw in os.environ.items():
        if not env_key.startswith(PREFIX):
            continue
        parts = env_key[len(PREFIX):].lower().split("__")
        if len(parts) != 2:
            continue
        section, field_name = parts
        if section not in sections:
            continue
        section_obj = getattr(cfg, section)
        valid = {f.name: f for f in fields(section_obj)}
        if field_name not in valid:
            continue
        current = getattr(section_obj, field_name)
        try:
            setattr(section_obj, field_name, _coerce(raw, current))
        except (ValueError, TypeError) as exc:
            raise ConfigError(
                f"invalid value for {env_key}={raw!r}: {exc}"
            ) from exc

    # Explicit conveniences.
    if os.environ.get("AI_VISION_MOCK") is not None:
        cfg.model.use_mock = _coerce(os.environ["AI_VISION_MOCK"], cfg.model.use_mock)
    if cfg.model.cache_dir is None and os.environ.get("HF_HOME"):
        cfg.model.cache_dir = os.environ["HF_HOME"]


def load_config(path: Optional[str] = None) -> AppConfig:
    """Load configuration from defaults + JSON + environment."""
    cfg = AppConfig()

    config_path = path or os.environ.get(CONFIG_ENV) or default_config_path()
    if config_path and os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"invalid JSON in {config_path}: {exc}") from exc
        if not isinstance(data, dict):
            raise ConfigError(f"config root must be an object: {config_path}")
        _apply_section(cfg, data)
    elif path:
        raise ConfigError(f"config file not found: {path}")

    _apply_env_overrides(cfg)
    return cfg


__all__ = [
    "AppConfig",
    "ModelConfig",
    "ToolsConfig",
    "SafetyConfig",
    "TimingConfig",
    "NetworkConfig",
    "ObservationConfig",
    "ParkingConfig",
    "ConfigError",
    "load_config",
    "default_config_path",
]
