# Dungeon Pal web app

All web app code, assets, tools, tests, and documentation live in this folder. Commands below run from the **project root**, the folder containing `main.py` and `models/`.

## Folder layout

| Path | Purpose |
| --- | --- |
| `web/server.py` | HTTP server and Python API |
| `web/web_adapter.py` | Converts loot inputs and calls the original solvers |
| `web/dungeon-pal.html` | Built frontend served at `/` |
| `web/index.html`, `app.js`, `styles.css`, `data.js`, `large-pools.js` | Editable frontend and sample data |
| `web/tools/` | Frontend builder and pool generator |
| `web/tests/` | API, adapter, and large-pool tests |
| `models/` | Shared original Python solvers, kept at the project root |

## Start

```bash
python3 web/server.py
```

Open http://localhost:4150. Python 3.10+ and its standard library are enough. The HTML is now a frontend for Python, so it must be served by `web/server.py`. Opening it as a file displays startup guidance and disables solving. A generic static file server cannot handle the API.

To change ports, use `python3 web/server.py --port 8080` and open http://localhost:8080.

## What actually runs

1. `web/app.js` sends selected items and the weight budget to `POST /api/solve` using `fetch`.
2. `web/server.py` parses and validates the JSON request through `web.web_adapter.solve_payload`.
3. The adapter calls the existing Python functions:

| Output | Original function |
| --- | --- |
| Main packing list and traditional DP row | `models.dp_traditional.solve(capacity, values, weights)` |
| Memory-function DP row | `models.dp_memory.solve(capacity, values, weights)` |
| Hash-table DP row | `models.dp_hash.solve(capacity, values, weights)` |
| Greedy merge-sort row and greedy comparison | `models.greedy_sort.solve(capacity, values, weights)` |
| Greedy heap row | `models.greedy_heap.solve(capacity, values, weights)` |

4. Their returned **1-based subset indices** are mapped back to item names and quantities and sent as JSON.
5. The page displays the Python result. There is **no JavaScript knapsack implementation, Web Worker solver, or fallback solver** in this version.

The returned JSON includes `backend: "python"` and the module path for each algorithm. The UI's completion message names `models.dp_traditional.solve`.

## Adapter behavior

The original Python functions accept integer-weight 0/1 instances. Their source files are unchanged. The adapter does the following before calling them:

- Multiplies each weight and the budget by 100 so two decimal places are exact.
- Divides positive weights by their greatest common divisor and floors capacity by that divisor. This preserves all feasible subsets and keeps the tables smaller.
- Caps capacity at the total available weight when the user's budget is larger.
- Expands quantities into **individual 0/1 copies**, not bundles. A stack of four swords becomes four entries passed to the existing functions.
- Includes all positive-value zero-weight loot separately, because it never competes for capacity and the original greedy implementations divide by weight. Weightless zero-value items are omitted.
- Adds the weightless loot's value to each displayed total. Python's raw score and subset are also available in each API report (`solverValue`, `subset`).

All five algorithms receive the same adapted positive-weight instance. Their operation counts and timings cover the **original solver call only**, excluding the web request, preprocessing, and output formatting. Hash-table bucket count is also reported by the API. The original `main.py` still runs the original benchmark inputs without this web adapter.

The main packing list is exactly the subset returned by traditional DP, plus positive-value weightless loot. No new minimum-weight tie breaker is applied; equal-value choices follow the original implementation. The three exact DP values are checked for agreement. The greedy functions retain their assignment-specific rule of **stopping at the first item that would overflow**, rather than skipping that item.

If no weighted copies are present, no optimization is needed: all five comparison rows report the weightless total, zero operations, and `called: false` in the API.

## Limits

To bound the original full-table allocations and recursive calls, the web adapter allows at most:

- 500 item types.
- 999 copies per type, but **500 weighted copies in total**. Weightless copies do not count toward the latter limit.
- 1,000,000 cells in the adapted `(n+1) × (W+1)` table.
- Weights and budget from 0 through 100,000, with up to two decimals.
- Integer gold values from 0 through 1,000,000,000.

Oversized inputs get a clear error. These are web demo limits; the original CLI is unchanged. Requests are processed sequentially. Changing inputs ignores any stale response; an already running Python computation may finish before the next request is processed.

## Manual loot and samples

The page keeps **My own loot**, four small fictional examples, and four larger dungeon item pools. Each mode has separate quantities and budget while the page stays open. Samples can be edited or reset. Custom items accept their actual name, weight, value, and quantity. Nothing here claims to be a full possible-loot database for Skyrim dungeons.

Choose a preset under **Large dungeon pools** to load many distinct finds at once:

| Pool | Distinct finds | Budget |
| --- | ---: | ---: |
| Bleak Falls Barrow | 50 | 70 |
| Mzulft | 150 | 140 |
| Blackreach | 300 | 220 |
| Labyrinthian | 500 | 300 |

Every find starts selected with quantity 1, so these are genuinely larger item pools, not just one row with a huge stack. Their generated weights and values are **synthetic test variants**, not actual Skyrim stats or documented dungeon drops. Fixed seeds make the pools repeatable. They deliberately exceed the available weight budget and stay within the original adapter's 500-copy and one-million-cell limits. Use the existing comparison table to see how your Python algorithms behave on them.

To regenerate the pool data after editing its templates or seeds:

```bash
python3 web/tools/generate_pools.py
node web/tools/build_frontend.mjs
```

The generated `web/large-pools.js` is included, so neither command is required to use the supplied app.


## Editing the frontend

The editable files are in `web/`. The server can serve `/web/index.html` directly during development. Rebuild `web/dungeon-pal.html` after editing with:

```bash
node web/tools/build_frontend.mjs
```

Node is only needed for rebuilding. The supplied HTML is already built, and Python alone runs the application.

## Verification

```bash
python3 -m unittest discover -s web/tests -v
python3 main.py 0
```

The 15 automated tests check actual calls to all five original model functions, decimal and quantity adaptation, zero-weight items, zero capacity, original greedy stop behavior, resource and input errors, the four sample outcomes, and 80 small cases compared with exhaustive enumeration. They also verify the four large pools contain 50/150/300/500 distinct finds and successfully solve every pool through all five original Python algorithms. They also start a real local HTTP server and test the API.

The existing `p00` input matches all five recorded values and operation counts: values `37, 37, 37, 25, 25`; operations `76, 72, 112, 18, 28`.

An additional simulated-DOM check sent ten real HTTP requests from the frontend controls to this Python server, covering manual/custom loot, the small samples, the large 50- and 500-item solves, 150/300-row loading, comparisons, errors, and file-open guidance. The DOM was simulated; the HTTP requests and Python functions were real. Native browser layout remains unverified in this environment.
