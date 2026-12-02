"""Model loading, cache handling and GPU diagnostics.

This is the only place that knows about the Hugging Face cache, the device
selection and GPU verification. It never logs tokens or secrets, and it never
downloads weights unless explicitly allowed.

All heavy imports (torch, transformers, huggingface_hub, strands_decider) are
lazy so importing this module is safe offline.
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional, Tuple

from ..config.settings import AppConfig


@dataclass
class GpuInfo:
    torch_available: bool = False
    torch_version: Optional[str] = None
    cuda_available: bool = False
    cuda_version: Optional[str] = None
    device_count: int = 0
    device_names: list = field(default_factory=list)
    mps_available: bool = False
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ModelStatus:
    repo_id: str
    revision: Optional[str]
    cache_dir: Optional[str]
    cached: bool
    use_mock: bool
    requested_device: str
    selected_device: Optional[str]
    loaded: bool
    on_gpu: Optional[bool]
    vision: bool
    gpu: GpuInfo
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        return data


def detect_gpu() -> GpuInfo:
    info = GpuInfo()
    try:
        import torch
    except ImportError as exc:
        info.error = f"torch not installed: {exc}"
        return info
    info.torch_available = True
    info.torch_version = getattr(torch, "__version__", None)
    try:
        info.cuda_available = bool(torch.cuda.is_available())
        info.cuda_version = getattr(torch.version, "cuda", None)
        if info.cuda_available:
            info.device_count = torch.cuda.device_count()
            info.device_names = [torch.cuda.get_device_name(i)
                                 for i in range(info.device_count)]
    except Exception as exc:  # pragma: no cover - environment dependent
        info.error = str(exc)
    try:
        info.mps_available = bool(getattr(torch.backends, "mps", None)
                                  and torch.backends.mps.is_available())
    except Exception:  # pragma: no cover
        info.mps_available = False
    return info


def select_device(cfg: AppConfig, gpu: Optional[GpuInfo] = None) -> str:
    if cfg.model.device and cfg.model.device != "auto":
        return cfg.model.device
    gpu = gpu or detect_gpu()
    if gpu.cuda_available:
        return "cuda"
    if gpu.mps_available:
        return "mps"
    return "cpu"


def resolve_cache_dir(cfg: AppConfig) -> str:
    if cfg.model.cache_dir:
        return os.path.expanduser(cfg.model.cache_dir)
    if os.environ.get("HF_HOME"):
        return os.path.join(os.path.expanduser(os.environ["HF_HOME"]), "hub")
    if os.environ.get("HUGGINGFACE_HUB_CACHE"):
        return os.path.expanduser(os.environ["HUGGINGFACE_HUB_CACHE"])
    return os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")


def _repo_folder(repo_id: str) -> str:
    return "models--" + repo_id.replace("/", "--")


def is_cached(cfg: AppConfig) -> bool:
    """Best-effort cache check. Never downloads."""
    repo_id = cfg.model.repo_id
    try:
        from huggingface_hub import try_to_load_from_cache  # type: ignore
        config_hit = try_to_load_from_cache(
            repo_id, "config.json", cache_dir=resolve_cache_dir(cfg))
        if config_hit and config_hit is not None \
                and not isinstance(config_hit, type(None)) \
                and str(config_hit) != "None":
            return True
    except Exception:
        pass
    folder = os.path.join(resolve_cache_dir(cfg), _repo_folder(repo_id))
    snapshots = os.path.join(folder, "snapshots")
    if not os.path.isdir(snapshots):
        return False
    for entry in os.listdir(snapshots):
        candidate = os.path.join(snapshots, entry, "config.json")
        if os.path.exists(candidate):
            return True
    return False


def ensure_checkpoint(cfg: AppConfig, allow_download: bool = False) -> Dict[str, Any]:
    """Return a small status dict; optionally download into the cache."""
    status: Dict[str, Any] = {
        "repo_id": cfg.model.repo_id,
        "revision": cfg.model.revision,
        "cache_dir": resolve_cache_dir(cfg),
        "cached": is_cached(cfg),
        "downloaded": False,
    }
    if status["cached"]:
        return status
    if not allow_download:
        return status
    try:
        from huggingface_hub import snapshot_download  # type: ignore
        snapshot_download(
            repo_id=cfg.model.repo_id,
            revision=cfg.model.revision,
            cache_dir=resolve_cache_dir(cfg),
        )
        status["downloaded"] = True
        status["cached"] = True
    except Exception as exc:  # pragma: no cover - network dependent
        status["error"] = str(exc)
    return status


def verify_inference_device(model: Any) -> Optional[bool]:
    """Return True/False if the model's parameters are on a CUDA device, else None."""
    try:
        param = next(model.parameters())  # type: ignore[attr-defined]
        return bool(param.is_cuda)
    except Exception:
        try:
            return bool(getattr(model, "device", "").type == "cuda")
        except Exception:
            return None


def load_model(cfg: AppConfig, allow_download: bool = False
               ) -> Tuple[Any, ModelStatus]:
    """Load the Strands Decider checkpoint on the GPU computer.

    The caller is responsible for only invoking this on the AI/GPU machine.
    Raises RuntimeError with a diagnostic message on failure.
    """
    gpu = detect_gpu()
    device = select_device(cfg, gpu)
    status = ModelStatus(
        repo_id=cfg.model.repo_id,
        revision=cfg.model.revision,
        cache_dir=resolve_cache_dir(cfg),
        cached=is_cached(cfg),
        use_mock=cfg.model.use_mock,
        requested_device=cfg.model.device,
        selected_device=device,
        loaded=False,
        on_gpu=None,
        vision=cfg.model.enable_vision,
        gpu=gpu,
    )

    if cfg.model.use_mock:
        status.error = "mock mode enabled; model not loaded"
        return None, status

    if cfg.model.require_gpu and not gpu.cuda_available:
        status.error = "require_gpu is set but no CUDA device is available"
        raise RuntimeError(status.error)

    checkpoint = ensure_checkpoint(cfg, allow_download=allow_download)
    status.cached = checkpoint.get("cached", False)

    try:
        from strands_decider.modeling import StrandsDeciderModel  # type: ignore
    except ImportError as exc:
        status.error = (
            "strands-decider is not installed. Install it on the GPU computer: "
            "pip install strands-decider (and 'strands-decider[vision]' for images)."
        )
        raise RuntimeError(status.error) from exc

    kwargs: Dict[str, Any] = {}
    if cfg.model.revision:
        kwargs["revision"] = cfg.model.revision
    try:
        model = StrandsDeciderModel.load(cfg.model.repo_id, **kwargs)
        status.loaded = True
        status.on_gpu = verify_inference_device(model)
        if status.on_gpu is False and cfg.model.require_gpu:
            raise RuntimeError(
                "model loaded but is not on a CUDA device while require_gpu is set"
            )
        return model, status
    except Exception as exc:
        status.error = f"model load failed: {exc}"
        raise RuntimeError(status.error) from exc


__all__ = [
    "GpuInfo",
    "ModelStatus",
    "detect_gpu",
    "select_device",
    "resolve_cache_dir",
    "is_cached",
    "ensure_checkpoint",
    "verify_inference_device",
    "load_model",
]
