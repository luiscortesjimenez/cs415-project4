import math
import sys


class HashTable:
    """Open hash table with separate chaining.

    Each bucket is a list of ((i, j), value) tuples. Every inspection of a
    bucket entry counts as one basic operation (chain-traversal cost).
    """

    def __init__(self, k: int, hash_fn) -> None:
        self.k = k
        self.hash_fn = hash_fn
        self.buckets: list[list[tuple[tuple[int, int], int]]] = [[] for _ in range(k)]
        self.ops = 0
        self.entries = 0

    def get(self, i: int, j: int):
        bucket_index = self.hash_fn(i, j, self.k)
        bucket = self.buckets[bucket_index]

        for key, value in bucket:
            self.ops += 1  # Inspecting a chain entry counts as one operation
            if key == (i, j):
                return value

        return None  # Not found; caller treats this the same as F[i][j] < 0

    def put(self, i: int, j: int, value: int) -> None:
        bucket_index = self.hash_fn(i, j, self.k)
        bucket = self.buckets[bucket_index]

        # Walk the chain in case the key already exists (update-in-place semantics)
        for idx in range(len(bucket)):
            self.ops += 1  # Inspecting a chain entry counts as one operation
            if bucket[idx][0] == (i, j):
                bucket[idx] = ((i, j), value)
                return

        bucket.append(((i, j), value))
        self.ops += 1  # Appending to the chain counts as one operation
        self.entries += 1


def make_vanilla_hash(W: int, n: int):
    """h(i, j) = ((i - 1) * W + j) mod k."""

    def _hash(i: int, j: int, k: int) -> int:
        return ((i - 1) * W + j) % k

    return _hash


def make_bit_concat_hash(W: int, n: int):
    """Hash function that concatenates binary representations.

    b_n = ceil(log2(n + 1)), b_w = ceil(log2(W + 1))
    r_ij = 1 followed by (i padded to b_n bits) followed by (j padded to b_w bits)
    h(i, j) = r_ij mod k
    """
    b_n = max(1, math.ceil(math.log2(n + 1)))
    b_w = max(1, math.ceil(math.log2(W + 1)))

    leading_one = 1 << (b_n + b_w)
    i_shift = b_w

    def _hash(i: int, j: int, k: int) -> int:
        r_ij = leading_one | (i << i_shift) | j
        return r_ij % k

    return _hash


def default_k(n: int, W: int) -> int:
    """Default bucket count: scale with input, kept significantly smaller than nW."""
    return max(n, (n * W) // 10)


def solve(
    capacity: int,
    values: list[int],
    weights: list[int],
    k: int | None = None,
    hash_name: str = "vanilla",
) -> tuple[int, list[int], int, int]:
    n = len(values)
    W = capacity

    sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))

    if k is None:
        k = default_k(n, W)

    if hash_name == "vanilla":
        hash_fn = make_vanilla_hash(W, n)
    elif hash_name == "bit":
        hash_fn = make_bit_concat_hash(W, n)
    else:
        raise ValueError(f"Unknown hash function: {hash_name}")

    table = HashTable(k, hash_fn)

    # Op counter outside the hash-table bookkeeping (recursion decisions, comparisons)
    algo_ops = 0

    def mf_knapsack(i: int, j: int) -> int:
        nonlocal algo_ops

        # Base cases: i == 0 or j == 0 -> value 0 (equivalent to the textbook's
        # row-0 / column-0 initialization, but without storing those cells in the
        # table to preserve the space advantage of this approach)
        if i == 0 or j == 0:
            return 0

        cached = table.get(i, j)
        algo_ops += 1  # Checking whether F[i, j] is in the memo counts as one operation
        if cached is not None:
            return cached

        w_i = weights[i - 1]
        v_i = values[i - 1]

        algo_ops += 1  # Comparing j to the current item's weight counts as one operation
        if j < w_i:
            value = mf_knapsack(i - 1, j)
        else:
            without_item = mf_knapsack(i - 1, j)
            with_item = v_i + mf_knapsack(i - 1, j - w_i)
            algo_ops += 1  # The addition for "with_item" counts as one operation
            algo_ops += 1  # The max comparison between the two choices counts as one operation
            value = with_item if with_item > without_item else without_item

        table.put(i, j, value)
        algo_ops += 1  # Assigning F[i, j] (via the put call) counts as one operation
        return value

    optimal_value = mf_knapsack(n, W)

    # Recover the subset by walking back from (n, W). Any cells that aren't in
    # the memo yet get filled through the same recursion, and those ops are
    # counted as part of the subset-recovery cost
    subset: list[int] = []
    i, j = n, W
    while i > 0 and j > 0:
        above = mf_knapsack(i - 1, j)
        current = mf_knapsack(i, j)
        algo_ops += 1  # Comparing F[i, j] to F[i-1, j] counts as one operation
        if current != above:
            subset.append(i)  # Item i (1-indexed) is included in the optimal subset
            j -= weights[i - 1]
        i -= 1

    total_ops = algo_ops + table.ops
    space_taken = k  # Number of hash-table buckets allocated

    return optimal_value, subset, total_ops, space_taken
