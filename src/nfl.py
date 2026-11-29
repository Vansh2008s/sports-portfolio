"""Observed NFL fourth-down choices, not an optimal-policy or causal model."""
import csv
import gzip
from collections import Counter, defaultdict
from .sports_common import DATA, OUT, ASSETS, checkpoint, write_csv, write_json

GAMEBOOK = 'https://static.www.nfl.com/image/upload/v1725620489/gamecenter/7d3e8f84-1312-11ef-afd1-646009f18b2e.pdf'
FAKE_SOURCE = 'https://www.detroitlions.com/news/recap-lions-at-chiefs-goff-montgomery-branch'


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def flag(row, key):
    return number(row.get(key)) == 1


def classify(row):
    if flag(row, 'play_deleted'):
        return 'deleted'
    if flag(row, 'penalty'):
        return 'penalty flag (including declined/offset)'
    if flag(row, 'qb_kneel') or flag(row, 'qb_spike') or 'ABORTED' in row.get('desc', '').upper():
        return 'kneel, spike or aborted'
    distance, field = number(row.get('ydstogo')), number(row.get('yardline_100'))
    if distance is None or field is None or distance < 1 or not 0 < field <= 100:
        return 'missing or invalid situation'
    kind = row.get('play_type')
    if kind in {'run', 'pass'}:
        if flag(row, 'punt_attempt') or flag(row, 'field_goal_attempt'):
            return 'ambiguous kick flags'
        if number(row.get('fourth_down_converted')) not in {0, 1} or number(row.get('fourth_down_failed')) not in {0, 1}:
            return 'unknown conversion'
        if int(flag(row, 'fourth_down_converted')) + int(flag(row, 'fourth_down_failed')) != 1:
            return 'unknown conversion'
        return 'go'
    if kind == 'punt':
        return 'punt'
    if kind == 'field_goal':
        return 'field_goal'
    return 'no-play or unclassified'


def summarize(rows):
    attempts = [r for r in rows if r['decision'] == 'go']
    converted = sum(r['converted'] for r in attempts)
    return {'decisions': len(rows), 'attempts': len(attempts), 'conversions': converted,
            'go_rate': len(attempts) / len(rows) if rows else None,
            'conversion_rate': converted / len(attempts) if attempts else None}


def select(rows, low=1, high=99, territory='all', season='all'):
    return [r for r in rows if low <= r['yards_to_go'] <= high and (season == 'all' or str(r['season']) == str(season))
            and (territory == 'all' or territory == 'own' and r['yardline_100'] > 50
                 or territory == 'opponent' and 20 < r['yardline_100'] <= 50
                 or territory == 'redzone' and r['yardline_100'] <= 20)]


def run_nfl():
    rows, exclusions, coverage, checks = [], Counter(), [], []
    fourth_downs = 0
    raw_examples = {}
    for season in (2023, 2024):
        games, teams = set(), defaultdict(set)
        with gzip.open(DATA / f'nfl/play_by_play_{season}.csv.gz', 'rt', encoding='utf-8', newline='') as f:
            for raw in csv.DictReader(f):
                if raw['season_type'] != 'REG':
                    continue
                games.add(raw['game_id'])
                for side in ('home_team', 'away_team'):
                    teams[raw[side]].add(raw['game_id'])
                if number(raw['down']) != 4:
                    continue
                fourth_downs += 1
                decision = classify(raw)
                if decision not in {'go', 'punt', 'field_goal'}:
                    exclusions[(season, decision)] += 1
                    continue
                converted = int(flag(raw, 'fourth_down_converted')) if decision == 'go' else 0
                offense_first_down = flag(raw, 'first_down') or (flag(raw, 'touchdown') and raw.get('td_team') == raw.get('posteam'))
                if decision == 'go':
                    assert bool(converted) == bool(offense_first_down), f"Conversion flags disagree: {raw['game_id']} {raw['play_id']}"
                row = {'season': season, 'game_id': raw['game_id'], 'play_id': raw['play_id'],
                       'quarter': int(float(raw['qtr'])), 'clock': raw['time'], 'team': raw['posteam'],
                       'yards_to_go': int(float(raw['ydstogo'])), 'yardline_100': int(float(raw['yardline_100'])),
                       'decision': decision, 'converted': converted, 'description': raw['desc']}
                rows.append(row)
                if raw['game_id'] in {'2024_01_BAL_KC', '2023_01_DET_KC'}:
                    raw_examples[(raw['game_id'], raw['play_id'])] = row
        assert len(games) == 272 and len(teams) == 32 and all(len(v) == 17 for v in teams.values()), season
        coverage.append({'season': season, 'expected_games': 272, 'available_games': len(games), 'teams': len(teams), 'games_per_team': 17})
    expected = [('1265', 2, '09:45', 3, 50, 'go', 0), ('3584', 4, '06:34', 1, 22, 'go', 1), ('3684', 4, '04:58', 4, 14, 'field_goal', 0)]
    for play_id, quarter, clock, distance, field, decision, converted in expected:
        row = raw_examples[('2024_01_BAL_KC', play_id)]
        actual = (row['quarter'], row['clock'], row['yards_to_go'], row['yardline_100'], row['decision'], row['converted'])
        assert actual == (quarter, clock, distance, field, decision, converted)
        checks.append({'game_id': row['game_id'], 'play_id': play_id, 'quarter': quarter, 'clock': clock,
                       'yards_to_go': distance, 'yardline_100': field, 'decision': decision,
                       'converted': converted, 'passed': True, 'source': GAMEBOOK})
    fake = [r for r in raw_examples.values() if r['game_id'] == '2023_01_DET_KC' and r['team'] == 'DET' and r['yards_to_go'] == 2 and r['yardline_100'] == 83 and r['decision'] == 'go']
    assert len(fake) == 1 and fake[0]['converted'] == 1
    checks.append({'game_id': fake[0]['game_id'], 'play_id': fake[0]['play_id'], 'quarter': fake[0]['quarter'], 'clock': fake[0]['clock'],
                   'yards_to_go': 2, 'yardline_100': 83, 'decision': 'go', 'converted': 1, 'passed': True, 'source': FAKE_SOURCE})
    full = summarize(rows)
    assert full['decisions'] + sum(exclusions.values()) == fourth_downs
    # Exhaustive UI filter cells provide an independent expected fixture for JS tests.
    grid = []
    for season in ('all', '2023', '2024'):
        for low, high in ((1, 1), (2, 3), (4, 6), (7, 10), (11, 99), (1, 99)):
            for territory in ('all', 'own', 'opponent', 'redzone'):
                grid.append({'season': season, 'low': low, 'high': high, 'territory': territory,
                             **summarize(select(rows, low, high, territory, season))})
    short = summarize(select(rows, 1, 1))
    long = summarize(select(rows, 7, 99))
    summary = {**full, 'coverage': coverage, 'raw_regular_fourth_downs': fourth_downs,
               'exclusions': [{'season': y, 'reason': reason, 'plays': count} for (y, reason), count in sorted(exclusions.items())],
               'short_yardage': short, 'seven_plus_yards': long, 'verified_plays': len(checks)}
    write_csv(OUT / 'nfl_plays.csv', rows)
    write_csv(OUT / 'nfl_filter_totals.csv', grid)
    write_csv(OUT / 'nfl_verified_plays.csv', checks)
    write_json(OUT / 'nfl.json', summary)
    write_json(ASSETS / 'data/nfl.json', {'summary': summary, 'plays': rows, 'filter_checks': grid})
    checkpoint('nfl', f'{full["decisions"]} classified decisions from 544 games; {len(checks)} published plays verified')
    return summary
