"""Run with Python 3.10+; no extra packages required."""
import argparse
import importlib.util
import json
import gc
import tracemalloc
from decimal import Decimal, InvalidOperation
from math import log1p
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent
SOLVERS = {}
for name, label, exact in [
    ('dp_traditional', 'Traditional DP', True),
    ('dp_memory', 'Memory-function DP', True),
    ('dp_hash', 'Hash-table DP', True),
    ('greedy_sort', 'Greedy (merge sort)', False),
    ('greedy_heap', 'Greedy (max heap)', False),
]:
    spec = importlib.util.spec_from_file_location('flight_' + name, ROOT.parent / 'models' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    SOLVERS[name] = {'module': module, 'label': label, 'exact': exact}
SOLVER = SOLVERS['dp_traditional']['module']


def scalar(value, label):
    if type(value) not in (int, float):
        raise ValueError(f'{label} must be a number between 0 and 1 (up to two decimals).')
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not 0 <= number <= 1 or number * 100 != (number * 100).to_integral_value():
            raise ValueError
        return int(number * 100)
    except (ValueError, InvalidOperation):
        raise ValueError(f'{label} must be between 0 and 1 (up to two decimals).')


def solve_trip(catalog, payload):
    if not isinstance(payload, dict):
        raise ValueError('Enter a flight length and choose genres.')
    approach = payload.get('approach', 'dp_traditional')
    if type(approach) is not str or approach not in SOLVERS:
        raise ValueError('Choose one of the listed solver approaches.')
    solver = SOLVERS[approach]
    capacity, genres = payload.get('minutes'), payload.get('genres')
    if type(capacity) is not int or not 1 <= capacity <= 1440:
        raise ValueError('Flight length must be a whole number from 1 to 1,440 minutes.')
    if not isinstance(genres, list) or not genres or any(type(g) is not str or g not in catalog['genres'] for g in genres):
        raise ValueError('Choose at least one of the listed genres.')
    genres = list(dict.fromkeys(genres))
    columns = [catalog['genres'].index(g) for g in genres]
    weights = payload.get('genreWeights', {})
    if not isinstance(weights, dict) or any(g not in genres for g in weights):
        raise ValueError('Genre weights must refer to selected genres.')
    genre_weights = [scalar(weights.get(g, 1), g + ' weight') for g in genres]
    popularity_weight = scalar(payload.get('popularityWeight', 0), 'Popularity influence')
    minimum_minutes = payload.get('minimumMinutes', 0)
    if type(minimum_minutes) is not int or not 0 <= minimum_minutes <= 180:
        raise ValueError('Minimum length must be a whole number from 0 to 180 minutes.')
    prefer_movies = payload.get('preferMovies', False)
    if type(prefer_movies) is not bool:
        raise ValueError('Movie preference must be true or false.')
    if not any(genre_weights) and popularity_weight == 0:
        raise ValueError('Increase at least one genre weight or the popularity influence.')
    max_count = max((m.get('ratingCount', 0) for m in catalog['movies']), default=0)
    popularity_denominator = log1p(max_count) if max_count > 0 else 1
    scale = 10_000_000 * len(genres)
    scores = {}
    buckets = {}
    for movie in catalog['movies']:
        if movie['minutes'] > capacity or movie['minutes'] < minimum_minutes:
            continue
        if prefer_movies and (movie.get('titleType') != 'movie' or movie['minutes'] < 40):
            continue
        genre_sum = sum(movie['relevance'][i] * w for i, w in zip(columns, genre_weights))
        popularity = round(1000 * log1p(movie.get('ratingCount', 0)) / popularity_denominator)
        value = (100 - popularity_weight) * genre_sum + popularity_weight * popularity * 100 * len(genres)
        scores[movie['id']] = (genre_sum / (1000 * len(genres)), popularity / 10)
        if value > 0:
            buckets.setdefault(movie['minutes'], []).append((value, movie))
    candidates = []
    for duration, movies in sorted(buckets.items()):
        movies.sort(key=lambda pair: (-pair[0], pair[1]['id']))
        # Exact pruning: no solution can fit more than capacity//duration
        # items of this duration, so lower-value extras cannot improve it.
        candidates.extend(movies[:capacity // duration] if solver['exact'] else movies)
    values = [v for v, _ in candidates]
    runtimes = [m['minutes'] for _, m in candidates]
    started = perf_counter()
    report = solver['module'].solve(capacity, values, runtimes)
    elapsed = perf_counter() - started
    # Profile a separate run so allocation tracking does not inflate runtime.
    # Existing inputs/catalog were allocated before tracking and are excluded.
    gc.collect()
    tracemalloc.start()
    try:
        solver['module'].solve(capacity, values, runtimes)
        _, peak_memory_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    optimum, subset, operations = report[:3]
    selected = []
    for index in subset:  # Project solver returns ONE-based indices.
        value, movie = candidates[index - 1]
        selected.append({'id': movie['id'], 'title': movie['title'],
            'minutes': movie['minutes'], 'match': scores[movie['id']][0],
            'score': value / scale * 100, 'popularity': scores[movie['id']][1],
            'ratingCount': movie.get('ratingCount', 0), 'titleType': movie.get('titleType', 'unknown'),
            'genres': {g: movie['relevance'][i] / 10 for g, i in zip(genres, columns)}})
    selected.sort(key=lambda m: (-m['score'], m['id']))
    used = sum(m['minutes'] for m in selected)
    return {'movies': selected, 'minutes': used, 'remaining': capacity - used,
        'capacity': capacity, 'value': optimum / scale,
        'solver': f'models.{approach}.solve', 'approach': approach,
        'solverLabel': solver['label'], 'exact': solver['exact'], 'operations': operations,
        'seconds': elapsed, 'peakMemoryBytes': peak_memory_bytes,
        'memoryMeasurement': 'Peak Python allocations during a separate solver run; excludes existing inputs and catalog.',
        'candidates': len(candidates),
        'eligible': sum(len(b) for b in buckets.values()),
        'preferMovies': prefer_movies, 'popularityWeight': popularity_weight / 100,
        'minimumMinutes': minimum_minutes}


def make_handler(catalog):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, mime='application/json; charset=utf-8'):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            route = self.path.split('?')[0]
            if route == '/api/catalog':
                self.send(200, {k: v for k, v in catalog.items() if k != 'movies'} | {'count': len(catalog['movies'])})
                return
            files = {'/': ('index.html', 'text/html; charset=utf-8'),
                     '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                     '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if route not in files:
                self.send(404, {'error': 'Page not found.'})
                return
            name, mime = files[route]
            self.send(200, (ROOT / 'static' / name).read_bytes(), mime)

        def do_POST(self):
            if self.path != '/api/solve':
                self.send(404, {'error': 'Page not found.'})
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 8192:
                    raise ValueError('Request is empty or too large.')
                result = solve_trip(catalog, json.loads(self.rfile.read(length)))
            except (ValueError, UnicodeDecodeError) as exc:
                self.send(400, {'error': str(exc)})
                return
            self.send(200, result)
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=4151)
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'data' / 'catalog.json').read_text(encoding='utf-8'))
    server = HTTPServer(('127.0.0.1', args.port), make_handler(catalog))
    print(f'Flight Movies: http://localhost:{args.port} ({len(catalog["movies"]):,} movies)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
