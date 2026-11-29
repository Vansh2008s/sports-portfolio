from collections import defaultdict
import csv
import statistics
import unittest
import xml.etree.ElementTree as ET
from src.project_sources import ROOT
from src.powerplay_recovery import analyze, innings_row
from src.sports_common import read_json


class PowerplayRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=read_json(ROOT/'results/sports/powerplay-recovery.json')

    def test_coverage_and_independent_final_states(self):
        d=self.data
        self.assertEqual((d['available_matches'],d['eligible_innings'],d['teams']),(23,23,10))
        self.assertFalse(d['exclusions'])
        final=d['verified_final'];expected=read_json(ROOT/'data/expansion/reference/powerplay-expected.json')['final']
        for key in ('powerplay_runs','powerplay_wickets','innings_runs','innings_wickets'):
            self.assertEqual(final[key],expected[key])
        self.assertEqual(final['powerplay_runs']+final['recovery_runs'],expected['ten_over_runs'])
        self.assertEqual(final['powerplay_wickets']+final['recovery_wickets'],expected['ten_over_wickets'])

    def test_match_ledger_recomputes_groups_and_preserves_small_sample(self):
        groups=defaultdict(list)
        with (ROOT/'results/sports/powerplay-recovery-matches.csv').open(newline='',encoding='utf-8') as f:
            for r in csv.DictReader(f):
                self.assertEqual(int(r['powerplay_balls']),36)
                self.assertEqual(int(r['recovery_balls']),24)
                groups[str(min(int(r['powerplay_wickets']),3))].append(int(r['recovery_runs']))
        self.assertEqual([len(groups[str(i)]) for i in range(4)],[7,6,9,1])
        for g in self.data['groups']:
            values=groups[g['bucket']]
            self.assertEqual(statistics.mean(values),g['mean_runs'])
            self.assertEqual((min(values),max(values)),(g['min_runs'],g['max_runs']))
        self.assertTrue(self.data['groups'][-1]['small_sample'])
        for suffix in ('','-mobile'):ET.parse(ROOT/f'site/assets/powerplay-recovery{suffix}.svg')

    def test_incomplete_window_is_excluded_without_imputation(self):
        ball={'batter':'A','bowler':'B','runs':{'batter':1,'extras':0,'total':1}}
        match={'info':{'dates':['2024-10-03'],'teams':['A','B'],'balls_per_over':6,'overs':20,'team_type':'international',
                       'gender':'female','city':'Sharjah','venue':'Sharjah Cricket Stadium','event':{'match_number':1}},
               'innings':[{'team':'A','overs':[{'over':0,'deliveries':[ball]}]}]}
        row=innings_row('test',match)
        self.assertFalse(row['eligible']);self.assertEqual(row['recovery_balls'],0)

    @unittest.skipUnless((ROOT/'data/expansion/raw/icc_womens_t20_world_cup_json.zip').exists(),'Run fetch_projects.py for raw reproduction')
    def test_raw_tournament_reproduces_every_match_and_group(self):self.assertEqual(analyze(),self.data)


if __name__=='__main__':unittest.main()
