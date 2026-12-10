import importlib.util
import itertools
import json
import random
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('flight', ROOT / 'server.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


def movie(i, minutes, relevance):
    return {'id': i, 'title': f'Movie {i}', 'minutes': minutes, 'relevance': relevance}


class FlightTests(unittest.TestCase):
    def test_actual_original_solver_and_one_based_mapping(self):
        c = {'genres': ['Action'], 'movies': [movie(1, 90, [900]), movie(2, 60, [700]), movie(3, 60, [700])]}
        with patch.object(app.SOLVER, 'solve', wraps=app.SOLVER.solve) as solver:
            r = app.solve_trip(c, {'minutes': 120, 'genres': ['Action']})
        self.assertEqual(solver.call_count, 2)
        self.assertEqual({m['id'] for m in r['movies']}, {2, 3})
        self.assertEqual((r['value'], r['remaining']), (1.4, 0))
        self.assertEqual(Path(app.SOLVER.__file__).resolve(), ROOT.parent / 'models' / 'dp_traditional.py')

    def test_equal_genre_weight_full_precision(self):
        c = {'genres': ['A', 'B'], 'movies': [movie(1, 10, [999, 0]), movie(2, 10, [500, 500])]}
        r = app.solve_trip(c, {'minutes': 10, 'genres': ['A', 'B', 'A']})
        self.assertEqual(r['movies'][0]['id'], 2)
        self.assertEqual(r['movies'][0]['match'], 50)
        self.assertEqual(r['value'], .5)

    def test_reduction_preserves_global_optimum_against_exhaustive_search(self):
        rng = random.Random(415)
        for _ in range(80):
            movies = [movie(i, rng.randrange(1, 9), [rng.randrange(1001), rng.randrange(1001)]) for i in range(9)]
            capacity = rng.randrange(1, 30)
            c = {'genres': ['A', 'B'], 'movies': movies}
            r = app.solve_trip(c, {'minutes': capacity, 'genres': ['A', 'B']})
            expected = max(sum(sum(m['relevance']) for m, take in zip(movies, flags) if take)
                for flags in itertools.product((0, 1), repeat=len(movies))
                if sum(m['minutes'] for m, take in zip(movies, flags) if take) <= capacity)
            self.assertAlmostEqual(r['value'] * 2000, expected)
            self.assertLessEqual(r['minutes'], capacity)
            self.assertEqual(len(r['movies']), len({m['id'] for m in r['movies']}))

    def test_bad_inputs(self):
        c = {'genres': ['A'], 'movies': []}
        bad = [None, [], {}, {'minutes': True, 'genres': ['A']}, {'minutes': 0, 'genres': ['A']},
               {'minutes': 1441, 'genres': ['A']}, {'minutes': 60.5, 'genres': ['A']},
               {'minutes': 60, 'genres': []}, {'minutes': 60, 'genres': [['A']]},
               {'minutes': 60, 'genres': ['unknown']}]
        for payload in bad:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                app.solve_trip(c, payload)

    def test_no_movie_fits(self):
        c = {'genres': ['A'], 'movies': [movie(1, 90, [900])]}
        r = app.solve_trip(c, {'minutes': 1, 'genres': ['A']})
        self.assertEqual((r['movies'], r['value'], r['remaining']), ([], 0, 1))

    def test_real_catalog_and_24_hour_flight(self):
        c = json.loads((ROOT / 'data/catalog.json').read_text())
        self.assertEqual(c['total'], len(c['movies']) + c['excluded'])
        self.assertGreater(len(c['movies']), 9000)
        self.assertEqual(next(m for m in c['movies'] if m['id'] == 1)['minutes'], 81)
        self.assertTrue(all(m['minutes'] > 0 and len(m['relevance']) == len(c['genres']) for m in c['movies']))
        r = app.solve_trip(c, {'minutes': 1440, 'genres': c['genres']})
        self.assertLessEqual(r['minutes'], 1440)
        self.assertEqual(r['minutes'] + r['remaining'], 1440)
        self.assertEqual(len(r['movies']), len({m['id'] for m in r['movies']}))

    def test_http(self):
        c = {'genres': ['A'], 'movies': [movie(1, 60, [800])], 'total': 1, 'excluded': 0}
        server = HTTPServer(('127.0.0.1', 0), app.make_handler(c))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            for route in ['/', '/app.js', '/style.css', '/api/catalog']:
                with urllib.request.urlopen(base + route) as response:
                    self.assertEqual(response.status, 200)
            request = urllib.request.Request(base + '/api/solve', data=json.dumps({'minutes': 60, 'genres': ['A']}).encode(), headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(request) as response:
                self.assertEqual(json.load(response)['movies'][0]['id'], 1)
            for body in [b'{', b'null', b'{"minutes":-1,"genres":["A"]}']:
                with self.assertRaises(urllib.error.HTTPError) as raised:
                    urllib.request.urlopen(urllib.request.Request(base + '/api/solve', data=body))
                self.assertEqual(raised.exception.code, 400)
                raised.exception.close()
            with self.assertRaises(urllib.error.HTTPError) as raised:
                urllib.request.urlopen(base + '/../server.py')
            self.assertEqual(raised.exception.code, 404)
            raised.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
