"""Adapt browser loot to the existing integer 0/1 solvers; no new solver here."""
from decimal import Decimal, InvalidOperation
from functools import reduce
from math import gcd
from time import perf_counter

from models import dp_traditional, dp_memory, dp_hash, greedy_sort, greedy_heap

# Bound the full tables and recursive depth used by the original implementations.
MAX_ITEM_TYPES = 500
MAX_WEIGHTED_COPIES = 500
MAX_TABLE_CELLS = 1_000_000
SOLVERS = [
    ("dp_traditional", "Traditional DP", dp_traditional, True),
    ("dp_memory", "Memory-function DP", dp_memory, True),
    ("dp_hash", "Hash-table DP", dp_hash, True),
    ("greedy_sort", "Greedy merge-sort", greedy_sort, False),
    ("greedy_heap", "Greedy heap", greedy_heap, False),
]


class InputError(ValueError):
    """An invalid or oversized browser input."""


def weight_units(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise InputError(f"{label} must be a number.")
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number < 0 or number > 100_000:
            raise InputError(f"{label} must be between 0 and 100,000.")
        units = number * 100
        if units != units.to_integral_value():
            raise InputError(f"{label} supports at most two decimal places.")
        return int(units)
    except InvalidOperation as error:
        raise InputError(f"{label} must be a finite number.") from error


def whole_number(value, label, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise InputError(f"{label} must be a whole number between 0 and {maximum:,}.")
    return value


def solve_payload(payload):
    if not isinstance(payload, dict):
        raise InputError("Send an object containing items and budget.")
    capacity_units = weight_units(payload.get("budget"), "Weight budget")
    raw_items = payload.get("items")
    if not isinstance(raw_items, list) or len(raw_items) > MAX_ITEM_TYPES:
        raise InputError(f"Use at most {MAX_ITEM_TYPES} item types.")
    items, ids = [], set()
    for raw in raw_items:
        if not isinstance(raw, dict):
            raise InputError("Each item must be an object.")
        identity, name = raw.get("id"), raw.get("name")
        if not isinstance(identity, str) or not 1 <= len(identity) <= 100 or identity in ids:
            raise InputError("Each item needs a unique ID of up to 100 characters.")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
            raise InputError("Each item needs a name of up to 80 characters.")
        ids.add(identity)
        items.append({
            "id": identity, "name": name.strip(),
            "units": weight_units(raw.get("weight"), "Item weight"),
            "value": whole_number(raw.get("value"), "Gold value", 1_000_000_000),
            "quantity": whole_number(raw.get("quantity"), "Quantity", 999),
        })

    # The original functions require integer, positive weights. Multiplying by
    # 100 preserves decimal weights exactly; a GCD reduction keeps tables small.
    # All positive-value weightless items can be taken without an optimization.
    free_counts = {
        item["id"]: item["quantity"] if item["units"] == 0 and item["value"] > 0 else 0
        for item in items
    }
    bonus = sum(item["value"] * free_counts[item["id"]] for item in items)
    weighted = [item for item in items if item["units"] > 0 and item["quantity"] > 0]
    n = sum(item["quantity"] for item in weighted)
    if n > MAX_WEIGHTED_COPIES:
        raise InputError(f"Use at most {MAX_WEIGHTED_COPIES} weighted item copies in this web demo; reduce quantities.")
    divisor = reduce(gcd, (item["units"] for item in weighted), 0) or 1
    total_units = sum(item["units"] * item["quantity"] for item in weighted)
    capacity = min(capacity_units, total_units) // divisor
    if (n + 1) * (capacity + 1) > MAX_TABLE_CELLS:
        raise InputError("This input needs too large a Python DP table. Reduce the budget, quantities, or weight precision.")

    # Expand quantities into individual 0/1 items. Position k maps the solvers'
    # returned 1-based index k+1 back to its original browser row.
    copies = [item for item in weighted for _ in range(item["quantity"])]
    values = [item["value"] for item in copies]
    weights = [item["units"] // divisor for item in copies]
    reports, primary = [], None
    for identity, label, model, exact in SOLVERS:
        if n:
            started = perf_counter()
            # THIS calls the user's actual, unmodified models/*.py function.
            solved = model.solve(capacity, values, weights)
            elapsed = (perf_counter() - started) * 1000
            value, subset, operations = solved[:3]
            space = solved[3] if len(solved) == 4 else None
        else:
            value, subset, operations, elapsed, space = 0, [], 0, 0.0, None
        counts = dict(free_counts)
        if len(set(subset)) != len(subset) or any(type(index) is not int or not 1 <= index <= n for index in subset):
            raise RuntimeError(f"{identity} returned invalid item indices.")
        for index in subset:
            counts[copies[index - 1]["id"]] += 1
        selected_value = sum(item["value"] * counts[item["id"]] for item in items)
        selected_weight = sum(item["units"] * counts[item["id"]] for item in items)
        if selected_value != value + bonus or selected_weight > capacity_units:
            raise RuntimeError(f"{identity} returned an inconsistent result.")
        report = {
            "id": identity, "name": label, "module": f"models.{identity}.solve",
            "exact": exact, "totalValue": selected_value,
            "totalWeight": selected_weight / 100, "basicOps": operations,
            "elapsedMs": round(elapsed, 4), "subset": subset,
            "solverValue": value, "called": bool(n),
        }
        if space is not None:
            report["hashBuckets"] = space
        reports.append(report)
        if identity == "dp_traditional":
            take, leave = [], []
            for item in items:
                row = {"id": item["id"], "name": item["name"], "weight": item["units"] / 100, "value": item["value"]}
                chosen = counts[item["id"]]
                if chosen:
                    take.append({**row, "quantity": chosen})
                if chosen < item["quantity"]:
                    leave.append({**row, "quantity": item["quantity"] - chosen})
            primary = {
                "counts": counts, "take": take, "leave": leave,
                "totalValue": selected_value, "totalWeight": selected_weight / 100,
                "totalQuantity": sum(counts.values()),
                "remaining": (capacity_units - selected_weight) / 100,
            }
    if len({row["totalValue"] for row in reports if row["exact"]}) != 1:
        raise RuntimeError("The Python DP solvers disagree on the optimal value.")
    return {
        "backend": "python", "result": primary, "algorithms": reports,
        "input": {
            "weightScale": 100, "weightDivisor": divisor,
            "solverCapacity": capacity, "weightedCopies": n,
            "weightlessCopiesTaken": sum(free_counts.values()),
        },
    }
