"""Interpretable IPL chase model, trained before a whole-season holdout.

No third-party ML dependency: Newton's method fits a ridge logistic regression.
Each training match has total weight one regardless of its number of snapshots.
Only current chase state enters the model; match outcome is used only as a label.
"""
import math
import zipfile
from collections import Counter
from pathlib import Path
import json
from .cricket import deliveries, totals
from .sports_common import DATA, OUT, ASSETS, checkpoint, write_csv, write_json


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-35, min(35, z))))


def features(state):
    return [1, state['runs_needed'] / 100, state['balls_remaining'] / 60,
            (10 - state['wickets_in_hand']) / 5]


def predict(coefficients, state):
    return sigmoid(sum(a * b for a, b in zip(coefficients, features(state))))


def solve(matrix, vector):
    """Gaussian elimination with pivoting for this four-parameter model."""
    n = len(vector)
    a = [list(row) + [value] for row, value in zip(matrix, vector)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        a[col], a[pivot] = a[pivot], a[col]
        assert abs(a[col][col]) > 1e-12
        scale = a[col][col]
        a[col] = [v / scale for v in a[col]]
        for row in range(n):
            if row != col:
                scale = a[row][col]
                a[row] = [x - scale * y for x, y in zip(a[row], a[col])]
    return [row[-1] for row in a]


def fit(matches, ridge=1.0):
    points = []
    for match in matches:
        states = [s for s in match['states'] if not s['terminal']]
        points.extend((features(s), match['won'], 1 / len(states)) for s in states)
    beta = [0.0] * 4
    for iteration in range(60):
        gradient = [0.0] * 4
        hessian = [[0.0] * 4 for _ in range(4)]
        for x, y, weight in points:
            p = sigmoid(sum(a * b for a, b in zip(beta, x)))
            for j in range(4):
                gradient[j] += weight * (p - y) * x[j]
                for k in range(4):
                    hessian[j][k] += weight * p * (1 - p) * x[j] * x[k]
        for j in range(1, 4):
            gradient[j] += ridge * beta[j]
            hessian[j][j] += ridge
        hessian[0][0] += 1e-8
        step = solve(hessian, gradient)
        beta = [b - d for b, d in zip(beta, step)]
        if max(abs(d) for d in step) < 1e-8:
            break
    return beta, iteration + 1


def eligible_reason(match):
    i = match['info']
    normal = [a for a in match['innings'] if not a.get('super_over')]
    if i.get('outcome', {}).get('result') == 'tie':
        return 'tie (including super-over resolution)'
    if not i.get('outcome', {}).get('winner') or len(normal) != 2:
        return 'no completed ordinary result'
    if i.get('overs') != 20 or i.get('outcome', {}).get('method') or any(a.get('target', {}).get('overs', 20) != 20 for a in normal):
        return 'shortened or revised target'
    if i.get('missing') or any(any(a.get('penalty_runs', {}).values()) for a in normal):
        return 'missing data or unphased penalty'
    # Allocated powerplays identify pre-toss cuts when nominal info.overs is stale.
    if any(p.get('to', 5.6) < 5.6 for a in normal for p in a.get('powerplays', []) if p.get('type') == 'mandatory'):
        return 'shortened powerplay'
    return 'included'


def chase_states(mid, match):
    normal = [a for a in match['innings'] if not a.get('super_over')]
    all_rows = deliveries(mid, match)
    first = [r for r in all_rows if r['innings'] == 1]
    chase = [r for r in all_rows if r['innings'] == 2]
    target = normal[1].get('target', {}).get('runs', totals(first)['team_runs'] + 1)
    assert target == totals(first)['team_runs'] + 1, f'Unmarked revised target {mid}'
    won = int(match['info']['outcome']['winner'] == normal[1]['team'])
    states = []
    runs = wickets = balls = 0
    def add(over, terminal=False):
        states.append({'over': over, 'overs_display': f'{balls // 6}.{balls % 6}', 'balls_bowled': balls, 'runs': runs, 'wickets': wickets,
                       'runs_needed': max(0, target - runs), 'balls_remaining': max(0, 120 - balls),
                       'wickets_in_hand': max(0, 10 - wickets), 'terminal': terminal})
    add(0)
    over_rows = {}
    for row in chase:
        over_rows.setdefault(row['over_zero_based'], []).append(row)
    for over, rows in sorted(over_rows.items()):
        t = totals(rows)
        runs += t['team_runs']; wickets += t['team_wickets']; balls += t['legal_balls']
        terminal = over == max(over_rows)
        add(over + 1 if not terminal else round(balls / 6, 3), terminal)
    assert (runs >= target) == bool(won), mid
    return {'id': mid, 'date': match['info']['dates'][0], 'season': str(match['info']['season']),
            'batting_team': normal[1]['team'], 'bowling_team': normal[0]['team'],
            'target': target, 'won': won, 'states': states}


def run_chase():
    matches, decisions = [], []
    with zipfile.ZipFile(DATA / 'cricket/ipl_json.zip') as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith('.json'):
                continue
            match = json.loads(archive.read(name))
            season = str(match['info']['season'])
            if season not in {'2022', '2023', '2024', '2025'}:
                continue
            mid = Path(name).stem
            reason = eligible_reason(match)
            decisions.append({'match_id': mid, 'season': season, 'date': match['info']['dates'][0], 'decision': reason})
            if reason == 'included':
                matches.append(chase_states(mid, match))
        for name in ('README.txt', 'LICENSE.txt'):
            if name in archive.namelist():
                (DATA / 'cricket' / name).write_bytes(archive.read(name))
    train = [m for m in matches if m['season'] != '2025']
    test = [m for m in matches if m['season'] == '2025']
    assert train and test and max(m['date'] for m in train) < min(m['date'] for m in test)
    assert not ({m['id'] for m in train} & {m['id'] for m in test})
    beta, iterations = fit(train)
    baseline = sum(m['won'] for m in train) / len(train)
    points, predictions = [], []
    for match in matches:
        split = 'holdout' if match['season'] == '2025' else 'train'
        for state in match['states']:
            state['probability'] = float(match['won']) if state['terminal'] else predict(beta, state)
            state['baseline'] = baseline
            predictions.append({'match_id': match['id'], 'season': match['season'], 'split': split,
                                'won': match['won'], **state})
            if split == 'holdout' and not state['terminal']:
                points.append((match['id'], state['probability'], match['won']))
    def errors(match, probability):
        nonterminal = [s for s in match['states'] if not s['terminal']]
        ps = [probability(s) for s in nonterminal]
        brier = sum((p - match['won']) ** 2 for p in ps) / len(ps)
        logloss = -sum(match['won'] * math.log(max(1e-12, p)) + (1 - match['won']) * math.log(max(1e-12, 1 - p)) for p in ps) / len(ps)
        return brier, logloss
    model = [errors(m, lambda s: s['probability']) for m in test]
    base = [errors(m, lambda s: baseline) for m in test]
    calibration = []
    for low in (0, .2, .4, .6, .8):
        group = [(mid, p, y) for mid, p, y in points if min(4, int(p * 5)) == round(low * 5)]
        if group:
            calibration.append({'low': low, 'high': low + .2, 'snapshots': len(group), 'matches': len({mid for mid, _, _ in group}),
                                'mean_probability': sum(p for _, p, _ in group) / len(group), 'observed_win_fraction': sum(y for _, _, y in group) / len(group)})
    summary = {'competition': 'IPL', 'train_seasons': ['2022', '2023', '2024'], 'holdout_season': '2025',
               'training_matches': len(train), 'holdout_matches': len(test), 'holdout_snapshots': len(points),
               'model_brier': sum(x[0] for x in model) / len(model), 'baseline_brier': sum(x[0] for x in base) / len(base),
               'model_log_loss': sum(x[1] for x in model) / len(model), 'baseline_log_loss': sum(x[1] for x in base) / len(base),
               'baseline_probability': baseline, 'coefficients': beta, 'ridge': 1.0, 'iterations': iterations,
               'calibration': calibration, 'archive_season_counts': dict(Counter(d['season'] for d in decisions)),
               'excluded': dict(Counter(d['decision'] for d in decisions if d['decision'] != 'included'))}
    write_csv(OUT / 'chase_matches.csv', decisions)
    write_csv(OUT / 'chase_predictions.csv', predictions)
    write_csv(OUT / 'chase_calibration.csv', calibration)
    write_json(OUT / 'chase.json', summary)
    write_json(ASSETS / 'data/chase.json', {'summary': summary, 'matches': test})
    checkpoint('chase', f'{len(train)} training matches; {len(test)} held out; Brier {summary["model_brier"]:.4f} vs {summary["baseline_brier"]:.4f}')
    return summary
