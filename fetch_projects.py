"""Restore hash-pinned extension inputs without running the old raw-data downloader."""
import json
from src.project_sources import MANIFEST, fetch

if __name__ == '__main__':
    for relative in json.loads(MANIFEST.read_text(encoding='utf-8'))['files']:
        fetch(relative)
