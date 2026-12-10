import importlib.util
import json
import threading
import tracemalloc
import unittest
import urllib.request
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('flight_approaches', ROOT / 'server.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


def movie(i, minutes, value):
    return dict(id=i, title=str(i), minutes=minutes, relevance=[value])


class ApproachTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {'genres': ['A'], 'movies': [movie(1, 10, 300), movie(2, 20, 500), movie(3, 30, 600)]}
        self.payload = {'minutes': 50, 'genres': ['A']}

    def test_all_five_original_modules_are_called_and_labeled(self):
        for name, config in app.SOLVERS.items():
            with self.subTest(approach=name), patch.object(config['module'], 'solve', wraps=config['module'].solve) as solve:
                r = app.solve_trip(self.catalog, self.payload | {'approach': name})
                self.assertEqual(solve.call_count, 2)
                self.assertEqual(r['solver'], f'models.{name}.solve')
                self.assertEqual(Path(config['module'].__file__).resolve(), ROOT.parent / 'models' / (name + '.py'))
                self.assertEqual(r['exact'], not name.startswith('greedy'))
                self.assertEqual(r['value'], 1.1 if r['exact'] else .8)
                self.assertEqual({m['id'] for m in r['movies']}, {2, 3} if r['exact'] else {1, 2})
                self.assertGreaterEqual(r['seconds'], 0)
                self.assertIsInstance(r['peakMemoryBytes'], int)
                self.assertGreater(r['peakMemoryBytes'], 0)
                self.assertLessEqual(r['minutes'], 50)

    def test_sub_millisecond_runtime_is_not_rounded_away(self):
        with patch.object(app, 'perf_counter', side_effect=[10, 10.00001234]):
            r = app.solve_trip(self.catalog, self.payload)
        self.assertAlmostEqual(r['seconds'], .00001234)
        self.assertGreater(r['seconds'], 0)

    def test_invalid_selection(self):
        for name in ['missing', '../dp_traditional', [], None, 1]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                app.solve_trip(self.catalog, self.payload | {'approach': name})

    def test_greedy_receives_full_instance_to_preserve_original_stop_rule(self):
        c = {'genres': ['A'], 'movies': [movie(1, 6, 900), movie(2, 6, 800), movie(3, 4, 100)]}
        for approach in ['greedy_sort', 'greedy_heap']:
            r = app.solve_trip(c, dict(minutes=10, genres=['A'], approach=approach))
            self.assertEqual(r['candidates'], 3)
            self.assertEqual([m['id'] for m in r['movies']], [1])
            self.assertEqual(r['remaining'], 4)

    def test_empty_instance_for_every_solver(self):
        for name in app.SOLVERS:
            r = app.solve_trip({'genres': ['A'], 'movies': []}, self.payload | {'approach': name})
            self.assertEqual((r['movies'], r['value']), ([], 0))

    def test_real_catalog_exact_methods_agree(self):
        c = json.loads((ROOT / 'data/catalog.json').read_text())
        results = []
        for name in app.SOLVERS:
            r = app.solve_trip(c, dict(minutes=360, genres=['Adventure', 'Sci-Fi'],
                preferMovies=True, minimumMinutes=60, popularityWeight=.25, approach=name))
            self.assertTrue(r['movies'])
            self.assertLessEqual(r['minutes'], 360)
            self.assertEqual(len(r['movies']), len({m['id'] for m in r['movies']}))
            if r['exact']:
                results.append(r['value'])
        self.assertEqual(len(set(results)), 1)

    def test_http_dispatch_and_runtime(self):
        server = HTTPServer(('127.0.0.1', 0), app.make_handler(self.catalog))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f'http://127.0.0.1:{server.server_port}'
            with urllib.request.urlopen(base) as response:
                self.assertIn(b'id="solve-runtime"', response.read())
            for name in app.SOLVERS:
                request = urllib.request.Request(base + '/api/solve', data=json.dumps(self.payload | {'approach': name}).encode(), headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(request) as response:
                    r = json.load(response)
                self.assertEqual(r['approach'], name)
                self.assertIsInstance(r['seconds'], float)
                self.assertIsInstance(r['peakMemoryBytes'], int)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


class MemoryTests(unittest.TestCase):
    def test_memory_captures_transient_allocations_and_excludes_existing_inputs(self):
        existing = bytearray(2_000_000)
        c = {'genres': ['A'], 'movies': [], 'existing': existing}
        tracing_states = []
        def fake_solver(*args):
            tracing_states.append(tracemalloc.is_tracing())
            temporary = bytearray(1_000_000)
            return (0, [], len(temporary))
        with patch.object(app.SOLVER, 'solve', side_effect=fake_solver):
            result = app.solve_trip(c, dict(minutes=90, genres=['A']))
        self.assertEqual(tracing_states, [False, True])
        self.assertGreaterEqual(result['peakMemoryBytes'], 1_000_000)
        self.assertLess(result['peakMemoryBytes'], 2_000_000)
        self.assertFalse(tracemalloc.is_tracing())

    def test_tracking_is_stopped_if_profiled_solve_raises(self):
        with patch.object(app.SOLVER, 'solve', side_effect=[(0, [], 0), RuntimeError('profile error')]):
            with self.assertRaisesRegex(RuntimeError, 'profile error'):
                app.solve_trip({'genres': ['A'], 'movies': []}, dict(minutes=90, genres=['A']))
        self.assertFalse(tracemalloc.is_tracing())
