"""Optional SAM / SAM2 segmentation tool.

Segmentation is invoked only when the Decoder asks for it (for example when the
OpenCV candidates are ambiguous or partially occluded). The tool is deliberately
backend-agnostic: a backend is any object exposing
``segment(image, prompt) -> dict`` with keys ``mask_area``, ``bbox`` and
optionally ``centroid``/``confidence``/``mask``. Real SAM adapters are loaded
lazily and are not required for offline testing.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ..config.settings import ToolsConfig
from ..state.snapshot import StateSnapshot
from .base import Tool, ToolResult, failure

TOOL_NAME = "segmentation"


class SamSegmentationTool(Tool):
    name = TOOL_NAME
    description = "Segment the target region and return mask statistics."
    argument_schema = {
        "prompt": "dict with 'bbox' [x,y,w,h] or 'point' [x,y] to seed segmentation",
        "image": "optional BGR ndarray; defaults to the snapshot frame image",
    }
    requires = ("segment_anything|sam2",)

    def __init__(self, backend: Optional[Any] = None,
                 cfg: Optional[ToolsConfig] = None, enabled: bool = True):
        self.cfg = cfg or ToolsConfig()
        self.backend = backend
        self.enabled = enabled

    def available(self) -> bool:
        return bool(self.enabled and self.backend is not None)

    def run(self, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        start = time.monotonic()
        frame = snapshot.frame if snapshot is not None else None
        frame_id = frame.frame_id if frame else None
        state_version = snapshot.version if snapshot else None

        if not self.available():
            return failure(self.name, "segmentation_unavailable",
                           frame_id=frame_id, state_version=state_version,
                           started_at=start)

        image = kwargs.get("image")
        if image is None and frame is not None:
            image = frame.image
        prompt = kwargs.get("prompt") or {}

        try:
            raw = self.backend.segment(image, prompt) or {}
        except Exception as exc:  # pragma: no cover - backend dependent
            return failure(self.name, f"segmentation_error: {exc}",
                           frame_id=frame_id, state_version=state_version,
                           started_at=start)

        mask_area = raw.get("mask_area")
        if not mask_area:
            return failure(self.name, "empty_mask",
                           frame_id=frame_id, state_version=state_version,
                           started_at=start,
                           warnings=list(raw.get("warnings", [])))

        now = time.monotonic()
        result = {
            "mask_area": int(mask_area),
            "bbox": raw.get("bbox"),
            "centroid": raw.get("centroid"),
            "mask_ref": raw.get("mask_ref"),
        }
        return ToolResult(
            success=True,
            tool_name=self.name,
            result=result,
            frame_id=frame_id,
            input_state_version=state_version,
            started_at=start,
            completed_at=now,
            duration_ms=(now - start) * 1000.0,
            measurement_timestamp=frame.captured_at if frame else now,
            confidence=raw.get("confidence"),
            warnings=list(raw.get("warnings", [])),
        )


class SamBackend:
    """Thin adapter over a SAM / SAM2 image predictor.

    ``segment(image, prompt)`` accepts an HxWx3 numpy image and a prompt with
    either ``bbox`` ``[x, y, w, h]`` or ``point`` ``[x, y]``. It returns
    ``mask_area``, ``bbox``, ``centroid`` and ``confidence``.

    Imports numpy lazily; the predictor is injected so this class needs no SAM
    import at module load time.
    """

    def __init__(self, predictor: Any, point_based: bool = False):
        self._predictor = predictor
        self._point_based = point_based
        self._multimask = True

    def segment(self, image: Any, prompt: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        import numpy as np

        if image is None:
            raise ValueError("no image supplied to segment()")
        prompt = prompt or {}
        self._predictor.set_image(image)

        bbox = prompt.get("bbox")
        point = prompt.get("point")
        if bbox is not None:
            masks, scores, _ = self._predictor.predict(
                box=np.asarray(bbox, dtype=float), multimask_output=self._multimask)
        elif point is not None:
            masks, scores, _ = self._predictor.predict(
                point_coords=np.asarray([point], dtype=float),
                point_labels=np.asarray([1]), multimask_output=self._multimask)
        else:  # whole frame
            height, width = image.shape[:2]
            masks, scores, _ = self._predictor.predict(
                box=np.asarray([0, 0, width, height], dtype=float),
                multimask_output=self._multimask)

        masks = np.asarray(masks)
        scores = np.asarray(scores)
        best = int(np.argmax(scores))
        mask = masks[best].astype(np.uint8)
        area = int(mask.sum())
        if area == 0:
            return {}
        ys, xs = np.where(mask)
        bbox_out = [int(xs.min()), int(ys.min()),
                    int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
        centroid = [float(xs.mean()), float(ys.mean())]
        return {
            "mask_area": area,
            "bbox": bbox_out,
            "centroid": centroid,
            "confidence": float(scores[best]),
        }


def load_sam_backend(cfg: ToolsConfig) -> Optional[Any]:  # pragma: no cover - heavy deps
    """Load a real SAM / SAM2 predictor when the checkpoint and deps are present.

    Returns ``None`` (never raises) when SAM is disabled, a dependency is
    missing, or no checkpoint is configured, so the tool simply reports itself
    unavailable.
    """
    if not cfg.sam_enabled:
        return None
    if not cfg.sam_checkpoint:
        return None
    try:
        import torch  # noqa: F401  (device selection)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if cfg.sampling_backend == "sam2":
            from sam2.build_sam import build_sam2
            from sam2.sam2_image_predictor import SAM2ImagePredictor
            config_name = cfg.sam_config or "sam2.1_hiera_l.yaml"
            model = build_sam2(config_name, cfg.sam_checkpoint, device=device)
            return SamBackend(SAM2ImagePredictor(model))
        from segment_anything import SamPredictor, sam_model_registry
        builder = sam_model_registry.get(cfg.sam_model_type)
        if builder is None:
            return None
        sam = builder(checkpoint=cfg.sam_checkpoint)
        sam.to(device=device)
        return SamBackend(SamPredictor(sam))
    except Exception:
        return None


__all__ = ["TOOL_NAME", "SamSegmentationTool", "SamBackend", "load_sam_backend"]
