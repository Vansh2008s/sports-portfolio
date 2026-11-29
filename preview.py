"""Preview only the Pages artifact under the published repository URL path."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser
import subprocess
import sys
from urllib.parse import urlsplit

from build_pages import build_pages


class PagesHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, base_path='/sports-portfolio/', **kwargs):
        self.base_path = base_path
        super().__init__(*args, **kwargs)

    def send_head(self):
        path = urlsplit(self.path).path
        if path == '/' and self.base_path != '/':
            self.send_response(302)
            self.send_header('Location', self.base_path)
            self.end_headers()
            return None
        if not path.startswith(self.base_path):
            self.send_error(404, 'Not in the published site')
            return None
        return super().send_head()

    def translate_path(self, path):
        return super().translate_path('/' + path[len(self.base_path):])

    def list_directory(self, path):
        self.send_error(404, 'No website page at this path')
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Open the preview in your default browser")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(root / 'build_site.py')], cwd=root, check=True)
    output = build_pages(root)
    handler = partial(PagesHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/sports-portfolio/"
    print(f"Portfolio preview: {url}", flush=True)
    print("Serving the website artifact only. Press Ctrl+C to stop.", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
