"""Boston 2023-24: shot selection and shot-making against the other 29 teams."""
from collections import Counter, defaultdict
import csv
import io
import math
import tarfile
from .project_sources import ROOT, verify
from .pipeline import write_csv, write_json
from .sports_common import read_json
from .charts import SVG, INK, MUTED, TEAL, BLUE, ORANGE, slug

TEAM = 'Boston Celtics'
ZONES = ('Restricted Area', 'In The Paint (Non-RA)', 'Mid-Range', 'Left Corner 3',
         'Right Corner 3', 'Above the Break 3', 'Backcourt')
SHORT = ('At the rim', 'Other paint', 'Mid-range', 'Left corner 3', 'Right corner 3', 'Above-break 3', 'Backcourt')


def shots():
    path = verify('data/expansion/raw/shotdetail_2023.tar.xz')
    with tarfile.open(path) as archive:
        members = [m for m in archive.getmembers() if m.isfile()]
        assert len(members) == 1 and members[0].name == 'shotdetail_2023.csv'
        yield from csv.DictReader(io.TextIOWrapper(archive.extractfile(members[0]), encoding='utf-8'))


def summarize(rows):
    zones = defaultdict(Counter)
    bins = defaultdict(Counter)
    games = defaultdict(set)
    game_rows = defaultdict(Counter)
    seen = set()
    dates = set()
    outside = Counter()
    for r in rows:
        key = (r['GAME_ID'], r['GAME_EVENT_ID'])
        assert key not in seen, f'Duplicate shot: {key}'
        seen.add(key)
        assert r['SHOT_ATTEMPTED_FLAG'] == '1'
        assert r['SHOT_ZONE_BASIC'] in ZONES
        assert r['SHOT_TYPE'] in ('2PT Field Goal', '3PT Field Goal')
        made = int(r['SHOT_MADE_FLAG']); assert made in (0, 1)
        assert r['EVENT_TYPE'] == ('Made Shot' if made else 'Missed Shot')
        value = 3 if r['SHOT_TYPE'] == '3PT Field Goal' else 2
        side = 'team' if r['TEAM_NAME'] == TEAM else 'rest'
        games[r['TEAM_NAME']].add(r['GAME_ID'])
        dates.add(r['GAME_DATE'])
        counts = {'attempts': 1, 'made': made, 'points': value * made,
                  'three_attempts': int(value == 3), 'three_made': made * int(value == 3)}
        zones[(side, r['SHOT_ZONE_BASIC'])].update(counts)
        if side == 'team':
            game_rows[(r['GAME_ID'], r['GAME_DATE'])].update(counts)
        x, y = float(r['LOC_X']) / 10, float(r['LOC_Y']) / 10
        assert math.isfinite(x) and math.isfinite(y)
        if -25 <= x <= 25 and -5.25 <= y <= 41.75:
            # Six-foot location bins. Group by two/three to avoid mixing shot values.
            bx = min(8, int((x + 25) // 6)); by = int((y + 5.25) // 6)
            bins[(bx, by, value, side)].update(counts)
        else:
            outside[side] += 1
    assert len(games) == 30 and all(len(ids) == 82 for ids in games.values())
    all_games = set().union(*games.values())
    assert len(all_games) == 1230
    appearances = Counter(game for ids in games.values() for game in ids)
    assert set(appearances.values()) == {2}
    totals = {side: sum((counts for (s, _), counts in zones.items() if s == side), Counter()) for side in ('team', 'rest')}
    result = []
    for zone, label in zip(ZONES, SHORT):
        row = {'zone': zone, 'label': label}
        for side in ('team', 'rest'):
            c = zones[(side, zone)]
            row.update({f'{side}_{k}': c[k] for k in ('attempts', 'made', 'points')})
            row[f'{side}_share'] = c['attempts'] / totals[side]['attempts']
            row[f'{side}_fg'] = c['made'] / c['attempts'] if c['attempts'] else None
            row[f'{side}_pps'] = c['points'] / c['attempts'] if c['attempts'] else None
        row['small_sample'] = row['team_attempts'] < 50
        result.append(row)
    selection = sum((r['team_share'] - r['rest_share']) * r['rest_pps'] for r in result)
    making = sum(r['team_share'] * (r['team_pps'] - r['rest_pps']) for r in result)
    gap = totals['team']['points']/totals['team']['attempts'] - totals['rest']['points']/totals['rest']['attempts']
    assert abs(selection + making - gap) < 1e-10
    spatial = []
    for bx, by, value in sorted({(x, y, v) for x, y, v, side in bins if side == 'team'}):
        a, b = bins[(bx, by, value, 'team')], bins[(bx, by, value, 'rest')]
        spatial.append({'x': min(24, -22 + bx * 6), 'y': -2.25 + by * 6, 'value': value,
                        'attempts': a['attempts'], 'made': a['made'], 'rest_attempts': b['attempts'],
                        'rest_made': b['made'], 'fg_gap': a['made']/a['attempts'] - b['made']/b['attempts'] if b['attempts'] else None})
    assert sum(r['attempts'] for r in spatial) + outside['team'] == totals['team']['attempts']
    return {'status': 'verified', 'team': TEAM, 'season': '2023-24', 'games': 82, 'league_games': 1230,
            'teams': 30, 'source_shots': len(seen), 'first_date': min(dates), 'last_date': max(dates),
            'totals': {side: dict(c) for side, c in totals.items()}, 'zones': result, 'bins': spatial,
            'off_chart_attempts': dict(outside), 'selection_pps': selection, 'making_pps': making, 'pps_gap': gap}, [
                {'game_id': gid, 'date': date, **dict(c)} for (gid, date), c in sorted(game_rows.items())]


def bin_id(b):
    return slug('bin', b['value'], b['x'], b['y'])


def chart(data, path, mobile=False):
    width = 400 if mobile else 940
    height = 690 if mobile else 720
    s = SVG(width, height, 'Where Boston shot: 2023–24 regular season',
            'Six-foot court bins; circle area shows attempts and color shows field-goal percentage versus the rest of the league in the same location and shot-value bin. Zone counts and rates appear in the page table.')
    scale = 7 if mobile else 12
    left, top = (25, 90) if mobile else (32, 90)
    def point(x, y): return left + (x+25)*scale, top + (y+5.25)*scale
    s.rect(left, top, 50*scale, 47*scale, '#f8f6f2')
    for x1,y1,x2,y2 in [(-25,-5.25,25,-5.25),(-25,41.75,25,41.75),(-25,-5.25,-25,41.75),(25,-5.25,25,41.75),(-8,-5.25,-8,13.75),(8,-5.25,8,13.75),(-8,13.75,8,13.75),(-22,-5.25,-22,8.95),(22,-5.25,22,8.95)]:
        s.line(*point(x1,y1), *point(x2,y2), '#a5abae')
    for radius in (4,23.75):
        pts=[]
        for i in range(101):
            theta=math.pi*i/100
            x,y=radius*math.cos(theta),radius*math.sin(theta)
            if radius==23.75 and abs(x)>22: continue
            pts.append(','.join(map(str,point(x,y))))
        s.parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#a5abae"/>')
    # Two/three-point sub-bins are offset slightly so their counts remain distinct.
    for b in data['bins']:
        x,y=point(b['x']+(0.8 if b['value']==3 else -0.8),b['y'])
        s.begin(bin_id(b),'pt',value=b['value'])
        enough=b['attempts']>=20 and b['rest_attempts']>=50 and b['fg_gap'] is not None
        color=TEAL if enough and b['fg_gap']>=0 else ORANGE if enough else '#7c8791'
        radius=2.5*scale*math.sqrt(b['attempts']/max(row['attempts'] for row in data['bins']))
        s.circle(x,y,radius,color)
        s.parts[-1] = s.parts[-1].replace('/>', f'><title>{b["value"]}-point bin: {b["made"]}/{b["attempts"]} made; rest {b["rest_made"]}/{b["rest_attempts"]}</title></circle>')
        if b['attempts']>=400:
            s.text(x,y+5,b['attempts'],14 if mobile else 18,'#fff',700,'middle')
        s.end()
    s.circle(*point(0,0), .75*scale, INK)
    lx,ly=(18,455) if mobile else (680,120)
    for i,(color,label) in enumerate([(TEAL,'Above rest-of-league FG%'),(ORANGE,'Below rest-of-league FG%'),('#7c8791','Small location sample')]):
        s.circle(lx+5,ly+i*38,5,color);s.text(lx+20,ly+6+i*38,label,16,MUTED)
    s.text(lx,ly+133,'Circle area = attempt count',16,weight=700)
    s.text(lx,ly+161,'Counts labeled at ≥400 attempts',14,MUTED)
    s.text(18,height-49,f'{data["off_chart_attempts"]["team"]} attempts beyond this half-court view',16,MUTED)
    s.text(18,height-22,'Counts include misses. Free throws are excluded.',16,MUTED)
    s.shift(60)
    s.save(path)


def run():
    data, games = summarize(shots())
    expected = read_json(ROOT/'data/expansion/reference/nba-shot-expected.json')
    actual = {'games': data['games'], 'fga': data['totals']['team']['attempts'], 'fgm': data['totals']['team']['made'],
              'three_attempts': data['totals']['team']['three_attempts'], 'three_made': data['totals']['team']['three_made'],
              'league_games': data['league_games'], 'teams': data['teams']}
    assert all(actual[k] == expected[k] for k in actual), (actual, expected)
    data['verification'] = actual
    output=ROOT/'results/sports'
    write_json(output/'nba-shot-profile.json', data)
    write_csv(output/'nba-shot-zones.csv', data['zones'])
    write_csv(output/'nba-shot-games.csv', games)
    for mobile in (False, True):
        chart(data,ROOT/f'site/assets/nba-shot-profile{"-mobile" if mobile else ""}.svg',mobile)
    print('VERIFIED NBA shot profile:', actual, 'PPS gap:', round(data['pps_gap'],4))
    return data


if __name__ == '__main__':
    run()
