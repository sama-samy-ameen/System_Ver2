#!/usr/bin/env python3
"""Live runner for the ai_vision loop.

Builds a system from configuration and runs it, streaming one-line step traces.
This is the entry point used on the AI/GPU computer (and for bench tests). It
does NOT special-case mock vs real: use the flags/config to select them.

Examples:
    # Dry run with the mock decoder and no frames (validates wiring only)
    python3 -m ai_vision.run --steps 5 --allow-movement

    # Real run: Strands Decider HTTP server + OAK backend frames over SocketIO
    python3 -m ai_vision.run \
        --decider-url http://127.0.0.1:8000 \
        --camera socketio \
        --transport ros \
        --allow-movement

Ctrl-C triggers an emergency stop and exits cleanly.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_vision.config import load_config
from ai_vision.factory import build_system
from ai_vision.safety import EmergencyStop


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=None, help="path to a JSON config file")
    parser.add_argument("--steps", type=int, default=None, help="max loop iterations")
    parser.add_argument("--allow-movement", action="store_true",
                        help="enable the master movement switch (dangerous; hardware only)")
    parser.add_argument("--decider-url", default=None,
                        help="Strands Decider HTTP server, e.g. http://127.0.0.1:8000")
    parser.add_argument("--camera", default=None,
                        choices=["mock", "opencv", "socketio", "ros"],
                        help="observation source")
    parser.add_argument("--transport", default=None,
                        choices=["mock", "ros", "tcp"], help="command transport")
    parser.add_argument("--json", action="store_true", help="print the full JSON summary")
    return parser


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    cfg = load_config(args.config)

    if args.decider_url:
        cfg.model.decider_url = args.decider_url
        cfg.model.use_mock = False
    if args.camera:
        cfg.observation.source = args.camera
    if args.transport:
        cfg.network.transport = args.transport
    if args.allow_movement:
        cfg.safety.allow_movement = True

    system = build_system(cfg)
    stop = EmergencyStop()
    system.loop.emergency_stop = stop

    def _handler(_signum, _frame):
        stop.trigger("sigint")

    signal.signal(signal.SIGINT, _handler)

    print(f"ai_vision run: decoder={system.decoder.name} "
          f"transport={cfg.network.transport} camera={cfg.observation.source} "
          f"movement={'ON' if cfg.safety.allow_movement else 'off'}")

    def on_step(outcome):
        print(f"  [{outcome.step:03d}] {outcome.decision_action} "
              f"conf={outcome.decision_confidence} notes={outcome.notes}")

    try:
        summary = system.run(max_steps=args.steps, on_step=on_step)
    finally:
        system.close()

    print(f"\nsteps={summary['steps']} stop_reason={summary['stop_reason']}")
    print(f"parking={summary.get('last_parking')}")
    if args.json:
        print(json.dumps(summary, indent=2))
    return 0 if (summary.get("last_parking") or {}).get("success") else 1


if __name__ == "__main__":
    raise SystemExit(main())
