"""Shared files, provenance checks and progress checkpoints for the sports work."""
import hashlib
import json
from .pipeline import ROOT, write_csv, write_json

DATA = ROOT / 'data/sports'
OUT = ROOT / 'results/sports'
ASSETS = ROOT / 'site/assets'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify_inputs():
    manifest = read_json(DATA / 'sources.json')
    for relative, record in manifest['files'].items():
        path = ROOT / relative
        if not path.exists():
            raise FileNotFoundError(f'{relative}: run python fetch_sports.py first')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record['stored_sha256'], relative
    return manifest


def checkpoint(project, summary):
    path = ROOT / 'docs/checkpoints.json'
    records = read_json(path) if path.exists() else {}
    records[project] = {'state': 'analysis verified', 'date': '2026-11-28', 'summary': summary}
    write_json(path, records)
    print(f'Checkpoint: {project}: {summary}', flush=True)
