import json
from pathlib import Path
import unittest

from web.tools.generate_pools import make_pools
from web.web_adapter import MAX_TABLE_CELLS, solve_payload

ROOT = Path(__file__).resolve().parents[1]


def load_pools():
    source = (ROOT / "large-pools.js").read_text(encoding="utf-8")
    return json.loads(source.split("export const LARGE_RUNS = ", 1)[1].strip().removesuffix(";"))


class LargePoolTests(unittest.TestCase):
    def test_distinct_find_counts_and_reproducible_data(self):
        pools = load_pools()
        self.assertEqual(pools, make_pools())
        self.assertEqual([len(pool["items"]) for pool in pools], [50, 150, 300, 500])
        for pool in pools:
            with self.subTest(pool=pool["id"]):
                self.assertEqual(len({item["id"] for item in pool["items"]}), len(pool["items"]))
                self.assertEqual(len({item["name"] for item in pool["items"]}), len(pool["items"]))
                self.assertTrue(all(quantity == 1 for quantity in pool["quantities"].values()))
                self.assertGreater(sum(item["weight"] for item in pool["items"]), pool["budget"])
                self.assertIn("synthetic", pool["description"])

    def test_all_large_pools_run_through_original_python_solvers(self):
        for pool in load_pools():
            with self.subTest(pool=pool["id"]):
                items = [{**item, "quantity": pool["quantities"][item["id"]]} for item in pool["items"]]
                response = solve_payload({"budget": pool["budget"], "items": items})
                result = response["result"]
                self.assertEqual(response["backend"], "python")
                self.assertEqual(response["input"]["weightedCopies"], len(items))
                self.assertLessEqual((len(items) + 1) * (response["input"]["solverCapacity"] + 1), MAX_TABLE_CELLS)
                self.assertEqual(len(response["algorithms"]), 5)
                self.assertTrue(all(algorithm["called"] for algorithm in response["algorithms"]))
                self.assertEqual(len({algorithm["totalValue"] for algorithm in response["algorithms"] if algorithm["exact"]}), 1)
                self.assertLessEqual(result["totalWeight"], pool["budget"])
                self.assertGreater(result["totalValue"], 0)
                self.assertGreater(len(result["take"]), 0)
                self.assertGreater(len(result["leave"]), 0)
                self.assertTrue(all(count in (0, 1) for count in result["counts"].values()))


if __name__ == "__main__":
    unittest.main()
