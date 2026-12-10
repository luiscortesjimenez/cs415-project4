import csv,gzip,io,json,urllib.request
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description='Download IMDb title types for the prepared movie catalog.')
parser.add_argument('--links',type=Path,required=True)
args=parser.parse_args()
p=Path(__file__).resolve().parents[1]
catalog=json.loads((p/'data/catalog.json').read_text())
ids={m['id'] for m in catalog['movies']}
links={}
with args.links.open() as f:
 for r in csv.DictReader(f):
  if int(r['movieId']) in ids and r['imdbId']:
   links['tt'+r['imdbId'].zfill(7)]=int(r['movieId'])
print('Looking up',len(links),'IMDb IDs',flush=True)
found={}
with urllib.request.urlopen('https://datasets.imdbws.com/title.basics.tsv.gz',timeout=60) as response:
 with io.TextIOWrapper(gzip.GzipFile(fileobj=response),encoding='utf-8') as stream:
  next(stream)
  for line in stream:
   imdb_id,kind,*_=line.split('\t',2)
   if imdb_id in links:
    found[str(links[imdb_id])]={'imdbId':imdb_id,'titleType':kind}
print('Found',len(found),'types',flush=True)
(p/'data/title_types.json').write_text(json.dumps({'source':'https://datasets.imdbws.com/title.basics.tsv.gz','downloaded':__import__('datetime').date.today().isoformat(),'titles':found},separators=(',',':')))
