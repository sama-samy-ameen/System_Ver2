"""Real Strands Decider adapter (typed-decision model).

Strands Decider answers typed questions (``noul`` yes/no, ``choice`` one-of-N,
``score`` ordered scale), each with a calibrated confidence. It is NOT a
function-calling LLM, so this adapter frames the next action as a ``choice``
question over the permitted options and maps the winning option back to an
application action.

NOT VERIFIED ON HARDWARE/MODEL HERE: the exact Python call surface of
``strands-decider`` could not be exercised in the authoring environment (no GPU,
package not installed). The adapter is defensive: it supports dependency
injection (``decision_fn`` / ``model``) for offline tests and raises a clear
:class:`DecoderError` if the installed release does not expose a usable call.
See Vision/ai_vision/README.md for the model card references.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from ..config.settings import AppConfig
from .base import Decision, DecoderAdapter, DecoderError, DecoderState, validate_decision
from . import model_loader
from . import options as act

CHOICE_QUESTION = "Which action should the robot take next, given the current state?"


def _parse_choice(answer: Any, options: List[str]) -> Dict[str, Any]:
    """Normalise several plausible answer shapes into {choice, confidence, ...}."""
    if answer is None:
        raise DecoderError("empty decoder answer")

    if isinstance(answer, str):
        if answer not in options:
            raise DecoderError(f"model returned an unknown action: {answer!r}")
        return {"choice": answer, "confidence": 0.0}

    if not isinstance(answer, dict):
        raise DecoderError(f"unexpected decoder answer type: {type(answer).__name__}")

    # {"action": {"choice": "...", "confidence": ...}}
    node = answer
    if "answers" in answer and isinstance(answer["answers"], dict):
        node = next(iter(answer["answers"].values()), {})
    if "choice" in node:
        choice = node["choice"]
        if choice not in options:
            raise DecoderError(f"model chose an unknown action: {choice!r}")
        return {"choice": choice, "confidence": node.get("confidence", 0.0), "raw": answer}

    # distribution: {"options": {"a": p, ...}} or {"scores": {...}}
    dist = node.get("options") or node.get("scores") or node.get("distribution")
    if isinstance(dist, dict) and dist:
        best = max(dist.items(), key=lambda kv: kv[1])
        if best[0] not in options:
            raise DecoderError(f"model ranked an unknown action: {best[0]!r}")
        total = sum(dist.values()) or 1.0
        return {"choice": best[0], "confidence": best[1] / total, "raw": answer}

    raise DecoderError(f"could not interpret decoder answer: {answer!r}")


class StrandsDeciderAdapter(DecoderAdapter):
    name = "strands_decider"

    def __init__(self, cfg: AppConfig,
                 model: Optional[Any] = None,
                 decision_fn: Optional[Callable[[DecoderState], Decision]] = None):
        self.cfg = cfg
        self._model = model
        self._decision_fn = decision_fn
        self._status: Optional[model_loader.ModelStatus] = None
        self._loaded = (model is not None or decision_fn is not None
                        or bool(cfg.model.decider_url))

    @property
    def loaded(self) -> bool:
        return self._loaded

    def load(self, allow_download: bool = False) -> "StrandsDeciderAdapter":
        if self._loaded:
            return self
        if self.cfg.model.decider_url:
            self._loaded = True
            return self
        model, status = model_loader.load_model(self.cfg, allow_download=allow_download)
        self._model = model
        self._status = status
        self._loaded = True
        return self

    def status(self) -> Dict[str, Any]:
        return self._status.to_dict() if self._status else {}

    # -------------------------------------------------------------- decisions
    def decide(self, state: DecoderState) -> Decision:
        if self._decision_fn is not None:
            return validate_decision(self._decision_fn(state), state.allowed_actions)
        if self._model is None and not self.cfg.model.decider_url:
            raise DecoderError("Strands Decider model is not loaded; call load() first")

        options = [a for a in state.allowed_actions or list(act.ALL_ACTIONS)]
        try:
            answer = self._ask_choice(state.text, CHOICE_QUESTION, options, state.images)
            parsed = _parse_choice(answer, options)
        except DecoderError:
            raise
        except Exception as exc:
            raise DecoderError(f"decoder inference failed: {exc}") from exc

        return validate_decision(Decision(
            action=parsed["choice"],
            confidence=float(parsed.get("confidence", 0.0)),
            rationale="strands-decider choice",
            raw=parsed.get("raw", answer if isinstance(answer, dict) else {"answer": answer}),
        ), options)

    # ---------------------------------------------------------- model calls
    def _ask_choice(self, text: str, question: str, options: List[str],
                    images: Optional[List[Any]] = None) -> Any:
        """Call Strands Decider as a ``choice`` question.

        Preference order:
          1. HTTP server (``cfg.model.decider_url``) via ``POST /v1/systemone`` --
             the documented, stable call surface.
          2. In-process model exposing ``.ask(**request)`` or ``.decide(**request)``.
        """
        request = {
            "state": text,
            "questions": {
                "action": {
                    "type": "choice",
                    "instructions": question,
                    "criteria": act.choice_criteria(options),
                }
            },
        }
        if images:
            request["images"] = images

        if self.cfg.model.decider_url:
            return self._http_query(request)
        if hasattr(self._model, "ask"):
            return self._model.ask(**request)
        if hasattr(self._model, "decide"):
            return self._model.decide(**request)
        raise DecoderError(
            "installed strands-decider exposes neither .ask() nor .decide(); "
            "adapt StrandsDeciderAdapter._ask_choice to the release API."
        )

    def _http_query(self, request: Dict[str, Any]) -> Any:
        """POST one request to the Strands Decider HTTP server (/v1/systemone)."""
        import json as _json
        import urllib.error
        import urllib.request

        url = self.cfg.model.decider_url.rstrip("/") + "/v1/systemone"
        payload = _json.dumps(request).encode("utf-8")
        http_request = urllib.request.Request(
            url, data=payload, headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(
                    http_request, timeout=self.cfg.model.decider_timeout_s) as response:
                return _json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise DecoderError(f"decider HTTP request failed: {exc}") from exc

    def ask_noul(self, text: str, question: str, images: Optional[List[Any]] = None) -> float:
        if self._model is None:
            raise DecoderError("model not loaded")
        request = {"state": text,
                   "questions": {"noul": {"type": "noul", "instructions": question}}}
        if images:
            request["images"] = images
        answer = self._model.ask(**request) if hasattr(self._model, "ask") \
            else self._model.decide(**request)
        node = answer
        if isinstance(answer, dict) and "answers" in answer:
            node = next(iter(answer["answers"].values()), {})
        return float(node.get("noul", 0.0)) if isinstance(node, dict) else float(node)


__all__ = ["StrandsDeciderAdapter", "CHOICE_QUESTION", "_parse_choice"]
