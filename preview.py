"""Serve the complete project so relative data/source links also work."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser
import subprocess
import sys


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Open the preview in your default browser")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if not (root / "downloads/sports-portfolio.zip").exists():
        subprocess.run([sys.executable, str(root / "package_project.py")], cwd=root, check=True)
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Portfolio preview: {url}", flush=True)
    print("Press Ctrl+C to stop. All files are also usable offline.", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
