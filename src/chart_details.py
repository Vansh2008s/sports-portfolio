"""Detail panels and table keys for each selectable figure, built only from verified results."""
from html import escape
from .charts import slug, SHORT
from .cricket import PHASES, PHASE_OVERS, TSK
from .interactive import mark, dl

BENCH_NOTE = 'Descriptive comparison; no venue, lineup or game-state adjustment.'


# ---------- TSK batting ----------
def batting_keys(data):
    return [slug('bat', r['phase'], 'tsk' if r['side'] == TSK else 'rest') for r in data['batting']]


def batting_marks(data):
    marks = {}
    for phase in PHASES:
        a, b = [r for r in data['batting'] if r['phase'] == phase]
        keys = [slug('bat', phase, 'tsk'), slug('bat', phase, 'rest')]
        diff = a['tsk_minus_benchmark_rpo']
        items = [('Texas Super Kings', f'{a["runs_per_over"]:.2f} runs/over · {a["runs"]} runs · {a["legal_balls"]} legal balls · {a["innings_reached"]} innings reached · {a["wickets"]} wickets'),
                 ('Rest of league (excludes TSK)', f'{b["runs_per_over"]:.2f} runs/over · {b["runs"]} runs · {b["legal_balls"]} legal balls · {b["innings_reached"]} innings reached · {b["wickets"]} wickets'),
                 ('TSK minus rest', f'<strong>{diff:+.2f}</strong> runs per over')]
        note = f'Runs per over = 6 × runs ÷ legal balls, pooled within the phase. Innings counts differ because only innings that reached overs {PHASE_OVERS[phase]} contribute. {BENCH_NOTE}'
        tip = f'{phase} (overs {PHASE_OVERS[phase]}): TSK {a["runs_per_over"]:.2f} vs rest {b["runs_per_over"]:.2f} runs/over, difference {diff:+.2f}; innings {a["innings_reached"]} vs {b["innings_reached"]}'
        pair = lambda sel: mark(f'{phase}, {sel}', tip, dl(f'{phase} · overs {PHASE_OVERS[phase]}', items, note), rows=keys if sel != 'comparator' else keys[::-1])
        marks[slug('bat', phase)] = pair('phase pair')
        marks[keys[0]] = pair('TSK')
        marks[keys[1]] = pair('comparator')
    return marks


# ---------- TSK bowling ----------
def bowling_keys(data):
    return [slug('bow', r['bowler'], r['phase']) for r in data['bowling']]


def bowling_marks(data):
    marks = {}
    lookup = {(r['bowler'], r['phase']): r for r in data['bowling']}
    bowlers = sorted({r['bowler'] for r in data['bowling']})
    for bowler in bowlers:
        group = slug(bowler)
        glabel = f'{bowler}’s cells across phases'
        own = [slug('bow', bowler, p) for p in PHASES if (bowler, p) in lookup]
        shares = []
        for phase in PHASES:
            r = lookup.get((bowler, phase))
            shares.append((phase, f'{r["workload_share_pct"]:.1f}% of {r["phase_team_legal_balls"]} balls ({r["legal_balls"]} legal balls)' + (' · small sample' if r['legal_balls'] < 24 else '') if r else 'no observations (did not bowl; not a measured 0%)'))
        marks[slug('bow', bowler)] = mark(f'{bowler}, all phases', f'{bowler}: ' + '; '.join(f'{p} {t.split(" of")[0] if "%" in t else "—"}' for p, t in shares),
                                         dl(bowler, shares, 'Workload share is the share of TSK legal balls in each phase. It is not a performance measure.'),
                                         rows=own or None, group=group, group_label=glabel)
        for phase in PHASES:
            r = lookup.get((bowler, phase))
            key = slug('bow', bowler, phase)
            if not r:
                marks[key] = mark(f'{bowler}, {phase}', f'{bowler} · {phase}: no observations (did not bowl in this phase)',
                                  dl(f'{bowler} · {phase}', [('Observation', 'No legal balls bowled in this phase across the ten TSK bowling innings. This is a missing observation, not a measured 0% share.')]),
                                  group=group, group_label=glabel)
                continue
            small = r['legal_balls'] < 24
            warn = '<strong class="warn">Small sample: fewer than 24 legal balls. Treat economy and wickets with caution.</strong>' if small else ''
            items = [('Workload share', f'<strong>{r["workload_share_pct"]:.1f}%</strong> of TSK legal balls in the phase'),
                     ('Legal balls', f'{r["legal_balls"]} of {r["phase_team_legal_balls"]} phase legal balls'),
                     ('Innings bowled', r['innings_bowled']),
                     ('Economy', f'{r["economy"]:.2f} runs per over ({r["bowler_runs"]} runs charged)'),
                     ('Credited wickets', f'{r["bowler_wickets"]} ({r["wickets_per_24_balls"]:.2f} per 24 balls)'),
                     ('Sample', r['sample_note'])]
            marks[key] = mark(f'{bowler}, {phase}', f'{bowler} · {phase}: {r["workload_share_pct"]:.1f}% share, {r["legal_balls"]} legal balls' + (' (small sample)' if small else ''),
                              dl(f'{bowler} · {phase}', items, 'Workload share (usage) and economy/wickets (performance) answer different questions. Bowler runs = batter runs + wides + no-balls; credited wickets exclude run-outs.') + warn,
                              rows=[key], group=group, group_label=glabel)
    return marks


# ---------- Seattle scouting ----------
def scouting_keys(data):
    return [slug('sc', r['match_id']) for r in data['scouting_matches']]


def scouting_marks(data):
    seattle, other = data['scouting']
    marks = {}
    for r in data['scouting_matches']:
        key = slug('sc', r['match_id'])
        diff = r['dot_ball_pct'] - other['dot_ball_pct']
        order = 'batted first' if r['innings'] == 1 else 'batted second'
        items = [('Batting team', 'Seattle Orcas'), ('Bowling opponent', escape(r['opponent'])), ('Date (local)', r['date']), ('Venue', escape(r['venue'])), ('Innings', f'Seattle {order} (innings {r["innings"]})'),
                 ('Powerplay score', f'{r["runs"]}/{r["wickets"]} (wickets lost)'), ('Dot balls', f'{r["team_dot_balls"]} of {r["legal_balls"]} legal balls'),
                 ('Dot-ball rate', f'<strong>{r["dot_ball_pct"]:.1f}%</strong> ({diff:+.1f} points vs the {other["dot_ball_pct"]:.1f}% pooled benchmark)')]
        note = 'Every row is Seattle batting; the named opponent is the bowling team. Lower rates mean fewer scoreless legal deliveries. The benchmark pools other teams, excluding Seattle and including Texas Super Kings. Independent scouting exercise from a Texas Super Kings perspective.'
        marks[key] = mark(f'{r["date"][5:].replace("-", "/")} v {r["opponent"]}', f'{r["date"]} · Seattle batting v {r["opponent"]}: {r["team_dot_balls"]}/{r["legal_balls"]} dot balls ({r["dot_ball_pct"]:.1f}%), {r["runs"]}/{r["wickets"]}',
                          dl(f'Seattle batting v {r["opponent"]}', items, note), rows=[key])
    return marks


# ---------- NBA shot profile ----------
def nba_shot_marks(data):
    from .nba_shots import bin_id
    marks = {}
    for b in data['bins']:
        value = b['value']
        enough = b['attempts'] >= 20 and b['rest_attempts'] >= 50 and b['fg_gap'] is not None
        fg = b['made'] / b['attempts']
        rest_fg = b['rest_made'] / b['rest_attempts'] if b['rest_attempts'] else None
        if enough:
            status = 'Boston above' if b['fg_gap'] >= 0 else 'Boston below'
            status += ' the rest-of-league FG% for this location and shot value (teal/rust on the court)'
        else:
            status = 'Small location sample, gray on the court: comparison needs at least 20 Boston and 50 comparator attempts'
        diff = f'{(fg - rest_fg) * 100:+.1f} percentage points' if rest_fg is not None else '—'
        items = [('Shot value', f'{value}-point attempts'),
                 ('Location', f'six-foot bin near x {b["x"]:+g} ft, y {b["y"]:g} ft (hoop at 0, 0)'),
                 ('Boston', f'{b["made"]}/{b["attempts"]} made · FG% {fg:.1%}'),
                 ('Rest of league', f'{b["rest_made"]}/{b["rest_attempts"]} made · FG% ' + (f'{rest_fg:.1%}' if rest_fg is not None else '—')),
                 ('Difference', diff), ('Sample status', status)]
        note = 'This is an aggregate court bin, not an individual shot. Two- and three-point bins at one location are separate marks; click the same spot again to cycle through overlapping marks. Attempts outside the half-court view stay in all season and zone totals.'
        tip = f'{value}-point bin: Boston {b["made"]}/{b["attempts"]} ({fg:.1%}) vs rest {b["rest_made"]}/{b["rest_attempts"]}' + (f' ({rest_fg:.1%})' if rest_fg is not None else '')
        marks[bin_id(b)] = mark(f'{value}-point bin ({b["x"]:+g}, {b["y"]:g})', tip, dl(f'{value}-point court bin', items, note), tag=value)
    return marks


# ---------- NBA lineups ----------
def lineup_keys(data):
    return [slug('lu', r['group_id']) for r in data['top_lineups']]


def lineup_marks(data):
    marks = {}
    for r in data['top_lineups']:
        players = r['players'].split(' - ')
        key = slug('lu', r['group_id'])
        flag = ' Small sample: under 100 minutes or 200 possessions.' if r['small_sample'] else ''
        items = [('Players', '<ol class="plain">' + ''.join(f'<li>{escape(p)}</li>' for p in players) + '</ol>'),
                 ('Games', r['games']), ('Published minutes', f'{r["minutes"]:.0f}'), ('Reconstructed minutes', f'{r["reconstructed_minutes"]:.1f} (clock-interval estimate; difference {r["minute_difference"]:+.1f})'),
                 ('Offensive possessions', f'{r["possessions"]:,}'), ('Ratings per 100 possessions', f'offense {r["off_rating"]:.1f} · defense {r["def_rating"]:.1f} · net {r["net_rating"]:+.1f}')]
        note = 'Season aggregates, not a game timeline. Published minutes and reconstructed minutes are separate measures; ratings are the provider’s observed figures, not a causal ranking.' + flag
        marks[key] = mark(' · '.join(p.split('. ')[-1] for p in players), f'{" · ".join(players[:3])}… {r["minutes"]:.0f} published min, net {r["net_rating"]:+.1f}', dl('Five-player group', items, note), rows=[key])
        for q, minutes in r['quarter_minutes'].items():
            qn = 'overtime' if q == '5' else f'quarter {q}'
            qlabel = 'OT' if q == '5' else f'Q{q}'
            games = r['quarter_games'][q]
            qi = [('Lineup', escape(' · '.join(players))), ('Segment', qn.capitalize()), ('Reconstructed minutes', f'{minutes:.1f} (of {r["reconstructed_minutes"]:.1f} for this lineup)'),
                  ('Appearances', f'{games} of {r["games"]} games with this lineup included {qn}')]
            marks[slug('lu', r['group_id'], f'q{q}')] = mark(f'{qlabel} segment', f'{qlabel}: {minutes:.1f} reconstructed minutes in {games} games',
                                                              dl(f'{qlabel} usage', qi, 'Season total by quarter, not a single game. “Appearance” means the lineup played at least one event in that quarter; it does not imply a full quarter.'), rows=[key])
    return marks


# ---------- powerplay recovery ----------
def powerplay_keys(data):
    return [slug('pp', r['match_id']) for r in data['matches'] if r['eligible']]


def powerplay_marks(data):
    marks = {}
    members = {}
    for r in data['matches']:
        if not r['eligible']:
            continue
        key = slug('pp', r['match_id'])
        members.setdefault(r['bucket'], []).append(key)
        items = [('Match', f'{escape(r["batting_team"])} batting v {escape(r["opponent"])}'), ('Date · venue', f'{r["date"]} · {escape(r["venue"])}'), ('Stage', f'{escape(r["stage"])}, match {r["match_number"]}'),
                 ('After the powerplay (overs 1–6)', f'{r["powerplay_runs"]}/{r["powerplay_wickets"]} in {r["powerplay_balls"]} legal balls'),
                 ('Overs 7–10', f'<strong>{r["recovery_runs"]} runs</strong>, {r["recovery_wickets"]} wickets, {r["recovery_balls"]} legal balls'),
                 ('Innings total', f'{r["innings_runs"]}/{r["innings_wickets"]}')]
        marks[key] = mark(f'{r["batting_team"]} v {r["opponent"]}', f'{r["date"]} · {r["batting_team"]} v {r["opponent"]}: PP {r["powerplay_runs"]}/{r["powerplay_wickets"]}; overs 7–10 {r["recovery_runs"]} runs, {r["recovery_wickets"]} wkts',
                          dl('First innings', items, 'Horizontal position inside a group is jitter only; the match identity is stable.'), rows=[key])
    for g in data['groups']:
        warn = '<strong class="warn">Only one innings: no stable estimate for this group.</strong>' if g['innings'] == 1 else ('<strong class="warn">Fewer than five innings: small sample.</strong>' if g['small_sample'] else '')
        items = [('Powerplay wickets lost', g['label']), ('Innings · batting teams', f'{g["innings"]} · {g["teams"]}'), ('Mean runs, overs 7–10', f'{g["mean_runs"]:.1f} (median {g["median_runs"]})'),
                 ('Observed range', f'{g["min_runs"]}–{g["max_runs"]} runs (range of the observed innings, not a confidence interval)'), ('Mean wickets, overs 7–10', f'{g["mean_wickets"]:.2f}'), ('Legal balls', g['legal_balls'])]
        keys = members.get(g['bucket'], [])
        marks[slug('ppg', g['bucket'])] = mark(f'{g["label"]} wickets group', f'{g["label"]} powerplay wickets: {g["innings"]} innings, mean {g["mean_runs"]:.1f} runs in overs 7–10, range {g["min_runs"]}–{g["max_runs"]}',
                                              dl(f'Group: {g["label"]} wickets in overs 1–6', items, 'Group summary of observed first innings; wickets were not randomly assigned.') + warn, rows=keys or None)
    return marks


# ---------- chase calibration ----------
def calibration_keys(chase):
    return [slug('cal', r['low']) for r in chase['calibration']]


def calibration_marks(chase):
    marks = {}
    for r in chase['calibration']:
        key = slug('cal', r['low'])
        items = [('Predicted-probability bin', f'{r["low"]:.0%} to {r["high"]:.0%}'), ('Mean predicted win probability', f'{r["mean_probability"]:.1%}'), ('Observed win fraction', f'{r["observed_win_fraction"]:.1%}'),
                 ('Snapshots', f'{r["snapshots"]:,}'), ('Distinct matches', f'{r["matches"]}')]
        marks[key] = mark(f'{r["low"]:.0%}–{r["high"]:.0%} bin', f'{r["low"]:.0%}–{r["high"]:.0%}: predicted {r["mean_probability"]:.1%}, observed {r["observed_win_fraction"]:.1%}, {r["snapshots"]} snapshots from {r["matches"]} matches',
                          dl('Calibration bin', items, 'Snapshots from the same match are correlated, so snapshot counts are not independent trials. No confidence intervals are shown. This is separate from the match replay.'), rows=[key])
    return marks


# ---------- Baltimore early downs (static overview; the explorer module keeps filters in sync) ----------
def early_marks(data, labels):
    marks = {}
    for r in data['downs']:
        name = labels['down'][r['down']]
        base = [('Situation', f'{name}, all distances, scores and clock windows'), ('Baltimore sample', f'{r["matched"]} supported plays of {r["eligible"]} eligible ({r["unmatched"]} lack comparator support and are excluded from both rates)'),
                ('Designed runs', f'{r["runs"]} of {r["matched"]}'), ('Comparator', f'{r["rest_plays"]:,} other-offense plays in the same situation cells')]
        small = '<strong class="warn">Small sample: fewer than 50 Baltimore plays.</strong>' if r['small_sample'] else ''
        for suffix, who in (('', 'overview'), ('bal', 'Baltimore'), ('rest', 'rest of league')):
            items = base + [('Designed-run share', f'Baltimore <strong>{r["run_rate"]:.1%}</strong> · rest of league, reweighted to Baltimore’s situations <strong>{r["expected_run_rate"]:.1%}</strong>'), ('Gap', f'{r["gap"] * 100:+.1f} percentage points')]
            key = slug('ed', r['down'], suffix) if suffix else slug('ed', r['down'])
            m = mark(f'{name}, {who}', f'{name}: Baltimore {r["run_rate"]:.1%} vs reweighted rest {r["expected_run_rate"]:.1%} (n={r["matched"]})',
                     dl(name, items, 'Selecting a down also sets the explorer’s down filter below. Sacks and scrambles count as dropbacks; run + dropback = 100%.') + small)
            m['sync'] = {'down': r['down']}
            marks[key] = m
    return marks
