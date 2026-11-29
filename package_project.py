"""Create a portable ZIP, excluding generated ZIPs, caches and QA logs."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import shutil

root = Path(__file__).resolve().parent
output = root / "downloads/sports-portfolio.zip"
output.parent.mkdir(exist_ok=True)
staging = output.with_suffix('.zip.tmp')
with ZipFile(staging, "w", ZIP_DEFLATED) as archive:
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if not path.is_file() or any(part in {"downloads", "__pycache__", ".venv", ".git", ".tools", "soccer-local"} for part in relative.parts):
            continue
        if path.suffix in {".pyc", ".log"}:
            continue
        archive.write(path, Path('sports-portfolio') / relative)
staging.replace(output)
shutil.copyfile(output, root / 'downloads/cricket-analytics-portfolio.zip')
print(f"Packaged {output.name}: {output.stat().st_size:,} bytes")
