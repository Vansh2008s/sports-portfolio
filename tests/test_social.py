"""Crawler-visible metadata and the committed social image; no JavaScript needed."""
from html.parser import HTMLParser
from pathlib import Path
import struct
import unittest
from urllib.parse import urlsplit

from src.social import SITE_URL, IMAGE_URL, IMAGE_PATH, metadata

ROOT = Path(__file__).resolve().parents[1]


class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.meta = {}
        self.canonical = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'head':
            self.inside = True
        if not self.inside:
            return
        if tag == 'meta':
            key = attrs.get('property', attrs.get('name'))
            if key:
                self.meta.setdefault(key, []).append(attrs.get('content', ''))
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs['href'])

    def handle_endtag(self, tag):
        if tag == 'head':
            self.inside = False


class SocialSharing(unittest.TestCase):
    def test_every_static_page_has_complete_unique_head_metadata(self):
        pages = [ROOT/'index.html', *sorted((ROOT/'site').glob('*.html'))]
        self.assertGreater(len(pages), 20)
        for page in pages:
            with self.subTest(page=page.name):
                head = Head()
                head.feed(page.read_text(encoding='utf-8'))
                for key in ('og:title', 'og:description', 'og:image', 'og:url', 'og:type',
                            'og:image:width', 'og:image:height', 'og:image:type', 'og:image:alt',
                            'twitter:card', 'twitter:title', 'twitter:description', 'twitter:image', 'twitter:image:alt'):
                    self.assertEqual(len(head.meta[key]), 1, key)
                    self.assertTrue(head.meta[key][0].strip(), key)
                url = SITE_URL if page.name == 'index.html' else SITE_URL+'site/'+page.name
                self.assertEqual(head.meta['og:url'], [url])
                self.assertEqual(head.canonical, [url])
                self.assertEqual(head.meta['og:type'], ['website'])
                self.assertEqual(head.meta['twitter:card'], ['summary_large_image'])
                self.assertEqual(head.meta['og:title'], head.meta['twitter:title'])
                self.assertEqual(head.meta['og:description'], head.meta['twitter:description'])
                for key in ('og:image', 'og:image:secure_url', 'twitter:image'):
                    self.assertEqual(head.meta[key], [IMAGE_URL])
                for value in (url, IMAGE_URL):
                    self.assertEqual(urlsplit(value).scheme, 'https')
                    self.assertEqual(urlsplit(value).netloc, 'vansh2008s.github.io')
                    self.assertNotIn('localhost', value)

    def test_png_dimensions_size_and_declared_type_match(self):
        image = (ROOT/IMAGE_PATH).read_bytes()
        self.assertEqual(image[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(image[12:16], b'IHDR')
        self.assertEqual(struct.unpack('>II', image[16:24]), (1200, 630))
        self.assertLess(len(image), 5*1024*1024)
        head = Head()
        head.feed((ROOT/'index.html').read_text(encoding='utf-8'))
        self.assertEqual(head.meta['og:image:width'], ['1200'])
        self.assertEqual(head.meta['og:image:height'], ['630'])
        self.assertEqual(head.meta['og:image:type'], ['image/png'])

    def test_root_entry_contains_card_before_existing_browser_redirect(self):
        root = (ROOT/'index.html').read_text(encoding='utf-8')
        self.assertLess(root.index('property="og:image"'), root.index('http-equiv="refresh"'))
        self.assertIn('content="0; url=./site/"', root)
        home, entry = Head(), Head()
        home.feed((ROOT/'site/index.html').read_text(encoding='utf-8'))
        entry.feed(root)
        social = lambda head: {k:v for k,v in head.meta.items() if k.startswith(('og:', 'twitter:'))}
        self.assertEqual(social(home), social(entry))

    def test_page_titles_are_safely_escaped_in_static_attributes(self):
        head = Head()
        head.feed('<head>'+metadata('A "quoted" question & answer', 'nba-shot-profile.html')+'</head>')
        self.assertEqual(head.meta['og:title'], ['A "quoted" question & answer'])
        self.assertEqual(head.meta['og:url'], [SITE_URL+'site/nba-shot-profile.html'])


if __name__ == '__main__':
    unittest.main()
