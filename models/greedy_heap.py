class MaxHeap:
    """Array-backed max-heap keyed on value/weight ratio.

    Each entry is a (ratio, original_index_1_based, value, weight) tuple.
    """

    def __init__(self) -> None:
        self.data: list[tuple[float, int, int, int]] = []
        self.ops = 0

    def _sift_down(self, i: int) -> None:
        n = len(self.data)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            largest = i

            if left < n:
                self.ops += 1  # Comparing the left child's ratio with the current node's counts as one operation
                if self.data[left][0] > self.data[largest][0]:
                    largest = left
            if right < n:
                self.ops += 1  # Comparing the right child's ratio with the current largest's counts as one operation
                if self.data[right][0] > self.data[largest][0]:
                    largest = right

            if largest == i:
                break

            # Swap counts as two writes (one for each endpoint of the swap)
            self.data[i], self.data[largest] = self.data[largest], self.data[i]
            self.ops += 2
            i = largest

    def build(self, items: list[tuple[float, int, int, int]]) -> None:
        """Bottom-up Theta(n) heap construction."""
        self.data = list(items)
        self.ops += len(items)  # Copying each item into the heap array counts as one operation per item
        for i in range(len(self.data) // 2 - 1, -1, -1):
            self._sift_down(i)

    def is_empty(self) -> bool:
        return len(self.data) == 0

    def peek(self) -> tuple[float, int, int, int]:
        return self.data[0]

    def delete_max(self) -> tuple[float, int, int, int]:
        top = self.data[0]
        last = self.data.pop()
        self.ops += 1  # Removing the last element counts as one operation
        if self.data:
            self.data[0] = last
            self.ops += 1  # Moving the last element to the root counts as one operation
            self._sift_down(0)
        return top


def solve(capacity: int, values: list[int], weights: list[int]) -> tuple[int, list[int], int]:
    n = len(values)

    items: list[tuple[float, int, int, int]] = []
    for idx in range(n):
        ratio = values[idx] / weights[idx]
        items.append((ratio, idx + 1, values[idx], weights[idx]))

    heap = MaxHeap()
    heap.build(items)

    total_ops = 0
    best_value = 0
    remaining_capacity = capacity
    subset: list[int] = []

    while not heap.is_empty():
        _, original_index, value, weight = heap.delete_max()
        total_ops += 1  # Comparing the popped item's weight to remaining capacity counts as one operation
        if weight > remaining_capacity:
            break  # Per instructions: stop at the first item that would overflow
        subset.append(original_index)
        best_value += value
        remaining_capacity -= weight
        total_ops += 1  # Updating the running total value counts as one operation

    total_ops += heap.ops
    return best_value, subset, total_ops
