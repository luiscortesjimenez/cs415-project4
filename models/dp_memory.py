import sys


def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)
    W = capacity

    # Defensively raise the recursion limit; recursion depth is bounded by n
    sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))

    # F[i][j] initialized to -1 everywhere, with row 0 and column 0 set to 0 as per the textbook
    F: list[list[int]] = [[-1] * (W + 1) for _ in range(n + 1)]
    for j in range(W + 1):
        F[0][j] = 0
    for i in range(n + 1):
        F[i][0] = 0

    total_ops = 0

    def mf_knapsack(i: int, j: int) -> int:
        nonlocal total_ops

        total_ops += 1  # Checking the memo entry F[i][j] < 0 counts as one operation
        if F[i][j] < 0:
            w_i = weights[i - 1]
            v_i = values[i - 1]

            total_ops += 1  # Comparing j to the current item's weight counts as one operation
            if j < w_i:
                value = mf_knapsack(i - 1, j)
            else:
                without_item = mf_knapsack(i - 1, j)
                with_item = v_i + mf_knapsack(i - 1, j - w_i)
                total_ops += 1  # The addition for "with_item" counts as one operation
                total_ops += 1  # The max comparison between the two choices counts as one operation
                value = with_item if with_item > without_item else without_item

            F[i][j] = value
            total_ops += 1  # Assigning F[i][j] counts as one operation

        return F[i][j]

    optimal_value = mf_knapsack(n, W)

    # Recover the subset by walking back from (n, W). Any cells we haven't filled
    # yet get filled now via the same recursion, and those recursive ops are
    # counted as part of the subset-recovery cost
    subset: list[int] = []
    i, j = n, W
    while i > 0 and j > 0:
        above = mf_knapsack(i - 1, j)
        current = F[i][j]  # Already computed by the forward pass
        total_ops += 1  # Comparing F[i][j] to F[i-1][j] counts as one operation
        if current != above:
            subset.append(i)  # Item i (1-indexed) is included in the optimal subset
            j -= weights[i - 1]
        i -= 1

    return optimal_value, subset, total_ops
