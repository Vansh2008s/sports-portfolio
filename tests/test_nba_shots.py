import csv
import itertools
import unittest
import xml.etree.ElementTree as ET
from src.nba_shots import shots, summarize
from src.project_sources import ROOT
from src.sports_common import read_json


class NBAShotProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_json(ROOT/'results/sports/nba-shot-profile.json')
        cls.expected = read_json(ROOT/'data/expansion/reference/nba-shot-expected.json')

    def test_independent_season_totals_and_per_game_ledger(self):
        data=self.data
        with (ROOT/'results/sports/nba-shot-games.csv').open(newline='',encoding='utf-8') as f:
            games=list(csv.DictReader(f))
        self.assertEqual(len(games),len({r['game_id'] for r in games}))
        self.assertEqual(len(games),82)
        for metric, expected in [('attempts','fga'),('made','fgm'),('three_attempts','three_attempts'),('three_made','three_made')]:
            self.assertEqual(sum(int(r[metric]) for r in games),self.expected[expected])
            self.assertEqual(data['totals']['team'][metric],self.expected[expected])
        self.assertEqual(data['source_shots'],218701)
        self.assertEqual((data['teams'],data['league_games']),(30,1230))

    def test_zone_selection_accuracy_and_decomposition(self):
        for side in ('team','rest'):
            total=self.data['totals'][side]
            self.assertEqual(sum(r[f'{side}_attempts'] for r in self.data['zones']),total['attempts'])
            self.assertEqual(sum(r[f'{side}_points'] for r in self.data['zones']),total['points'])
            self.assertAlmostEqual(sum(r[f'{side}_share'] for r in self.data['zones']),1)
            for row in self.data['zones']:
                self.assertAlmostEqual(row[f'{side}_fg'],row[f'{side}_made']/row[f'{side}_attempts'])
        self.assertAlmostEqual(self.data['selection_pps']+self.data['making_pps'],self.data['pps_gap'])
        self.assertGreater(self.data['totals']['team']['three_attempts']/7396,.47)
        self.assertTrue(self.data['zones'][-1]['small_sample'])

    def test_location_bins_account_for_every_attempt_and_charts_parse(self):
        self.assertEqual(sum(b['attempts'] for b in self.data['bins'])+self.data['off_chart_attempts']['team'],7396)
        self.assertEqual(self.data['off_chart_attempts']['team'],11)
        for mobile in ('','-mobile'):
            root=ET.parse(ROOT/f'site/assets/nba-shot-profile{mobile}.svg').getroot()
            self.assertIsNotNone(root.find('{http://www.w3.org/2000/svg}desc'))

    @unittest.skipUnless((ROOT/'data/expansion/raw/shotdetail_2023.tar.xz').exists(),'Run fetch_projects.py for raw-input reproduction')
    def test_raw_input_reproduces_stored_analysis_and_rejects_duplicate(self):
        data,_=summarize(shots())
        self.assertEqual(data,{k:v for k,v in self.data.items() if k!='verification'})
        sample=list(itertools.islice(shots(),2))
        with self.assertRaisesRegex(AssertionError,'Duplicate shot'):
            summarize([sample[0],sample[0]])


if __name__=='__main__':
    unittest.main()
