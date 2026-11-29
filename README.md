# Shreyansh Maheshwari — sports portfolio

A dedicated sports portfolio with direct application links:

- Sports Analytics: `site/analytics.html`
- Sports Media: `site/media.html`
- Home: `site/index.html`

Seven projects plus the published Off The Pitch Cricket interview with Aakarshit
Gomel. Engineering work stays separate. No contact or engineering URL is invented.

## Open the finished preview

Double-click **preview.cmd**, or open PowerShell in this folder:

```powershell
python preview.py --open
```

Open [http://127.0.0.1:8765/](http://127.0.0.1:8765/); the root entry opens `./site/`.
Use `--port 8766` if needed; Ctrl+C stops the server. Serve the **project root**,
so links to results/source files work. The interactive demos need HTTP, so use the
preview rather than opening HTML files directly. All runtime assets load locally;
External citations, the published YouTube interview and GitHub ZIP downloads
require internet.

## Publish on GitHub Pages

Push this project to [vansh2008s/sports-portfolio](https://github.com/vansh2008s/sports-portfolio)
on the `main` branch. In the repository's **Settings → Pages**, choose **Deploy
from a branch**, then **main** and **/(root)**.

The published entry is [https://vansh2008s.github.io/sports-portfolio/](https://vansh2008s.github.io/sports-portfolio/).
The root `index.html` opens `./site/`, and `.nojekyll` serves the checked-in files
without Jekyll processing. Keep `site/`, `results/`, `src/` and the other project
folders together at the repository root so existing relative links keep working.

All website ZIP buttons use [GitHub's main-branch source archive](https://github.com/vansh2008s/sports-portfolio/archive/refs/heads/main.zip).
They work after the repository is published, without checking in generated ZIPs.
`/downloads/`, `.tools/` and the local StatsBomb cache remain ignored. GitHub's
archive extracts to `sports-portfolio-main`; `python package_project.py` still
creates the separate portable bundle locally.

## Regenerate and verify

Analysis requirements: **Python 3.10+**, standard library only. Tested with Python
3.15.2 on Windows. **Node 18+** is used only for JavaScript verification; no npm or
pip packages are required to run or regenerate the portfolio analyses.

```powershell
python fetch_sports.py
python run.py
python package_project.py
python -m unittest discover -s tests -v
node tests/test_browser_logic.mjs
python preview.py --open
```

`fetch_sports.py` verifies/reuses the pinned cache. The ZIP includes Cricsheet and
nflverse inputs under their licenses. **StatsBomb raw events are excluded** from
the ZIP and must be downloaded once before regenerating its analysis. Their
commit and original/stored hashes are pinned in `data/sports/sources.json`.
The finished site, maps and aggregate results work without that raw cache.
Changed upstream bytes stop reproduction rather than silently changing results.

`run.py` runs the original MLC verification gate and analyses, then the chase,
NFL and soccer pipelines, charts and website generation. For presentation-only edits, `python build_site.py` uses the included verified
results without downloading raw data. Repackage after edits:
`downloads/sports-portfolio.zip` contains the complete portable site and source.
The old download name remains an alias. Source folder naming is retained for
compatibility; the extracted bundle is named `sports-portfolio`.

## What shipped

- **Three preserved MLC 2026 analyses:** TSK batting, TSK bowling and Seattle
  scouting, now with individual pages. Original charts, CSVs, source and 38-check
  scorecard verification remain. `site/cricket.html` retains the original page;
  the old home fragment IDs still point to their project cards. See
  [the original guide](docs/cricket-README.md) for its worked phase calculation.
- **IPL chase probability:** 215 training matches from 2022–2024; 68 whole-match
  holdouts from 2025 and 1,270 nonterminal snapshots. Match-balanced Brier score
  **0.1482 vs 0.2505** for the constant baseline; log loss **0.4598 vs 0.6941**.
  Includes coefficients, coarse calibration and an interactive real-match replay.
- **NFL fourth downs:** 2023–2024 regular seasons, all **544/544 games**; 7,488
  classified decisions. Fourth-and-1: **591/859** go attempts (68.8%), converting
  **422/591** (71.4%). Filters show separate choice and conversion denominators.
  Four published play checks pass, including a fake punt; all 72 UI filter
  combinations match Python.
- **Women’s soccer:** all **64/64 matches** of WWC 2023, 1,635 non-shootout shots.
  Spain had crosses on **20/54** linked open-play shots (37.0%) versus **94/435**
  (21.6%) for other teams. Annotated maps cover all 32 teams, with open-play,
  set-piece-passage, penalty and Other aggregates and nominal-minute exposure.
- **Shot logger:** local video, timestamp/tag/note editing, keyboard shortcuts,
  browser persistence, CSV preview/download and a fictional sample session.
- **Published media:** the Gomel interview and supplied planning, research,
  questions, editing and publishing credits. YouTube metadata confirms the title
  and Off The Pitch Cricket channel (`data/reference/media.json`).

## Methods and limits

The chase model uses only current runs needed, legal balls remaining and wickets
lost. Ties, shortened/revised targets and no-results are excluded; terminal states
are not fitted/scored. Splits remain chronological and whole-match. Calibration
snapshots are correlated within matches; the model omits player and venue effects.

NFL rates describe selected eligible decisions, not an optimal strategy. Excluding
all penalty flags also removes declined/offset penalties. Conversion flags
reconcile to first downs/offense touchdowns; fakes recorded as run/pass count.

Soccer set-piece passages include throw-in origins and may continue for several
passes. They are broader than direct dead-ball shots. Penalties remain separate;
shootouts and own-goal events are excluded. Per-90 exposure uses 90/120 nominal
minutes, excluding stoppage time. Missing linked passes are not called self-created.
One x=120.5 source coordinate is clamped **only on figures**, retaining its count/xG.

Project pages contain full definitions, limitations, data links and source code.
[QA notes](docs/sports-qa.md) record automated and desktop/mobile browser checks.

## Layout and sources

```text
src/                  Shared cricket parser, analyses and site/chart builders
site/                 Personal home, two landing pages, project/evidence pages
site/assets/          Local CSS, JS, charts and generated demo JSON
results/sports/       New CSV/JSON results, eligibility, coverage and checks
results/              Preserved MLC results and delivery ledger
data/raw/             Preserved MLC ZIP and original license notices
data/sports/          Pinned sources and raw caches
data/sports/soccer-local/  Local-only StatsBomb cache; never packaged
data/reference/       Independent expectations and verified media metadata
examples/             Fictional CSVs and a tiny synthetic QA video
tests/                Python tests and JavaScript/Python parity checks
docs/                 Method decisions, checkpoints, guides and QA records
downloads/            Portable project ZIP
```

Attribution: **Cricsheet**, ODC-By 1.0; **nflverse**, CC BY 4.0; **StatsBomb**,
Public Data User Agreement (not CC-BY). Original notices, StatsBomb logo and the
agreement are included. Aggregate analysis/maps may be shared under the applicable
terms; underlying StatsBomb events stay local. See `site/sources.html` for links.

The optional `examples/make_test_video.py` uses imageio-ffmpeg only to author the
included synthetic test clip. It is not a portfolio runtime dependency. No real
TSTV or interview footage is redistributed.
