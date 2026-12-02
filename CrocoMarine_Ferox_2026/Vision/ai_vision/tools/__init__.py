"""Perception, localization and state-estimation tools.

ORB is intentionally excluded: it is not registered, imported or required.
"""

from typing import Any, Optional

from ..config.settings import AppConfig
from .base import Tool, ToolRegistry, ToolResult, failure
from .depth import OakDepthTool, load_depth_provider
from .red_box import RedBoxTool
from .segmentation import SamSegmentationTool, load_sam_backend
from .vlm import VlmTool

__all__ = [
    "Tool",
    "ToolRegistry",
    "ToolResult",
    "failure",
    "RedBoxTool",
    "SamSegmentationTool",
    "OakDepthTool",
    "VlmTool",
    "build_default_registry",
]


def build_default_registry(cfg: AppConfig, *,
                           depth_provider: Optional[Any] = None,
                           sam_backend: Optional[Any] = None,
                           vlm_describe: Optional[Any] = None) -> ToolRegistry:
    """Wire the standard tool set. Optional backends default to None and their
    tools report themselves unavailable until a backend is supplied."""
    registry = ToolRegistry()
    registry.register(RedBoxTool(cfg.tools))
    registry.register(SamSegmentationTool(
        backend=sam_backend, cfg=cfg.tools, enabled=cfg.tools.sam_enabled,
    ))
    registry.register(OakDepthTool(
        provider=depth_provider, cfg=cfg.tools, enabled=cfg.tools.depth_enabled,
    ))
    registry.register(VlmTool(
        describe=vlm_describe, cfg=cfg.tools, enabled=cfg.tools.vlm_enabled,
    ))
    return registry
