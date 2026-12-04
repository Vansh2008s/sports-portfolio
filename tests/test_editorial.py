"""Accessibility and navigation checks for the shared editorial theme."""
import re
import unittest
from pathlib import Path
from src.sports_site import PROJECTS

ROOT = Path(__file__).resolve().parents[1]


def luminance(hex_color):
    if len(hex_color)==4:
        hex_color='#'+''.join(c*2 for c in hex_color[1:])
    values = [int(hex_color[i:i+2], 16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(linear, (.2126,.7152,.0722)))


class EditorialTheme(unittest.TestCase):
    def test_small_text_palette_meets_aa_on_all_reading_surfaces(self):
        css = (ROOT/'site/assets/portfolio.css').read_text(encoding='utf-8')
        colors = dict(re.findall(r'--([\w-]+):\s*(#[\da-f]{6}|#[\da-f]{3})(?![\da-f])', css))
        for foreground in ('ink','ink-2','muted','accent','accent-dark'):
            for background in ('paper','surface','white'):
                high,low = sorted((luminance(colors[foreground]),luminance(colors[background])),reverse=True)
                self.assertGreaterEqual((high+.05)/(low+.05),4.5,(foreground,background))

    def test_generated_pages_have_one_header_and_keep_project_routes(self):
        for page in (ROOT/'site').glob('*.html'):
            html = page.read_text(encoding='utf-8')
            self.assertEqual(html.count('<header'),1,page.name)
            self.assertNotIn('class="subnav"',html,page.name)
            self.assertIn('href="#main"',html,page.name)
            self.assertIn('alt="StatsBomb"',html,page.name)
            self.assertNotIn('class="focus-list"',html,page.name)
        analytics = (ROOT/'site/analytics.html').read_text(encoding='utf-8')
        for project in PROJECTS:
            if project[4]=='Analytics':self.assertIn(f'href="{project[3]}"',analytics)

    def test_published_figures_use_the_shared_palette_and_local_type(self):
        for path in (ROOT/'site/assets').glob('*.svg'):
            svg = path.read_text(encoding='utf-8')
            self.assertNotRegex(svg, r'#(?:0f766e|08766c)\b',path.name)
        css = (ROOT/'site/assets/portfolio.css').read_text(encoding='utf-8')
        self.assertIn('@media(prefers-reduced-motion:reduce)',css)
        self.assertIn(':focus-visible',css)
        self.assertNotIn('Refinement layer',css)


if __name__=='__main__':
    unittest.main()
