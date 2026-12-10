# Flight Movies

A single-page flight watchlist planner using the local Tag Genome data and Project 4's original exact knapsack solver. Python 3.10+ and its standard library are enough; there are no packages to install and no API keys. The prepared catalog is included, so running the app does not require internet access.

## Run

From the project root:

```bash
python3 flight_movies/server.py
```

Open http://localhost:4151. To choose another port, add `--port 8080`. Opening the HTML directly or using a generic static server cannot run the Python solver. Stop the server with Ctrl+C.

Choose one or more genres, enter the available watching time in hours and minutes, then select **Find my movies**. Flight length is limited to 1–1,440 minutes.

## Preferences and optimization

**Prefer movies** is enabled by default. It limits results to IMDb `movie` titles at least 40 minutes long, excluding TV, shorts, direct-to-video, and unknown types. Turn it off to include the entire catalog. This is a strict feature-film filter despite the short button label.

**Advanced** expands to show a 0–1 slider (0.01 steps) for each selected genre. Slider values are remembered when a genre is deselected and selected again while the page stays open. All begin at 1. Each scalar multiplies the genre’s relevance before averaging over the selected genres. The denominator is the number of selected genres, not the sum of the scalars: lowering a slider reduces that genre’s contribution directly.

**Minimum movie length** is a 0–180 minute slider in 5-minute steps, defaulting to 60 minutes in the browser. Titles shorter than the chosen length are removed before optimization; a title exactly at the threshold remains eligible. Zero adds no length filter. The separate movie-type filter still applies when enabled. If the minimum is longer than the available flight time, the result is empty with guidance to adjust it.

Popularity influence is another 0–1 slider, defaulting to 0.25. Popularity uses the number of ratings in the local MovieLens Tag Genome dataset (2014), not average rating or a live trend. It is normalized as `log(1 + count) / log(1 + maximum catalog count)` and rounded to thousandths. Letterboxd’s API requires approval and currently excludes recommendation projects, so no Letterboxd data is claimed or used. See [their access policy](https://letterboxd.com/api-beta/access/).

The movie value is:

```
genre_match = sum(genre_scalar * genre_relevance) / number_of_selected_genres
value = (1 - popularity_influence) * genre_match + popularity_influence * popularity
```

The app maximizes the sum of those values, with each title available once, runtime as weight, and flight time as capacity. Fractional metadata runtimes are rounded up. The UI displays weighted genre match, normalized popularity, rating count, and combined score for each selection. Popularity-only optimization is allowed; if both popularity influence and all genre weights are zero, the app asks for a nonzero setting.

The solver dropdown calls one of five original Project 4 modules directly: `dp_traditional`, `dp_memory`, `dp_hash`, `greedy_sort`, or `greedy_heap`. The model files are unchanged. Traditional DP is the default. The three DP solvers are exact; the greedy solvers are approximate, retain their stop-at-first-overflow rule, and are never labeled optimal. Hash-table DP uses its default hash configuration. Results show the approach and solve runtime, measured with `perf_counter` around the solver call only, including solver operation counting and excluding preprocessing, response formatting, and network time. Timing is shown in milliseconds below one second, with three decimals, and seconds otherwise. These are single-run timings, not a benchmark average. Each request also repeats the same solver once under Python’s `tracemalloc` to record peak traced Python allocations; the timed run is untraced. `peakMemoryBytes` reports the measured peak in bytes, and the UI automatically uses B, KB (1,000 bytes), or MB (1,000,000 bytes), with the exact byte count available in a tooltip. The peak includes solver-allocated tables, heaps, hash structures, temporary objects, and output allocations tracked by Python; it excludes pre-existing catalog/input arrays and is not total process RSS or a theoretical space-complexity estimate. Unreachable cycles from the timed run are collected before the memory run, outside both measurements. Memory tracking adds request latency, but that overhead is excluded from the displayed solve runtime. It returns one-based subset indices, which map back to titles. Integer arithmetic preserves relevance thousandths, scalar hundredths, and the rounded popularity thousandths exactly during optimization.

For each exact runtime `d`, only the highest-valued `floor(capacity/d)` titles need to be passed to the solver: no feasible solution can contain more titles of that runtime. This reduction is applied only to the exact DP methods and preserves their global optimum, including with weights, popularity, and filters. Greedy methods receive all eligible positive-value titles so removing items cannot change their original stop behavior. Their input order is deterministic: runtime ascending, then value descending, then movie ID. DP timings therefore cover a reduced instance, whereas greedy timings cover the full eligible instance; result details report both eligible and solver-item counts. Equal-value ties follow the original solver; unused time is allowed. Genres are preferences rather than requirements to represent every genre. With the movie filter off, a sum of values can favor many shorts.

API callers can send `genreWeights` (a selected-genre-to-scalar object), `popularityWeight`, `preferMovies`, and `minimumMinutes` (integer, 0–180; API default 0). The optional `approach` selects one of the module names listed above and defaults to `dp_traditional`; unknown names are rejected. Missing genre weights default to 1. For compatibility with the first version, omitted popularity influence defaults to 0 and omitted movie preference defaults to false; the browser explicitly sends its current controls.

## Data

`data/catalog.json` contains 9,681 movies with usable runtimes and complete scores, out of 9,734 local Tag Genome movies. The remaining 53 are excluded; runtimes are never invented.

The local source is `../movies/` relative to the project root:

- `movies.dat`: MovieLens ID, title, number of ratings. **The third field is popularity, not runtime.**
- `tags.dat`: tag ID, tag text, tag popularity.
- `tag_relevance.dat`: movie ID, tag ID, relevance between 0 and 1.

The 18 displayed genres map to their exact lowercase tag names, including `sci-fi`. `Children` and `Family` are separate tags. The mapping is in `prepare_data.GENRES` and in the catalog. MovieLens rating counts are preserved as `ratingCount`.

Runtime data comes from [The Movies Dataset by Rounak Banik](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset), containing TMDB metadata collected in 2017. Downloaded files: [movies_metadata.csv](https://huggingface.co/datasets/gaygaaa/THEMOVIEDATASET/resolve/main/movies_metadata.csv) and [links.csv](https://huggingface.co/datasets/gaygaaa/THEMOVIEDATASET/resolve/main/links.csv), using a public mirror. The join is **MovieLens movie ID → links.csv TMDB ID → metadata ID**, never a title-only match. Missing, zero, invalid, or conflicting duplicate runtimes are excluded. Metadata runtimes may differ from another edition or an airline cut.

The original Tag Genome terms and attribution are retained in `data/GENOME-README.htm`. Review these before redistributing the derived catalog. Runtime source URLs and download hashes are retained in `data/sources.json`.

Title types come from [IMDb’s non-commercial title basics dataset](https://developer.imdb.com/non-commercial-datasets/), matched by IMDb IDs in `links.csv`. The compact `data/title_types.json` includes provenance and is retained when rebuilding the catalog. Unknown types are labeled and excluded by the feature-film filter. IMDb’s non-commercial usage terms apply to these title types; review before redistribution or commercial use.

To refresh title types (downloads and streams the full, large IMDb basics file):

```bash
python3 flight_movies/tools/fetch_title_types.py --links /path/to/links.csv
```

Then regenerate after downloading the two runtime files:

```bash
python3 flight_movies/prepare_data.py --metadata /path/to/movies_metadata.csv --links /path/to/links.csv
```

The default genome path is the sibling `movies` folder; override with `--genome /path/to/movies`. Restart the server after regenerating.

## Verify

From the project root:

```bash
python3 -m unittest discover -s flight_movies/tests -v
```

Tests cover the actual solver call, one-based mapping, genre scalars, popularity normalization/blending, title-type and minimum-length filtering, threshold boundaries, invalid preferences, catalog coverage, a 24-hour flight, real HTTP endpoints, solver dispatch, timing, approximation labels, and 120 small instances checked against exhaustive search (80 original cases plus 40 weighted/popularity/filter cases).
