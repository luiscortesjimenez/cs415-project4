def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)
    W = capacity

    # F[i][j] = optimal value considering the first i items with capacity j
    # Row 0 and column 0 are initialized to 0 (base case: no items or no capacity -> value 0)
    F: list[list[int]] = [[0] * (W + 1) for _ in range(n + 1)]

    total_ops = 0

    # Fill the table bottom-up
    for i in range(1, n + 1):
        # values and weights are 0-indexed in Python; item i corresponds to index i-1
        w_i = weights[i - 1]
        v_i = values[i - 1]

        for j in range(1, W + 1):
            total_ops += 1  # Comparing j to the current item's weight is one operation
            if j < w_i:
                F[i][j] = F[i - 1][j]
                total_ops += 1  # Assignment of F[i][j] counts as one operation
            else:
                without_item = F[i - 1][j]
                with_item = v_i + F[i - 1][j - w_i]
                total_ops += 1  # The addition for "with_item" counts as one operation
                total_ops += 1  # The max comparison between the two choices counts as one operation
                F[i][j] = with_item if with_item > without_item else without_item
                total_ops += 1  # Assignment of F[i][j] counts as one operation

    optimal_value = F[n][W]

    # Recover the subset by walking back through the table from (n, W)
    subset: list[int] = []
    i, j = n, W
    while i > 0 and j > 0:
        total_ops += 1  # Comparing F[i][j] to F[i-1][j] counts as one operation
        if F[i][j] != F[i - 1][j]:
            subset.append(i)  # Item i (1-indexed) is included in the optimal subset
            j -= weights[i - 1]
        i -= 1

    return optimal_value, subset, total_ops
