"""Pinned inputs for the four portfolio extensions; raw caches never ship."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'data/expansion/sources.json'


def fetch(relative, url=None):
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {'files': {}}
    prior = manifest['files'].get(relative)
    path = ROOT / relative
    if path.exists() and prior:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == prior['sha256'], relative
        return path
    if prior:
        url = prior['url']
    if not url:
        raise FileNotFoundError(f'No pinned input: {relative}')
    with urlopen(Request(url, headers={'User-Agent': 'SportsPortfolio/2.0'}), timeout=90) as response:
        data = response.read()
    sha = hashlib.sha256(data).hexdigest()
    if prior and prior['sha256'] != sha:
        raise ValueError(f'Upstream bytes changed: {relative}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    if not prior:
        manifest['files'][relative] = {'url': url, 'sha256': sha, 'bytes': len(data), 'retrieved': '2026-11-28'}
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'Verified {relative}: {len(data):,} bytes', flush=True)
    return path


def verify(relative):
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    path = ROOT / relative
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['files'][relative]['sha256'], relative
    return path
