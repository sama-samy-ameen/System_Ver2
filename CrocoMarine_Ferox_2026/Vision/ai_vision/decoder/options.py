"""The action vocabulary the Decoder chooses from.

These are illustrative-but-stable names. The orchestrator maps each permitted
action to exactly one application function or tool. Outputs that do not map to a
permitted action are rejected by the application (never executed).
"""

from __future__ import annotations

from typing import List

REQUEST_NEW_FRAME = "REQUEST_NEW_FRAME"
RUN_OPENCV = "RUN_OPENCV"
RUN_SEGMENTATION = "RUN_SEGMENTATION"
ESTIMATE_DEPTH = "ESTIMATE_DEPTH"
GENERATE_MOVEMENT_ARGUMENTS = "GENERATE_MOVEMENT_ARGUMENTS"
REQUEST_MORE_EVIDENCE = "REQUEST_MORE_EVIDENCE"
PROPOSE_STOP = "PROPOSE_STOP"
VERIFY_PARKING = "VERIFY_PARKING"

ALL_ACTIONS: List[str] = [
    REQUEST_NEW_FRAME,
    RUN_OPENCV,
    RUN_SEGMENTATION,
    ESTIMATE_DEPTH,
    GENERATE_MOVEMENT_ARGUMENTS,
    REQUEST_MORE_EVIDENCE,
    PROPOSE_STOP,
    VERIFY_PARKING,
]

PERMITTED_ACTIONS = frozenset(ALL_ACTIONS)

#: Plain-language descriptions used as the ``criteria`` map for a Strands Decider
#: ``choice`` question (option name -> description of when it is correct).
ACTION_DESCRIPTIONS = {
    REQUEST_NEW_FRAME: "the current frame is missing or too old to act on; capture a fresh one",
    RUN_OPENCV: "detect red candidate regions in the current frame with HSV thresholds/contours",
    RUN_SEGMENTATION: "the red candidates are ambiguous or occluded; segment the target region",
    ESTIMATE_DEPTH: "a valid distance to the target is needed but missing or stale",
    GENERATE_MOVEMENT_ARGUMENTS: "the target is localized with fresh evidence; move toward or align",
    REQUEST_MORE_EVIDENCE: "no usable target is visible; gather more observation before acting",
    PROPOSE_STOP: "the parking goal is verified or no safe/useful action remains; stop",
    VERIFY_PARKING: "check whether the vehicle is parked beside the target from fresh evidence",
}


def choice_criteria(actions: "list[str]") -> "dict[str, str]":
    """Return a ``{action: description}`` map for the given actions."""
    return {a: ACTION_DESCRIPTIONS.get(a, a) for a in actions}


class InvalidAction(ValueError):
    """Raised when an action name is not part of the permitted vocabulary."""


def is_valid_action(name: str) -> bool:
    return name in PERMITTED_ACTIONS


def require_valid_action(name: str) -> str:
    if not is_valid_action(name):
        raise InvalidAction(name)
    return name


__all__ = [
    "REQUEST_NEW_FRAME",
    "RUN_OPENCV",
    "RUN_SEGMENTATION",
    "ESTIMATE_DEPTH",
    "GENERATE_MOVEMENT_ARGUMENTS",
    "REQUEST_MORE_EVIDENCE",
    "PROPOSE_STOP",
    "VERIFY_PARKING",
    "ALL_ACTIONS",
    "PERMITTED_ACTIONS",
    "ACTION_DESCRIPTIONS",
    "choice_criteria",
    "InvalidAction",
    "is_valid_action",
    "require_valid_action",
]
