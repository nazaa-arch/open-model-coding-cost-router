import json
import threading
import unittest
from urllib import request

from cost_router import CodingCostRouter, classify_prompt
from cost_router.gateway import create_server


class TestCodingCostRouter(unittest.TestCase):
    def test_routine_prompt_routes_to_open_small(self) -> None:
        res = classify_prompt("Write unit test and docstring for helper.py boilerplate")
        self.assertEqual(res.recommended_tier, "open_small")
        self.assertIn("unit test", res.matched_routine_signals)

    def test_complex_prompt_routes_to_frontier(self) -> None:
        prompt = (
            "Design a zero-trust distributed architecture to fix a concurrency race condition "
            "and security vulnerability across auth.py, worker.py, and queue.py"
        )
        res = classify_prompt(prompt)
        self.assertEqual(res.recommended_tier, "frontier")
        self.assertGreaterEqual(res.file_reference_count, 3)

    def test_medium_prompt_routes_to_open_medium(self) -> None:
        res = classify_prompt("Refactor the payment service in billing.py and invoice.py")
        self.assertEqual(res.recommended_tier, "open_medium")

    def test_cost_ledger_tracks_savings(self) -> None:
        router = CodingCostRouter()
        d1 = router.route("Generate docstring for math_utils.py", expected_output_tokens=500)
        d2 = router.route("Add CRUD boilerplate and regex validation", expected_output_tokens=500)
        d3 = router.route(
            "Audit cryptography vulnerability and deadlock in distributed architecture",
            expected_output_tokens=1000,
        )
        self.assertEqual(d1.tier, "open_small")
        self.assertEqual(d2.tier, "open_small")
        self.assertEqual(d3.tier, "frontier")

        summary = router.ledger.summary()
        self.assertEqual(summary["total_requests"], 3)
        self.assertGreater(summary["total_saved_usd"], 0.0)
        self.assertGreater(summary["savings_pct"], 25.0)

    def test_force_tier_override(self) -> None:
        router = CodingCostRouter()
        d = router.route("Write a simple docstring", force_tier="frontier")
        self.assertEqual(d.tier, "frontier")
        self.assertEqual(d.saved_usd, 0.0)

    def test_http_gateway_route_and_metrics(self) -> None:
        server, _ = create_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            req = request.Request(
                f"http://127.0.0.1:{port}/v1/route",
                data=json.dumps({"prompt": "Add unit test and docstring for app.py", "expected_output_tokens": 600}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["tier"], "open_small")
                self.assertGreater(payload["saved_usd"], 0.0)

            with request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=5) as resp:
                metrics = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(metrics["total_requests"], 1)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
