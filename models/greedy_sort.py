def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)

    # Each item is a (ratio, original_index_1_based, value, weight) tuple
    items: list[tuple[float, int, int, int]] = []
    for idx in range(n):
        ratio = values[idx] / weights[idx]
        items.append((ratio, idx + 1, values[idx], weights[idx]))

    total_ops = 0

    def merge_sort(arr: list[tuple[float, int, int, int]]) -> list[tuple[float, int, int, int]]:
        nonlocal total_ops

        if len(arr) <= 1:
            return arr

        mid = len(arr) // 2
        left = merge_sort(arr[:mid])
        right = merge_sort(arr[mid:])

        merged: list[tuple[float, int, int, int]] = []
        i = j = 0
        while i < len(left) and j < len(right):
            total_ops += 1  # Comparing the ratios of two items counts as one operation
            # Sort in decreasing order of ratio so the greedy scan can walk left-to-right
            if left[i][0] >= right[j][0]:
                merged.append(left[i])
                total_ops += 1  # Writing to the merged array counts as one operation
                i += 1
            else:
                merged.append(right[j])
                total_ops += 1  # Writing to the merged array counts as one operation
                j += 1

        while i < len(left):
            merged.append(left[i])
            total_ops += 1  # Writing to the merged array counts as one operation
            i += 1
        while j < len(right):
            merged.append(right[j])
            total_ops += 1  # Writing to the merged array counts as one operation
            j += 1

        return merged

    sorted_items = merge_sort(items)

    # Greedy scan: take items in decreasing ratio until the next one would overflow
    best_value = 0
    remaining_capacity = capacity
    subset: list[int] = []

    for _, original_index, value, weight in sorted_items:
        total_ops += 1  # Comparing weight to remaining capacity counts as one operation
        if weight > remaining_capacity:
            break  # Per instructions: stop at the first item that would overflow
        subset.append(original_index)
        best_value += value
        remaining_capacity -= weight
        total_ops += 1  # Updating the running total value counts as one operation

    return best_value, subset, total_ops
