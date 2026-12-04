"""Regenerate every static figure from the already-verified result files.

No dataset is read and no statistic is recomputed: chart functions receive the stored results.
Soccer team maps need shot-level rows that are not kept in the repository, so the existing maps
are restyled in place (same shapes and values; type scale, palette and redundant headline only).
"""
import re
from .charts import SVG, FONT, INK, MUTED, TEAL, BLUE, ORANGE, PALE
from .sports_common import ASSETS, read_json
from .pipeline import ROOT

RESULTS = ROOT / 'results'
COLOR_MAP = {'#142c3c': INK, '#4c6270': MUTED, '#08766c': TEAL, '#ab421c': ORANGE, '#4965a1': BLUE}
COLOR_MAP.update({'#1f2328': INK, '#57606a': MUTED, '#0f766e': TEAL, '#3f5f9e': BLUE,
                  '#b4541f': ORANGE, '#f2f8f5': '#f8f6f2', '#93b5a9': '#a5abae',
                  '#f4f6f6': '#f8f6f2', '#f5f8f9': '#f8f6f2', '#b5dcd5': '#d7c1aa',
                  '#edf4f3': '#f3efe9', '#9ccfc8': '#c4b3a2'})


def brand_svg(path):
    """Recolor preserved maps without changing geometry, labels or data marks."""
    svg = path.read_text(encoding='utf-8')
    for old, new in COLOR_MAP.items():
        svg = svg.replace(old, new)
    svg = re.sub(r'<style>.*?</style>', f'<style>text{{font-family:{FONT};font-variant-numeric:tabular-nums}}</style>', svg, count=1)
    path.write_text(svg, encoding='utf-8')


def restyle_soccer_map(path):
    """Apply the shared type scale to an existing soccer map and drop its in-image headline."""
    svg = path.read_text(encoding='utf-8')
    if 'data-v=' in svg.split('>', 1)[0]:
        return
    mobile = float(re.search(r'viewBox="0 0 ([\d.]+) ', svg).group(1)) <= 480
    # The first three <text> elements are the team name, sample line and legend hint, all in the page.
    for _ in range(3):
        svg = re.sub(r'<text [^>]*>.*?</text>', '', svg, count=1)
    svg = re.sub(r'<style>.*?</style>', f'<style>text{{font-family:{FONT};font-variant-numeric:tabular-nums}}</style>', svg, count=1)

    def scale(match):
        size = float(match.group(1))
        size = max(size * (0.92 if mobile else 0.84), 14 if mobile else 12.5)
        return f'font-size="{size:.1f}"'
    svg = re.sub(r'font-size="([\d.]+)"', scale, svg)
    svg = svg.replace('font-weight="700"', 'font-weight="600"')
    for old, new in COLOR_MAP.items():
        svg = svg.replace(old, new)
    crop = 72 if mobile else 60
    width, height = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()
    new_height = float(height) - crop
    svg = svg.replace(f'viewBox="0 0 {width} {height}"', f'data-v="2" viewBox="0 0 {width} {new_height:g}"', 1)
    svg = svg.replace(f'<rect width="{width}" height="{height}" fill="#fff"/>',
                      f'<rect width="{width}" height="{new_height:g}" fill="#fff"/><g transform="translate(0,{-crop})">', 1)
    svg = svg.replace('</svg>', '</g></svg>')
    path.write_text(svg, encoding='utf-8')


def thumb_canvas(slug):
    s = SVG(320, 240, slug, 'Preview of the project visualization')
    return s


def save_thumb(s, slug):
    s.save(ASSETS / f'thumb-{slug}.svg')


def thumb_nba_shots(data):
    s = thumb_canvas('nba-shots')
    k, left, top = 5.0, 35, 5
    point = lambda x, y: (left + (x + 25) * k, top + (y + 5.25) * k)
    s.rect(left, top, 50 * k, 47 * k, '#f4f6f6')
    for x1, y1, x2, y2 in [(-8, -5.25, -8, 13.75), (8, -5.25, 8, 13.75), (-8, 13.75, 8, 13.75)]:
        s.line(*point(x1, y1), *point(x2, y2), '#b6bec2')
    top_attempts = max(b['attempts'] for b in data['bins'])
    for b in data['bins']:
        x, y = point(b['x'] + (0.8 if b['value'] == 3 else -0.8), b['y'])
        enough = b['attempts'] >= 20 and b['rest_attempts'] >= 50 and b['fg_gap'] is not None
        color = TEAL if enough and b['fg_gap'] >= 0 else ORANGE if enough else '#a9b1b6'
        s.circle(round(x, 1), round(y, 1), round(2.5 * k * (b['attempts'] / top_attempts) ** .5, 1), color)
    save_thumb(s, 'nba-shots')


def thumb_nba_lineups(data):
    s = thumb_canvas('nba-lineups')
    colors = [TEAL, BLUE, '#718095', '#7c350c', '#8b8e91']
    top = max(r['reconstructed_minutes'] for r in data['top_lineups'])
    for i, r in enumerate(data['top_lineups']):
        x, y = 24, 24 + i * 40
        for q, color in enumerate(colors, 1):
            w = r['quarter_minutes'][str(q)] / top * 272
            s.rect(round(x, 1), y, round(w, 1), 24, color)
            x += w
    save_thumb(s, 'nba-lineups')


def thumb_chase(data):
    s = thumb_canvas('chase')
    x0, y0, w, h = 40, 20, 250, 190
    for t in (0, .25, .5, .75, 1):
        s.line(x0, y0 + t * h, x0 + w, y0 + t * h)
    s.line(x0, y0 + h, x0 + w, y0, MUTED, '5 5')
    for row in data['calibration']:
        s.circle(round(x0 + row['mean_probability'] * w, 1), round(y0 + (1 - row['observed_win_fraction']) * h, 1), 7, TEAL)
    save_thumb(s, 'chase')


def thumb_powerplay(data):
    s = thumb_canvas('powerplay')
    base, top = 210, 24
    y = lambda v: base - v / 40 * (base - top)
    for v in (0, 10, 20, 30, 40):
        s.line(24, y(v), 296, y(v))
    for i, g in enumerate(data['groups']):
        x = 24 + (i + .5) * 68
        s.line(x, y(g['min_runs']), x, y(g['max_runs']), '#aab4b9')
        recs = [r for r in data['matches'] if r['eligible'] and r['bucket'] == g['bucket']]
        for j, r in enumerate(recs):
            jitter = 0 if len(recs) == 1 else (j / (len(recs) - 1) - .5) * 36
            s.circle(round(x + jitter, 1), round(y(r['recovery_runs']), 1), 4.5, TEAL)
        s.line(x - 15, y(g['mean_runs']), x + 15, y(g['mean_runs']), ORANGE)
    save_thumb(s, 'powerplay')


def thumb_nfl_early(data):
    s = thumb_canvas('nfl-early')
    for i, r in enumerate(data['downs']):
        y = 40 + i * 96
        for j, (key, color) in enumerate((('run_rate', TEAL), ('expected_run_rate', BLUE))):
            s.rect(30, y + j * 34, round(r[key] * 250, 1), 26, color, 3)
    save_thumb(s, 'nfl-early')


def thumb_nfl(data):
    """Actual fourth-down rates, without a miniature dashboard interface."""
    s = thumb_canvas('nfl')
    short, long_ = data['short_yardage'], data['seven_plus_yards']
    for i, (label, rate, color) in enumerate((('Go, fourth-and-1', short['go_rate'], TEAL),
                                             ('Convert, fourth-and-1', short['conversion_rate'], BLUE),
                                             ('Go, seven-plus yards', long_['go_rate'], TEAL))):
        y = 25 + i * 72
        s.text(20, y, label, 16, MUTED)
        s.text(300, y, f'{rate:.1%}', 16, INK, 700, 'end')
        s.rect(20, y+12, 280, 22, '#eee8e0')
        s.rect(20, y+12, round(280*rate,1), 22, color)
    save_thumb(s, 'nfl')


def thumb_batting(data):
    s = thumb_canvas('batting')
    for i, phase in enumerate(('Powerplay', 'Middle', 'Death')):
        rows = [r for r in data['batting'] if r['phase'] == phase]
        for j, r in enumerate(rows):
            s.rect(30, 30 + i * 70 + j * 28, round(r['runs_per_over'] / 12 * 260, 1), 22, [TEAL, BLUE][j], 3)
    save_thumb(s, 'batting')


def thumb_bowling(data):
    s = thumb_canvas('bowling')
    bowlers = sorted({r['bowler'] for r in data['bowling']})
    lookup = {(r['bowler'], r['phase']): r['workload_share_pct'] for r in data['bowling']}
    row_h = 220 / len(bowlers)
    for i, b in enumerate(bowlers):
        for j, phase in enumerate(('Powerplay', 'Middle', 'Death')):
            share = lookup.get((b, phase), 0)
            fill = TEAL if share >= 20 else '#d7c1aa' if share >= 10 else '#f3efe9'
            s.rect(30 + j * 88, round(10 + i * row_h, 1), 82, round(row_h - 3, 1), fill, 3)
    save_thumb(s, 'bowling')


def thumb_scouting(data):
    s = thumb_canvas('scouting')
    rows = sorted(data['scouting_matches'], key=lambda r: r['date'])
    bench = data['scouting'][1]['dot_ball_pct']
    k = 270 / 80
    bx = 24 + bench * k
    s.line(bx, 14, bx, 226, BLUE, '5 4')
    for i, r in enumerate(rows):
        y = 26 + i * 20.5
        x = 24 + r['dot_ball_pct'] * k
        s.line(24, y, round(x, 1), y, '#9ccfc8')
        s.circle(round(x, 1), round(y, 1), 5, TEAL)
    save_thumb(s, 'scouting')


def thumb_soccer():
    spain = ASSETS / 'soccer-spain-women-s.svg'
    if spain.exists():
        svg = spain.read_text(encoding='utf-8')
        svg = re.sub(r'viewBox="0 0 [\d.]+ [\d.]+"', 'viewBox="20 60 456 342"', svg, count=1)
        svg = re.sub(r'<text [^>]*>.*?</text>', '', svg)
        (ASSETS / 'thumb-soccer.svg').write_text(svg, encoding='utf-8')


def build_figures():
    from . import nba_shots, nba_lineups, powerplay_recovery, nfl_early_downs
    shots = read_json(RESULTS / 'sports/nba-shot-profile.json')
    lineups = read_json(RESULTS / 'sports/nba-lineups.json')
    recovery = read_json(RESULTS / 'sports/powerplay-recovery.json')
    early = read_json(RESULTS / 'sports/nfl-early-downs.json')
    chase = read_json(RESULTS / 'sports/chase.json')
    nfl = read_json(RESULTS / 'sports/nfl.json')
    legacy = read_json(RESULTS / 'analysis.json')
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        nba_shots.chart(shots, ASSETS / f'nba-shot-profile{suffix}.svg', mobile)
        nba_lineups.chart(lineups, ASSETS / f'nba-lineups{suffix}.svg', mobile)
        powerplay_recovery.chart(recovery, ASSETS / f'powerplay-recovery{suffix}.svg', mobile)
        nfl_early_downs.chart(early, mobile)
    for path in sorted(ASSETS.glob('soccer-*.svg')):
        restyle_soccer_map(path)
        annotate_soccer_map(path)
    thumb_nba_shots(shots); thumb_nba_lineups(lineups); thumb_chase(chase); thumb_powerplay(recovery)
    thumb_nfl_early(early); thumb_nfl(nfl); thumb_batting(legacy); thumb_bowling(legacy); thumb_scouting(legacy)
    thumb_soccer()
    for path in sorted(ASSETS.glob('*.svg')):
        brand_svg(path)


def annotate_soccer_map(path):
    """Mark each category panel and each inside/outside-the-box shot group (v2 -> v3, idempotent).

    Groups are derived from the already-published map geometry; no shot-level values are added.
    """
    svg = path.read_text(encoding='utf-8')
    if 'data-v="2"' not in svg.split('>', 1)[0]:
        return
    labels = [(m.start(), 'open' if m.group(1) == 'Open play' else 'set') for m in re.finditer(r'<text [^>]*>(Open play|Set piece) · \d+ shots</text>', svg)]
    foot = re.search(r'<text [^>]*>Dark outline', svg).start()
    bounds = [pos for pos, _ in labels] + [foot]
    out = svg[:bounds[0]]
    for (start, cat), end in zip(labels, bounds[1:]):
        seg = svg[start:end]
        x0, y0, w, h = map(float, re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="3"', seg).groups())

        def wrap(match):
            px, py = (float(match.group(1)) - x0) / w * 120, (float(match.group(2)) - y0) / h * 80
            inside = px >= 101.99 and 17.99 <= py <= 62.01
            goal = 'stroke-width="2"' in match.group(0)
            return (f'<g class="mk" data-mark="soc-{cat}-{"in" if inside else "out"}" data-kind="grp" data-goal="{int(goal)}">{match.group(0)}</g>')
        seg = re.sub(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" fill="#[0-9a-f]{6}" fill-opacity="0.58"[^>]*/>', wrap, seg)
        out += f'<g class="mk soccer-pn" data-mark="soc-{cat}" data-kind="panel">{seg}</g>'
    out += svg[foot:]
    out = out.replace('data-v="2"', 'data-v="3"', 1)
    path.write_text(out, encoding='utf-8')
