import csv
from collections import defaultdict
import unittest
import xml.etree.ElementTree as ET
from src.nba_lineups import analyze, clock, group_key
from src.project_sources import ROOT
from src.sports_common import read_json


class NBALineups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=read_json(ROOT/'results/sports/nba-lineups.json')

    def test_time_coverage_and_reported_lineup_samples(self):
        d=self.data
        self.assertEqual((d['games'],d['periods'],d['team_minutes']),(82,334,3966))
        self.assertAlmostEqual(d['allocated_minutes']*60+sum(r['seconds'] for r in d['unresolved']),3966*60)
        self.assertEqual(d['identical_event_duplicates'],1909)
        self.assertEqual([r['minutes'] for r in d['top_lineups']],[623,311,118,105,96])
        self.assertEqual([r['games'] for r in d['top_lineups']],[37,32,20,32,22])
        self.assertEqual([r['small_sample'] for r in d['top_lineups']],[False,False,False,False,True])
        for r in d['top_lineups']:
            self.assertAlmostEqual(sum(r['quarter_minutes'].values()),r['reconstructed_minutes'])
            self.assertLessEqual(abs(r['off_rating']-r['def_rating']-r['net_rating']),.15)

    def test_interval_ledger_independently_recomputes_quarter_usage(self):
        totals=defaultdict(float)
        with (ROOT/'results/sports/nba-lineup-intervals.csv').open(newline='',encoding='utf-8') as f:
            for r in csv.DictReader(f):
                duration=clock(r['start_clock'])-clock(r['end_clock'])
                self.assertEqual(duration,float(r['seconds']))
                self.assertGreater(duration,0)
                totals[(r['group_id'],str(min(int(r['period']),5)))]+=duration
        for lineup in self.data['top_lineups']:
            self.assertEqual(len(lineup['group_id'].split('-')),5)
            for q,value in lineup['quarter_minutes'].items():
                self.assertAlmostEqual(totals[(lineup['group_id'],q)]/60,value)
        self.assertAlmostEqual(sum(totals.values())/60,self.data['allocated_minutes'])
        for suffix in ('','-mobile'):ET.parse(ROOT/f'site/assets/nba-lineups{suffix}.svg')
        with self.assertRaises(AssertionError):group_key(['1','1','2','3','4'])

    @unittest.skipUnless((ROOT/'data/expansion/raw/nbastats_2023.tar.xz').exists(),'Run fetch_projects.py for raw reproduction')
    def test_raw_lineups_reproduce_all_saved_results(self):
        actual,_=analyze()
        self.assertEqual(actual,self.data)


if __name__=='__main__':unittest.main()
