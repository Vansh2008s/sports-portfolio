"""Baltimore early-down tendencies: descriptive state-standardized comparisons."""
import csv
import gzip
import math
from collections import Counter, defaultdict
from .project_sources import ROOT, verify
from .sports_common import OUT, ASSETS, write_csv, write_json, read_json
from .charts import SVG, TEAL, BLUE, MUTED, slug
from .nfl import flag

INPUT = 'data/sports/nfl/play_by_play_2024.csv.gz'
LABELS = {
    'down': {'1': 'First down', '2': 'Second down'},
    'distance': {'short': '1–3 yards', 'medium': '4–6 yards', 'long': '7–10 yards', 'very_long': '11+ yards'},
    'score': {'trail_big': 'Trailing by 9+', 'trail': 'Trailing by 1–8', 'tied': 'Tied', 'lead': 'Leading by 1–8', 'lead_big': 'Leading by 9+'},
    'clock': {'q1': 'Q1', 'q2': 'Q2, more than 2 min', 'q2_late': 'Q2, last 2 min', 'q3': 'Q3', 'q4': 'Q4, more than 5 min', 'q4_mid': 'Q4, 2–5 min', 'q4_late': 'Q4, last 2 min'},
}


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def classify(r):
    if flag(r, 'play_deleted'):
        return 'deleted'
    if flag(r, 'penalty'):
        return 'penalty flag, including declined/offset'
    if flag(r, 'qb_kneel') or flag(r, 'qb_spike') or 'ABORTED' in r.get('desc', '').upper():
        return 'kneel, spike or aborted'
    if any(flag(r, k) for k in ('punt_attempt', 'field_goal_attempt', 'kickoff_attempt')):
        return 'kick'
    if r.get('play_type') not in ('run', 'pass'):
        return 'no-play or unclassified'
    if flag(r, 'qb_dropback'):
        return 'dropback'
    if any(flag(r, k) for k in ('sack', 'qb_scramble', 'pass_attempt')):
        return 'conflicting dropback flags'
    if flag(r, 'rush_attempt'):
        return 'run'
    return 'no-play or unclassified'


def state(r):
    d, y, s, q, clock = [number(r.get(k)) for k in ('down', 'ydstogo', 'score_differential', 'qtr', 'quarter_seconds_remaining')]
    if d not in (1, 2) or y is None or y < 1 or s is None or q not in (1, 2, 3, 4) or clock is None or not 0 <= clock <= 900:
        return None
    distance = 'short' if y <= 3 else 'medium' if y <= 6 else 'long' if y <= 10 else 'very_long'
    score = 'trail_big' if s < -8 else 'trail' if s < 0 else 'tied' if s == 0 else 'lead' if s <= 8 else 'lead_big'
    period = 'q1' if q == 1 else ('q2_late' if clock <= 120 else 'q2') if q == 2 else 'q3' if q == 3 else 'q4_late' if clock <= 120 else 'q4_mid' if clock <= 300 else 'q4'
    return dict(zip(LABELS, (str(int(d)), distance, score, period)))


def empty():
    return {'n': 0, 'run': 0, 'dropback': 0, 'scrambles': 0, 'sacks': 0,
            **{f'{k}_{v}': 0 for k in ('run', 'dropback') for v in ('result_n', 'yards', 'epa', 'success')}}


def add(a, r, kind):
    a['n'] += 1
    a[kind] += 1
    a['scrambles'] += int(flag(r, 'qb_scramble'))
    a['sacks'] += int(flag(r, 'sack'))
    epa, yards = number(r['epa']), number(r['yards_gained'])
    if epa is not None and yards is not None:
        assert number(r['success']) == int(epa > 0), (r['game_id'], r['play_id'])
        a[f'{kind}_result_n'] += 1
        a[f'{kind}_yards'] += yards
        a[f'{kind}_epa'] += epa
        a[f'{kind}_success'] += int(epa > 0)


def summarize(cells, filters=None):
    filters = filters or {}
    selected = [c for c in cells if all(v == 'all' or c[k] == v for k, v in filters.items())]
    eligible = sum(c['team']['n'] for c in selected)
    matched = [c for c in selected if c['rest']['n'] >= 20]
    n = sum(c['team']['n'] for c in matched)
    run = sum(c['team']['run'] for c in matched)
    expected = sum(c['team']['n'] * c['rest']['run'] / c['rest']['n'] for c in matched)
    result = {'eligible': eligible, 'matched': n, 'unmatched': eligible-n, 'runs': run,
              'rest_plays': sum(c['rest']['n'] for c in matched if c['team']['n']),
              'run_rate': run/n if n else None, 'expected_run_rate': expected/n if n else None,
              'gap': (run-expected)/n if n else None,
              'small_sample': n < 50, 'outcomes': []}
    for kind in ('run', 'dropback'):
        supported = [c for c in matched if c['rest'][f'{kind}_result_n'] >= 10]
        total = sum(c['team'][f'{kind}_result_n'] for c in supported)
        row = {'kind': kind, 'n': total, 'excluded': sum(c['team'][kind] for c in matched)-total}
        for metric in ('yards', 'epa', 'success'):
            row[metric] = sum(c['team'][f'{kind}_{metric}'] for c in supported)/total if total else None
            row[f'rest_{metric}'] = sum(c['team'][f'{kind}_result_n']*c['rest'][f'{kind}_{metric}']/c['rest'][f'{kind}_result_n'] for c in supported)/total if total else None
        row['small_sample'] = total < 50
        result['outcomes'].append(row)
    return result


def analyze():
    games, teams, ids = set(), defaultdict(set), set()
    exclusions, early, checks = Counter(), Counter(), {}
    cells = {}
    ledger = []
    expected = read_json(ROOT/'data/expansion/reference/nfl-early-expected.json')
    with gzip.open(verify(INPUT), 'rt', encoding='utf-8', newline='') as stream:
        for r in csv.DictReader(stream):
            if r['season_type'] != 'REG':
                continue
            game = r['game_id']
            games.add(game)
            for side in ('home_team', 'away_team'):
                teams[r[side]].add(game)
            key = (game, r['play_id'])
            assert key not in ids, key
            ids.add(key)
            if number(r['down']) not in (1, 2):
                continue
            cohort = 'team' if r['posteam'] == 'BAL' else 'rest'
            early[cohort] += 1
            if game == expected['game_id'] and r['play_id'] in expected['plays']:
                e = expected['plays'][r['play_id']]
                actual = {'kind': classify(r), 'qtr': int(number(r['qtr'])), 'down': int(number(r['down'])), 'yards_to_go': int(number(r['ydstogo'])), 'clock': r['time'], 'scramble': int(flag(r,'qb_scramble')), 'sack': int(flag(r,'sack'))}
                if 'yards' in e:
                    actual['yards'] = number(r['yards_gained'])
                assert actual == e, (key, actual, e)
                checks[r['play_id']] = actual
            if number(r['qtr']) not in (1, 2, 3, 4):
                exclusions[f'{cohort}: overtime'] += 1
                continue
            kind = classify(r)
            if kind not in ('run', 'dropback'):
                exclusions[f'{cohort}: {kind}'] += 1
                continue
            situation = state(r)
            if situation is None or r['posteam'] not in teams:
                exclusions[f'{cohort}: invalid situation'] += 1
                continue
            cell_key = tuple(situation.values())
            if cell_key not in cells:
                cells[cell_key] = {**situation, 'team': empty(), 'rest': empty()}
            add(cells[cell_key][cohort], r, kind)
            ledger.append({'game_id':game, 'play_id':r['play_id'], 'team':r['posteam'], **situation, 'kind':kind,
                           'scramble':int(flag(r,'qb_scramble')), 'sack':int(flag(r,'sack')),
                           'yards':number(r['yards_gained']), 'epa':number(r['epa'])})
    assert len(games) == 272 and len(teams) == 32 and all(len(v) == 17 for v in teams.values())
    assert set(checks) == set(expected['plays'])
    values = [cells[k] for k in sorted(cells)]
    assert not any('conflicting' in k for k in exclusions)
    for cohort in ('team','rest'):
        assert early[cohort] == sum(c[cohort]['n'] for c in values) + sum(v for k,v in exclusions.items() if k.startswith(cohort+':'))
    report = {'status':'verified', 'season':2024, 'team':'BAL', 'games':len(games), 'team_games':len(teams['BAL']),
              'early_down_records':dict(early), 'exclusions':dict(exclusions), 'source':expected['source'], 'published_checks':checks,
              'cells':values, 'summary':summarize(values),
              'downs':[{ 'down':d, **summarize(values, {'down':d})} for d in ('1','2')],
              'clock_splits':[{ 'clock':k, 'label':v, **summarize(values, {'clock':k})} for k,v in LABELS['clock'].items()]}
    return report, ledger


def chart(data, mobile=False):
    s = SVG(400 if mobile else 940, 560 if mobile else 455, 'Baltimore early-down designed-run rate, 2024',
            'Baltimore versus the rest of the league standardized to Baltimore’s down, distance, pre-play score and clock situations. Sacks and scrambles are dropbacks.')
    left = 16 if mobile else 28
    s.rect(left,53,12,12,TEAL); s.text(left+20,65,'Baltimore',17)
    s.rect(left,80,12,12,BLUE); s.text(left+20,92,'Rest of league, reweighted',17)
    for i, r in enumerate(data['downs']):
        y = 135+i*(195 if mobile else 140)
        s.begin(slug('ed',r['down']),'bar')
        s.text(left,y,LABELS['down'][r['down']],23,weight=700)
        s.end()
        start = left if mobile else 200
        top = y+17 if mobile else y-15
        scale = 290 if mobile else 560
        for j, (key, color) in enumerate((('run_rate',TEAL),('expected_run_rate',BLUE))):
            width=r[key]*scale
            s.begin(slug('ed',r['down'],'bal' if j==0 else 'rest'),'bar')
            s.rect(start,top+j*35,width,25,color,2)
            s.text(start+width+8,top+20+j*35,f'{r[key]:.1%}',19,weight=700)
            s.end()
        s.text(left,y+111 if mobile else y+79,f'n={r["matched"]} Baltimore · Δ {r["gap"]*100:+.1f} pp',17,MUTED)
    s.text(left,535 if mobile else 428,'Run + dropback = 100% · regulation only',17,MUTED)
    s.shift(24)
    s.save(ASSETS/('nfl-early-downs-mobile.svg' if mobile else 'nfl-early-downs.svg'))


def run():
    data, ledger = analyze()
    write_json(OUT/'nfl-early-downs.json',data)
    write_csv(OUT/'nfl-early-down-plays.csv',ledger)
    write_csv(OUT/'nfl-early-down-cells.csv', [{**{k:c[k] for k in LABELS}, 'cohort':cohort, **c[cohort]} for c in data['cells'] for cohort in ('team','rest')])
    write_json(ASSETS/'data/nfl-early-downs.json',{'season':2024,'labels':LABELS,'cells':data['cells']})
    for mobile in (False,True):
        chart(data,mobile)
    print(json_summary(data),flush=True)


def json_summary(data):
    return {k:data[k] for k in ('status','team_games','games','summary','downs','exclusions')}


if __name__ == '__main__':
    run()
