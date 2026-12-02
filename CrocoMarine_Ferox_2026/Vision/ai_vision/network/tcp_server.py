"""Optional JSON-over-TCP command ingress.

For deployments where the AI/GPU computer is not on the ROS2 DDS network, it can
send :class:`~ai_vision.control.command.AutonomousCommand` JSON to this server,
which re-validates it with the independent safety supervisor before forwarding it
to a sink.

Safety default: unless a trusted :class:`SafetyContext` is supplied (fresh state
age, valid depth, confidence), the supervisor rejects movement and raises a
safe-stop. A remote command is never trusted on its own.
"""

from __future__ import annotations

import json
import socketserver
import threading
import time
from typing import Any, Callable, Dict, Optional, Tuple

from ..config.settings import AppConfig
from ..control.command import AutonomousCommand, CommandError, validate_schema
from ..safety import SafetyContext, SafetySupervisor
from ..control.adapter import FAILED, REJECTED, SENT

_MAX_LINE = 65536


def decode_and_validate(cfg: AppConfig, supervisor: SafetySupervisor, raw: Any,
                        context: Optional[SafetyContext] = None
                        ) -> Tuple[Optional[AutonomousCommand], Dict[str, Any]]:
    """Decode + schema-check + supervisor-check one inbound command.

    Returns ``(command_or_None, result_dict)``. ``result_dict`` always contains
    ``accepted`` and ``reasons``; it never raises for malformed input.
    """
    try:
        command = AutonomousCommand.decode(raw)
        validate_schema(command)
    except CommandError as exc:
        return None, {"accepted": False, "reasons": [f"invalid: {exc}"], "phase": REJECTED}

    if context is None:
        context = SafetyContext(
            now_mono=time.monotonic(),
            manual_override=False,
            link_ok=True,
            state_age_ms=None,       # unknown -> supervisor forces a safe stop
            depth_valid=False,
            confidence=0.0,
        )
    decision = supervisor.evaluate(command, context)
    return command, {
        "accepted": decision.accepted,
        "reasons": decision.reasons,
        "safe_stop": decision.safe_stop,
    }


class _Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        line = self.rfile.readline(_MAX_LINE)
        if not line:
            return
        server: "CommandTcpServer" = self.server  # type: ignore[assignment]
        try:
            raw = json.loads(line.decode("utf-8", "replace"))
        except json.JSONDecodeError as exc:
            reply = {"accepted": False, "reasons": [f"invalid JSON: {exc}"], "phase": REJECTED}
            self.wfile.write((json.dumps(reply) + "\n").encode("utf-8"))
            return

        context = server.context_provider() if server.context_provider else None
        command, result = decode_and_validate(server.cfg, server.supervisor, raw, context)
        if result.get("accepted") and command is not None:
            detail = server.sink.send(command)
            result["phase"] = detail.get("phase", SENT)
            result["detail"] = detail.get("detail", "")
        else:
            result.setdefault("phase", REJECTED)
        self.wfile.write((json.dumps(result) + "\n").encode("utf-8"))


class CommandTcpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, cfg: AppConfig, sink: Any, supervisor: SafetySupervisor,
                 host: Optional[str] = None, port: Optional[int] = None,
                 context_provider: Optional[Callable[[], SafetyContext]] = None):
        self.cfg = cfg
        self.sink = sink
        self.supervisor = supervisor
        self.context_provider = context_provider
        host = host or cfg.network.tcp_host
        port = cfg.network.tcp_port if port is None else port
        super().__init__((host, port), _Handler)
        self._thread: Optional[threading.Thread] = None

    def start(self) -> "CommandTcpServer":
        self._thread = threading.Thread(target=self.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self.shutdown()
        self.server_close()

    @property
    def address(self) -> Tuple[str, int]:
        return self.server_address  # type: ignore[return-value]


__all__ = ["CommandTcpServer", "decode_and_validate"]
