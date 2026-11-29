# Four new portfolio projects

Projects are implemented and verified sequentially. Raw extension inputs are
stored in ignored `data/expansion/raw/`; URLs, SHA-256 hashes and retrieval dates
are pinned in `data/expansion/sources.json`. `python fetch_projects.py` restores
those exact inputs and rejects changed upstream bytes. None enter `_site/`.

## 1. NBA shot profile — verified

Boston Celtics, 2023–24 regular season, selected for complete 82-game coverage.
The source archive has 218,701 unique NBA game/event shots, 30 teams with 82
appearances each and two teams in all 1,230 games. Boston reconciles to independently
published totals: 7,396 FGA, 3,601 FGM, 3,482 3PA and 1,351 3PM. Expected values
and the original published URLs are saved separately from the analysis.

Run `python -m src.nba_shots`. It writes the season summary, zone table and
82-game ledger under `results/sports/`, plus desktop/mobile SVGs. Provider zones
are retained. The comparator excludes Boston. Selection uses attempts/all FGA;
shot-making uses makes/zone attempts and points/attempt. Free throws are outside
the field-goal denominators. Six-foot chart bins retain two/three-point values
separately. Eleven out-of-view Boston attempts stay in every aggregate total.
Location comparisons require 20 team and 50 comparator attempts; zones below
50 Boston attempts are flagged. The scoring-gap decomposition uses rest-of-league
zone values as its reference and is descriptive, not a causal shot-quality model.

Permission/provenance review: the original collector's `shufinskiy/nba_data`
repository distributes its dataset under Apache 2.0. Its pinned license is retained
at `data/expansion/licenses/nba-LICENSE.txt`; the input manifest pins commit
`46488f0f8e1cab58fc1256511ea808166a443a15`. NBA Stats and Vladislav Shufinskiy are
credited on the project page. Publication is limited to original aggregate tables
and graphics, with modification/method notes; no NBA logos or raw shot records
are shipped. The archive license is the documented reuse basis, not a claim of
NBA endorsement or an additional license from the NBA.

Verification: season expectations, per-game/zone/spatial conservation, duplicate
rejection, scoring-gap identity, valid SVGs and an exact raw-input rerun are tested.

## 2. NBA lineup rotations — verified

The official live lineup endpoint timed out, but licensed archived data made the
requested lineup analysis possible, so the Four Factors fallback was not needed.
Boston 2023–24 remains the focus. Run `python -m src.nba_lineups`.

SportsDataverse's hoopR NBA Stats season aggregate and inferred event-lineup
exports are used with NBA Stats event clocks from the independently pinned
Shufinskiy archive. All 82 game IDs match the shot archive. Every retained event
contains five distinct players per side with no cross-team player overlap.
There are 1,909 identical repeated event records; these are explicitly deduplicated.
Conflicting duplicates are rejected. The five leading groups' game counts match
their published aggregates exactly: 37, 32, 20, 32 and 22.

Clock reconstruction covers all 334 regulation/overtime periods. Of 3,966 team
minutes, 3,965.8 are allocated; a missing join at game 0022300659, Q1, event 79
leaves 12 seconds unassigned. No group is imputed. The independently reconstructed
top-five order agrees with the published minute ranking. The season aggregate
contains 75 Boston groups while the event data contains 390, so the aggregate is
not claimed as a complete inventory of every group. Top-five reconstructed times
differ from the published capture by −1.7 to +1.6 minutes; both are displayed,
and quarter timing is explicitly kept separate from the provider's ratings.

The season rates use the original published offensive possessions and ratings.
They describe observed groups; no causal ranking or extra-minute counterfactual
is inferred. Fewer than 100 minutes or 200 offensive possessions triggers a small
sample flag. Unit five has 96 minutes / 188 possessions and is flagged.

Permission/provenance: the hoopR NBA Stats repository explicitly licenses data,
code and documentation under CC BY 4.0. The pinned license and schema are retained
locally and in the source manifest. The project credits SportsDataverse, NBA Stats
and Shufinskiy, links CC BY 4.0, and describes filtering, joins and deduplication.
Only original aggregate charts/tables are published; input captures and interval
ledgers stay outside the website bundle. Reproduction tests independently rebuild
quarter totals from the interval CSV and rerun all raw joins.

## 3. International T20 powerplay recovery — verified

The 2024 Women's T20 World Cup was selected for full 23/23 coverage. The men's
2021 archive was inspected first but contains only 40/45 fixtures; it was not
used for the analysis. The chosen event has 20 numbered group games, four group
appearances for each of ten teams, two semi-finals and a final. The revised ICC
UAE schedule is the independent reference. Warm-ups and qualifiers are excluded.

Run `python -m src.powerplay_recovery`. It uses the shared, tested delivery parser
and selects first innings only. Recorded overs 0–5 are the powerplay; 6–9 are
the next four overs. Team extras count in runs; wides/no-balls do not count as
legal balls; retired hurt is not a wicket. All 23 powerplays have 36 legal balls
and all recovery windows have 24. Incomplete windows are explicitly excluded
without imputing runs or balls (a synthetic early-end test checks this behavior).
Phase sums conserve full-innings runs, wickets and legal balls.

Powerplay-wicket groups 0, 1, 2 and 3+ contain 7, 6, 9 and 1 innings. Means,
medians, ranges and all individual match windows are retained. The 3+ group is
flagged below five observations. Wicketless and two-down groups average 21.3 and
21.4 runs respectively; neither a causal effect nor a general recovery target is
inferred from these unequal, context-dependent samples.

The ICC's final report independently checks New Zealand's 43/1 at six overs,
70/2 at ten and final 158/5: the window contributes 27 runs and one wicket.
Expectations are saved in a separate reference JSON. Tests recompute all groups
from the match ledger and rerun the raw tournament.

Permission/provenance: Cricsheet JSON is ODC-By 1.0 and explicitly permits derived
works with attribution. Original license/notices are retained, the archive is
hash-pinned, and the page credits Cricsheet and links its data terms. Only derived
match summaries, group statistics and original SVGs are published.

## 4. NFL early-down play calling — verified

Run `python -m src.nfl_early_downs`. The existing 2024 nflverse gzip is pinned
by its original SHA-256 in both input manifests. Coverage is 272 regular-season
games, 32 teams and 17 games per team. All game/play IDs are unique. The
first/second-down record count reconciles exactly to retained plays plus exclusions.
All 17 Baltimore games are present. Regulation only is used; overtime, penalties
(including declined/offset), deleted plays, kicks, kneels, spikes, aborted plays,
no-plays and invalid situations are excluded symmetrically for both cohorts.

`qb_dropback` defines pass attempts, sacks and scrambles together. Designed runs
are rushing attempts without that flag; contradictory flags stop verification.
Baltimore retains 806 plays including 33 scrambles and 18 sacks. The pinned
nflreadr dictionary defines these fields. This is provider-coded play intent,
not independent film charting, and scrambles are not moved to designed runs.

Cells cross down (1/2), distance (1–3/4–6/7–10/11+), pre-play offense score
margin (trailing9+/trailing1–8/tied/leading1–8/leading9+) and seven clock groups
(Q1; Q2>2min; Q2<=2min; Q3; Q4>5min; 2<Q4<=5min; Q4<=2min). No post-play
information defines a situation. The comparator excludes Baltimore. Require
20 comparator plays per selection cell and standardize its run rate to
Baltimore's cell counts. 764/806 plays are supported; 42 remain outside support.
395/764 are designed runs (51.7%) versus 46.9% standardized comparator runs.
The page displays support after every filter and flags fewer than 50 team plays.

Yards, EPA and EPA>0 success are descriptive results conditional on the play
actually chosen. Each type's comparator is separately weighted to Baltimore's
valid-outcome cell counts, requiring ten valid comparator outcomes per cell.
Thus the result samples (388 runs, 364 dropbacks at default) differ from the
selection sample. Missing outcomes are excluded, never set to zero. This is
not a causal play-choice comparison: field position, formation, personnel,
opponents and within-band differences remain uncontrolled. No standard errors
or significance claim are presented. The second-and-4–6 subgroup (49/74 runs,
66.2% vs 48.8%) was chosen after inspecting four distance bands and is explicitly
exploratory. It suggests a run-fit film-review priority, not an optimal defense.

Independent expectations in `nfl-early-expected.json` come from the NFL's
September 5 BAL–KC gamebook, pp.8–9: Henry's 15:00 Q1 run, Hill's 13:55 Q1
reception, Jackson's 14:53 Q2 sack and explicit 4:36 Q2 scramble. The sack's
net play yards are not confused with sack loss because the fumble changes the
final spot. These four checks cover distinct classifications, not every play.

Permission/provenance: nflverse data is CC BY 4.0, with the original license
retained in `data/sports/nfl/LICENSE.md`. The page credits nflverse and links
the terms, definitions and official gamebook. Filtering and aggregation changes
are described. Raw plays and analysis CSVs remain outside Pages; the demo gets
only derived cell totals. Python/Node parity tests cover all 720 filter
combinations; ledger, weighting, sparse-support, classification and raw rebuild
tests pass.

## Reproduce all four

`python fetch_projects.py` restores only hash-pinned inputs; changed upstream
bytes stop reproduction. `python analyze_projects.py` runs the four analyses
in order and halts on the first failed verification. Then run `python build_site.py`,
`python build_pages.py` and `python -m unittest discover -s tests -v`.
The Pages workflow builds from included results and does not download raw data.
All source, licenses, detailed ledgers and reproduction instructions stay in
GitHub; the website offers charts, findings, methodology and original-source
citations without project/source/dataset download controls.
