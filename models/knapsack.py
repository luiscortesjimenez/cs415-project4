import os


def _format_prefix(prefix: int) -> str:
    # Per instructions: prefix 10 should read p10*.txt not p010*.txt
    # So we zero-pad to width 2 when prefix < 10 and leave as-is otherwise
    if prefix < 10:
        return f"p0{prefix}"
    return f"p{prefix}"


def load_instance(prefix: int, data_dir: str) -> tuple[int, list[int], list[int]]:
    file_prefix = _format_prefix(prefix)

    capacity_path = os.path.join(data_dir, f"{file_prefix}_c.txt")
    values_path = os.path.join(data_dir, f"{file_prefix}_v.txt")
    weights_path = os.path.join(data_dir, f"{file_prefix}_w.txt")

    with open(capacity_path) as f:
        capacity = int(f.read().strip())

    with open(values_path) as f:
        values = [int(tok) for tok in f.read().split()]

    with open(weights_path) as f:
        weights = [int(tok) for tok in f.read().split()]

    if len(values) != len(weights):
        raise ValueError(
            f"Values ({len(values)}) and weights ({len(weights)}) counts do not match"
        )

    return capacity, values, weights


def format_subset(items: list[int]) -> str:
    sorted_items = sorted(items)
    return "{" + ", ".join(str(i) for i in sorted_items) + "}"
