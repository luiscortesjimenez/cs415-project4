import argparse
import os
import sys

from models import dp_traditional, dp_memory, dp_hash, greedy_sort, greedy_heap
from models.knapsack import load_instance, format_subset

DATA_DIR = "KnapsackTestData"

parser = argparse.ArgumentParser(
    description="Solve the 0/1 knapsack problem using five different approaches."
)
parser.add_argument(
    "prefix",
    type=int,
    help="Prefix of the test data file (e.g. 7 reads p07_c.txt, p07_v.txt, p07_w.txt; 10 reads p10_*.txt).",
)
parser.add_argument(
    "--k",
    type=int,
    default=None,
    help="Number of hash-table buckets for Task 1c. Defaults to max(n, (n*W)//10).",
)
parser.add_argument(
    "--hash",
    dest="hash_name",
    choices=["vanilla", "bit", "improved"],
    default="vanilla",
    help="Hash function for Task 1c. Default is the vanilla one described in the instructions.",
)

args = parser.parse_args()

try:
    capacity, values, weights = load_instance(args.prefix, DATA_DIR)
except FileNotFoundError as e:
    print(f"Error: could not find the test data for prefix {args.prefix}: {e}")
    sys.exit(1)

n = len(values)

def file_prefix(p: int) -> str:
    return f"p0{p}" if p < 10 else f"p{p}"

fp = file_prefix(args.prefix)
print(
    f"File containing the capacity, weights, and values are: "
    f"{fp}_c.txt, {fp}_w.txt, and {fp}_v.txt"
)
print()
print(f"Knapsack capacity = {capacity} Total number of items = {n}")
print()

# Task 1a
value_1a, subset_1a, ops_1a = dp_traditional.solve(capacity, values, weights)
print(f"(1a) Traditional Dynamic Programming Optimal value: {value_1a}")
print(f"(1a) Traditional Dynamic Programming Optimal subset: {format_subset(subset_1a)}")
print(f"(1a) Traditional Dynamic Programming Total Basic Ops: {ops_1a}")
print()

# Task 1b
value_1b, subset_1b, ops_1b = dp_memory.solve(capacity, values, weights)
print(f"(1b) Memory-function Dynamic Programming Optimal value: {value_1b}")
print(f"(1b) Memory-function Dynamic Programming Optimal subset: {format_subset(subset_1b)}")
print(f"(1b) Memory-function Dynamic Programming Total Basic Ops: {ops_1b}")
print()

# Task 1c
value_1c, subset_1c, ops_1c, space_1c = dp_hash.solve(
    capacity, values, weights, k=args.k, hash_name=args.hash_name
)
print(f"(1c) Space-efficient Dynamic Programming Optimal value: {value_1c}")
print(f"(1c) Space-efficient Dynamic Programming Optimal subset: {format_subset(subset_1c)}")
print(f"(1c) Space-efficient Dynamic Programming Total Basic Ops: {ops_1c}")
print(f"(1c) Space-efficient Dynamic Programming Space Taken: {space_1c}")
print()

# Task 2a
value_2a, subset_2a, ops_2a = greedy_sort.solve(capacity, values, weights)
print(f"(2a) Greedy Approach Optimal value: {value_2a}")
print(f"(2a) Greedy Approach Optimal subset: {format_subset(subset_2a)}")
print(f"(2a) Greedy Approach Total Basic Ops: {ops_2a}")
print()

# Task 2b
value_2b, subset_2b, ops_2b = greedy_heap.solve(capacity, values, weights)
print(f"(2b) Heap-based Greedy Approach Optimal value: {value_2b}")
print(f"(2b) Heap-based Greedy Approach Optimal subset: {format_subset(subset_2b)}")
print(f"(2b) Heap-based Greedy Approach Total Basic Ops: {ops_2b}")
