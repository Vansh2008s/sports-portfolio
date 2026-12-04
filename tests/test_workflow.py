"""Run with: python -m unittest discover -s tests -v."""
import copy
import csv
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile

from src.cricket import TSK, deliveries, exclusion_reason, phase_for_over, phase_summary, totals
from src.pipeline import ROOT
from src.verification import scorecard_check


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.images, self.external_assets = [], set(), [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        for key in ('href', 'src', 'srcset'):
            if key in a:
                self.refs.append(a[key])
                # A canonical URL identifies the page; it is not a fetched asset.
                runtime_asset = tag in {'script', 'img', 'source'} or tag == 'link' and a.get('rel') != 'canonical'
                if runtime_asset and urlsplit(a[key]).scheme:
                    self.external_assets.append(a[key])
        if tag == 'img':
            self.images.append(a)


def sample_ball(runs=0, extras=None, wickets=None):
    extras = extras or {}
    ball = {'batter': 'Batter', 'bowler': 'Bowler',
            'runs': {'batter': runs, 'extras': sum(extras.values()), 'total': runs + sum(extras.values())}}
    if extras:
        ball['extras'] = extras
    if wickets:
        ball['wickets'] = [{'kind': k, 'player_out': 'Batter'} for k in wickets]
    return ball


def synthetic_match(overs):
    return {'info': {'balls_per_over': 6, 'dates': ['2026-01-01'], 'teams': ['A', 'B'],
                     'venue': 'Test', 'overs': 20, 'event': {'match_number': 1}, 'outcome': {'winner': 'A'}},
            'innings': [{'team': 'A', 'overs': overs}, {'team': 'B', 'overs': [], 'target': {'runs': 50, 'overs': 20}}]}


class CricketEdgeCases(unittest.TestCase):
    def test_recorded_over_boundaries_survive_illegal_deliveries_and_miscounts(self):
        m = synthetic_match([{'over': 5, 'deliveries': [sample_ball(extras={'wides': 5})] * 9},
                             {'over': 6, 'deliveries': [sample_ball()]},
                             {'over': 14, 'deliveries': [sample_ball()]},
                             {'over': 15, 'deliveries': [sample_ball()]}])
        phases = [r['phase'] for r in deliveries('test', m)]
        self.assertEqual(phases, ['Powerplay'] * 9 + ['Middle', 'Middle', 'Death'])
        with self.assertRaises(ValueError):
            phase_for_over(20)

    def test_illegal_runs_penalties_byes_and_dismissals(self):
        m = synthetic_match([{'over': 0, 'deliveries': [
            sample_ball(extras={'wides': 3}),
            sample_ball(4, {'noballs': 1}),
            sample_ball(extras={'byes': 4}),
            sample_ball(extras={'legbyes': 2}),
            sample_ball(extras={'penalty': 5}),
            sample_ball(wickets=['retired hurt']),
            sample_ball(wickets=['run out']),
            sample_ball(wickets=['retired out']),
            sample_ball(wickets=['caught'])]}])
        t = totals(deliveries('test', m))
        self.assertEqual(t['team_runs'], 19)
        self.assertEqual(t['bowler_runs'], 8)
        self.assertEqual(t['legal_balls'], 7)
        self.assertEqual(t['team_wickets'], 3)
        self.assertEqual(t['bowler_wickets'], 1)
        self.assertEqual(t['team_dot'], 4)  # byes/leg-byes/penalties aren't team dots

    def test_unphased_penalty_stops_for_review(self):
        m = synthetic_match([])
        m['innings'][0]['penalty_runs'] = {'pre': 5}
        with self.assertRaisesRegex(ValueError, 'penalty needs manual review'):
            deliveries('test', m)

    def test_super_over_is_not_a_normal_phase(self):
        m = synthetic_match([{'over': 0, 'deliveries': [sample_ball(1)]}])
        m['innings'].append({'team': 'A', 'super_over': True, 'overs': [{'over': 0, 'deliveries': [sample_ball(6)]}]})
        self.assertEqual(totals(deliveries('test', m))['team_runs'], 1)

    def test_early_chase_is_kept_but_shortened_allocation_is_excluded(self):
        m = synthetic_match([{'over': 0, 'deliveries': [sample_ball(6)]}])
        self.assertEqual(exclusion_reason(m), 'included')
        m['innings'][1]['target']['overs'] = 14
        self.assertEqual(exclusion_reason(m), 'shortened allocation')

    def test_rates_are_pooled_and_reached_innings_are_not_imputed(self):
        # 1 run / 1 ball + 9 runs / 3 balls: pooled 15 R/over, not mean-rate 12.
        rows = [{'match_id': str(j), 'innings': 1, 'phase': 'Death', 'team_runs': n,
                 'team_wickets': 1, 'legal_balls': balls, 'bowler_runs': n,
                 'bowler_wickets': 1, 'wides': 0, 'noballs': 0, 'byes': 0,
                 'legbyes': 0, 'penalty': 0, 'team_dot': 0} for j, (n, balls) in enumerate([(1, 1), (9, 3)])]
        death = phase_summary(rows, 'A')[2]
        self.assertEqual(death['innings_reached'], 2)
        self.assertEqual(death['runs_per_over'], 15)
        self.assertEqual(death['wickets_per_innings_reached'], 1)
        self.assertIsNone(phase_summary(rows, 'A')[0]['runs_per_over'])


class FinalWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'results/analysis.json').read_text(encoding='utf-8'))

    def test_independent_scorecard_and_phase_example(self):
        expected = json.loads((ROOT / 'data/reference/scorecard_expected.json').read_text())
        with zipfile.ZipFile(ROOT / 'data/raw/mlc_json.zip') as z:
            match = json.loads(z.read(expected['match_id'] + '.json'))
        checks = scorecard_check(match, expected)
        self.assertEqual(len(checks), 38)
        rows = [r for r in deliveries(expected['match_id'], match)
                if r['batting_team'] == 'Seattle Orcas' and r['phase'] == 'Powerplay']
        self.assertEqual(len(rows), 39)
        self.assertEqual([sum(r['team_runs'] for r in rows if r['over_zero_based'] == o) for o in range(6)], [16, 6, 8, 13, 5, 9])
        t = totals(rows)
        self.assertEqual((t['team_runs'], t['legal_balls'], t['bowler_runs'], t['team_wickets']), (57, 36, 52, 0))
        # Make sure independent expectations actually reject a corrupted transcription.
        bad = copy.deepcopy(match)
        bad['innings'][0]['overs'][0]['deliveries'][0]['runs']['batter'] += 1
        bad['innings'][0]['overs'][0]['deliveries'][0]['runs']['total'] += 1
        with self.assertRaises(AssertionError):
            scorecard_check(bad, expected)

    def test_sample_and_non_generated_readme_claims(self):
        c = self.data['coverage']
        self.assertEqual((c['available_matches'], c['available_regular_matches'], c['eligible_matches'], c['eligible_innings']), (34, 30, 29, 58))
        batting = self.data['batting']
        mid = next(r for r in batting if r['side'] == TSK and r['phase'] == 'Middle')
        self.assertEqual((mid['runs'], mid['legal_balls'], mid['innings_reached']), (632, 540, 10))
        self.assertAlmostEqual(mid['tsk_minus_benchmark_rpo'], -1.1050925925925927)
        pp = self.data['workload_leaders']['Powerplay']
        self.assertEqual(pp['bowler'], 'AF Milne')
        self.assertEqual((pp['legal_balls'], pp['phase_team_legal_balls'], pp['bowler_runs']), (96, 360, 98))
        self.assertEqual(f"{pp['economy']:.2f}", '6.12')
        scout, baseline = self.data['scouting']
        self.assertEqual((scout['team_dot_balls'], scout['legal_balls'], scout['innings']), (143, 360, 10))
        self.assertEqual((baseline['team_dot_balls'], baseline['legal_balls'], baseline['innings'], baseline['matches']), (730, 1728, 48, 29))
        self.assertEqual(self.data['scouting_below_baseline_matches'], 6)
        self.assertEqual((min(r['dot_ball_pct'] for r in self.data['scouting_matches']), max(r['dot_ball_pct'] for r in self.data['scouting_matches'])), (700/36, 2300/36))
        readme = (ROOT / 'docs/cricket-README.md').read_text(encoding='utf-8')
        for text in ('7.02', '8.13', '−1.11', '26.7%', '27.0%', '6.12', '10.64', '39.72%', '42.25%', '−2.52', '19.44–63.89%'):
            self.assertIn(text, readme)

    def test_all_innings_and_phase_accounting(self):
        with (ROOT / 'results/innings_reconciliation.csv').open(newline='') as f:
            innings = list(csv.DictReader(f))
        self.assertEqual(len(innings), 58)
        self.assertTrue(all(r['passed'] == 'True' for r in innings))
        for phase in ('Powerplay', 'Middle', 'Death'):
            rows = [r for r in self.data['bowling'] if r['phase'] == phase]
            self.assertAlmostEqual(sum(r['workload_share_pct'] for r in rows), 100)
        self.assertEqual(self.data['coverage']['delivery_penalty_runs'], 0)

    def test_csvs_match_final_analysis_objects(self):
        for filename, key in [('tsk_batting_phases.csv', 'batting'), ('tsk_bowling_phases.csv', 'bowling'),
                              ('scouting_summary.csv', 'scouting'), ('scouting_matches.csv', 'scouting_matches')]:
            with (ROOT / 'results' / filename).open(newline='') as f:
                stored = list(csv.DictReader(f))
            self.assertEqual(len(stored), len(self.data[key]))
            for a, b in zip(stored, self.data[key]):
                for name, value in b.items():
                    if isinstance(value, float):
                        self.assertAlmostEqual(float(a[name]), value, places=7)
                    else:
                        self.assertEqual(a[name], str(value))

    def test_site_local_links_fragments_alts_and_no_external_assets(self):
        pages = {}
        for path in (ROOT / 'site').glob('*.html'):
            parsed = Links()
            parsed.feed(path.read_text(encoding='utf-8'))
            pages[path.resolve()] = parsed
            self.assertFalse(parsed.external_assets, str(path))
            # Decorative card thumbnails intentionally use alt="" beside a text link.
            self.assertTrue(all('alt' in i for i in parsed.images))
        for path, parsed in pages.items():
            for ref in parsed.refs:
                url = urlsplit(ref)
                if url.scheme or url.netloc:
                    continue
                self.assertFalse(url.path.startswith('/'), 'Local URLs must stay relative')
                target = (path.parent / unquote(url.path)).resolve() if url.path else path
                self.assertTrue(target.is_relative_to(ROOT), ref)
                self.assertTrue(target.exists(), f'{path.name}: missing {ref}')
                if url.fragment and target in pages:
                    self.assertIn(url.fragment, pages[target].ids, f'{path.name}: bad anchor {ref}')

    def test_all_svg_assets_are_valid(self):
        for name in ('batting', 'bowling', 'scouting'):
            for suffix in ('', '-mobile'):
                root = ET.parse(ROOT / f'site/assets/{name}{suffix}.svg').getroot()
                self.assertIsNotNone(root.find('{http://www.w3.org/2000/svg}title'))
                self.assertIsNotNone(root.find('{http://www.w3.org/2000/svg}desc'))


if __name__ == '__main__':
    unittest.main()
