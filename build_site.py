"""Rebuild presentation from already verified results, without raw-data downloads."""
from src.pipeline import ROOT
from src.sports_common import read_json
from src.presentation import build_presentation
from src.sports_site import build_sports_site
from src.figures import build_figures

if __name__ == '__main__':
    legacy=read_json(ROOT/'results/analysis.json')
    build_presentation(legacy)
    build_figures()
    build_sports_site(legacy, *[read_json(ROOT/f'results/sports/{name}.json') for name in ('chase','nfl','soccer')])
    print('Rebuilt all portfolio pages from verified result files.')
