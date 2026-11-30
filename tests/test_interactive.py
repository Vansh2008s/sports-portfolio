"""Behavioural coverage for the interactive figures: mark ids, linked rows, derived groups, replay data."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
PAGES = ['mlc.html', 'tsk-batting.html', 'tsk-bowling.html', 'seattle-scouting.html', 'nba-shot-profile.html',
         'nba-lineups.html', 'powerplay-recovery.html', 'chase.html', 'nfl-early-downs.html']


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.rows, self.marks, self.data = [], set(), {}, {}
        self._chart, self._script = None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'figure' and 'data-ichart' in a:
            self._chart = a['data-ichart']
            self.marks.setdefault(self._chart, set())
        if tag == 'tr' and 'data-row' in a:
            self.rows.add(a['data-row'])
        if 'data-mark' in a and self._chart:
            self.marks[self._chart].add(a['data-mark'])
        if tag == 'script' and a.get('class') == 'ichart-data':
            self._script, self._buf = True, ''

    def handle_data(self, data):
        if self._script:
            self._buf += data

    def handle_endtag(self, tag):
        if tag == 'script' and self._script:
            self.data[self._chart] = json.loads(self._buf)
            self._script = False
        if tag == 'figure':
            self._chart = None


def parse(name):
    c = Collector()
    c.feed((SITE / name).read_text(encoding='utf-8'))
    return c


class InteractiveFigures(unittest.TestCase):
    def test_every_mark_has_details_and_linked_rows_exist(self):
        for name in PAGES:
            c = parse(name)
            self.assertTrue(c.data, name)
            for chart, config in c.data.items():
                svg_marks = c.marks[chart]
                self.assertTrue(svg_marks, f'{name}:{chart} has no marks')
                self.assertEqual(svg_marks - set(config['marks']), set(), f'{name}:{chart} marks without details')
                for mid, mark in config['marks'].items():
                    self.assertIn(mid, svg_marks, f'{name}:{chart}:{mid} has details but no mark')
                    for key in mark.get('rows', []):
                        self.assertIn(key, c.rows, f'{name}:{chart}:{mid} links missing row {key}')

    def test_inline_charts_have_unique_ids(self):
        for name in PAGES + ['index.html', 'soccer.html', 'nfl.html']:
            ids = parse(name).ids
            self.assertEqual(len(ids), len(set(ids)), name)

    def test_inline_svgs_do_not_ship_global_styles(self):
        for name in PAGES:
            html = (SITE / name).read_text(encoding='utf-8')
            self.assertNotIn('<style>text{', html, name)

    def test_soccer_location_groups_match_published_aggregates(self):
        data = json.loads((SITE / 'assets/data/soccer.json').read_text(encoding='utf-8'))
        for team in data['teams']:
            svg = (SITE / f'assets/soccer-{team["map_slug"]}.svg').read_text(encoding='utf-8')
            for category, key in (('Open play', 'open'), ('Set piece', 'set')):
                split = next((s for s in data['splits'] if s['team'] == team['team'] and s['category'] == category), None)
                inside, outside = svg.count(f'data-mark="soc-{key}-in"'), svg.count(f'data-mark="soc-{key}-out"')
                if split:
                    self.assertEqual((inside, inside + outside), (split['inside_box_shots'], split['shots']), (team['team'], category))
                else:
                    self.assertEqual(inside + outside, 0)

    def test_chase_regression_states_are_read_from_the_dataset(self):
        data = json.loads((SITE / 'assets/data/chase.json').read_text(encoding='utf-8'))
        match = next(m for m in data['matches'] if m['id'] == '1473438')
        by_balls = {s['balls_bowled']: s for s in match['states']}
        five, ten = by_balls[30], by_balls[60]
        self.assertEqual((five['overs_display'], five['runs'], five['wickets'], five['runs_needed'], five['balls_remaining']), ('5.0', 75, 0, 100, 90))
        self.assertAlmostEqual(five['probability'], 0.864, places=3)
        self.assertEqual((ten['overs_display'], ten['runs'], ten['wickets'], ten['runs_needed'], ten['balls_remaining']), ('10.0', 104, 1, 71, 60))
        self.assertAlmostEqual(ten['probability'], 0.837, places=3)
        final = match['states'][-1]
        self.assertTrue(final['terminal'])
        self.assertEqual(final['overs_display'], '16.2')
        self.assertEqual(sum(s['terminal'] for s in match['states']), 1)
        for m in data['matches']:
            balls = [s['balls_bowled'] for s in m['states']]
            self.assertEqual(balls, sorted(set(balls)), m['id'])      # unique, ordered legal-ball ids

    def test_chase_page_loads_interaction_modules_and_no_autoplay(self):
        html = (SITE / 'chase.html').read_text(encoding='utf-8')
        self.assertIn('chase-view.mjs', html)
        self.assertIn('static-figures.mjs', html)
        script = (SITE / 'assets/chase-view.mjs').read_text(encoding='utf-8')
        self.assertNotRegex(script, r'setInterval\([^)]*\)\s*;\s*render\(\)\s*;\s*$')
        self.assertEqual(len(re.findall(r'setInterval\(', script)), 1)   # only inside the manual Play handler


if __name__ == '__main__':
    unittest.main()
