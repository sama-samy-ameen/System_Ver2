"""Assemble a runnable system from configuration.

:func:`build_system` is the single entry point used by both the live runner and
deployments. It chooses the decoder, tool backends, sink and observer from
:class:`~ai_vision.config.AppConfig`, and returns a :class:`VisionSystem`.

Nothing heavy is imported unless the corresponding feature is enabled, so a
mock-configured system still builds on a machine with no GPU / ROS / camera.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .argument_generation import ArgumentGenerator
from .config.settings import AppConfig, load_config
from .control.adapter import CommandSink, build_sink
from .decoder.base import DecoderAdapter
from .decoder.mock import MockDecoder
from .observation import FrameObserver, build_observer
from .orchestrator.loop import AutonomousLoop
from .safety import CommandWatchdog, SafetySupervisor
from .state.store import StateStore
from .tools import build_default_registry


@dataclass
class VisionSystem:
    loop: AutonomousLoop
    cfg: AppConfig
    decoder: DecoderAdapter
    sink: CommandSink
    observer: FrameObserver
    registry: Any
    store: StateStore
    supervisor: SafetySupervisor

    def run(self, max_steps: Optional[int] = None, on_step=None):
        return self.loop.run(max_steps=max_steps, on_step=on_step)

    def close(self) -> None:
        try:
            self.observer.close()
        except Exception:
            pass
        for closer in ("stop", "close"):
            fn = getattr(self.sink, closer, None)
            if callable(fn):
                try:
                    fn()
                except Exception:
                    pass


def build_decoder(cfg: AppConfig, *, decoder: Optional[DecoderAdapter] = None,
                  allow_download: bool = False) -> DecoderAdapter:
    if decoder is not None:
        return decoder
    if cfg.model.use_mock and not cfg.model.decider_url:
        return MockDecoder()
    from .decoder.strands_decider import StrandsDeciderAdapter
    return StrandsDeciderAdapter(cfg).load(allow_download=allow_download)


def build_system(cfg: Optional[AppConfig] = None, *,
                 decoder: Optional[DecoderAdapter] = None,
                 sink: Optional[CommandSink] = None,
                 observer: Optional[FrameObserver] = None,
                 depth_provider: Optional[Any] = None,
                 allow_download: bool = False) -> VisionSystem:
    cfg = cfg or load_config()

    decoder = build_decoder(cfg, decoder=decoder, allow_download=allow_download)

    if depth_provider is None and not cfg.model.use_mock:
        from .tools.depth import load_depth_provider
        depth_provider = load_depth_provider(cfg.tools)

    sam_backend = None
    if cfg.tools.sam_enabled:
        from .tools.segmentation import load_sam_backend
        sam_backend = load_sam_backend(cfg.tools)

    vlm_describe = None
    if cfg.tools.vlm_enabled:
        from .tools.vlm import load_vlm_backend
        vlm_describe = load_vlm_backend(cfg.tools)

    registry = build_default_registry(cfg, depth_provider=depth_provider,
                                      sam_backend=sam_backend, vlm_describe=vlm_describe)
    supervisor = SafetySupervisor(cfg)
    argument_generator = ArgumentGenerator(cfg)
    sink = sink or build_sink(cfg)
    observer = observer or build_observer(cfg)

    loop = AutonomousLoop(
        cfg,
        decoder=decoder,
        registry=registry,
        store=StateStore(),
        supervisor=supervisor,
        argument_generator=argument_generator,
        sink=sink,
        watchdog=CommandWatchdog(cfg.safety.command_timeout_ms),
        observer=observer,
    )
    return VisionSystem(loop=loop, cfg=cfg, decoder=decoder, sink=sink,
                        observer=observer, registry=registry, store=loop.store,
                        supervisor=supervisor)


__all__ = ["VisionSystem", "build_system", "build_decoder"]
