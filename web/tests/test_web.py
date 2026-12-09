import contextlib
from decimal import Decimal
import itertools
import json
import random
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import HTTPServer

from models.knapsack import load_instance
from web.server import Handler, PROJECT_ROOT
from web.web_adapter import InputError, SOLVERS, solve_payload


def item(identity, weight, value, quantity=1):
    return {"id": identity, "name": identity, "weight": weight, "value": value, "quantity": quantity}


TRAP = {"budget": 40, "items": [item("shield", 12, 60), item("sword", 10, 45), item("armor", 30, 125)]}


class AdapterTests(unittest.TestCase):
    def test_calls_all_five_original_python_functions(self):
        with contextlib.ExitStack() as stack:
            spies = [stack.enter_context(patch.object(model, "solve", wraps=model.solve)) for _, _, model, _ in SOLVERS]
            response = solve_payload(TRAP)
            for spy in spies:
                spy.assert_called_once()
                capacity, values, weights = spy.call_args.args
                self.assertEqual(capacity, 20)
                self.assertEqual(values, [60, 45, 125])
                self.assertEqual(weights, [6, 5, 15])
        self.assertEqual(response["backend"], "python")
        self.assertEqual(response["result"]["totalValue"], 170)
        self.assertEqual([row["totalValue"] for row in response["algorithms"]], [170, 170, 170, 105, 105])
        self.assertTrue(all(row["called"] for row in response["algorithms"]))
        self.assertEqual(response["result"]["counts"], {"shield": 0, "sword": 1, "armor": 1})

    def test_original_p00_dataset_and_operation_counts(self):
        capacity, values, weights = load_instance(0, str(PROJECT_ROOT / "KnapsackTestData"))
        response = solve_payload({"budget": capacity, "items": [item(str(i), w, v) for i, (w, v) in enumerate(zip(weights, values))]})
        self.assertEqual([r["totalValue"] for r in response["algorithms"]], [37, 37, 37, 25, 25])
        self.assertEqual([r["basicOps"] for r in response["algorithms"]], [76, 72, 112, 18, 28])

    def test_all_four_frontend_sample_outcomes(self):
        fixtures = [
            (30, [item("armor", 30, 125), item("hide", 5, 50), item("shield", 12, 60), item("sword", 10, 45)], 155, 27),
            (40, TRAP["items"], 170, 40),
            (7.5, [item("ingot", 1, 30, 8), item("bent", 2, 15, 4), item("solid", 25, 25), item("magicka", .5, 20, 3), item("healing", .5, 17, 4), item("gem", .1, 10, 2)], 251, 7.2),
            (25, [item("sword", 9, 25), item("hide", 5, 50), item("healing", .5, 17, 2), item("garnet", .1, 100), item("ore", 1, 2, 3)], 215, 18.1),
        ]
        for budget, items, value, weight in fixtures:
            with self.subTest(budget=budget):
                response = solve_payload({"budget": budget, "items": items})
                self.assertEqual(response["result"]["totalValue"], value)
                self.assertEqual(response["result"]["totalWeight"], weight)

    def test_fractional_weights_and_individual_quantity_mapping(self):
        response = solve_payload({"budget": .35, "items": [item("ring", .25, 90, 2), item("gem", .1, 40)]})
        result = response["result"]
        self.assertEqual(result["totalValue"], 130)
        self.assertEqual(result["counts"], {"ring": 1, "gem": 1})
        self.assertEqual(result["remaining"], 0)
        self.assertEqual(response["input"]["weightedCopies"], 3)

    def test_weightless_items_with_zero_capacity(self):
        response = solve_payload({"budget": 0, "items": [item("gold", 0, 1, 999), item("worthless", 0, 0, 2), item("sword", 9, 25)]})
        self.assertEqual(response["result"]["counts"], {"gold": 999, "worthless": 0, "sword": 0})
        self.assertTrue(all(row["totalValue"] == 999 for row in response["algorithms"]))
        self.assertEqual(response["result"]["totalWeight"], 0)

    def test_empty_and_only_weightless_inputs_need_no_model_call(self):
        for items, expected in [([], 0), ([item("gold", 0, 1, 20)], 20)]:
            response = solve_payload({"budget": 50, "items": items})
            self.assertEqual(response["result"]["totalValue"], expected)
            self.assertTrue(all(not row["called"] for row in response["algorithms"]))

    def test_nonfitting_item_preserves_original_greedy_stop_rule(self):
        response = solve_payload({"budget": 5, "items": [item("heavy", 6, 100), item("small", 1, 1)]})
        self.assertEqual([row["totalValue"] for row in response["algorithms"]], [1, 1, 1, 0, 0])

    def test_invalid_numeric_inputs(self):
        for budget in [-1, True, "5", float("nan"), float("inf"), .001, 100001, None]:
            with self.subTest(budget=budget), self.assertRaises(InputError):
                solve_payload({"budget": budget, "items": []})
        for key, invalid in [("quantity", -1), ("quantity", 1.5), ("quantity", 1000), ("quantity", True), ("value", -1), ("value", .5), ("weight", -.1), ("weight", .001)]:
            bad = item("x", 1, 1); bad[key] = invalid
            with self.subTest(key=key, invalid=invalid), self.assertRaises(InputError):
                solve_payload({"budget": 10, "items": [bad]})
        with self.assertRaises(InputError):
            solve_payload({"budget": 10, "items": [item("same", 1, 1), item("same", 2, 2)]})

    def test_resource_guards(self):
        with self.assertRaisesRegex(InputError, "500 weighted"):
            solve_payload({"budget": 20, "items": [item("x", 1, 1, 501)]})
        with self.assertRaisesRegex(InputError, "too large"):
            solve_payload({"budget": 100000, "items": [item("a", 100.01, 1, 100), item("b", 100.03, 1, 100)]})

    def test_agrees_with_brute_force_on_80_small_bounded_inputs(self):
        rng = random.Random(415)
        for case in range(80):
            entries = [item(str(i), Decimal(rng.randrange(0, 21)) / 100, rng.randrange(0, 30), rng.randrange(0, 3)) for i in range(5)]
            capacity = rng.randrange(0, 41)
            best = 0
            for counts in itertools.product(*(range(entry["quantity"] + 1) for entry in entries)):
                weight = sum(int(entry["weight"] * 100) * count for entry, count in zip(entries, counts))
                if weight <= capacity:
                    best = max(best, sum(entry["value"] * count for entry, count in zip(entries, counts)))
            response = solve_payload({"budget": Decimal(capacity) / 100, "items": entries})
            with self.subTest(case=case):
                self.assertEqual(response["result"]["totalValue"], best)
                self.assertLessEqual(response["result"]["totalWeight"], capacity / 100)


class QuietHandler(Handler):
    def log_message(self, *_):
        pass


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def test_home_serves_python_frontend(self):
        with urlopen(self.base) as response:
            html = response.read().decode()
        self.assertIn("Dungeon Pal", html)
        self.assertIn("fetch('/api/solve'", html)
        self.assertNotIn("solveKnapsack", html)
        self.assertNotIn("new Worker", html)

    def test_real_http_solve_uses_python_models(self):
        request = Request(self.base + "/api/solve", data=json.dumps(TRAP).encode(), headers={"Content-Type": "application/json"})
        with urlopen(request) as response:
            result = json.load(response)
        self.assertEqual(result["backend"], "python")
        self.assertEqual(result["result"]["totalValue"], 170)
        self.assertEqual(result["algorithms"][0]["module"], "models.dp_traditional.solve")
        self.assertEqual(result["algorithms"][3]["totalValue"], 105)

    def test_bad_inputs_and_unknown_routes(self):
        for body in [b'{broken', b'{"items":[],"budget":-1}']:
            request = Request(self.base + "/api/solve", data=body, headers={"Content-Type": "application/json"})
            with self.assertRaises(HTTPError) as caught:
                urlopen(request)
            self.assertEqual(caught.exception.code, 400)
            self.assertIn("error", json.load(caught.exception))
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/models/dp_traditional.py")
        self.assertEqual(caught.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
