"""Create reproducible fictional dungeon pools for the web app, not a benchmark.

Each row is a distinct generated find (quantity 1). Names draw on the starter
catalog, but weights and values are SYNTHETIC variants, not Skyrim loot data.
"""
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = [
    ("Iron Sword", 9, 25), ("Steel Sword", 10, 45),
    ("Iron Dagger", 2, 10), ("Ancient Nord Sword", 12, 13),
    ("Ancient Nord Bow", 12, 45), ("Iron Armor", 30, 125),
    ("Hide Armor", 5, 50), ("Iron Shield", 12, 60),
    ("Iron Ore", 1, 2), ("Iron Ingot", 1, 7),
    ("Mammoth Tusk", 5, 150), ("Dwarven Metal Ingot", 1, 30),
    ("Bent Dwemer Scrap Metal", 2, 15), ("Solid Dwemer Metal", 25, 25),
    ("Dwemer Cog", 10, 5), ("Potion of Healing", .5, 17),
]
CONFIGS = [
    ("large-barrow", "Bleak Falls Barrow — 50-item pool", 50, 70, 415050),
    ("large-mzulft", "Mzulft — 150-item pool", 150, 140, 415150),
    ("large-blackreach", "Blackreach — 300-item pool", 300, 220, 415300),
    ("large-labyrinthian", "Labyrinthian — 500-item pool", 500, 300, 415500),
]


def make_pools():
    pools = []
    for identity, name, count, budget, seed in CONFIGS:
        rng = random.Random(seed)
        items = []
        for index in range(count):
            label, weight, value = TEMPLATES[rng.randrange(len(TEMPLATES))]
            # Quarter-weight increments keep the largest pool within the existing
            # Python table limit, while distinct values create competing choices.
            quarters = max(1, round(weight * 4) + rng.randrange(-3, 6))
            items.append({
                "id": f"{identity}-{index + 1:03d}",
                "name": f"{label} — find {index + 1:03d}",
                "weight": quarters / 4,
                "value": max(1, round(value * rng.uniform(.5, 5)) + rng.randrange(31)),
            })
        pools.append({
            "id": identity, "name": name, "budget": budget,
            "description": f"{count} distinct generated finds, already selected. Weights and values are synthetic test variants, not actual Skyrim loot stats. Only a fraction will fit.",
            "items": items,
            "quantities": {entry["id"]: 1 for entry in items},
        })
    return pools


if __name__ == "__main__":
    output = ROOT / "large-pools.js"
    output.write_text("// Generated fictional data. Rebuild with python3 web/tools/generate_pools.py.\n"
                      "export const LARGE_RUNS = " + json.dumps(make_pools(), ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    print(f"Wrote {output.name}: 50, 150, 300, and 500 distinct items.")
