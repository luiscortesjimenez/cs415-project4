"""Join local Tag Genome with runtimes by MovieLens ID -> TMDB ID."""
import argparse
import csv
import json
import math
from decimal import Decimal
from pathlib import Path

GENRES = {'Action': 'action', 'Adventure': 'adventure', 'Animation': 'animation',
    'Children': 'children', 'Comedy': 'comedy', 'Crime': 'crime',
    'Documentary': 'documentary', 'Drama': 'drama', 'Family': 'family',
    'Fantasy': 'fantasy', 'Horror': 'horror', 'Musical': 'musical',
    'Mystery': 'mystery', 'Romance': 'romance', 'Sci-Fi': 'sci-fi',
    'Thriller': 'thriller', 'War': 'war', 'Western': 'western'}
ROOT = Path(__file__).resolve().parent


def prepare(genome, metadata, links):
    runtime_rows = {}
    with metadata.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            try:
                duration, tmdb_id = float(row['runtime']), int(row['id'])
            except (ValueError, TypeError):
                continue
            if math.isfinite(duration) and duration > 0:
                runtime_rows.setdefault(tmdb_id, set()).add(math.ceil(duration))
    # Conflicting duplicate metadata is excluded.
    runtimes = {k: next(iter(v)) for k, v in runtime_rows.items() if len(v) == 1}
    movie_runtime = {}
    with links.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            try:
                movie_runtime[int(row['movieId'])] = runtimes[int(row['tmdbId'])]
            except (ValueError, KeyError):
                continue
    type_file = ROOT / "data" / "title_types.json"
    title_types = json.loads(type_file.read_text())["titles"] if type_file.exists() else {}
    movie_rows = {}
    total = 0
    for line in (genome / 'movies.dat').read_text(encoding='utf-8').splitlines():
        movie_id, title, popularity = line.split('\t')
        total += 1
        movie_id = int(movie_id)
        if movie_id in movie_runtime:
            movie_rows[movie_id] = {'id': movie_id, 'title': title,
                'minutes': movie_runtime[movie_id], 'ratingCount': int(popularity),
                **title_types.get(str(movie_id), {'titleType': 'unknown'}),
                'relevance': [None] * len(GENRES)}
    tag_names = {line.split('\t')[1]: int(line.split('\t')[0])
        for line in (genome / 'tags.dat').read_text(encoding='utf-8').splitlines()}
    columns = {tag_names[tag]: i for i, tag in enumerate(GENRES.values())}
    with (genome / 'tag_relevance.dat').open(encoding='utf-8') as f:
        for line in f:
            movie_id, tag_id, relevance = line.rstrip().split('\t')
            column = columns.get(int(tag_id))
            if column is not None and int(movie_id) in movie_rows:
                value = Decimal(relevance) * 1000
                if value != value.to_integral_value() or not 0 <= value <= 1000:
                    raise ValueError('Expected relevance between 0 and 1 at three decimal places.')
                movie_rows[int(movie_id)]['relevance'][column] = int(value)
    movies = [m for m in movie_rows.values() if None not in m['relevance']]
    result = {'genres': list(GENRES), 'tagNames': GENRES, 'total': total,
        'excluded': total - len(movies), 'movies': movies,
        'popularitySource': 'MovieLens rating counts (Tag Genome, 2014)',
        'typeSource': 'IMDb non-commercial title basics',
        'typeKnown': sum(m['titleType'] != 'unknown' for m in movies),
        'featureCount': sum(m['titleType'] == 'movie' and m['minutes'] >= 40 for m in movies),
        'runtimeSource': 'The Movies Dataset (TMDB metadata, 2017)',
        'runtimeUrl': 'https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset'}
    (ROOT / 'data').mkdir(exist_ok=True)
    (ROOT / 'data' / 'catalog.json').write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Prepared {len(movies):,} movies; excluded {result["excluded"]:,} without usable runtime or complete relevance.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--genome', type=Path, default=ROOT.parent.parent / 'movies')
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--links', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.genome, args.metadata, args.links)
