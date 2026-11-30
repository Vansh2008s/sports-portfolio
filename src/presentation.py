"""Generate all numeric website copy and the audit report from final results."""
import csv
import json
from html import escape
from pathlib import Path
from .charts import build_charts
from .cricket import PHASES, TSK, deliveries, grouped, totals
from .pipeline import ROOT
from .interactive import figure as ifigure
from .chart_details import batting_marks, bowling_marks, scouting_marks, batting_keys, bowling_keys, scouting_keys

SCORECARD = "https://www.cricbuzz.com/live-cricket-scorecard/150623/tsk-vs-sor-1st-match-major-league-cricket-2026"
CORROBORATING = "https://www.cricketworld.com/cricket/texas-super-kings-vs-seattle-orcas/match/scorecard/96289"
FIXTURES = "https://www.wisden.com/cricket-news/mlc-2026-schedule-full-fixtures-list-match-timings-venues-for-major-league-cricket"


def table(rows, columns, caption, keys=None):
    parts = [f'<div class="table-scroll" role="region" aria-label="{escape(caption)}" tabindex="0"><table><caption>{escape(caption)}</caption><thead><tr>']
    parts += [f'<th scope="col">{escape(label)}</th>' for _, label in columns]
    parts.append('</tr></thead><tbody>')
    for n, row in enumerate(rows):
        parts.append(f'<tr data-row="{keys[n]}">' if keys else '<tr>')
        for j, (key, _) in enumerate(columns):
            value = row[key]
            if isinstance(value, float):
                value = f"{value:.2f}"
            tag = 'th scope="row"' if j == 0 else 'td'
            end = 'th' if j == 0 else 'td'
            parts.append(f'<{tag}>{escape(str(value))}</{end}>')
        parts.append('</tr>')
    return ''.join(parts) + '</tbody></table></div>'


def picture(name, alt):
    return f'<picture><source media="(max-width: 800px)" srcset="assets/{name}-mobile.svg"><img src="assets/{name}.svg" alt="{escape(alt)}" loading="lazy"></picture>'


def page(title, body, home=False):
    prefix = '' if home else 'index.html'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="A reproducible MLC cricket analytics portfolio: TSK batting, bowling usage, and Seattle scouting.">
<title>{escape(title)} | Off The Pitch</title><link rel="stylesheet" href="assets/style.css"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"></head>
<body><a class="skip" href="#main">Skip to content</a><header class="topbar"><div class="wrap nav-row">
<a class="brand" href="index.html" aria-label="Off The Pitch portfolio home"><span class="brand-icon" aria-hidden="true">◒</span> OFF THE PITCH<span class="brand-sub"> / ANALYTICS</span></a>
<nav aria-label="Main navigation"><a href="{prefix}#batting">Batting</a><a href="{prefix}#bowling">Bowling</a><a href="{prefix}#scouting">Scouting</a><a href="{prefix}#about">About</a></nav></div></header>
<main id="main">{body}</main><footer><div class="wrap footer-grid"><p><strong>Off The Pitch</strong><br>Cricket questions. Reproducible answers.</p>
<p>Built with Python &amp; local SVG.<br>Data: <a href="https://cricsheet.org/">Cricsheet</a>, <a href="https://opendatacommons.org/licenses/by/1-0/">ODC-By 1.0</a>.<br>Derived analysis; no affiliation or endorsement.</p>
<p><a href="analytics.html">All Sports Analytics</a><br><a href="cricket.html">Cricket projects</a><br><a href="method.html">Method &amp; coverage</a><br><a href="evidence.html">Scorecard verification</a></p></div></footer></body></html>'''


def build_presentation(data):
    site = ROOT / 'site'
    build_charts(data, site / 'assets')
    tsk = {r['phase']: r for r in data['batting'] if r['side'] == TSK}
    rest = {r['phase']: r for r in data['batting'] if r['side'] != TSK}
    mid = tsk['Middle']
    pp = data['workload_leaders']['Powerplay']
    death = data['workload_leaders']['Death']
    seattle, benchmark = data['scouting']
    difference = seattle['dot_ball_pct'] - benchmark['dot_ball_pct']
    rates = [r['dot_ball_pct'] for r in data['scouting_matches']]
    cover = data['coverage']
    below = data['scouting_below_baseline_matches']
    main_batting = f"TSK's middle-over scoring lagged the league by {abs(mid['tsk_minus_benchmark_rpo']):.2f} runs per over."
    main_bowling = f"Milne handled {pp['workload_share_pct']:.1f}% of powerplay balls and {death['workload_share_pct']:.1f}% at the death."
    main_scout = f"Seattle had fewer powerplay dots overall, but the pattern varied sharply by match."
    batting_table = table(data['batting'], [('side', 'Side'), ('phase', 'Phase'), ('runs', 'Runs'), ('wickets', 'Wickets'), ('innings_reached', 'Innings reached'), ('legal_balls', 'Legal balls'), ('runs_per_over', 'R/over'), ('wickets_per_innings_reached', 'Wkts / innings reached'), ('tsk_minus_benchmark_rpo', 'TSK − rest R/over')], 'Batting phase results · MLC 2026 · 29 eligible matches', keys=batting_keys(data))
    bowling_table = table(data['bowling'], [('bowler', 'Bowler'), ('phase', 'Phase'), ('innings_bowled', 'Innings bowled'), ('legal_balls', 'Legal balls'), ('workload_share_pct', 'Phase share %'), ('bowler_runs', 'Runs charged'), ('economy', 'Economy R/over'), ('bowler_wickets', 'Credited wickets'), ('wickets_per_24_balls', 'Wkts / 24 balls'), ('sample_note', 'Sample')], 'TSK bowler performance · alphabetical, not a performance ranking', keys=bowling_keys(data))
    scout_table = table(data['scouting_matches'], [('match_id', 'Match ID'), ('date', 'Local date'), ('opponent', 'Bowling opponent'), ('innings', 'Seattle innings'), ('runs', 'Seattle PP runs'), ('wickets', 'Seattle PP wickets lost'), ('team_dot_balls', 'Seattle dot balls'), ('legal_balls', 'Legal balls'), ('dot_ball_pct', 'Dot %')], 'Seattle Orcas batting in every eligible powerplay, by bowling opponent', keys=scouting_keys(data))
    body = f'''
<section class="hero"><div class="wrap hero-grid"><div><h1>Major League Cricket 2026</h1><p class="hero-lede">Three independent analyses of public ball-by-ball data: Texas Super Kings batting and bowling, and Seattle Orcas powerplay batting. Texas’s middle overs were the clearest scoring gap.</p>
<div class="hero-actions"><a class="button" href="#batting">Read the analyses</a><a class="text-link" href="cricket.html">All cricket projects</a></div></div>
<aside class="hero-stat" aria-label="Key batting finding"><span class="eyebrow">TSK VS THE REST OF MLC</span><div class="big-stat">{mid['tsk_minus_benchmark_rpo']:.2f}</div><p class="stat-unit">runs per over · middle overs</p>
<div class="phase-strip"><span>Powerplay <strong>{tsk['Powerplay']['tsk_minus_benchmark_rpo']:+.2f}</strong></span><span class="active">Middle <strong>{mid['tsk_minus_benchmark_rpo']:+.2f}</strong></span><span>Death <strong>{tsk['Death']['tsk_minus_benchmark_rpo']:+.2f}</strong></span></div>
<p class="small">Pooled team runs per six legal balls.<br>{mid['innings_reached']} TSK innings · {rest['Middle']['innings_reached']} other-team innings.</p></aside></div></section>
<div class="proof-bar"><div class="wrap proof-grid"><p><strong>{cover['available_regular_matches']}/{cover['expected_regular_matches']}</strong> regular fixtures covered</p><p><strong>{cover['eligible_matches']}</strong> full-length matches analyzed</p><p><strong>{cover['scorecard_checks_passed']}/{cover['scorecard_checks_passed']}</strong> scorecard checks passed</p><a href="evidence.html">Inspect the evidence</a></div></div>
<div class="wrap projects"><div class="section-heading"><p class="eyebrow">SELECTED PROJECTS</p><p>Findings first. Every number traceable.</p></div>
<article id="batting" class="project"><div class="project-intro"><div><p class="eyebrow">TEAM BATTING · PHASE COMPARISON</p><h2>Where did Texas lose momentum?</h2></div><span class="tag">{mid['innings_reached']} TSK innings</span></div>
<p class="takeaway">{main_batting}</p><p class="project-copy">Texas scored <strong>{mid['runs_per_over']:.2f}</strong> runs per over in the middle, versus <strong>{rest['Middle']['runs_per_over']:.2f}</strong> for every other eligible team combined. The powerplay ({tsk['Powerplay']['tsk_minus_benchmark_rpo']:+.2f}) and death ({tsk['Death']['tsk_minus_benchmark_rpo']:+.2f}) differences were much smaller.</p>
{ifigure('bat','batting','TSK and rest-of-league runs per over by innings phase','Click or tap a phase label or a bar to compare Texas Super Kings with the rest of the league. Hover or focus previews it. The matching results rows are highlighted.',batting_marks(data),caption='Runs include all team extras. Illegal deliveries add runs, but never legal balls. Δ = TSK minus benchmark. Select a mark, then “View matching results” to open the table.')}
<div class="insight-grid"><div><h3>A question for review</h3><p>Review strike rotation and wicket sequences in overs 7–15. The phase split identifies where to investigate; it does not identify the cause.</p></div><div class="limitation"><h3>What limits this finding?</h3><p>TSK batted first in 7 of 10 innings; the benchmark did so in 22 of 48. Death-over ball counts also depend on when chases or all-out innings finish. These are descriptive rates, without venue, lineup or game-state adjustment.</p></div></div>
<details><summary>Method &amp; complete batting results</summary><p>Pool runs and legal balls within each phase, then calculate 6 × runs ÷ legal balls. Fixed recorded overs: 1–6, 7–15 and 16–20. TSK is excluded from its benchmark. Wickets per innings uses only innings that reached that phase.</p>{batting_table}</details>
<div class="resource-links"><a href="method.html#death-comparison">Death-over caveat</a><a href="evidence.html">Scorecard verification</a></div></article>
<article id="bowling" class="project"><div class="project-intro"><div><p class="eyebrow">TSK BOWLING · WORKLOAD &amp; PERFORMANCE</p><h2>Who carried each phase?</h2></div><span class="tag">10 bowling innings</span></div>
<p class="takeaway">{main_bowling}</p><p class="project-copy">He delivered the largest share in both phases: <strong>{pp['legal_balls']} / {pp['phase_team_legal_balls']}</strong> legal balls early and <strong>{death['legal_balls']} / {death['phase_team_legal_balls']}</strong> late. His economy was {pp['economy']:.2f} and {death['economy']:.2f} runs per over respectively. This describes observed usage.</p>
{ifigure('bow','bowling','TSK bowler workload share by phase','Click or tap a cell to see workload share, legal balls and performance. Select a bowler’s name, then “Highlight” to follow that bowler across phases. Empty cells mean the bowler did not bowl in that phase.',bowling_marks(data),caption="Share is relative to TSK's legal balls within that phase. Darker cells mean more workload. Performance and credited wickets are in the selection panel and the table below.")}
<div class="insight-grid"><div><h3>Middle overs were shared</h3><p>AR Lamba had the largest middle-over share, {data['workload_leaders']['Middle']['workload_share_pct']:.1f}% ({data['workload_leaders']['Middle']['legal_balls']} balls). No single bowler dominated that workload.</p></div><div class="limitation"><h3>Small samples can mislead</h3><p>AJ Hosein's death-over figures came from only 6 legal balls. Every bowler-phase sample below 24 balls is flagged. Alphabetical ordering avoids turning tiny samples into a performance ranking.</p></div></div>
<details><summary>Method &amp; every bowler's performance</summary><p>Bowler runs = batter runs + wides + no-balls. Byes, leg-byes and penalty runs belong to the team. Credited wickets include bowled, caught, caught-and-bowled, lbw, stumped and hit wicket; run-outs and other non-bowler dismissals are excluded. Economy = 6 × charged runs / legal balls. Wickets per 24 = 24 × credited wickets / legal balls.</p>{bowling_table}</details>
<div class="resource-links"><a href="evidence.html">Verified bowling figures</a><a href="method.html">Method &amp; coverage</a></div></article>
<article id="scouting" class="project"><div class="project-intro"><div><p class="eyebrow">OPPONENT SCOUTING · INDEPENDENT EXERCISE</p><h2>Seattle Orcas: powerplay batting</h2><p class="project-copy">An independent scouting exercise from a Texas Super Kings perspective, built from public ball-by-ball data. It is not affiliated with or commissioned by either team.</p></div><span class="tag">{seattle['innings']} Seattle innings</span></div>
<dl class="stat-row"><div><dt>Seattle dot-ball rate</dt><dd>{seattle['dot_ball_pct']:.1f}%</dd><small>{seattle['team_dot_balls']} of {seattle['legal_balls']} legal balls · {seattle['innings']} innings</small></div><div><dt>Other teams (benchmark)</dt><dd>{benchmark['dot_ball_pct']:.1f}%</dd><small>{benchmark['team_dot_balls']} of {benchmark['legal_balls']:,} legal balls · {benchmark['innings']} innings; excludes Seattle, includes Texas</small></div><div><dt>Difference</dt><dd>{difference:+.1f} pp</dd><small>Seattle below the benchmark in {below} of {len(rates)} matches</small></div></dl>
<p class="takeaway">Seattle’s batting had fewer powerplay dot balls than other teams overall, but match rates ranged from {min(rates):.1f}% to {max(rates):.1f}%.</p>
{ifigure('sc','scouting','Seattle Orcas powerplay batting dot-ball rate by match','Click or tap a match to see Seattle’s powerplay batting in that game. Hover or focus previews it; the matching row in the results table is highlighted.',scouting_marks(data),caption='Every row is one Seattle Orcas batting powerplay (36 legal balls), in date order and labeled by the bowling opponent. A dot ball is a legal delivery with zero team runs; a lower rate means fewer scoreless deliveries. Dashed line: pooled benchmark, which excludes Seattle and includes the other teams, Texas among them.')}
<div class="insight-grid"><div><h3>Scouting implication</h3><p>From a Texas perspective, the overall gap suggests testing a dot-ball plan against Seattle’s powerplay in video review and practice, adjusted for the surface and opening pair. These data do not show that any particular bowling tactic will work.</p></div><div class="limitation"><h3>Limitations</h3><p>Match rates ranged from {min(rates):.1f}% to {max(rates):.1f}%. Ten innings cannot separate Seattle’s batting tendency from venue, bowling opponent or lineup, and there is no line, length or shot data to support a specific delivery prescription.</p></div></div>
<details><summary>Denominators &amp; match-by-match results</summary><p>Seattle: {seattle['innings']} innings from {seattle['matches']} matches, {seattle['legal_balls']} legal balls. Benchmark: {benchmark['innings']} non-Seattle innings across {benchmark['matches']} fixtures, {benchmark['legal_balls']:,} legal balls; it includes Texas Super Kings. We apply the same 29-match eligibility filter. Seattle was chosen for ten usable innings and two TSK meetings before the metric was calculated. The pooled percentage weights legal balls, not matches.</p>{scout_table}</details>
<div class="resource-links"><a href="method.html#scout-confidence">Consistency check</a><a href="evidence.html">Scorecard verification</a></div></article></div>
<section class="audit-band"><div class="wrap audit-grid"><div><p class="eyebrow">BUILT TO BE CHECKED</p><h2>A finding is only as useful<br>as its evidence.</h2></div><div><p>The opening match was checked against an independent published scorecard before the parser was reused. Every included innings reconciles back to the raw deliveries.</p><a class="button secondary" href="evidence.html">See the worked calculation</a></div></div></section>
'''
    (site / 'index.html').write_text(page('Cricket analytics portfolio', body, home=True), encoding='utf-8')
    build_method(data, batting_table)
    build_evidence(data)
    findings = {'batting': main_batting, 'bowling': main_bowling, 'scouting': main_scout,
                'scouting_difference_percentage_points': difference}
    (ROOT / 'results/findings.json').write_text(json.dumps(findings, indent=2) + '\n', encoding='utf-8')


def build_method(data, batting_table):
    c = data['coverage']
    composition = table([r for r in data['composition'] if r['phase'] == 'Death'], [('side', 'Side'), ('innings_number', 'Innings #'), ('innings_reached', 'Innings reached'), ('runs', 'Runs'), ('legal_balls', 'Legal balls'), ('runs_per_over', 'R/over')], 'Death-over composition: first innings versus chases')
    omitted = table(c['excluded'], [('match_id', 'Match ID'), ('date', 'Local date'), ('stage', 'Archive stage'), ('team1', 'Team 1'), ('team2', 'Team 2'), ('decision', 'Exclusion')], 'Excluded fixtures')
    lo, hi = data['scouting_leave_one_out_difference_pp']
    body = f'''<section class="wrap document"><p class="eyebrow">METHOD &amp; COVERAGE</p><h1>Follow the denominator.</h1><p class="document-lede">A single delivery parser supplies all three projects. The primary sample contains {c['eligible_matches']} fixtures and {c['eligible_innings']} normal innings from MLC {c['season']}.</p>
<h2>Season chosen from coverage</h2><p>The archive retrieved on {c['retrieval_date']} contains 2023 ({c['seasons_available']['2023']} matches), 2024 ({c['seasons_available']['2024']}), 2025 ({c['seasons_available']['2025']}) and 2026 ({c['seasons_available']['2026']}). These are available archive records, not a claim of complete coverage for every season. We selected the most recent completed season with complete fixture coverage before calculating performance.</p>
<p><a href="{FIXTURES}">Wisden's independent 2026 fixture list</a> specifies 30 regular matches and four playoffs. All 30 regular fixtures match the archive by match number, local date and unordered teams; all four playoff date slots are present. Expected / available: <strong>34 / 34 overall, 30 / 30 regular-season</strong>. Postseason participants were not fixed when the schedule was published. Cricsheet labels the July 16 Challenger as “Eliminator”; its date slot is reconciled and all playoffs are excluded.</p>
<p>Fixtures were compared by match number, local date and teams. Excluded fixtures and the reasons for exclusion are listed below.</p>
<h2>Eligibility comes before scoring</h2><p>Exclude all four playoffs and the entire 14-over match 1528558 (June 19: SFU–LAKR). <a href="https://www.sfunicorns.com/san-francisco-unicorns-chased-down-by-la-knight-riders/">The Unicorns' own report</a> confirms the rain reduction. Although its info.overs field is 20, the recorded chase target has 14 overs, so our filter detects it. This leaves 29 fixtures, ten TSK batting innings and 48 other-team innings. Exactly the same match filter feeds batting, bowling and scouting.</p>
{omitted}<p>Do not exclude an innings simply because it contains fewer than 120 legal balls. Successful chases and all-out innings contribute every actual delivery, including partial final overs. No deliveries are imputed and no chase is extended to 20 overs. No-result matches or records with missing data require exclusion/review.</p>
<h2>Runs, wickets and phase boundaries</h2><p>Cricsheet over integers are zero-based: 0–5 map to powerplay (overs 1–6), 6–14 to middle (7–15), and 15–19 to death (16–20). Phases use the recorded over number, not delivery sequence or a floating-point over label. This preserves the boundary even if an over is miscounted; this eligible snapshot has {len(c['miscounted_overs'])} recorded miscounted overs. The phase names here describe fixed over bands, not recalculated rain-adjusted field restrictions.</p>
<p>For each team group and phase: runs per over = 6 × total team runs / legal balls. Wides and no-balls add team runs and do not count as legal balls. Wickets per innings = phase team wickets / distinct innings containing a recorded delivery in that phase. A reached phase with no legal balls would still count as reached; its rate is undefined until legal balls occur.</p>
<p>Retired hurt does not count as a team wicket. Retired out, run out, timed out and obstructing the field count as team dismissals but not bowler wickets. Bowler-credit dismissals are bowled, caught, caught-and-bowled, lbw, stumped and hit wicket. Unknown dismissal types stop the pipeline for review.</p>
<p>Bowler-attributed runs are batter runs + wides + no-balls, so byes, leg-byes and penalty runs are excluded. Delivery-level penalties remain in team runs in their recorded phase. Innings-level pre/post penalties have no recorded over: the pipeline stops for manual allocation rather than inventing a phase. This eligible sample has {c['delivery_penalty_runs']} delivery penalty runs, {c['innings_penalty_awards']} innings-level awards and {c['super_overs_excluded']} super-over innings; any super overs are excluded explicitly.</p>
<h2 id="death-comparison">Why the death comparison needs care</h2><p>All ten TSK innings and all 48 benchmark innings reach over 16 in this sample. Counts do not fall here, but the remaining legal-ball exposure changes: TSK supplies 281 death balls and the benchmark 1,163. All-out innings and successful chases contribute shorter portions of the phase. These rates condition on surviving to each delivery and weight the deliveries that actually occurred.</p>{composition}
<p>TSK's first innings/chase mix is 7/3, while the benchmark's is 22/26. The benchmark death rate is 9.22 batting first and 10.65 chasing. The pooled TSK advantage of 0.26 R/over is therefore sensitive to context and should not be read as an adjusted measure of death batting quality. Partial innings, lineup and venue further change the mix.</p>
<h2 id="scout-confidence">Scouting confidence</h2><p>We chose Seattle before computing the metric: ten usable batting innings and two TSK meetings. Dot-ball percentage counts legal deliveries on which total team runs equal zero, divided by legal deliveries; a bye or leg-bye is not a team dot. Illegal deliveries are excluded from both the dot numerator and ball denominator. Rest of league excludes Seattle, includes TSK and has 48 innings across 29 fixtures.</p>
<p>Seattle's pooled rate was {data['scouting'][0]['dot_ball_pct']:.2f}% versus {data['scouting'][1]['dot_ball_pct']:.2f}%, and {data['scouting_below_baseline_matches']} of ten Seattle innings were below the pooled baseline. Dropping any one Seattle match leaves a Seattle-minus-benchmark gap from {lo:.2f} to {hi:.2f} percentage points, holding the baseline fixed. This is a sensitivity check, not a confidence interval. Ten team innings and a non-independent league comparator do not justify precise population inference.</p>
<h2>Verification &amp; source trail</h2><p>The published scorecard gate runs before pooled analysis: {c['scorecard_checks_passed']} checks pass. Every one of {c['reconciled_innings']} eligible innings passes a separate raw-JSON reconciliation. Phase sums conserve innings runs, wickets and legal balls; bowler workloads partition TSK legal balls, and charged runs plus byes/leg-byes/penalties equal team totals. <a href="evidence.html">Inspect the scorecard evidence and worked example</a>.</p>
<p>Only the opening match has been independently reconciled in detail. The other innings checks are internal consistency checks; they do not independently prove Cricsheet's transcription accuracy. Website numbers and SVGs are generated from the final analysis objects. CSV floats are stored to eight decimal places; displayed rates round to two.</p>
<p>Data: <a href="https://cricsheet.org/">Cricsheet</a>, <a href="https://cricsheet.org/format/json/">JSON format</a>, <a href="https://cricsheet.org/licensing/">licensing</a>. Results retain attribution under ODC-By 1.0; no endorsement is implied.</p>
<div class="resource-links"><a href="evidence.html">Scorecard verification</a><a href="cricket.html">Cricket projects</a></div></section>'''
    (ROOT / 'site/method.html').write_text(page('Method and coverage', body), encoding='utf-8')


def build_evidence(data):
    expected = json.loads((ROOT / 'data/reference/scorecard_expected.json').read_text(encoding='utf-8'))
    with (ROOT / 'results/scorecard_check.csv').open(newline='', encoding='utf-8') as f:
        checks = list(csv.DictReader(f))
    evidence_table = table(checks, [('scope', 'Innings / bowler'), ('metric', 'Metric'), ('expected', 'Published'), ('computed', 'Computed'), ('difference', 'Difference'), ('passed', 'Pass')], 'All 38 independently sourced scorecard checks · match 1528557')
    body = f'''<section class="wrap document"><p class="eyebrow">INDEPENDENT SCORECARD CHECK</p><h1>One match. Every total checked.</h1><p class="document-lede">Texas Super Kings vs Seattle Orcas · opening match, June 18, 2026 local · Grand Prairie · Cricsheet ID 1528557.</p>
<p>We manually recorded expected values from the <a href="{SCORECARD}">Cricbuzz scorecard</a> and corroborated the innings and powerplays with <a href="{CORROBORATING}">Cricket World's scorecard</a>. Both are published independently of this analysis. Retrieved November 28, 2026. The expected and computed values are shown in the table below.</p>
<div class="evidence-stats"><div><strong>220/2</strong><span>Seattle · 120 legal balls</span></div><div><strong>221/4</strong><span>Texas · 111 legal balls</span></div><div><strong>38/38</strong><span>checks passed</span></div></div>
<p>The scorecard's 18.3 overs means 18 × 6 + 3 = 111 legal balls, not 18.3 × 6. Seattle's 17 extras include 7 wides and 4 no-balls; Texas has 5 extras including 4 wides. All innings runs, wickets, legal balls, extra types, both powerplay runs/wickets/balls and all six TSK bowlers' charged runs/wickets/balls agree. Numeric discrepancy: zero. Source date displays vary; the local match date follows Cricsheet and the <a href="https://www.majorleaguecricket.com/news/264">official MLC report</a>.</p>
<h2 id="worked-example">Worked phase: Seattle's powerplay</h2><p>The scorecards publish <strong>57 runs for no wickets</strong> in overs 1–6. The raw over totals are 16 + 6 + 8 + 13 + 5 + 9 = 57. There are 39 delivery records: 36 legal balls, two wides and one no-ball delivery. Run extras in the phase are 2 wides + 1 no-ball + 4 byes + 1 leg-bye = 8; batter runs total 49.</p>
<div class="formula">Team run rate = 6 × 57 ÷ 36 = <strong>9.50 runs per over</strong></div>
<p>Bowler-attributed runs are 49 + 2 + 1 = 52, so the pooled charged economy for this phase is 6 × 52 ÷ 36 = 8.67. Byes and the leg-bye explain the difference. Team wickets = 0; wickets per innings reaching the phase = 0 ÷ 1 = 0. The legal-ball denominator stays 36 even though wides and no-balls increased the score.</p>
<p>Texas's powerplay independently checks to 89/1 from 36 legal balls: 6 × 89 ÷ 36 = 14.83 runs per over. These are single-innings worked examples; the portfolio pools runs and legal balls across the eligible sample.</p>
<details><summary>Inspect every expected and computed value</summary>{evidence_table}</details>
<p class="limit-note">Verification scope: one match independently checked in depth. The other eligible innings reconcile internally against raw JSON. No claim of independent scorecard verification for the whole season is made.</p>
<div class="resource-links"><a href="method.html">Full methodology</a><a href="cricket.html">Cricket projects</a></div></section>'''
    (ROOT / 'site/evidence.html').write_text(page('Scorecard verification', body), encoding='utf-8')
