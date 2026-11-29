# Shreyansh Maheshwari — sports portfolio

A dedicated sports portfolio with direct application links:

- Sports Analytics: `site/analytics.html`
- NBA: `site/nba.html`
- Cricket (IPL, International and MLC): `site/cricket.html`
- NFL: `site/nfl-analytics.html`
- Sports Media: `site/media.html`
- Home: `site/index.html`

Eleven projects plus the published Off The Pitch Cricket interview with Aakarshit
Gomel. Engineering work stays separate. No contact or engineering URL is invented.

## Open the finished preview

Double-click **preview.cmd**, or open PowerShell in this folder:

```powershell
python preview.py --open
```

Open [http://127.0.0.1:8765/sports-portfolio/](http://127.0.0.1:8765/sports-portfolio/).
Use `--port 8766` if needed; Ctrl+C stops the server. The preview regenerates the
pages and builds `_site/`, then serves **only that deployment bundle**, using the
same `/sports-portfolio/` URL prefix as GitHub Pages. Its root entry opens `./site/`.
The interactive demos need HTTP, so use the preview rather than opening HTML
files directly. Runtime assets load locally; external citations and the published
YouTube interview require internet.

## Publish on GitHub Pages

The previous Pages setup published `main` from `/(root)`. The new
[Pages workflow](.github/workflows/pages.yml) builds the website from the included
verified results, runs the tests and uploads **only `_site/`** as its Pages artifact.
Pull requests build and test; pushes to `main` and manual runs on `main` also deploy.

**One-time setting change:** after pushing the workflow to
[vansh2008s/sports-portfolio](https://github.com/vansh2008s/sports-portfolio), open
**Settings → Pages → Build and deployment → Source** and change **Deploy from a
branch** to **GitHub Actions**. Then run **Publish portfolio to GitHub Pages** from
the Actions tab on `main` (or push the next commit). Do not select a branch folder
for this deployment. See [GitHub's publishing-source instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site#publishing-with-a-custom-github-actions-workflow).

The published entry is [https://vansh2008s.github.io/sports-portfolio/](https://vansh2008s.github.io/sports-portfolio/).
The bundle retains the root `index.html`, `.nojekyll` and the `site/` path, so
existing project URLs keep working. `cricket.html` is now the cricket index;
its old batting, bowling, scouting and about fragments remain. The combined MLC
analysis also remains available at `site/mlc.html`.

`build_pages.py` copies HTML, CSS, browser JavaScript, charts, images and the four
approved interactive JSON datasets. It validates page links and rejects source,
build-file and dataset download anchors. Python, raw data, result CSVs, tests,
guides, project ZIPs and Git metadata remain outside the artifact. Code and build
instructions remain in this repository. The shot logger still exports the
visitor's own clip list; project and dataset download buttons are removed.

`/_site/`, `/downloads/`, `.tools/` and the local StatsBomb cache are ignored.
`python package_project.py` remains an optional local development bundle tool;
it is not used by Pages or the public preview.

## Adding completed work

`src/sports_site.py` defines the completed projects and their sport/competition
groups. The analytics index features completed NBA, Cricket and NFL work in that
order, omitting empty sports. Women's soccer remains directly accessible from
the index. Cricket groups are IPL, International and MLC; empty competitions are
also omitted. NBA now has shot-profile and rotation projects. International
cricket contains the verified 2024 Women's T20 World Cup recovery project.
Sports Media stays on its own page. Existing project URLs are preserved.

## Regenerate and verify

The four new projects can be reproduced independently, in the requested order:

```powershell
python fetch_projects.py
python analyze_projects.py
python build_site.py
python build_pages.py
python -m unittest discover -s tests -v
```

The new input manifest pins hashes and source URLs. Raw extension caches are
ignored and excluded from Pages. Analysis uses only Python's standard library;
the finished site rebuilds from committed derived results without raw inputs.
See [extension methods and rights](docs/expansion-methods.md) for sources,
independent checks, sample definitions and limitations for each project.

Analysis requirements: **Python 3.10+**, standard library only. Tested with Python
3.15.2 on Windows. **Node 18+** is used only for JavaScript verification; no npm or
pip packages are required to run or regenerate the portfolio analyses.

```powershell
python fetch_sports.py
python run.py
python build_pages.py
python -m unittest discover -s tests -v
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
results without downloading raw data. Follow it with `python build_pages.py` to
refresh the deployment artifact. The Pages workflow uses these two commands;
it never downloads or regenerates raw sports data. The test suite includes Node
parity checks and exercises the actual bundle under `/sports-portfolio/`,
including 404 checks for former source, dataset and ZIP URLs.

## What shipped

- **NBA shot profile:** Boston, 2023–24; 82/82 games and 7,396 attempts.
  Threes were 47.1% of its shots versus 39.2% for the other 29 teams. The shot
  chart encodes attempt counts separately from accuracy; zone tables retain
  small-sample flags and the complete season totals.
- **NBA rotations:** Boston's five most-used five-player groups, verified
  against all 82 games and 3,966 team minutes. The leading group played 623
  published minutes with a +11.0 net rating. Independent clock reconstruction
  leaves one unmatched 12-second interval unassigned; both minute estimates
  are shown. Small samples and observational limits are explicit.
- **International cricket recovery:** all 23 first innings at the 2024 Women's
  T20 World Cup. Overs 7–10 averaged 21.3 runs after no powerplay wickets (n=7)
  and 21.4 after two (n=9), with substantial match variation. The 3+ group has
  only one innings and is flagged. All match windows and an ICC final check
  accompany the main dot plot.
- **NFL early-down calling:** Baltimore 2024, all 17 games. Designed runs
  were 51.7% of 764 supported plays versus a situation-standardized 46.9%
  comparator; 42 of 806 eligible plays are outside support. Sacks and scrambles
  remain dropbacks. Four situational filters and type-specific outcome
  comparisons use aggregate cells only; all 720 filter combinations match Python.

- **Three preserved MLC 2026 analyses:** TSK batting, TSK bowling and Seattle
  scouting, now with individual pages. Original charts, CSVs, source and 38-check
  scorecard verification remain. `site/mlc.html` retains the combined analysis;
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

Project pages contain full definitions, limitations, findings and original-source
citations. Source code and detailed reproduction files are kept in GitHub.
[QA notes](docs/sports-qa.md) record automated and desktop/mobile browser checks.

## Layout and sources

```text
src/                  Shared cricket parser, analyses and site/chart builders
site/                 Personal home, two landing pages, project/evidence pages
site/assets/          Local CSS, JS, charts and generated demo JSON
_site/                Generated website-only Pages artifact (ignored)
build_pages.py        Artifact allowlist and public-link validation
.github/workflows/    Tested GitHub Pages build and deployment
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
