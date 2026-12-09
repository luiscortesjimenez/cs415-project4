import sys


def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)
    W = capacity

    # Bump the recursion limit just in case
    sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))

    # F starts at -1 everywhere w/ row 0 and column 0 set to 0 per the textbook
    F: list[list[int]] = [[-1] * (W + 1) for _ in range(n + 1)]
    for j in range(W + 1):
        F[0][j] = 0
    for i in range(n + 1):
        F[i][0] = 0

    total_ops = 0

    def mf_knapsack(i: int, j: int) -> int:
        nonlocal total_ops

        total_ops += 1  # Checking the memo entry F[i][j] < 0 counts as one op
        if F[i][j] < 0:
            w_i = weights[i - 1]
            v_i = values[i - 1]

            total_ops += 1  # Comparing j to the current item's weight counts as one op
            if j < w_i:
                value = mf_knapsack(i - 1, j)
            else:
                without_item = mf_knapsack(i - 1, j)
                with_item = v_i + mf_knapsack(i - 1, j - w_i)
                total_ops += 1  # The addition for with_item counts as one op
                total_ops += 1  # The max comparison between the two choices counts as one op
                value = with_item if with_item > without_item else without_item

            F[i][j] = value
            total_ops += 1  # Assigning F[i][j] counts as one op

        return F[i][j]

    optimal_value = mf_knapsack(n, W)

    # Walk back from (n, W) to recover the subset. Any cells we haven't filled
    # yet get filled now thru the same recursion
    subset: list[int] = []
    i, j = n, W
    while i > 0 and j > 0:
        above = mf_knapsack(i - 1, j)
        current = F[i][j]  # Already filled by the forward pass
        total_ops += 1  # Comparing F[i][j] to F[i-1][j] counts as one op
        if current != above:
            subset.append(i)  # Item i is included in the optimal subset
            j -= weights[i - 1]
        i -= 1

    return optimal_value, subset, total_ops
