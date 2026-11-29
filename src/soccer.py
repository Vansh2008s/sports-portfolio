"""Women's World Cup chance creation from local StatsBomb event files.

Share only aggregate tables and analytical figures, not underlying event rows.
Play patterns define set-piece passages; shot.type alone cannot do that.
"""
from collections import Counter, defaultdict
import gzip
import json
import math
import re
import unicodedata
import hashlib
from .charts import SVG, TEAL, ORANGE, INK, MUTED
from .sports_common import DATA, OUT, ASSETS, checkpoint, read_json, write_csv, write_json

CATEGORIES = ('Open play', 'Set piece', 'Penalty', 'Other')
SET_PATTERNS = {'From Corner', 'From Free Kick', 'From Throw In'}
LIVE_PATTERNS = {'Regular Play', 'From Counter', 'From Goal Kick', 'From Keeper', 'From Kick Off'}


def category(event):
    kind = event['shot']['type']['name']
    pattern = event.get('play_pattern', {}).get('name', 'Other')
    if kind == 'Penalty':
        return 'Penalty'
    if pattern in SET_PATTERNS or kind in {'Free Kick', 'Corner'}:
        return 'Set piece'
    return 'Open play' if pattern in LIVE_PATTERNS else 'Other'


def creation(event, by_id):
    key = event['shot'].get('key_pass_id')
    if not key or key not in by_id or by_id[key]['type']['name'] != 'Pass':
        return 'No linked key pass'
    p = by_id[key].get('pass', {})
    return 'Cut-back' if p.get('cut_back') else 'Cross' if p.get('cross') else 'Other linked pass'


def slug(name):
    simple = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    return re.sub('[^a-z0-9]+', '-', simple.lower()).strip('-')


def aggregate(team, group, minutes, matches):
    n = len(group)
    xg = sum(s['xg'] for s in group)
    return {'team': team, 'category': group[0]['category'] if group else '', 'matches': matches,
            'nominal_minutes': minutes, 'shots': n, 'goals_from_shots': sum(s['goal'] for s in group),
            'xg': xg, 'xg_per_shot': xg / n if n else None, 'shots_per_90': n * 90 / minutes,
            'xg_per_90': xg * 90 / minutes,
            'inside_box_shots': sum(s['inside_box'] for s in group),
            'linked_key_pass_shots': sum(s['creation'] != 'No linked key pass' for s in group),
            'cut_back_shots': sum(s['creation'] == 'Cut-back' for s in group),
            'cross_shots': sum(s['creation'] == 'Cross' for s in group),
            'other_linked_pass_shots': sum(s['creation'] == 'Other linked pass' for s in group)}


def shot_map(team, shots, summary, path, mobile=False):
    width, height = (400, 920) if mobile else (960, 580)
    s = SVG(width, height, f'{team}: open-play and set-piece shot creation',
            'Full-pitch shot locations, attacking to the right. Circle size reflects StatsBomb xG; dark outlines mark goals. Open-play and non-penalty set-piece passages shown separately. Penalties and Other are reported separately in the results table.')
    s.text(20 if mobile else 28, 30, team.replace(" Women's", ''), 25 if mobile else 30, weight=700)
    s.text(20 if mobile else 28, 61, f'{summary["matches"]} matches · {summary["nominal_minutes"]} nominal minutes', 19 if mobile else 20, MUTED)
    s.text(20 if mobile else 28, 90, 'Attack right · larger circle = higher xG', 18 if mobile else 19, MUTED)
    for j, cat in enumerate(('Open play', 'Set piece')):
        group = [v for v in shots if v['category'] == cat]
        x0, y0, w = (20, 148 + j * 364, 360) if mobile else (28 + j * 476, 154, 428)
        h = w * 80 / 120
        color = TEAL if j == 0 else ORANGE
        s.text(x0, y0 - 20, f'{cat} · {len(group)} shots', 22, color, 700)
        s.rect(x0, y0, w, h, '#f2f8f5', 3)
        # Pitch boundaries and both penalty areas, with a consistent 120×80 grid.
        for a, b, c, d in [(0,0,120,0),(0,80,120,80),(0,0,0,80),(120,0,120,80),
                            (60,0,60,80),(102,18,120,18),(102,62,120,62),(102,18,102,62),
                            (0,18,18,18),(0,62,18,62),(18,18,18,62),
                            (114,30,120,30),(114,50,120,50),(114,30,114,50)]:
            s.line(x0+a/120*w,y0+b/80*h,x0+c/120*w,y0+d/80*h,'#93b5a9')
        s.parts.append(f'<circle cx="{x0+w/2}" cy="{y0+h/2}" r="{w/120*9.15}" fill="none" stroke="#93b5a9"/>')
        s.text(x0+w, y0-4, 'Opponent goal', 15, MUTED, anchor='end')
        for shot in sorted(group, key=lambda v: -v['xg']):
            # One source corner-shot coordinate is x=120.5; clamp the figure only.
            x = x0 + max(0, min(120, shot['x'])) / 120 * w
            y = y0 + max(0, min(80, shot['y'])) / 80 * h
            radius = 2.2 + math.sqrt(shot['xg']) * 10
            s.parts.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" fill="{color}" fill-opacity="0.58" stroke="{INK if shot["goal"] else color}" stroke-width="{2 if shot["goal"] else .5}"/>')
        xg = sum(v['xg'] for v in group)
        inside = sum(v['inside_box'] for v in group)
        s.text(x0, y0+h+29, f'{xg:.2f} xG · {xg/len(group):.3f} xG/shot' if group else 'No shots in this category', 19, weight=700)
        s.text(x0, y0+h+56, f'{inside}/{len(group)} inside the penalty area', 18, MUTED)
    s.text(20 if mobile else 28, height-37, 'Dark outline: goal · penalties excluded from maps', 17 if mobile else 19, MUTED)
    s.text(20 if mobile else 28, height-11, 'Source: StatsBomb Open Data · WWC 2023', 17 if mobile else 19, MUTED)
    s.save(path)


def run_soccer():
    matches = read_json(DATA / 'soccer-local/matches.json')
    assert len(matches) == len({m['match_id'] for m in matches}) == 64
    shots = []
    minutes, appearances = Counter(), Counter()
    patterns = Counter()
    missing_links = 0
    plot_clamps = 0
    event_counts = []
    for match in matches:
        mid = match['match_id']
        with gzip.open(DATA / f'soccer-local/events/{mid}.json.gz', 'rt', encoding='utf-8') as f:
            events = json.load(f)
        by_id = {e['id']: e for e in events}
        assert len(by_id) == len(events)
        normal_events = [e for e in events if e['period'] <= 4]
        nominal = 120 if any(e['period'] in {3, 4} for e in normal_events) else 90
        for side in ('home_team', 'away_team'):
            team = match[side][side + '_name']
            minutes[team] += nominal; appearances[team] += 1
        count = 0
        for e in normal_events:
            if e['type']['name'] != 'Shot':
                continue
            count += 1
            x, y = e['location']
            xg = e['shot']['statsbomb_xg']
            assert -1 <= x <= 121 and -1 <= y <= 81 and 0 <= xg <= 1
            plot_clamps += int(not (0 <= x <= 120 and 0 <= y <= 80))
            patterns[e['play_pattern']['name']] += 1
            key = e['shot'].get('key_pass_id')
            if key and key not in by_id:
                missing_links += 1
            shots.append({'team': e['team']['name'], 'category': category(e), 'x': x, 'y': y,
                          'xg': xg, 'goal': int(e['shot']['outcome']['name'] == 'Goal'),
                          'inside_box': int(x >= 102 and 18 <= y <= 62), 'creation': creation(e, by_id)})
        event_counts.append({'match_id': mid, 'date': match['match_date'], 'events': len(events),
                             'normal_period_shots': count, 'nominal_minutes': nominal})
    assert len(minutes) == 32 and sum(appearances.values()) == 128
    teams, splits, mechanisms = [], [], []
    for team in sorted(minutes):
        sample = [s for s in shots if s['team'] == team]
        total = aggregate(team, sample, minutes[team], appearances[team])
        total['category'] = 'All'; total['map_slug'] = slug(team)
        teams.append(total)
        for cat in CATEGORIES:
            group = [s for s in sample if s['category'] == cat]
            row = aggregate(team, group, minutes[team], appearances[team]); row['category'] = cat
            splits.append(row)
            for method in ('Cut-back', 'Cross', 'Other linked pass', 'No linked key pass'):
                subset = [s for s in group if s['creation'] == method]
                mechanisms.append({'team': team, 'category': cat, 'creation': method, 'shots': len(subset),
                                   'xg': sum(s['xg'] for s in subset)})
        shot_map(team, sample, total, ASSETS / f'soccer-{slug(team)}.svg')
        shot_map(team, sample, total, ASSETS / f'soccer-{slug(team)}-mobile.svg', mobile=True)
        total['map_version'] = hashlib.sha256((ASSETS / f'soccer-{slug(team)}.svg').read_bytes()).hexdigest()[:10]
        total['mobile_map_version'] = hashlib.sha256((ASSETS / f'soccer-{slug(team)}-mobile.svg').read_bytes()).hexdigest()[:10]
    global_splits = []
    for cat in CATEGORIES:
        group = [s for s in shots if s['category'] == cat]
        row = aggregate('All teams', group, sum(minutes.values()), 64)
        row['category'] = cat
        global_splits.append(row)
    assert sum(r['shots'] for r in global_splits) == len(shots)
    focus = next(t for t in teams if t['team'] == "Spain Women's")
    focus_open = next(t for t in splits if t['team'] == "Spain Women's" and t['category'] == 'Open play')
    rest_open = [t for t in splits if t['team'] != "Spain Women's" and t['category'] == 'Open play']
    summary = {'competition': "2023 Women's World Cup", 'competition_id': 72, 'season_id': 107,
               'expected_matches': 64, 'available_matches': len(matches), 'teams': 32,
               'shots': len(shots), 'categories': global_splits, 'play_patterns': dict(patterns),
               'missing_key_pass_references': missing_links, 'plot_clamped_locations': plot_clamps, 'focus': focus,
               'focus_open': focus_open,
               'focus_open_cross_share': focus_open['cross_shots'] / focus_open['linked_key_pass_shots'],
               'rest_open_cross_shots': sum(t['cross_shots'] for t in rest_open),
               'rest_open_linked_shots': sum(t['linked_key_pass_shots'] for t in rest_open),
               'statsbomb_xg_note': 'Provider xG, not a model fitted in this portfolio'}
    write_csv(OUT / 'soccer_teams.csv', teams)
    write_csv(OUT / 'soccer_team_categories.csv', splits)
    write_csv(OUT / 'soccer_creation.csv', mechanisms)
    write_csv(OUT / 'soccer_match_coverage.csv', event_counts)
    write_json(OUT / 'soccer.json', summary)
    write_json(ASSETS / 'data/soccer.json', {'summary': summary, 'teams': teams, 'splits': splits})
    checkpoint('soccer', f'64/64 matches, {len(shots)} shots; {focus["shots"]} Spain shots; raw cache excluded from redistribution')
    return summary
