import csv
import itertools
import json
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from collections import defaultdict
from src.nfl_early_downs import analyze, classify, empty, summarize, LABELS
from src.project_sources import ROOT
from src.sports_common import read_json


class NFLEarlyDowns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read_json(ROOT/'results/sports/nfl-early-downs.json')

    def test_ledger_reconciles_coverage_classification_and_matching(self):
        with (ROOT/'results/sports/nfl-early-down-plays.csv').open(newline='',encoding='utf-8') as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),len({(r['game_id'],r['play_id']) for r in rows}))
        self.assertEqual(len({r['game_id'] for r in rows}),272)
        self.assertEqual(len({r['game_id'] for r in rows if r['team']=='BAL'}),17)
        self.assertEqual(sum(r['team']=='BAL' for r in rows),806)
        self.assertEqual(sum(r['team']=='BAL' and r['scramble']=='1' for r in rows),33)
        self.assertEqual(sum(r['team']=='BAL' and r['sack']=='1' for r in rows),18)
        self.assertTrue(all(r['kind']=='dropback' for r in rows if r['scramble']=='1' or r['sack']=='1'))
        cells=defaultdict(lambda:[0,0])
        for r in rows:
            if r['team']=='BAL':
                values=cells[tuple(r[k] for k in LABELS)]
                values[0]+=1;values[1]+=int(r['kind']=='run')
        for c in self.data['cells']:
            self.assertEqual(cells[tuple(c[k] for k in LABELS)],[c['team']['n'],c['team']['run']])
        supported=[c for c in self.data['cells'] if c['rest']['n']>=20]
        n=sum(c['team']['n'] for c in supported)
        self.assertEqual(n,764)
        self.assertEqual(sum(c['team']['run'] for c in supported),395)
        expected=sum(c['team']['n']*c['rest']['run']/c['rest']['n'] for c in supported)/n
        self.assertAlmostEqual(expected,self.data['summary']['expected_run_rate'])
        self.assertEqual(len(self.data['published_checks']),4)
        for cohort in ('team','rest'):
            self.assertEqual(self.data['early_down_records'][cohort],sum(c[cohort]['n'] for c in self.data['cells'])+sum(v for k,v in self.data['exclusions'].items() if k.startswith(cohort+':')))
        for suffix in ('','-mobile'):
            ET.parse(ROOT/f'site/assets/nfl-early-downs{suffix}.svg')

    def test_standardization_weights_team_situations_and_excludes_sparse_cells(self):
        def cell(team_n,team_run,rest_n,rest_run):
            return {'team':{**empty(),'n':team_n,'run':team_run,'dropback':team_n-team_run},'rest':{**empty(),'n':rest_n,'run':rest_run,'dropback':rest_n-rest_run}}
        data=[cell(90,45,100,90),cell(10,5,900,90),cell(5,5,19,19)]
        r=summarize(data)
        self.assertEqual((r['matched'],r['unmatched']),(100,5))
        self.assertAlmostEqual(r['expected_run_rate'],.82)
        self.assertAlmostEqual(r['run_rate'],.5)
        self.assertIsNone(summarize([])['run_rate'])
        self.assertEqual(summarize([])['outcomes'][0]['n'],0)

    def test_scrambles_and_sacks_remain_dropbacks_and_penalties_are_excluded(self):
        row={'play_type':'run','rush_attempt':'1','qb_scramble':'1','qb_dropback':'1'}
        self.assertEqual(classify(row),'dropback')
        self.assertEqual(classify({'play_type':'pass','sack':'1','qb_dropback':'1'}),'dropback')
        self.assertIn('penalty',classify({**row,'penalty':'1'}))
        self.assertIn('conflicting',classify({**row,'qb_dropback':'0'}))

    @unittest.skipUnless(shutil.which('node'),'Node required for browser calculation parity')
    def test_all_720_browser_filter_combinations_match_python(self):
        filters=[dict(zip(LABELS,values)) for values in itertools.product(*[['all',*v] for v in LABELS.values()])]
        self.assertEqual(len(filters),720)
        code="""import fs from 'node:fs'; import {summarize} from './site/assets/early-down-core.mjs';
const {cells,filters}=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(filters.map(f=>summarize(cells,f))));"""
        actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],input=json.dumps({'cells':self.data['cells'],'filters':filters}).encode(),cwd=ROOT))
        def compare(a,b):
            if isinstance(a,dict):
                self.assertEqual(set(a),set(b))
                for k in a:compare(a[k],b[k])
            elif isinstance(a,list):
                self.assertEqual(len(a),len(b))
                for x,y in zip(a,b):compare(x,y)
            elif isinstance(a,float):self.assertAlmostEqual(a,b,places=10)
            else:self.assertEqual(a,b)
        for f,js in zip(filters,actual):compare(summarize(self.data['cells'],f),js)
        runtime=read_json(ROOT/'site/assets/data/nfl-early-downs.json')
        self.assertEqual(runtime['cells'],self.data['cells'])
        self.assertNotIn('game_id',json.dumps(runtime))

    @unittest.skipUnless((ROOT/'data/sports/nfl/play_by_play_2024.csv.gz').exists(),'Fetch pinned NFL input for raw reproduction')
    def test_raw_input_reproduces_every_stored_cell_and_independent_play_check(self):
        report,_=analyze()
        self.assertEqual(report,self.data)


if __name__=='__main__':
    unittest.main()
