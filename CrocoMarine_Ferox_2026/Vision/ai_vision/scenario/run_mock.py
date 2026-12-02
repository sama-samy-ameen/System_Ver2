#!/usr/bin/env python3
"""Run the mock "find the red box, approach it, park beside it" scenario.

Fully offline: no camera, no ROS, no GPU, no model download, no thrusters.
Movement is simulated by :class:`MockWorld`.

Usage (from the repository's Vision/ directory):
    python3 -m ai_vision.scenario.run_mock --distance-cm 200 --lateral 0.2 --verbose
or:
    python3 ai_vision/scenario/run_mock.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

if __package__ in (None, ""):  # allow direct execution
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ai_vision.config import load_config
from ai_vision.scenario.mock_world import build_mock_system


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-cm", type=float, default=200.0,
                        help="initial distance to the red box (cm)")
    parser.add_argument("--lateral", type=float, default=0.0,
                        help="initial lateral offset of the target, -0.5..0.5")
    parser.add_argument("--distractor", action="store_true",
                        help="add a second red object to create ambiguity")
    parser.add_argument("--depth-noise-cm", type=float, default=0.0,
                        help="uniform depth noise (cm)")
    parser.add_argument("--no-movement", action="store_true",
                        help="keep the safety movement gate disabled (watch decisions only)")
    parser.add_argument("--max-steps", type=int, default=None,
                        help="safety bound on loop iterations")
    parser.add_argument("--verbose", action="store_true", help="trace each step")
    parser.add_argument("--json", action="store_true", help="print the full summary as JSON")
    return parser


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    cfg = load_config()

    loop, world, sink, cfg = build_mock_system(
        cfg,
        distance_cm=args.distance_cm,
        lateral=args.lateral,
        distractor=args.distractor,
        depth_noise_cm=args.depth_noise_cm,
        allow_movement=not args.no_movement,
    )

    print("=== ai_vision mock scenario (SIMULATED movement, no hardware) ===")
    print(f"movement gate: {'ENABLED (simulated)' if cfg.safety.allow_movement else 'disabled'}")
    print(f"start: distance={world.distance_cm:.0f}cm lateral={world.lateral:+.2f} "
          f"distractor={args.distractor}")

    def on_step(outcome):
        if args.verbose:
            print(f"  [{outcome.step:02d}] action={outcome.decision_action} "
                  f"conf={outcome.decision_confidence} notes={outcome.notes} "
                  f"cmd={outcome.command['note'] if outcome.command else '-'}")

    summary = loop.run(max_steps=args.max_steps, on_step=on_step)

    print(f"\nsteps={summary['steps']} stop_reason={summary['stop_reason']}")
    print(f"final distance={world.distance_cm:.1f}cm lateral={world.lateral:+.3f}")
    parking = summary.get("last_parking") or {}
    print(f"parking success={parking.get('success')} in_vicinity={parking.get('in_vicinity')} "
          f"subgoals={parking.get('subgoals')} reasons={parking.get('reasons')}")
    print(f"commands issued: {len(sink.sent)}")

    if args.json:
        print(json.dumps(summary, indent=2))

    return 0 if parking.get("success") else 1


if __name__ == "__main__":
    raise SystemExit(main())
