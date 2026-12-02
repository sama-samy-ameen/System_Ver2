"""Optional vision-language helper tool.

Used only when the Decoder decides a scene description would meaningfully
improve a decision. It is never mandatory: the primary Decoder (Strands Decider)
and the deterministic tools are sufficient on their own.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional

from ..config.settings import ToolsConfig
from ..state.snapshot import StateSnapshot
from .base import Tool, ToolResult, failure

TOOL_NAME = "vlm"


class VlmTool(Tool):
    name = TOOL_NAME
    description = "Answer a natural-language question about the current frame."
    argument_schema = {
        "question": "string question about the scene",
        "image": "optional image; defaults to the snapshot frame image",
    }
    requires = ("vlm_backend",)

    def __init__(self, describe: Optional[Callable[..., Any]] = None,
                 cfg: Optional[ToolsConfig] = None, enabled: bool = False):
        self.cfg = cfg or ToolsConfig()
        self._describe = describe
        self.enabled = enabled

    def available(self) -> bool:
        return bool(self.enabled and self._describe is not None)

    def run(self, snapshot: Optional[StateSnapshot], **kwargs: Any) -> ToolResult:
        start = time.monotonic()
        frame = snapshot.frame if snapshot is not None else None
        frame_id = frame.frame_id if frame else None
        state_version = snapshot.version if snapshot else None

        if not self.available():
            return failure(self.name, "vlm_unavailable", frame_id=frame_id,
                           state_version=state_version, started_at=start)

        question = kwargs.get("question") or ""
        image = kwargs.get("image")
        if image is None and frame is not None:
            image = frame.image

        try:
            answer = self._describe(question, image)
        except Exception as exc:  # pragma: no cover - backend dependent
            return failure(self.name, f"vlm_error: {exc}", frame_id=frame_id,
                           state_version=state_version, started_at=start)

        now = time.monotonic()
        if isinstance(answer, dict):
            text = answer.get("text", "")
            confidence = answer.get("confidence")
        else:
            text = str(answer)
            confidence = None
        return ToolResult(
            success=True,
            tool_name=self.name,
            result={"text": text},
            frame_id=frame_id,
            input_state_version=state_version,
            started_at=start,
            completed_at=now,
            duration_ms=(now - start) * 1000.0,
            measurement_timestamp=frame.captured_at if frame else now,
            confidence=confidence,
        )


class HuggingFaceVlmBackend:
    """Optional image-text-to-text backend (e.g. Qwen2.5-VL / SmolVLM).

    Wraps a ``transformers`` image-text-to-text pipeline. Imports are lazy and a
    failure to load returns ``None`` from :func:`load_vlm_backend`, so the VLM
    tool stays unavailable rather than breaking the loop.
    """

    def __init__(self, pipe: Any, device: str = "cpu"):
        self._pipe = pipe
        self._device = device

    def describe(self, question: str, image: Any) -> Dict[str, Any]:
        messages = [{
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": question or "Describe the scene."},
            ],
        }]
        output = self._pipe(messages, max_new_tokens=128)
        text = ""
        if isinstance(output, list) and output:
            generated = output[0].get("generated_text", output[0])
            if isinstance(generated, list):
                text = generated[-1].get("content", "")
            else:
                text = str(generated)
        return {"text": text}


def load_vlm_backend(cfg: ToolsConfig) -> Optional[Callable[..., Any]]:  # pragma: no cover
    """Load an optional HF VLM backend. Returns ``None`` when disabled/unavailable."""
    if not cfg.vlm_enabled or not cfg.vlm_model_id:
        return None
    try:
        import torch
        from transformers import pipeline

        device = 0 if torch.cuda.is_available() else -1
        pipe = pipeline("image-text-to-text", model=cfg.vlm_model_id,
                        device=device)
        backend = HuggingFaceVlmBackend(pipe, device="cuda" if device == 0 else "cpu")
        return backend.describe
    except Exception:
        return None


__all__ = ["TOOL_NAME", "VlmTool", "HuggingFaceVlmBackend", "load_vlm_backend"]
