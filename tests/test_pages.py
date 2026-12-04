"""Exercise the actual deployment artifact, including excluded legacy URLs."""
from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import tempfile
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from build_pages import ROOT, PageLinks, build_pages, validate_pages
from preview import PagesHandler
from src.sports_site import CRICKET_COMPETITIONS, SPORTS, sport_projects


class QuietHandler(PagesHandler):
    def log_message(self, *args):
        pass


class PagesDeployment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.source = Path(cls.temp.name)
        shutil.copytree(ROOT / 'site', cls.source / 'site')
        for name in ('index.html', '.nojekyll'):
            shutil.copyfile(ROOT / name, cls.source / name)
        # Files that must never be swept into the public artifact by a broad copy.
        for name in ('src/private.py', 'data/raw/input.zip', 'downloads/project.zip',
                     'site/assets/build.py', 'site/assets/raw.csv',
                     'site/assets/raw.json', 'site/assets/data/unapproved.json', '_site/stale.py'):
            path = cls.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('not website content', encoding='utf-8')
        cls.output = build_pages(cls.source)
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(cls.output)))
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}/sports-portfolio/'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temp.cleanup()

    def test_bundle_contains_only_runtime_files_and_approved_demo_data(self):
        files = [path.relative_to(self.output).as_posix() for path in self.output.rglob('*') if path.is_file()]
        self.assertFalse(any(name.startswith(('src/', 'data/', 'results/', 'tests/', 'downloads/')) for name in files))
        self.assertFalse(any(name.endswith(('.py', '.zip', '.csv', '.md', '.yml')) for name in files))
        self.assertNotIn('site/assets/raw.json', files)
        self.assertNotIn('stale.py', files)
        self.assertEqual({name for name in files if name.endswith('.json')}, {
            f'site/assets/data/{name}.json' for name in ('chase', 'nfl', 'soccer', 'nfl-early-downs')})
        self.assertIn('index.html', files)
        self.assertIn('.nojekyll', files)
        self.assertIn('site/assets/logger.mjs', files)

    def test_every_published_file_and_link_works_under_project_prefix(self):
        for path in self.output.rglob('*'):
            if not path.is_file():
                continue
            url = urljoin(self.base, path.relative_to(self.output).as_posix())
            with urlopen(Request(url, method='HEAD'), timeout=5) as response:
                self.assertEqual(response.status, 200, url)
                if path.suffix == '.mjs':
                    self.assertIn('javascript', response.headers['Content-Type'])
            if path.suffix == '.html':
                links = PageLinks()
                links.feed(path.read_text(encoding='utf-8'))
                for ref in links.refs:
                    if urlsplit(ref).scheme or urlsplit(ref).netloc:
                        continue
                    target = urljoin(url, ref)
                    self.assertTrue(target.startswith(self.base), target)
                    with urlopen(Request(target, method='HEAD'), timeout=5) as response:
                        self.assertEqual(response.status, 200, target)
        with urlopen(self.base, timeout=5) as response:
            self.assertIn('url=./site/', response.read().decode())
        soccer = json.loads((self.output / 'site/assets/data/soccer.json').read_text(encoding='utf-8'))
        for team in soccer['teams']:
            for suffix in ('', '-mobile'):
                self.assertTrue((self.output / f'site/assets/soccer-{team["map_slug"]}{suffix}.svg').is_file())

    def test_former_source_dataset_and_zip_urls_return_404(self):
        paths = ['README.md', 'build_site.py', 'build_pages.py', 'preview.py',
                 'fetch_sports.py', 'package_project.py', '.github/workflows/pages.yml',
                 'src/cricket.py', 'src/pipeline.py', 'src/chase.py', 'src/nfl.py',
                 'src/soccer.py', 'src/verification.py', 'tests/test_workflow.py',
                 'data/raw/mlc_json.zip', 'data/reference/scorecard_expected.json',
                 'data/sports/sources.json', 'results/coverage.json',
                 'results/sports/nfl_plays.csv', 'results/scorecard_check.csv',
                 'downloads/sports-portfolio.zip', 'downloads/cricket-analytics-portfolio.zip',
                 'archive/refs/heads/main.zip',
                 'docs/checkpoints.json', 'site/assets/data/', 'src/private.py',
                 'src/nba_shots.py', 'src/nba_lineups.py', 'src/powerplay_recovery.py', 'src/nfl_early_downs.py',
                 'results/sports/nba-shot-zones.csv', 'results/sports/nfl-early-down-plays.csv',
                 'data/expansion/raw/shotdetail_2023.tar.xz', 'data/expansion/raw/icc_womens_t20_world_cup_json.zip']
        for path in paths:
            for method in ('GET', 'HEAD'):
                with self.assertRaises(HTTPError, msg=f'{method} {path}') as caught:
                    urlopen(Request(urljoin(self.base, path), method=method), timeout=5)
                self.assertEqual(caught.exception.code, 404, path)
                caught.exception.close()

    def test_crawlers_receive_static_social_tags_and_public_png(self):
        for path in ('', 'site/', 'site/index.html', 'site/analytics.html'):
            request = Request(urljoin(self.base, path), headers={'User-Agent': 'LinkedInBot/1.0'})
            with urlopen(request, timeout=5) as response:
                html = response.read().decode('utf-8')
                head = html.split('</head>', 1)[0]
                for key in ('og:title', 'og:description', 'og:image', 'og:url', 'og:type'):
                    self.assertIn(f'property="{key}"', head)
                self.assertIn('name="twitter:card" content="summary_large_image"', head)
                self.assertIn('https://vansh2008s.github.io/sports-portfolio/site/assets/social-preview.png', head)
        for method in ('GET', 'HEAD'):
            request = Request(urljoin(self.base, 'site/assets/social-preview.png'), method=method,
                              headers={'User-Agent': 'LinkedInBot/1.0'})
            with urlopen(request, timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers.get_content_type(), 'image/png')
                self.assertEqual(int(response.headers['Content-Length']), (ROOT/'site/assets/social-preview.png').stat().st_size)

    def test_only_completed_sports_and_cricket_groups_are_visible(self):
        analytics = (self.output / 'site/analytics.html').read_text(encoding='utf-8')
        cricket = (self.output / 'site/cricket.html').read_text(encoding='utf-8')
        for sport, label in SPORTS:
            self.assertEqual(f'>{label}</a>' in analytics, bool(sport_projects(sport)), label)
        for group, label in CRICKET_COMPETITIONS:
            self.assertEqual(f'id="{group}"' in cricket, bool(sport_projects('cricket', group)), label)
        self.assertIn('href="soccer.html"', analytics)
        self.assertIn('href="media.html"', analytics)
        for route in ('chase', 'nfl', 'soccer', 'tsk-batting', 'tsk-bowling', 'seattle-scouting', 'media', 'logger', 'interview', 'method', 'evidence'):
            self.assertTrue((self.output / f'site/{route}.html').is_file(), route)
        for old_id in ('batting', 'bowling', 'scouting', 'about'):
            self.assertIn(f'id="{old_id}"', cricket)

    def test_validation_rejects_reintroduced_download_and_build_links(self):
        for ref in ('../src/chase.py', '../README.md', 'assets/logger.mjs',
                    'https://github.com/Vansh2008s/sports-portfolio/archive/refs/heads/main.zip',
                    'https://example.com/raw.csv'):
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                (output / 'index.html').write_text(f'<a href="{ref}">Download</a>', encoding='utf-8')
                with self.assertRaises(ValueError, msg=ref):
                    validate_pages(output)


if __name__ == '__main__':
    unittest.main()
