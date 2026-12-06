"""Lightweight stdlib HTTP gateway for BYOM coding prompt routing."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Tuple, Type

from .router import CodingCostRouter


def make_handler(router: CodingCostRouter) -> Type[BaseHTTPRequestHandler]:
    class RouterRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send_json(200, {"status": "ok"})
            elif self.path == "/metrics":
                self._send_json(200, router.ledger.summary())
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/v1/route":
                self._send_json(404, {"error": "not_found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            prompt = str(data.get("prompt", ""))
            if not prompt.strip():
                self._send_json(400, {"error": "prompt is required"})
                return
            decision = router.route(
                prompt=prompt,
                expected_output_tokens=int(data.get("expected_output_tokens", 400)),
                file_count=int(data.get("file_count", 0)),
                force_tier=data.get("force_tier"),
            )
            self._send_json(200, decision.to_dict())

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    return RouterRequestHandler


def create_server(host: str = "127.0.0.1", port: int = 8080, router: CodingCostRouter | None = None) -> Tuple[HTTPServer, CodingCostRouter]:
    active_router = router or CodingCostRouter()
    server = HTTPServer((host, port), make_handler(active_router))
    return server, active_router
