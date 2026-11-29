"""Download pinned public sources. Standard library only; resume safely.

StatsBomb raw events stay in a local-only cache and are excluded from packaging.
The manifest records both original and compressed file hashes.
"""
import concurrent.futures
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'data/sports'
MANIFEST = BASE / 'sources.json'
RETRIEVED = '2026-11-28'


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'SportsPortfolio/1.0'}), timeout=90) as response:
        return response.read()


def run():
    BASE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'retrieved': RETRIEVED, 'files': {}}
    def fetch(relative, url, compress=False, redistribute=True):
        path = ROOT / relative
        prior = manifest['files'].get(relative)
        if path.exists() and prior:
            if hashlib.sha256(path.read_bytes()).hexdigest() != prior['stored_sha256']:
                raise ValueError(f'Cache hash mismatch: {relative}')
            return path
        raw = download(prior['url'] if prior else url)
        sha = hashlib.sha256(raw).hexdigest()
        if prior and sha != prior['source_sha256']:
            raise ValueError(f'Upstream changed: {relative}; use the pinned snapshot or review the revision')
        stored = gzip.compress(raw, mtime=0) if compress else raw
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(stored)
        manifest['files'][relative] = {'url': url, 'source_sha256': sha,
            'stored_sha256': hashlib.sha256(stored).hexdigest(), 'redistribute': redistribute}
        print(f'Downloaded {relative}', flush=True)
        return path
    fetch('data/sports/cricket/ipl_json.zip', 'https://cricsheet.org/downloads/ipl_json.zip')
    for season in (2023, 2024):
        fetch(f'data/sports/nfl/play_by_play_{season}.csv.gz', f'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{season}.csv.gz')
    fetch('data/sports/nfl/LICENSE.md', 'https://raw.githubusercontent.com/nflverse/nflverse-data/main/LICENSE.md')
    fetch('data/sports/nfl/dictionary.csv', 'https://raw.githubusercontent.com/nflverse/nflreadr/main/data-raw/dictionary_pbp.csv')
    MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n')
    if 'statsbomb_commit' not in manifest:
        commit = json.loads(download('https://api.github.com/repos/statsbomb/open-data/commits/master'))['sha']
        manifest['statsbomb_commit'] = commit
    rawbase = f'https://raw.githubusercontent.com/statsbomb/open-data/{manifest["statsbomb_commit"]}'
    match_path = fetch('data/sports/soccer-local/matches.json', rawbase + '/data/matches/72/107.json', redistribute=False)
    matches = json.loads(match_path.read_bytes())
    assert len(matches) == len({m['match_id'] for m in matches}) == 64
    fetch('data/sports/StatsBomb-LICENSE.pdf', rawbase + '/LICENSE.pdf')
    fetch('site/assets/statsbomb.png', rawbase + '/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png')
    def event(match):
        mid = match['match_id']
        return fetch(f'data/sports/soccer-local/events/{mid}.json.gz', rawbase + f'/data/events/{mid}.json', compress=True, redistribute=False)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(event, matches))
    finally:
        MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n')
    print('All sports inputs verified and cached.', flush=True)


if __name__ == '__main__':
    run()
