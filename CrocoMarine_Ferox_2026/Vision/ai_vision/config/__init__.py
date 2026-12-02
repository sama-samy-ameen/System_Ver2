"""Configuration for ai_vision.

Settings are plain dataclasses loaded from a JSON file and overridden by
environment variables. No machine-specific absolute paths are hard-coded.
"""

from .settings import (
    AppConfig,
    ModelConfig,
    NetworkConfig,
    ObservationConfig,
    ParkingConfig,
    SafetyConfig,
    TimingConfig,
    ToolsConfig,
    ConfigError,
    load_config,
    default_config_path,
)

__all__ = [
    "AppConfig",
    "ModelConfig",
    "NetworkConfig",
    "ObservationConfig",
    "ParkingConfig",
    "SafetyConfig",
    "TimingConfig",
    "ToolsConfig",
    "ConfigError",
    "load_config",
    "default_config_path",
]
