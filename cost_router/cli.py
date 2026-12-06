"""CLI entry point for Self-Hosted Open-Model Coding Cost Router."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .gateway import create_server
from .router import CodingCostRouter


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="BYOM Coding Cost Router CLI & HTTP Gateway")
    sub = parser.add_subparsers(dest="command")

    route_p = sub.add_parser("route", help="Classify and route a single coding prompt")
    route_p.add_argument("prompt", type=str, help="Coding prompt text")
    route_p.add_argument("--files", type=int, default=0, help="Number of files in context")
    route_p.add_argument("--out-tokens", type=int, default=400, help="Expected output tokens")

    serve_p = sub.add_parser("serve", help="Start HTTP routing gateway")
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8080)

    args = parser.parse_args(argv)

    if args.command == "serve":
        server, _ = create_server(host=args.host, port=args.port)
        print(f"Coding Cost Router listening on http://{args.host}:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
        return 0

    router = CodingCostRouter()
    prompt = getattr(args, "prompt", None) or "Write docstrings and unit tests for utils.py"
    decision = router.route(
        prompt=prompt,
        expected_output_tokens=getattr(args, "out_tokens", 400),
        file_count=getattr(args, "files", 0),
    )
    print(json.dumps({"decision": decision.to_dict(), "ledger": router.ledger.summary()}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
