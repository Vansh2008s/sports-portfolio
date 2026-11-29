"""Optional reproducible download; never replace the pinned archive silently."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parent
manifest = json.loads((root / "data/source_manifest.json").read_text(encoding="utf-8"))
target = root / "data/raw/mlc_json.zip"
if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == manifest["sha256"]:
    print("Pinned archive is present; no download required.")
else:
    request = Request(manifest["url"], headers={"User-Agent": "CricketAnalyticsPortfolio/1.0"})
    with urlopen(request, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != manifest["sha256"]:
        changed = root / "data/raw/mlc_json_latest.zip"
        changed.write_bytes(data)
        raise SystemExit(f"Source has changed. Saved {changed.name} for review; expected {manifest['sha256']}, got {digest}. Restore the included snapshot for exact reproduction.")
    target.write_bytes(data)
    print(f"Downloaded pinned input: {digest}")
