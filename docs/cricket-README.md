> Archived original cricket guide. Run commands from the project root. The full sports rebuild is documented in ../README.md.

# Cricket analytics portfolio

Three reproducible coaching questions from **MLC 2026**, built with readable
Python. Background: UT Austin ECE student and co-founder of Off The Pitch Cricket.

## Open or regenerate

Requires **Python 3.10+**, standard library only. Tested on Windows / Python 3.15.2.
No pip packages, Node, JavaScript or external runtime assets are needed.

Double-click **preview.cmd**, or open PowerShell in this folder and run:

```powershell
python preview.py --open
```

Preview: [http://127.0.0.1:8765/site/](http://127.0.0.1:8765/site/). Keep the terminal
open; Ctrl+C stops it. Use `--port 8766` if needed. The preview creates the downloadable
project ZIP if absent. You can also open `site/index.html` directly offline.
Serve the **project root**, so relative links to source and results work.

To regenerate everything from the included, pinned input:

```powershell
python download_data.py
python run.py
python package_project.py
python -m unittest discover -s tests -v
python preview.py --open
```

The download step reuses the included ZIP without network. If the live archive
changes, it saves a separate file and stops rather than silently changing results.
`run.py` verifies the source hash, checks the independent scorecard before pooled
analysis, reconciles all eligible innings, and rebuilds CSVs, JSON, SVGs and HTML.
Repackage after edits. The downloadable ZIP is `downloads/cricket-analytics-portfolio.zip`.

## Findings

- **Batting:** TSK middle overs **7.02** R/over vs **8.13**, a **−1.11** gap.
  Powerplay +0.19; death +0.26. Ten TSK innings versus 48 other-team innings.
- **Bowling:** AF Milne had the largest opening and closing shares: **26.7%**
  (96/360 balls) and **27.0%** (66/244). Economies **6.12** and **10.64**.
- **Scouting:** Seattle's powerplay team-dot rate **39.72%** vs **42.25%**,
  a **−2.52** percentage-point gap. Six of ten matches were below baseline,
  but individual rates ranged **19.44–63.89%**. Treat this as a modest signal.

## Data, method and evidence

[Cricsheet MLC archive](https://cricsheet.org/downloads/mlc_json.zip), retrieved
**November 28, 2026**. Available records: 2023 (19), 2024 (23), 2025 (33), 2026 (34).
Season 2026 was selected from coverage before computing performance.
[Wisden's fixture list](https://www.wisden.com/cricket-news/mlc-2026-schedule-full-fixtures-list-match-timings-venues-for-major-league-cricket)
reconciles **34/34 total, 30/30 regular**. Exclude four playoffs and rain-shortened
match 1528558, leaving **29 fixtures / 58 innings**. All IDs are in
`results/match_manifest.csv`.

Phases use recorded overs 1–6, 7–15 and 16–20. R/over = 6 × team runs / legal
balls. Wides/no-balls add runs, not legal balls. Completed chases and all-out
innings contribute their actual deliveries. Team/bowler wicket and run accounting,
penalties, super overs and sample composition are explained in
[the method page](../site/method.html).

Independent check: **1528557**, TSK–Seattle, June 18, 2026 local, using
[Cricbuzz](https://www.cricbuzz.com/live-cricket-scorecard/150623/tsk-vs-sor-1st-match-major-league-cricket-2026)
and corroborating [Cricket World](https://www.cricketworld.com/cricket/texas-super-kings-vs-seattle-orcas/match/scorecard/96289).
**38/38 comparisons pass**, including innings, extras, powerplays and bowler figures.
Worked example: Seattle powerplay **57/0**, 39 delivery records, 36 legal balls;
**6 × 57 / 36 = 9.50 R/over**. See [the full calculation](../site/evidence.html#worked-example).

Limits: one match independently checked in depth; all 58 innings also reconcile
internally. Rates are descriptive, without venue/lineup/game-state adjustment.
TSK batted first 7/10 times, versus 22/48 for its benchmark. Death exposure varies
with innings endings; small bowler samples are flagged. See [browser QA](qa.md).

## Layout

```text
data/raw/           Pinned original ZIP, README and ODC-By license
data/reference/     Independent fixture/scorecard expectations and source URLs
data/source_manifest.json  Retrieval date, SHA-256 and selection policies
src/cricket.py      Shared parser, phases and all three metric calculations
src/verification.py Independent gate and innings reconciliation
src/pipeline.py     Coverage, exclusions and CSV/JSON generation
src/charts.py       Desktop/mobile SVG charts
src/presentation.py Generated website and evidence pages
results/            CSVs, normalized delivery ledger and JSON audit outputs
site/               Responsive portfolio and local assets
tests/              Cricket edge cases, evidence and link checks
docs/               Browser QA record
downloads/          Complete portable project ZIP
```

Data attribution: contains information from **Cricsheet**, available under
[ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Original archive notices
are preserved. Tables/charts are derived; no team or publisher endorsement is implied.
