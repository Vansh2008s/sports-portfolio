"""Dedicated personal sports portfolio; preserve the original cricket pages."""
import re
import hashlib
from html import escape
from .pipeline import ROOT
from .presentation import table
from .interactive import figure as ifigure
from .chart_details import calibration_marks, calibration_keys
from .sports_common import ASSETS, OUT, read_json, write_json
from .charts import SVG, TEAL, BLUE, MUTED, INK, slug
from .social import metadata, build_root_entry

SITE = ROOT / 'site'
INTERVIEW = 'https://www.youtube.com/watch?v=xYkKd8FuZAs'
PROJECTS = [
    ('nba-shots', 'Boston’s shot profile', 'Shot selection and shot-making, separately.', 'nba-shot-profile.html', 'Analytics', 'NBA · Boston · 2023–24'),
    ('nba-lineups', 'Boston’s five-player rotations', 'Usage, quarter timing and observed performance.', 'nba-lineups.html', 'Analytics', 'NBA · Boston · 2023–24'),
    ('soccer', 'Women’s soccer chance creation', 'Where did shots come from?', 'soccer.html', 'Analytics', 'StatsBomb · WWC 2023'),
    ('chase', 'Cricket chase win probability', 'A state-based model, tested on a later season.', 'chase.html', 'Analytics', 'Cricsheet · IPL 2022–2025'),
    ('powerplay', 'Powerplay wickets and the next four overs', 'Match-level recovery at the 2024 Women’s T20 World Cup.', 'powerplay-recovery.html', 'Analytics', 'Cricsheet · International · 2024'),
    ('nfl', 'NFL fourth-down explorer', 'Choices, conversions and the denominators behind them.', 'nfl.html', 'Analytics', 'nflverse · 2023–2024'),
    ('nfl-early', 'Baltimore’s early-down calls', 'Runs, dropbacks and results in comparable situations.', 'nfl-early-downs.html', 'Analytics', 'nflverse · Baltimore · 2024'),
    ('batting', 'TSK batting phases', 'Where Texas lost scoring momentum.', 'tsk-batting.html', 'Analytics', 'Cricsheet · MLC 2026'),
    ('bowling', 'TSK bowling usage', 'Who carried each phase, and how they performed.', 'tsk-bowling.html', 'Analytics', 'Cricsheet · MLC 2026'),
    ('scouting', 'Seattle Orcas scouting', 'A powerplay tendency, with match-level context.', 'seattle-scouting.html', 'Analytics', 'Cricsheet · MLC 2026'),
    ('logger', 'Sports video shot logger', 'A local tool for finding the clips that matter.', 'logger.html', 'Media', 'Browser tool · local video'),
    ('interview', 'In conversation with Aakarshit Gomel', 'An Off The Pitch Cricket interview.', 'interview.html', 'Media', 'Published work sample · YouTube'),
]

# Only completed projects belong in PROJECTS. Empty sports/competitions stay hidden.
SPORTS = (('nba', 'NBA'), ('nfl', 'NFL'), ('cricket', 'Cricket'), ('soccer', 'Soccer'))
SPORT_ROUTES = {'nba': 'nba.html', 'nfl': 'nfl-analytics.html', 'cricket': 'cricket.html'}
CRICKET_COMPETITIONS = (('ipl', 'IPL'), ('international', 'International'), ('mlc', 'MLC'))
PROJECT_GROUPS = {
    'nba-shots': ('nba', None),
    'nba-lineups': ('nba', None),
    'chase': ('cricket', 'ipl'),
    'powerplay': ('cricket', 'international'),
    'batting': ('cricket', 'mlc'),
    'bowling': ('cricket', 'mlc'),
    'scouting': ('cricket', 'mlc'),
    'nfl': ('nfl', None),
    'nfl-early': ('nfl', None),
    'soccer': ('soccer', None),
}
# Research question, demonstrated skills and whether the page has an interactive element.
# Findings are never written here: they are read from each generated project page.
META = {
    'nba-shots': ('Did Boston’s scoring edge come from where it shot or how well it shot?', 'Spatial binning · Rate decomposition · Reconciliation to published totals', False),
    'nba-lineups': ('Which five-player groups carried Boston’s minutes, and when?', 'Event-data joins · Lineup reconstruction · Possession-based ratings', False),
    'soccer': ('Where did chances come from at the 2023 Women’s World Cup?', 'Event data · Shot-map graphics · Interactive team comparison', True),
    'chase': ('How much of a chase is still in the balance, and does a simple model hold up on a later season?', 'Logistic regression · Chronological holdout · Brier score · Calibration', True),
    'powerplay': ('How did overs 7–10 differ after powerplay wickets?', 'Grouped comparisons · Fixture coverage audit', False),
    'nfl': ('What did teams actually do on fourth down?', 'Play classification · Interactive filtering · Denominator audit', True),
    'nfl-early': ('When did Baltimore choose the run on early downs?', 'Situation matching · Reweighted baselines · EPA', True),
    'batting': ('Where did Texas lose scoring momentum?', 'Phase aggregation · Scorecard reconciliation', False),
    'bowling': ('Who carried each phase of Texas’s bowling?', 'Workload shares · Small-sample flags · Scorecard reconciliation', False),
    'scouting': ('Could Texas build pressure on Seattle with dot balls?', 'Opponent scouting · Pooled rates · Match-level variation', False),
    'logger': ('How can useful moments be found faster in long footage?', 'Browser JavaScript · Local video handling · Clip-list export', True),
    'interview': ('An Off The Pitch Cricket interview.', 'Planning · Research · Question development · Editing · Publishing', False),
}
# Simplified previews of each project's real figure, drawn by src/figures.py from stored results.
ART = {slug: f'thumb-{slug}.svg' for slug in ('nba-shots', 'nba-lineups', 'chase', 'powerplay', 'nfl', 'nfl-early', 'soccer', 'batting', 'bowling', 'scouting')}
BY_ROUTE = {p[3]: p for p in PROJECTS}
LABELS = dict(SPORTS)
COMP_LABELS = dict(CRICKET_COMPETITIONS)


def project(slug):
    return next(p for p in PROJECTS if p[0] == slug)


def sport_projects(sport, competition=None):
    return [p for p in PROJECTS if PROJECT_GROUPS.get(p[0], (None, None))[0] == sport
            and (competition is None or PROJECT_GROUPS[p[0]][1] == competition)]


def sport_route(sport):
    projects = sport_projects(sport)
    return SPORT_ROUTES.get(sport) or (projects[0][3] if projects else 'analytics.html')


def strip_tags(text):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', text)).strip()


def headline(route):
    """The verified headline finding, read from the generated project page itself."""
    path = SITE / route
    if not path.exists():
        return None
    html = path.read_text(encoding='utf-8')
    found = re.search(r'<div class="finding">.*?<h2>(.*?)</h2>', html, re.S) or re.search(r'<p class="takeaway">(.*?)</p>', html, re.S)
    return strip_tags(found.group(1)) if found else None


def crumbs_for(name):
    home, analytics = ('Home', 'index.html'), ('Sports Analytics', 'analytics.html')
    media = ('Sports Media', 'media.html')
    if name == 'analytics.html':
        return [home, ('Sports Analytics', None)]
    if name == 'media.html':
        return [home, ('Sports Media', None)]
    if name in SPORT_ROUTES.values():
        sport = next(s for s, r in SPORT_ROUTES.items() if r == name)
        return [home, analytics, (LABELS[sport], None)]
    if name in ('mlc.html', 'method.html', 'evidence.html'):
        title = {'mlc.html': 'Overview', 'method.html': 'Method & coverage', 'evidence.html': 'Scorecard verification'}[name]
        return [home, analytics, ('Cricket', 'cricket.html'), ('MLC', 'cricket.html#mlc'), (title, None)]
    if name == 'sources.html':
        return [home, ('Sources & credits', None)]
    p = BY_ROUTE.get(name)
    if not p:
        return None
    if p[4] == 'Media':
        return [home, media, (p[1], None)]
    sport, comp = PROJECT_GROUPS[p[0]]
    trail = [home, analytics]
    if sport in SPORT_ROUTES:
        trail.append((LABELS[sport], SPORT_ROUTES[sport]))
    else:
        trail.append((LABELS[sport], f'analytics.html#sport-{sport}'))
    if comp:
        trail.append((COMP_LABELS[comp], f'cricket.html#{comp}'))
    trail.append((p[1], None))
    return trail


def crumb_html(trail):
    if not trail:
        return ''
    items = []
    for i, (label, href) in enumerate(trail):
        if i == len(trail) - 1:
            items.append(f'<li><span aria-current="page">{escape(label)}</span></li>')
        elif href:
            items.append(f'<li><a href="{href}">{escape(label)}</a></li>')
        else:
            items.append(f'<li>{escape(label)}</li>')
    return f'<div class="crumbs"><div class="wrap"><nav aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav></div></div>'


def subnav(active_sport=None):
    parts = []
    for sport, label in SPORTS:
        if not sport_projects(sport):
            continue
        cur = ' aria-current="true"' if sport == active_sport else ''
        parts.append(f'<a href="{sport_route(sport)}"{cur}>{label}</a>')
        if sport == 'cricket':
            for comp, comp_label in CRICKET_COMPETITIONS:
                if sport_projects('cricket', comp):
                    parts.append(f'<a class="sub" href="cricket.html#{comp}">{comp_label}</a>')
    return ('<div class="subnav"><div class="wrap" role="navigation" aria-label="Sports"><span class="sub">Analytics</span><i class="sep"></i>'
            + ''.join(parts) + '</div></div>')


def thumb(slug):
    route = project(slug)[3]
    if slug in ART:
        return f'<a class="thumb" href="{route}" tabindex="-1" aria-hidden="true"><img src="assets/{ART[slug]}" alt="" loading="lazy"></a>'
    label = dict(logger='00:42.500', interview='OFF THE PITCH').get(slug, 'SPORT')
    return f'<a class="thumb plain {slug}" href="{route}" tabindex="-1" aria-hidden="true"><span class="card-symbol">{label}</span></a>'


def entry(slug, lead=False):
    _, title, subtitle, route, category, source = project(slug)
    question, skills, interactive = META[slug]
    found = headline(route)
    tag = '<b>Interactive</b> · ' if interactive else ''
    result = f'<p class="result"><span>Finding</span>{escape(found)}</p>' if found else ''
    label = 'Watch the interview' if slug == 'interview' else 'Open the project'
    cls = 'lead entry' if lead else 'entry'
    ident = f'featured-{slug}' if lead else slug
    return (f'<article id="{ident}" class="{cls}" data-category="{category}">{thumb(slug)}'
            f'<div class="entry-body"><p class="entry-meta">{tag}{escape(source)}</p><h3><a href="{route}">{escape(title)}</a></h3>'
            f'<p class="q">{escape(question)}</p>{result}<p class="skills"><b>Skills</b>{escape(skills)}</p>'
            f'<a class="card-link" href="{route}">{label}</a></div></article>')


def card(project_tuple, featured=False):
    """Listing entry for a project; shared by every sport page."""
    return entry(project_tuple[0])


def facts_strip(name):
    p = BY_ROUTE.get(name)
    if not p or p[0] not in META or p[4] == 'Media':
        return ''
    question, skills, interactive = META[p[0]]
    return ('<div class="facts-wrap"><div class="wrap"><dl class="facts">'
            f'<div><dt>Data</dt><dd>{escape(p[5])}</dd></div>'
            f'<div><dt>Skills</dt><dd>{escape(skills)}</dd></div></dl></div></div>')


def sport_rows():
    rows = []
    for sport, label in SPORTS:
        projects = sport_projects(sport)
        if not projects:
            continue
        route = sport_route(sport)
        comps = ''
        if sport == 'cricket':
            inner = ''.join(f'<a href="cricket.html#{c}">{l}</a>' for c, l in CRICKET_COMPETITIONS if sport_projects('cricket', c))
            comps = f'<div class="comps">{inner}</div>'
            blurb = 'Chase probabilities, international T20 recovery, and MLC batting, bowling and scouting.'
        else:
            blurb = '; '.join(p[1] for p in projects[:3]) + '.'
        n = len(projects)
        rows.append(f'<div id="sport-{sport}" class="sport-row"><h3><a href="{route}">{label}</a></h3><div><p>{escape(blurb)}</p>{comps}</div>'
                    f'<span class="count">{n} project{"s" if n != 1 else ""}</span></div>')
    return '<div class="sport-index">' + ''.join(rows) + '</div>'


def build_analytics_index():
    body = intro('', 'Sports analytics',
                 'Completed projects organized by sport. Each states its question, finding, data and limitations.')
    body += '<section class="wrap section"><div class="section-heading"><h2>By sport</h2></div>' + sport_rows() + '</section>'
    body += '<section class="wrap section"><div class="section-heading"><h2>All projects</h2><p>New sports and competitions appear here as projects are added.</p></div><div class="entry-list">'
    body += ''.join(entry(p[0]) for p in PROJECTS if p[4] == 'Analytics') + '</div></section>'
    save('analytics.html', 'Sports Analytics', body, section='analytics')


def build_cricket_index():
    groups = [(group, label, sport_projects('cricket', group)) for group, label in CRICKET_COMPETITIONS]
    body = intro('', 'Cricket analytics',
                 'Projects by competition, from a chase model to batting phases, bowling usage and opponent scouting. Samples and limitations accompany every finding.')
    body += '<div class="wrap"><nav class="competition-nav" aria-label="Cricket competitions">'
    body += ''.join(f'<a href="#{group}">{label}</a>' for group, label, projects in groups if projects)
    body += '</nav></div>'
    for group, label, projects in groups:
        if not projects:
            continue
        body += f'<section id="{group}" class="wrap section"><div class="section-heading"><h2>{label}</h2><p>{len(projects)} project{"s" if len(projects) != 1 else ""}</p></div><div class="entry-list">'
        body += ''.join(entry(p[0]) for p in projects) + '</div>'
        if group == 'mlc':
            body += links([('mlc.html', 'MLC overview'), ('method.html', 'Method & coverage'), ('evidence.html', 'Scorecard verification')])
        body += '</section>'
    # Preserve the old combined cricket page's About fragment as well as project IDs.
    body += '<section id="about" class="wrap section"><div class="section-heading"><h2>About the analysis</h2></div><p>These projects use public ball-by-ball records to describe what happened, with explicit samples and limits.</p>' + links([('analytics.html', 'All Sports Analytics'), ('sources.html', 'Sources & credits')]) + '</section>'
    save('cricket.html', 'Cricket Analytics', body, section='analytics')


def base(title, body, script=None, section='', name=''):
    css_version=hashlib.sha256((ASSETS/'portfolio.css').read_bytes()).hexdigest()[:10]
    bundle=(ASSETS/script).read_bytes() if script else b''
    for core in ('logger-core.mjs','nfl-core.mjs','early-down-core.mjs','chart-kit.mjs','static-figures.mjs'):
        bundle+=(ASSETS/core).read_bytes()
    dataset={'chase-view.mjs':'chase.json','nfl-view.mjs':'nfl.json','soccer-view.mjs':'soccer.json','early-down-view.mjs':'nfl-early-downs.json'}.get(script)
    if dataset:
        bundle+=(ASSETS/'data'/dataset).read_bytes()
    script_version=hashlib.sha256(bundle).hexdigest()[:10]
    if name in BY_ROUTE and BY_ROUTE[name][0] in PROJECT_GROUPS:
        active = PROJECT_GROUPS[BY_ROUTE[name][0]][0]
    else:
        active = next((s for s, r in SPORT_ROUTES.items() if r == name), None)
    if name in ('mlc.html', 'method.html', 'evidence.html'):
        active = 'cricket'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Shreyansh Maheshwari</title><meta name="description" content="Shreyansh Maheshwari’s sports analytics and sports media portfolio: reproducible analysis, statistical models, practical tools and published interviews.">
{metadata(title + ' | Shreyansh Maheshwari', name or 'index.html')}
<link rel="stylesheet" href="assets/portfolio.css?v={css_version}"><link rel="icon" type="image/svg+xml" href="assets/favicon.svg"></head><body>
<a class="skip" href="#main">Skip to content</a><header class="masthead"><div class="wrap nav"><a class="wordmark" href="index.html">Shreyansh <span>Maheshwari</span></a>
<nav aria-label="Main navigation"><a {'aria-current="page"' if section=='analytics' else ''} href="analytics.html">Sports Analytics</a><a {'aria-current="page"' if section=='media' else ''} href="media.html">Sports Media</a><a href="index.html#about">About</a></nav></div></header>
{subnav(active)}{crumb_html(crumbs_for(name))}
<main id="main">{body}</main><footer><div class="wrap footer"><div><strong>Shreyansh Maheshwari</strong><p>Sports analytics, statistical modeling and sports media.</p></div><div><a href="analytics.html">Sports Analytics</a><br><a href="media.html">Sports Media</a><br><a href="cricket.html">Cricket</a> · <a href="nba.html">NBA</a> · <a href="nfl-analytics.html">NFL</a> · <a href="soccer.html">Soccer</a></div><div><p>Sources: NBA Stats · Cricsheet · nflverse · StatsBomb</p><img class="sb-logo" src="assets/statsbomb.png" alt="StatsBomb"><p class="fine">Independent portfolio; no affiliation with data providers.<br><a href="sources.html">Sources, credits &amp; data terms</a></p></div></div></footer>
{f'<script type="module" src="assets/static-figures.mjs?v={script_version}"></script>' if 'data-ichart' in body or '<table' in body else ''}{f'<script type="module" src="assets/{script}?v={script_version}"></script>' if script else ''}</body></html>'''


def save(name, title, body, script=None, section=''):
    facts = facts_strip(name)
    if facts:
        body = body.replace('</section>', '</section>' + facts, 1)
    (SITE / name).write_text(base(title, body, script, section, name), encoding='utf-8')


def intro(kicker, title, subtitle, meta=''):
    """Page head. The breadcrumb trail replaces the old kicker line."""
    return f'<section class="page-hero"><div class="wrap"><h1>{title}</h1><p class="lede">{subtitle}</p>{f"<p class=meta>{meta}</p>" if meta else ""}</div></section>'


def links(items):
    return '<div class="resources">' + ''.join(f'<a href="{url}">{label}</a>' for url, label in items) + '</div>'


def calibration_chart(chase):
    s = SVG(600, 450, 'IPL 2025 holdout calibration', 'Coarse snapshot calibration bins; points compare mean predicted probability with observed chase-win frequency. Snapshots from the same match are correlated.')
    x0,y0,w,h=80,70,450,300
    for tick in (0,.25,.5,.75,1):
        s.line(x0,y0+(1-tick)*h,x0+w,y0+(1-tick)*h)
        s.text(x0-12,y0+(1-tick)*h+6,f'{tick:.0%}',17,MUTED,anchor='end')
        s.text(x0+tick*w,y0+h+28,f'{tick:.0%}',17,MUTED,anchor='middle')
    s.line(x0,y0+h,x0+w,y0,BLUE,'6 6')
    for row in chase['calibration']:
        x=x0+row['mean_probability']*w;y=y0+(1-row['observed_win_fraction'])*h
        s.begin(slug('cal',row['low']),'pt')
        s.circle(x,y,7,TEAL)
        s.text(x+11,y-9,f'n={row["snapshots"]}',15,MUTED)
        s.end()
    s.text(x0,429,'Predicted win chance; vertical axis = observed win fraction',17,MUTED)
    s.shift(34)
    s.save(ASSETS / 'calibration.svg')


def build_sports_site(legacy, chase, nfl, soccer):
    build_root_entry()
    calibration_chart(chase)
    # Keep the entire old portfolio available; individual project cards retain old fragment IDs.
    old = (SITE / 'index.html').read_text(encoding='utf-8')
    save('mlc.html','MLC overview',re.search(r'<main id="main">(.*?)</main>',old,re.S).group(1),section='analytics')
    standalone = [
        ('batting', 'tsk-batting.html', 'TSK batting phases', 'Texas Super Kings batting by phase',
         'Where did Texas lose scoring momentum in MLC 2026? Pooled runs per over against all other eligible teams.', '29 eligible matches · Cricsheet ball-by-ball data'),
        ('bowling', 'tsk-bowling.html', 'TSK bowling usage', 'Texas Super Kings bowling workload',
         'Who bowled each phase, and how did they perform? Bowlers are listed alphabetically, with small samples flagged.', '10 TSK bowling innings · Cricsheet ball-by-ball data'),
        ('scouting', 'seattle-scouting.html', 'Seattle Orcas scouting', 'Seattle Orcas: powerplay batting',
         'An independent scouting exercise from a Texas Super Kings perspective. It is not affiliated with or commissioned by either team.', '10 Seattle innings · Cricsheet ball-by-ball data · MLC 2026')]
    for slug, filename, title, heading, lede, meta in standalone:
        article = re.search(rf'<article id="{slug}".*?</article>',old,re.S).group(0)
        # The page head carries the title, question and sample, so the article's own heading block is dropped.
        article = re.sub(r'<div class="project-intro">.*?</span></div>', '', article, count=1, flags=re.S)
        head = intro('', heading, lede, meta)
        save(filename,title,head + '<div class="wrap legacy-project">'+article+'</div>',section='analytics')
    for filename, title in [('method.html','Cricket method & coverage'),('evidence.html','Cricket scorecard verification')]:
        html = (SITE / filename).read_text(encoding='utf-8')
        body = re.search(r'<main id="main">(.*?)</main>',html,re.S).group(1)
        save(filename,title,body,section='analytics')
    # Index pages read each project's headline from its generated page, so they are built last.
    build_chase_page(chase)
    build_nfl_page(nfl)
    build_soccer_page(soccer)
    build_logger_page()
    build_interview_page()
    build_sources()
    from .new_projects_site import build_extensions
    build_extensions()
    build_front_pages(soccer)


def build_front_pages(soccer):
    hero_slug = 'nba-shots'
    hero = project(hero_slug)
    hero_found = headline(hero[3])
    hero_fig = (f'<figure class="hero-figure"><a href="{hero[3]}"><picture><source media="(max-width: 800px)" srcset="assets/nba-shot-profile-mobile.svg">'
                f'<img src="assets/nba-shot-profile.svg" alt="Boston shot-location chart: circle area shows attempts and color compares field-goal accuracy with the rest of the league"></picture></a>'
                f'<figcaption><strong>{escape(hero_found or hero[1])}</strong>{escape(hero[1])}: {escape(META[hero_slug][0])} <a href="{hero[3]}">Read the project</a></figcaption></figure>')
    focus = (
        '<ul class="focus-list">'
        '<li><b>Analytics</b><span>' + ' · '.join(f'<a href="{sport_route(s)}">{l}</a>' for s, l in SPORTS if sport_projects(s)) + '</span></li>'
        '<li><b>Methods</b><span>Ball-by-ball, play-by-play and event data; logistic models with chronological holdouts; reconciliation to published totals.</span></li>'
        '<li><b>Media</b><span><a href="media.html">Off The Pitch Cricket interviews and a sports video shot logger.</a></span></li>'
        '<li><b>Background</b><span>ECE student at UT Austin. Co-founder, Off The Pitch Cricket.</span></li></ul>')
    selected = ('chase', 'nfl-early', 'soccer', 'powerplay')
    home = f'''<section class="home-hero"><div class="wrap hero-layout"><div><p class="eyebrow">Sports analytics · Statistical modeling · Sports media</p><h1>Shreyansh Maheshwari</h1><p class="lede">I turn public sports data into checked, reproducible analysis, and I produce sports media. Each project below states its question, its sample and what the data cannot show.</p>{focus}<div class="actions"><a class="button" href="analytics.html">Sports analytics</a><a class="button outline" href="media.html">Sports media</a></div></div>{hero_fig}</div></section>
<section class="wrap section"><div class="section-heading"><h2>Selected analysis</h2><p><a href="analytics.html">All {len([p for p in PROJECTS if p[4] == 'Analytics'])} analytics projects</a></p></div><div class="entry-list entry-cols">{''.join(entry(s) for s in selected)}</div></section>
<section class="wrap section"><div class="section-heading"><h2>Browse by sport</h2><p>NBA · NFL · Cricket (IPL, International, MLC) · Soccer</p></div>{sport_rows()}</section>
<section class="media-band"><div class="wrap"><div class="section-heading"><h2>Sports media</h2><p><a href="media.html">Media portfolio</a></p></div><div class="band-grid"><div><p class="eyebrow">Off The Pitch Cricket</p><h3><a href="interview.html">In conversation with Aakarshit Gomel</a></h3><p>A published interview. As co-founder I handled episode planning, interview research, question development, video editing and publishing.</p><p class="fine"><a href="{INTERVIEW}" target="_blank" rel="noopener noreferrer">Watch on YouTube</a></p></div><div><p class="eyebrow">Tool</p><h3><a href="logger.html">Sports video shot logger</a></h3><p>A browser tool for timestamping events in local footage and exporting a clip list. Video stays on the visitor’s device.</p><p class="fine"><a href="logger.html">Try the logger</a></p></div></div></div></section>
<section id="about" class="wrap section about-grid"><div><h2>About</h2></div><div><p>I’m an ECE student at UT Austin and co-founder of Off The Pitch Cricket, where I work on episode planning, interview research, question development, video editing and publishing.</p><p>I also capture women’s soccer footage from the sidelines with TSTV Sports. This portfolio keeps that media work beside the analysis and the tools built around it. Engineering work is kept in a separate portfolio.</p>{links([('analytics.html','Sports analytics'),('media.html','Sports media'),('sources.html','Sources & credits')])}</div></section>'''
    save('index.html', 'Sports analytics & sports media', home)
    build_analytics_index()
    build_cricket_index()
    build_media_index()


def build_media_index():
    media = intro('', 'Sports media', 'Published interviews, sideline capture and tools that make useful moments easier to find.')
    media += ('<section class="wrap section"><div class="media-feature"><div class="interview-art"><p class="eyebrow">Off The Pitch Cricket</p><h2>In conversation<br>with Aakarshit Gomel</h2><p>A published interview, from planning to the final edit.</p><a class="button light" href="interview.html">View the work sample</a></div>'
              '<div><p class="eyebrow">Production responsibilities</p><h2>The work behind the conversation</h2><p>As co-founder of Off The Pitch Cricket, I handled episode planning, interview research, question development, video editing and publishing for this interview.</p>'
              + links([(INTERVIEW, 'Watch on YouTube'), ('interview.html', 'Production credits')]) + '</div></div>'
              '<div class="section-heading"><h2>Workflow and field work</h2></div><div class="two-up"><div class="entry-list">' + entry('logger') + '</div>'
              '<article class="text-card"><p class="eyebrow">TSTV Sports · Women’s soccer</p><h3>On the sidelines</h3><p>I capture women’s soccer footage from the sidelines with TSTV Sports. The shot logger is an independent tool for marking useful moments during a game or a footage review.</p><p class="fine">The logger’s sample session is fictional and contains no real match footage.</p></article></div></section>')
    save('media.html', 'Sports Media', media, section='media')


def build_interview_page():
    interview = intro('', 'In conversation<br>with Aakarshit Gomel', 'An Off The Pitch Cricket interview.', 'Co-founder · Planning · Research · Questions · Editing · Publishing')
    interview += f'<section class="wrap section reading"><div class="interview-art"><p class="eyebrow">Off The Pitch Cricket</p><h2>A conversation<br>beyond the scorecard</h2><a class="button light" href="{INTERVIEW}" target="_blank" rel="noopener noreferrer">Watch the interview on YouTube</a></div><h2>My responsibilities</h2><ul class="role-list"><li>Co-founded Off The Pitch Cricket.</li><li>Planned the episode and researched the interview.</li><li>Developed the questions.</li><li>Edited the video and published the episode.</li></ul><h2>Work sample</h2><p><strong>Published title:</strong> Cricket in India vs USA from former Mumbai Cricketer ft. Aakarshit Gomel | Off the Pitch Cricket Ep1. The episode is hosted on the Off The Pitch Cricket YouTube channel; no interview footage is rehosted here.</p>{links([(INTERVIEW,"Published interview"),("media.html","Back to Sports Media"),("logger.html","Try the shot logger")])}</section>'
    save('interview.html', 'Aakarshit Gomel interview', interview, section='media')



def build_chase_page(c):
    result = f'{c["model_brier"]:.4f} vs {c["baseline_brier"]:.4f}'
    body = intro('SPORTS ANALYTICS / CRICKET MODEL','How much of a chase<br>is still in the balance?','An interpretable state-based model, tested on a later IPL season.','Train: 2022–2024 · Holdout: 2025 · Real ball-by-ball data')
    body += f'''<section class="wrap section"><div class="finding"><p class="eyebrow">HELD-OUT RESULT</p><h2>Brier score {c["model_brier"]:.4f} vs {c["baseline_brier"]:.4f} for a constant baseline.</h2><p>The model is a ridge logistic regression on runs needed, legal balls remaining and wickets lost. It is compared with a constant baseline (the training chase-win rate, {c['baseline_probability']:.1%}) on <strong>{c['holdout_matches']} held-out 2025 IPL matches</strong> and {c['holdout_snapshots']:,} nonterminal snapshots. Lower Brier score is better: the model’s is {1-c['model_brier']/c['baseline_brier']:.0%} lower, which is a reduction in squared probability error, not a {1-c['model_brier']/c['baseline_brier']:.0%} gain in accuracy. Match-balanced log loss was {c['model_log_loss']:.4f}, versus {c['baseline_log_loss']:.4f} for the baseline.</p></div>
<div class="demo-panel" id="chase-demo"><div class="demo-header"><div><p class="eyebrow">REAL HELD-OUT MATCH REPLAY</p><h2>Walk through a chase.</h2></div><label>Match<select id="chase-match"><option>Loading matches…</option></select></label></div><p id="chase-outcome" class="fine"></p>
<p class="ichart-help"><strong>How to use:</strong> click or tap a point on the curve (or near it) to jump to that recorded state; hover or keyboard focus only previews. With the chart focused, ←/→ step through recorded states and Home/End jump to the first and last. Play steps through recorded states only; it never starts by itself. Marks are recorded snapshots, with no values between them.</p>
<div class="chase-score"><div><span id="chase-teams">Loading match state…</span><strong id="chase-score">—</strong><span id="chase-state">—</span></div><div class="probability"><strong id="chase-prob">—</strong><span id="chase-prob-label">estimated chase-win chance</span></div></div>
<div class="ichart-toolbar" role="toolbar" aria-label="Replay tools"><button type="button" id="chase-play" aria-pressed="false">Play</button><button type="button" id="chase-reset">Reset to first state</button><span class="spacer"></span><button type="button" id="chase-expand" aria-expanded="false">Larger view</button><button type="button" id="chase-share">Copy link to this view</button></div>
<div id="chase-stage" class="ichart-stage" tabindex="0" role="group" aria-label="Win probability by recorded snapshot. Use left and right arrow keys to move between snapshots, Home and End for the first and last."><div id="chase-plot" class="interactive-chart" role="img" aria-label="Chase win probability over the selected match"></div></div>
<div class="replay-controls"><button id="chase-prev" type="button">Previous state</button><label class="grow">Recorded state<input id="chase-over" type="range" min="0" max="19" value="0"></label><button id="chase-next" type="button">Next state</button></div><p id="chase-live" class="status" aria-live="polite"></p><p class="fine">The curve is a retrospective replay. Outcome is shown for review, never used as a predictor. Final states are known results, not forecasts, and are excluded from scoring. The dashed line is the constant training-set baseline.</p></div>
<div class="two-up"><div><h2>What goes into the model?</h2><p>Only current runs needed, legal balls remaining and wickets lost. A ridge logistic regression turns these into a win probability. Every snapshot of a match stays in the same split; neither team identity nor any later delivery enters the features.</p><p>The constant baseline is the training-set chase-win fraction: {c['baseline_probability']:.1%}. Both training and headline evaluation give each match equal weight, so longer chases do not dominate.</p></div>{ifigure('cal','calibration','Chase model calibration: mean predicted probability against observed win fraction, in five bins','Click or tap a bin to see its bounds, predicted and observed rates, and snapshot and match counts. This is separate from the match replay above.',calibration_marks(c),caption='Snapshot calibration uses five coarse bins. Bin samples overlap by match; these are not independent trials.')}</div>
<details><summary>Scope, coefficients, calibration &amp; limitations</summary><p>Available archive records: {', '.join(f'{k}: {v}' for k,v in c['archive_season_counts'].items())}. These are archive records, not a complete fixture certification. Retain completed full-allocation ordinary chases, including all-outs and early wins. Exclude ties including super-over resolutions, no-results, shortened allocations, revised targets, missing data and unphased penalties. Eligibility rules are applied before the chronological split. No 2025 result was used to select model features, ridge strength or stopping rule.</p><p>logit(p) = {c['coefficients'][0]:.4f} {c['coefficients'][1]:+.4f} × runs-needed/100 {c['coefficients'][2]:+.4f} × balls-remaining/60 {c['coefficients'][3]:+.4f} × wickets-lost/5. Ridge strength 1; intercept unpenalized. Terminal states are excluded from fitting. Predictions cover the start and ends of recorded overs; no within-over delivery forecasts are claimed.</p>{table(c['calibration'], [('low','Bin start'),('high','Bin end'),('snapshots','Snapshots'),('matches','Distinct matches'),('mean_probability','Mean prediction'),('observed_win_fraction','Observed wins')], '2025 holdout calibration',keys=calibration_keys(c))}<p>In the 60–80% bin, the model predicts about {c['calibration'][3]['mean_probability']:.0%} while the observed rate is {c['calibration'][3]['observed_win_fraction']:.0%}. Calibration remains imperfect. Only {c['holdout_matches']} independent held-out matches support this evaluation. Venue, players and tactical matchups are omitted; performance may shift across seasons or competitions.</p></details>
{links([('cricket.html#ipl','More IPL work'),('https://cricsheet.org/','Cricsheet data source')])}</section>'''
    save('chase.html','Cricket chase win probability',body,'chase-view.mjs','analytics')


def build_nfl_page(n):
    short=n['short_yardage'];long=n['seven_plus_yards']
    body=intro('SPORTS ANALYTICS / NFL','Fourth down.<br>What did teams actually do?','Explore observed choices and conversions, with the denominator always in view.','2023–2024 regular seasons · 544 / 544 games · nflverse play-by-play')
    body+=f'''<section class="wrap section"><div class="finding"><p class="eyebrow">A CONCRETE FOOTBALL TAKEAWAY</p><h2>One yard changed the decision.</h2><p>On fourth-and-1, teams went for it on <strong>{short['attempts']} / {short['decisions']}</strong> classified decisions ({short['go_rate']:.1%}) and converted {short['conversions']} / {short['attempts']} attempts ({short['conversion_rate']:.1%}). At seven or more yards, go frequency was {long['go_rate']:.1%} ({long['attempts']} / {long['decisions']}). These are selected situations, not evidence of an optimal policy.</p></div>
<div class="demo-panel"><div class="demo-header"><div><p class="eyebrow">FILTER THE REAL PLAYS</p><h2>Choose a situation.</h2></div><button id="nfl-reset">Reset filters</button></div><div class="filters"><label>Season<select id="nfl-season"><option value="all">2023 &amp; 2024</option><option value="2023">2023</option><option value="2024">2024</option></select></label><label>Yards to go<select id="nfl-distance"><option value="1,99">Any distance</option><option value="1,1">1 yard</option><option value="2,3">2–3 yards</option><option value="4,6">4–6 yards</option><option value="7,10">7–10 yards</option><option value="11,99">11+ yards</option></select></label><label>Field position<select id="nfl-territory"><option value="all">Anywhere</option><option value="own">Own territory (51–100)</option><option value="opponent">Opponent 50–21</option><option value="redzone">Red zone (20 or closer)</option></select></label></div><div class="metric-strip"><div><strong id="nfl-go">—</strong><span>go-for-it frequency</span><small id="nfl-go-n">—</small></div><div><strong id="nfl-convert">—</strong><span>conversion rate among attempts</span><small id="nfl-convert-n">—</small></div><div><strong id="nfl-total">—</strong><span>classified fourth downs</span></div></div><p class="ichart-help"><strong>How to use:</strong> click or tap a decision bar to list its plays below within the current filters; click it again to clear. The headline rates always use every classified decision in the filters, never only the selected bar.</p><div id="nfl-chart" class="decision-bars" role="group" aria-label="Fourth-down decision counts. Select a decision to list its plays."></div><p id="nfl-status" class="status" aria-live="polite"></p><div class="ichart-toolbar" role="toolbar" aria-label="Explorer tools"><button type="button" id="nfl-clear">Clear selection</button><span class="spacer"></span><button type="button" id="nfl-share">Copy link to this view</button></div><details id="nfl-drill"><summary>Inspect plays in this filter</summary><p id="nfl-drill-note" class="fine" aria-live="polite"></p><div class="table-scroll" tabindex="0" data-no-sort><table><caption>Matching NFL fourth downs</caption><thead><tr><th>Game / play</th><th>Situation</th><th>Decision</th><th>Result</th><th>Description</th></tr></thead><tbody id="nfl-plays"></tbody></table></div><div class="pager"><button type="button" id="nfl-prev">Previous 30</button><button type="button" id="nfl-next">Next 30</button></div></details></div>
<div class="two-up"><div><h2>What counts as a decision?</h2><p>Run/pass is a go attempt; punts and field goals are kicks. Passes include sacks and runs include scrambles. Fakes recorded as run/pass count as attempts—even if the description never says “fake.” We verify a Detroit fake punt in the source checks.</p><p>Conversions use nflverse’s fourth_down_converted flag and reconcile to first downs or touchdowns by the offense. Yards gained alone is not sufficient when laterals or fumbles complicate a play.</p></div><div class="caveat"><h2>Selection matters.</h2><p>Coaches choose when to attempt a conversion. Distance, score, clock, team strength and personnel influence that choice. A high observed conversion rate among attempts does not tell us what would have happened on all the kicks, and this explorer does not recommend an optimal decision.</p></div></div>
<details><summary>Coverage, exclusions &amp; published play checks</summary><p>Each season contains 272 distinct regular-season games, 32 teams and 17 games per team. Of {n['raw_regular_fourth_downs']:,} raw regular-season fourth-down rows, {n['decisions']:,} are classified. All penalty-flagged plays are excluded, including declined or offset penalties. Also exclude deleted rows, no-plays, kneels, spikes, aborted plays, missing situations and unresolved conversion/kick flags. This conservative rule changes the population; rates are conditional on eligibility.</p>{table(n['exclusions'], [('season','Season'),('reason','Reason'),('plays','Rows')], 'Exclusion audit')}<p>Three Baltimore–Kansas City plays reconcile to the official opening-week 2024 gamebook: failed 4th-and-3 at 9:45 Q2 (play 1265), Henry’s converted 4th-and-1 at 6:34 Q4 (3584), and Tucker’s field goal at 4:58 Q4 (3684). A fourth check confirms Detroit’s 2023 fake punt (4th-and-2 at its own 17). All {n['verified_plays']} published checks pass. The UI’s 72 filter combinations are checked against Python totals.</p></details>
{links([('https://static.www.nfl.com/image/upload/v1725620489/gamecenter/7d3e8f84-1312-11ef-afd1-646009f18b2e.pdf','Official NFL gamebook'),('https://nflverse.nflverse.com/','nflverse data source')])}</section>'''
    save('nfl.html','NFL fourth-down strategy explorer',body,'nfl-view.mjs','analytics')


def build_soccer_page(s):
    f=s['focus'];op=s['focus_open'];restshare=s['rest_open_cross_shots']/s['rest_open_linked_shots']
    body=intro('SPORTS ANALYTICS / WOMEN’S SOCCER','Where did the<br>chances come from?','Shot locations, creating passes and restart context across the 2023 Women’s World Cup.','64 / 64 matches · 32 teams · 1,635 shots outside penalty shootouts')
    body+=f'''<section class="wrap section"><div class="finding"><p class="eyebrow">SPAIN / A CHANCE-CREATION TENDENCY</p><h2>Crosses supplied {s['focus_open_cross_share']:.1%} of Spain’s linked open-play shots.</h2><p>That is <strong>{op['cross_shots']} / {op['linked_key_pass_shots']}</strong> shots with a linked key pass, versus {restshare:.1%} ({s['rest_open_cross_shots']} / {s['rest_open_linked_shots']}) for the other teams. Spain took {f['shots']} shots across {f['matches']} matches and {f['nominal_minutes']} nominal minutes. Missing key-pass links are not automatically “self-created” chances.</p></div>
<div class="demo-panel"><div class="demo-header"><div><p class="eyebrow">ANNOTATED TEAM SHOT MAPS</p><h2>Compare open play and set pieces.</h2></div><label>Team<select id="soccer-team"><option>Loading teams…</option></select></label></div><p id="soccer-team-summary" class="status" aria-live="polite"></p><div id="soccer-figure"><figure><picture id="soccer-picture"><source id="soccer-mobile" media="(max-width:800px)" srcset="assets/soccer-spain-women-s-mobile.svg"><img id="soccer-map" src="assets/soccer-spain-women-s.svg" alt="Spain’s annotated open-play and set-piece shot maps, attacking right"></picture><figcaption>StatsBomb coordinates, full pitch; attack right. Circle area increases with provider xG and dark outlines mark goals. Maps show non-penalty passages. Set pieces here include possession passages originating in corners, free kicks and throw-ins, not just immediate restart shots.</figcaption></figure></div><img class="sb-logo" src="assets/statsbomb.png" alt="StatsBomb"><div class="table-scroll" tabindex="0"><table><caption id="soccer-caption">Team chance creation by passage type</caption><thead><tr><th>Passage</th><th>Shots</th><th>xG</th><th>xG / shot</th><th>Inside box</th><th>Linked key passes</th><th>Crosses / cut-backs</th></tr></thead><tbody id="soccer-splits"></tbody></table></div></div>
<div class="two-up"><div><h2>Where and how.</h2><p>Spain put {op['inside_box_shots']} / {op['shots']} open-play shots inside the penalty area. The linked-pass split distinguishes crosses, cut-backs and other creating passes. Cut-backs take precedence when both provider flags are present. Shots without a key-pass link stay a separate category.</p><p>Consider video review of Spain’s cross delivery and box occupation. These events show where shots ended and which pass was linked; they do not establish that crossing caused better chances.</p></div><div class="caveat"><h2>A restart passage can be long.</h2><p>The play_pattern field describes the origin of a passage. A shot after several passes can still be tagged “From Throw In.” The set-piece group is therefore broader than direct dead-ball chances. Do not interpret its shot count as the number of rehearsed routines or immediate free-kick attempts.</p></div></div>
<details><summary>All teams, definitions &amp; coverage</summary><p>Open play = Regular Play, From Counter, From Keeper, From Goal Kick or From Kick Off, excluding penalties and direct free kicks/corners. Set piece = From Corner, From Free Kick or From Throw In, plus direct free-kick/corner shot types. Penalties are separate; Other is separate. All normal and extra-time periods (1–4) count; shootout period 5 does not. Goal totals count goals recorded as shots and exclude own-goal events.</p><p>Expected coverage is 64 fixtures according to FIFA; 64 match indexes and event files are available, with 32 teams and 128 team appearances. Nominal minutes are 90 or 120 per team appearance (extra time included; stoppage time excluded). Per-90 values use that exposure, not a raw per-match ranking. Provider xG is used as supplied, not fitted here.</p><p>Every shot reconciles into one of the four categories. There are {s['missing_key_pass_references']} broken key-pass references. One source shot has x=120.5, just outside the nominal pitch: its figure position is clamped to the boundary, but its shot and xG remain in all aggregates. Raw coordinates otherwise remain untouched.</p><div id="soccer-all-table"></div><p>StatsBomb attribution and logo are retained under the Public Data User Agreement. This page presents aggregate results and annotated maps; expected goals are the provider’s estimates.</p></details>
{links([('https://github.com/statsbomb/open-data','StatsBomb Open Data'),('https://inside.fifa.com/womens-football/media-releases/match-schedule-confirmed-for-fifa-womens-world-cup-2023','FIFA fixture count')])}</section>'''
    save('soccer.html','Women’s soccer chance creation',body,'soccer-view.mjs','analytics')


def build_logger_page():
    body=intro('SPORTS MEDIA / WORKING BROWSER TOOL','Log the moment.<br>Find the clip later.','A shot logger for the sideline and the edit. Timestamp an event, add context, and export a useful clip list.','Local video only · Entries saved on this device · Fictional sample session included')
    body+='''<section class="wrap section"><div class="demo-panel logger-panel"><div class="demo-header"><div><p class="eyebrow">SPORTS VIDEO SHOT LOGGER</p><h2>Your footage stays here.</h2></div><button id="sample-session">Load fictional sample session</button></div><p class="privacy-note">No uploads. Selecting a file creates a browser-local video reference. Entries persist in this browser; video content does not. Re-select your video after a reload.</p><div class="logger-layout"><div><label class="file-label">Choose a local video<input id="video-file" type="file" accept="video/*"></label><p id="video-name" class="fine">No video selected. The sample clock works without footage.</p><video id="local-video" controls playsinline hidden></video><div id="sample-player" class="sample-player"><div class="sample-field" aria-hidden="true"><span></span></div><strong>FICTIONAL SAMPLE CLOCK</strong><p>No footage or real match events are represented.</p><label>Sample playback position<input id="sample-clock" type="range" min="0" max="300" step="0.25" value="0"></label><output id="sample-time">00:00:00.000</output></div><p class="fine shortcut-line">Outside form fields: <kbd>S</kbd> shot · <kbd>G</kbd> goal · <kbd>C</kbd> chance · <kbd>K</kbd> save · <kbd>B</kbd> bookmark. Space toggles local video playback.</p></div><form id="log-form"><label>Timestamp<input id="log-time" type="text" required value="00:00:00.000" inputmode="decimal" aria-describedby="time-help"></label><small id="time-help">Seconds, MM:SS, or HH:MM:SS.mmm</small><button id="capture-time" type="button">Use current time</button><label>Event tag<select id="log-tag"><option>Shot</option><option>Goal</option><option>Chance</option><option>Save</option><option>Bookmark</option></select></label><label>Note<textarea id="log-note" rows="4" placeholder="What should the editor look for?"></textarea></label><div class="actions"><button id="save-entry" class="button" type="submit">Add entry</button><button id="cancel-edit" type="button" hidden>Cancel edit</button></div></form></div><div class="demo-header log-header"><p id="entry-count">0 entries</p><div class="actions"><button id="undo-remove" hidden>Undo remove</button><button id="export-log" disabled>Export CSV</button></div></div><p id="logger-status" class="status" role="status" aria-live="polite">Ready. Load a fictional sample or choose a local video.</p><p id="empty-log" class="empty">Your clip list will appear here.</p><div class="table-scroll" tabindex="0"><table><caption>Saved clip entries</caption><thead><tr><th>Timecode</th><th>Tag</th><th>Note</th><th>Source</th><th>Actions</th></tr></thead><tbody id="entry-body"></tbody></table></div></div><details id="csv-preview-panel" hidden><summary>Inspect CSV export</summary><label>CSV content<textarea id="csv-preview" rows="8" readonly></textarea></label><a id="csv-download" class="button" download="sports-shot-log.csv" href="#">Download CSV file</a></details><div class="two-up"><div><h2>Built for the production handoff.</h2><p>After filming, the useful unit is often a moment with context: when it happened, what it was and why it matters. This tool keeps those details together and exports a CSV for the next edit.</p></div><div class="caveat"><h2>Practical limits.</h2><p>This is a browser-local logger, not cloud storage or an editing system. Clearing browser storage removes saved entries; export them when needed. Timecodes follow the selected file, not a synchronized stadium clock. Codec support depends on the browser.</p></div></div>'''
    body+=links([('media.html','Back to Sports Media')])+'</section>'
    save('logger.html','Sports video shot logger',body,'logger.mjs','media')


def build_sources():
    body=intro('SOURCES &amp; CREDITS','Make the work<br>easy to check.','Public sources, explicit attribution and honest production credits.')
    body+='''<section class="wrap section reading"><h2>Cricket</h2><p>Ball-by-ball data: <a href="https://cricsheet.org/">Cricsheet</a>, under <a href="https://opendatacommons.org/licenses/by/1-0/">ODC-By 1.0</a>. The three MLC analyses retain their <a href="evidence.html">independent scorecard verification</a> and <a href="method.html">coverage audit</a>. The IPL replay explains the chronological split, model and exclusions.</p><h2>NFL</h2><p><a href="https://nflverse.nflverse.com/">nflverse</a> play-by-play, 2023 and 2024 regular seasons, retrieved November 28, 2026. Underlying files are covered by <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Four published play checks link to the official NFL gamebook and Detroit Lions recap. This portfolio is independent of the NFL and nflverse.</p><h2>Women’s soccer</h2><img class="sb-logo" src="assets/statsbomb.png" alt="StatsBomb"><p><a href="https://github.com/statsbomb/open-data">StatsBomb Open Data</a>, 2023 Women’s World Cup, competition 72 / season 107. Data and logo credited to StatsBomb. The current <a href="https://github.com/statsbomb/open-data#terms--conditions">Public Data User Agreement</a> governs use; it is not a CC-BY dataset. The website presents aggregate analysis and annotated figures, with credit to StatsBomb.</p><h2>Media &amp; background</h2><p>The <a href="https://www.youtube.com/watch?v=xYkKd8FuZAs">Aakarshit Gomel interview</a> is an Off The Pitch Cricket episode; my role as co-founder covered episode planning, research, question development, video editing and publishing. I also capture women’s soccer footage from the sidelines with TSTV Sports; no TSTV clip is presented as a work sample. The logger’s example events and its test video are explicitly synthetic.</p><p>The interview opens on its original YouTube page. Charts, fonts and demos load locally; the published video remains on YouTube.</p>'''
    body+='''<h2>NBA</h2><p>Boston’s 2023–24 shot records and event clocks originate with NBA Stats and are archived in Vladislav Shufinskiy’s <a href="https://github.com/shufinskiy/nba_data">NBA data archive</a>, distributed under Apache 2.0. Five-player lineup aggregates and inferred event lineups come from <a href="https://github.com/sportsdataverse/hoopR-nba-stats-data">SportsDataverse’s hoopR NBA Stats data</a>, whose data license is <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Original graphics and aggregates credit both archives and describe the filtering, joins and verification. The <a href="nba-shot-profile.html">shot profile</a> reconciles Boston’s published season totals; the <a href="nba-lineups.html">rotation project</a> discloses the unmatched 12-second interval and minute-capture differences.</p><h2>New international cricket and NFL analysis</h2><p>The <a href="powerplay-recovery.html">2024 Women’s T20 World Cup project</a> uses Cricsheet under ODC-By 1.0 and checks the full revised ICC schedule plus the final’s innings progression. The <a href="nfl-early-downs.html">Baltimore early-down project</a> uses the pinned 2024 nflverse release under CC BY 4.0, with four additional official gamebook checks. Source datasets are filtered and transformed into original derived summaries. Every project states coverage, sample sizes and observational limits; no data-provider affiliation is implied.</p>'''
    body+=links([('analytics.html','Sports Analytics'),('media.html','Sports Media')])+'</section>'
    save('sources.html','Sources and credits',body)
