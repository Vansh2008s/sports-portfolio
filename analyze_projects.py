"""Reproduce the four new projects in their requested order, verifying each."""
from src.nba_shots import run as shots
from src.nba_lineups import run as lineups
from src.powerplay_recovery import run as recovery
from src.nfl_early_downs import run as early_downs


if __name__ == '__main__':
    for project in (shots, lineups, recovery, early_downs):
        project()
