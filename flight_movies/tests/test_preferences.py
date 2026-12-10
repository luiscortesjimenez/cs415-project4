import importlib.util
import itertools
import json
import math
import random
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('flight_preferences', ROOT / 'server.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


def movie(i, relevance, count=10, kind='movie', minutes=90):
    return dict(id=i, title=str(i), minutes=minutes, relevance=relevance, ratingCount=count, titleType=kind)


class PreferencesTests(unittest.TestCase):
    def test_genre_scalar_changes_choice(self):
        catalog = {'genres': ['Action', 'Drama'], 'movies': [movie(1, [1000, 100]), movie(2, [100, 900])]}
        payload = {'minutes': 90, 'genres': catalog['genres'], 'genreWeights': {'Action': .1, 'Drama': 1}}
        result = app.solve_trip(catalog, payload)
        self.assertEqual(result['movies'][0]['id'], 2)
        self.assertEqual(result['movies'][0]['match'], 45.5)
        payload['genreWeights'] = {'Action': 1, 'Drama': 0}
        self.assertEqual(app.solve_trip(catalog, payload)['movies'][0]['id'], 1)

    def test_popularity_changes_choice_and_blend_is_correct(self):
        catalog = {'genres': ['Action'], 'movies': [movie(1, [1000], count=1), movie(2, [500], count=9999)]}
        payload = {'minutes': 90, 'genres': ['Action'], 'popularityWeight': 0}
        self.assertEqual(app.solve_trip(catalog, payload)['movies'][0]['id'], 1)
        payload['popularityWeight'] = .5
        result = app.solve_trip(catalog, payload)
        self.assertEqual(result['movies'][0]['id'], 2)
        self.assertEqual(result['movies'][0]['score'], 75)
        self.assertEqual(result['value'], .75)
        self.assertEqual(result['movies'][0]['ratingCount'], 9999)
        payload.update(popularityWeight=1, genreWeights={'Action': 0})
        self.assertEqual(app.solve_trip(catalog, payload)['movies'][0]['score'], 100)

    def test_movie_filter_uses_title_type_not_just_runtime(self):
        movies = [movie(1, [900], kind='tvSeries'), movie(2, [1000], kind='tvMovie'),
                  movie(3, [1000], kind='short'), movie(4, [800]),
                  movie(5, [1000], kind='unknown'), movie(6, [1000], minutes=30)]
        catalog = {'genres': ['Action'], 'movies': movies}
        payload = {'minutes': 90, 'genres': ['Action'], 'preferMovies': True}
        result = app.solve_trip(catalog, payload)
        self.assertEqual([m['id'] for m in result['movies']], [4])
        self.assertEqual(result['eligible'], 1)
        payload['preferMovies'] = False
        self.assertNotEqual([m['id'] for m in app.solve_trip(catalog, payload)['movies']], [4])

    def test_invalid_preferences(self):
        catalog = {'genres': ['A'], 'movies': []}
        base = {'minutes': 90, 'genres': ['A']}
        for option in [dict(genreWeights=[]), dict(genreWeights={'B': 1}),
                       dict(genreWeights={'A': -1}), dict(genreWeights={'A': .001}),
                       dict(genreWeights={'A': True}), dict(genreWeights={'A': 0}),
                       dict(popularityWeight=1.1), dict(popularityWeight=float('nan')),
                       dict(popularityWeight=float('inf')), dict(preferMovies='yes')]:
            with self.subTest(option=option), self.assertRaises(ValueError):
                app.solve_trip(catalog, base | option)

    def test_weighted_popularity_optimum_against_brute_force(self):
        rng = random.Random(4152)
        for _ in range(40):
            movies = [movie(i, [rng.randrange(1001), rng.randrange(1001)], rng.randrange(10000),
                            rng.choice(['movie', 'short', 'tvSeries']), rng.randrange(30, 100)) for i in range(8)]
            c = {'genres': ['A', 'B'], 'movies': movies}
            wa, wb, p = [rng.randrange(101) for _ in range(3)]
            cap, prefer = rng.randrange(30, 250), rng.choice([False, True])
            result = app.solve_trip(c, dict(minutes=cap, genres=['A', 'B'],
                genreWeights={'A': wa/100, 'B': wb/100}, popularityWeight=p/100, preferMovies=prefer))
            denominator = math.log1p(max(m['ratingCount'] for m in movies))
            eligible = [m for m in movies if not prefer or (m['titleType'] == 'movie' and m['minutes'] >= 40)]
            values = [(100-p)*(m['relevance'][0]*wa+m['relevance'][1]*wb) + p*round(1000*math.log1p(m['ratingCount'])/denominator)*200 for m in eligible]
            expected = max(sum(v for v, take in zip(values, flags) if take)
                for flags in itertools.product((0, 1), repeat=len(eligible))
                if sum(m['minutes'] for m, take in zip(eligible, flags) if take) <= cap)
            self.assertAlmostEqual(result['value'] * 20_000_000, expected, places=5)

    def test_real_catalog_features(self):
        c = json.loads((ROOT / 'data/catalog.json').read_text())
        self.assertGreater(c['featureCount'], 8000)
        self.assertGreater(c['typeKnown'], 9600)
        self.assertEqual(next(m for m in c['movies'] if m['id'] == 1)['ratingCount'], 53059)
        r = app.solve_trip(c, dict(minutes=360, genres=['Adventure', 'Sci-Fi'],
                                  genreWeights={'Adventure': .5, 'Sci-Fi': 1}, popularityWeight=.25, preferMovies=True))
        self.assertTrue(r['movies'])
        self.assertTrue(all(m['titleType'] == 'movie' and m['minutes'] >= 40 for m in r['movies']))
        self.assertLessEqual(r['minutes'], 360)


class MinimumLengthTests(unittest.TestCase):
    def test_minimum_length_is_inclusive_and_combines_with_movie_filter(self):
        c = {'genres': ['A'], 'movies': [movie(1, [1000], minutes=45),
             movie(2, [900], minutes=80), movie(3, [950], minutes=90, kind='tvMovie')]}
        payload = dict(minutes=90, genres=['A'], minimumMinutes=80)
        self.assertEqual([m['id'] for m in app.solve_trip(c, payload)['movies']], [3])
        payload['preferMovies'] = True
        result = app.solve_trip(c, payload)
        self.assertEqual([m['id'] for m in result['movies']], [2])
        self.assertEqual(result['minimumMinutes'], 80)
        payload['minimumMinutes'] = 91
        self.assertEqual(app.solve_trip(c, payload)['movies'], [])
        payload['minimumMinutes'] = 0
        self.assertEqual([m['id'] for m in app.solve_trip(c, payload)['movies']], [1])

    def test_invalid_minimum_lengths(self):
        for value in [-1, 181, True, '60', 60.5, None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                app.solve_trip({'genres': ['A'], 'movies': []}, dict(minutes=90, genres=['A'], minimumMinutes=value))
