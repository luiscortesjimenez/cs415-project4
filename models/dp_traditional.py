def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)
    W = capacity

    # F[i][j] = optimal value for first i items w/ capacity j
    # Row 0 and column 0 start at 0
    F: list[list[int]] = [[0] * (W + 1) for _ in range(n + 1)]

    total_ops = 0

    # Fill the table bottom up
    for i in range(1, n + 1):
        # item i maps to index i-1 in the 0 indexed arrays
        w_i = weights[i - 1]
        v_i = values[i - 1]

        for j in range(1, W + 1):
            total_ops += 1  # Comparing j to the current item's weight counts as one op
            if j < w_i:
                F[i][j] = F[i - 1][j]
                total_ops += 1  # Assigning F[i][j] counts as one op
            else:
                without_item = F[i - 1][j]
                with_item = v_i + F[i - 1][j - w_i]
                total_ops += 1  # The addition for with_item counts as one op
                total_ops += 1  # The max comparison between the two choices counts as one op
                F[i][j] = with_item if with_item > without_item else without_item
                total_ops += 1  # Assigning F[i][j] counts as one op

    optimal_value = F[n][W]

    # Walk back thru the table from (n, W) to recover the subset
    subset: list[int] = []
    i, j = n, W
    while i > 0 and j > 0:
        total_ops += 1  # Comparing F[i][j] to F[i-1][j] counts as one op
        if F[i][j] != F[i - 1][j]:
            subset.append(i)  # Item i is included in the optimal subset
            j -= weights[i - 1]
        i -= 1

    return optimal_value, subset, total_ops
