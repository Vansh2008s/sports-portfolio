import csv
import json
import math
from collections import defaultdict
from html.parser import HTMLParser
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from src.pipeline import ROOT
from src.chase import features, predict, eligible_reason
from src.soccer import category, creation


class SportsAnalysis(unittest.TestCase):
    def test_chronological_whole_match_holdout_and_error_recalculation(self):
        with (ROOT/'results/sports/chase_predictions.csv').open(newline='',encoding='utf-8') as f:
            rows=list(csv.DictReader(f))
        groups=defaultdict(list)
        for row in rows:groups[row['match_id']].append(row)
        self.assertTrue(all(len({r['split'] for r in group})==1 for group in groups.values()))
        train={m for m,g in groups.items() if g[0]['split']=='train'}
        test=set(groups)-train
        self.assertEqual((len(train),len(test)),(215,68))
        self.assertTrue(all(r['season']=='2025' for m in test for r in groups[m]))
        self.assertTrue(all(r['season'] in {'2022','2023','2024'} for m in train for r in groups[m]))
        summary=json.loads((ROOT/'results/sports/chase.json').read_text())
        model=[];baseline=[]
        for mid in test:
            states=[r for r in groups[mid] if r['terminal']=='False']
            model.append(sum((float(r['probability'])-int(r['won']))**2 for r in states)/len(states))
            baseline.append(sum((float(r['baseline'])-int(r['won']))**2 for r in states)/len(states))
            for r in states:
                self.assertTrue(0<float(r['probability'])<1)
                state={k:int(r[k]) for k in ['runs_needed','balls_remaining','wickets_in_hand']}
                self.assertAlmostEqual(predict(summary['coefficients'],state),float(r['probability']),places=7)
        self.assertAlmostEqual(sum(model)/len(model),summary['model_brier'],places=7)
        self.assertAlmostEqual(sum(baseline)/len(baseline),summary['baseline_brier'],places=7)
        self.assertEqual(sum(c['snapshots'] for c in summary['calibration']),summary['holdout_snapshots'])

    def test_features_ignore_future_labels(self):
        state={'runs_needed':80,'balls_remaining':48,'wickets_in_hand':7}
        self.assertEqual(features(state),[1,.8,.8,.6])
        self.assertEqual(features({**state,'won':1,'future_runs':100}),features(state))

    def test_ties_and_revised_targets_are_excluded(self):
        self.assertIn('tie',eligible_reason({'info':{'outcome':{'result':'tie'}},'innings':[]}))
        m={'info':{'overs':20,'outcome':{'winner':'B','method':'D/L'}},'innings':[{'team':'A'},{'team':'B'}]}
        self.assertIn('revised',eligible_reason(m))

    def test_nfl_coverage_uniqueness_and_published_checks(self):
        summary=json.loads((ROOT/'results/sports/nfl.json').read_text())
        self.assertEqual([c['available_games'] for c in summary['coverage']],[272,272])
        with (ROOT/'results/sports/nfl_plays.csv').open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),len({(r['game_id'],r['play_id']) for r in rows}))
        self.assertEqual(len(rows),7488)
        self.assertEqual(sum(r['decision']=='go' for r in rows),1525)
        self.assertEqual(sum(int(r['converted']) for r in rows),836)
        self.assertEqual(summary['decisions']+sum(e['plays'] for e in summary['exclusions']),8400)
        with (ROOT/'results/sports/nfl_verified_plays.csv').open(newline='') as f: checks=list(csv.DictReader(f))
        self.assertEqual(len(checks),4);self.assertTrue(all(c['passed']=='True' for c in checks))

    def test_soccer_categories_conserve_shots_and_key_passes(self):
        summary=json.loads((ROOT/'results/sports/soccer.json').read_text())
        with (ROOT/'results/sports/soccer_team_categories.csv').open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
        with (ROOT/'results/sports/soccer_match_coverage.csv').open(newline='') as f: coverage=list(csv.DictReader(f))
        self.assertEqual(len(coverage),64)
        self.assertEqual(sum(int(r['shots']) for r in rows),1635)
        self.assertEqual(sum(int(r['normal_period_shots']) for r in coverage),1635)
        self.assertEqual(len({r['team'] for r in rows}),32)
        for r in rows:
            self.assertEqual(int(r['linked_key_pass_shots']),sum(int(r[k]) for k in ['cut_back_shots','cross_shots','other_linked_pass_shots']))
        self.assertEqual(summary['missing_key_pass_references'],0)
        self.assertEqual(summary['plot_clamped_locations'],1)
        self.assertEqual(summary['focus_open']['cross_shots'],20)
        self.assertEqual(summary['focus_open']['linked_key_pass_shots'],54)

    def test_soccer_set_piece_context_and_missing_pass_are_explicit(self):
        e={'shot':{'type':{'name':'Open Play'}},'play_pattern':{'name':'From Corner'}}
        self.assertEqual(category(e),'Set piece')
        self.assertEqual(creation(e,{}),'No linked key pass')
        e['shot']['type']['name']='Penalty';self.assertEqual(category(e),'Penalty')
        e['shot']['key_pass_id']='pass';p={'pass':{'cross':True,'cut_back':True},'type':{'name':'Pass'}}
        self.assertEqual(creation(e,{'pass':p}),'Cut-back')

    def test_all_team_maps_and_unique_html_ids(self):
        for path in (ROOT/'site/assets').glob('soccer-*.svg'): ET.parse(path)
        class IDs(HTMLParser):
            def __init__(self):super().__init__();self.ids=[]
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if 'id'in a:self.ids.append(a['id'])
        for page in (ROOT/'site').glob('*.html'):
            p=IDs();p.feed(page.read_text(encoding='utf-8'))
            self.assertEqual(len(p.ids),len(set(p.ids)),str(page))

    @unittest.skipUnless(shutil.which('node'),'Node is only needed for browser-logic verification')
    def test_javascript_filter_and_csv_parity(self):
        result=subprocess.run(['node','tests/test_browser_logic.mjs'],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        with (ROOT/'examples/logger-core-export.csv').open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),3);self.assertTrue(all(r['source']=='sample' for r in rows))


if __name__=='__main__':unittest.main()
