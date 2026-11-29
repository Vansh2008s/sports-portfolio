# Sports portfolio verification

Verified in this session on Windows with Python 3.15.2 and Node 26.13.1.

## Data and calculations

- The original MLC results, CSVs and six comparison SVGs are preserved. All 38
  independent opening-match scorecard checks and all 58 innings reconciliations pass.
- All downloaded sports inputs match the source manifest's stored hashes. StatsBomb
  events use a pinned repository commit. No underlying StatsBomb events or shot-level
  tables enter the distributable ZIP or website JSON.
- IPL: 215 training matches (2022–2024), 68 chronological whole-match holdouts
  (2025), 1,270 nonterminal evaluation snapshots. Tests independently recompute
  match-balanced Brier scores and predictions from saved coefficients; splits do
  not overlap. Calibration bin snapshot counts conserve the evaluated sample.
- NFL: all 544 scheduled regular-season games, 32 teams and 17 games/team/season.
  Raw fourth-down rows 8,400 = 7,488 eligible + 912 excluded. Unique game/play IDs;
  conversions agree with first-down/offense-TD indicators. Four published play
  checks pass. Every one of the 72 UI filter cells matches the Python denominator.
- Soccer: all 64 match files, 32 teams, 128 team appearances, 1,635 non-shootout
  shots. Categories, linked passes and per-match totals conserve counts. Zero
  broken key-pass references. One slightly out-of-pitch coordinate is clamped
  only in figures; sample size and provider xG are retained.
- Twenty Python tests pass, including the Node parity/timecode/CSV suite. CSV
  tests include commas, quotes, newlines and spreadsheet-formula protection.
- YouTube oEmbed independently confirms the supplied interview URL, title and
  Off The Pitch Cricket channel. Production-role credits come from Shreyansh.

## Browser exercises

- Desktop 1280×900: personal homepage, navigation, analytics landing, chase
  replay, football filters and soccer selector load. Separate media landing
  and individual project routes work.
- Mobile 390×844 and narrow 320×800: media landing and team shot maps inspected; no horizontal
  page overflow (document widths 375px and 305px including scrollbar allowance). Wide
  tables remain in their own scroll regions.
- The shot-map panels initially had overlapping annotations. Their desktop
  and mobile spacing was increased, with stable source geometry and samples.
- Chase replay: next-over button and range keyboard control change score,
  state and probability. Selecting the 2025 final and moving to the end gives
  Punjab 184/7, target 191, 0 balls left and known-result 0%; terminal states
  are explicitly excluded from evaluation.
- NFL: selecting 2024 / fourth-and-1 / own territory shows 78/171 attempts,
  52/78 conversions. Reset restores the pooled 7,488-play population.
- Soccer: selecting England changes its map and table to 94 shots / 7 matches /
  660 nominal minutes. Source figure switches to the dedicated mobile asset.
- Logger: load fictional sample, edit time/note, reload and confirm persistence;
  keyboard S adds a shot. Export preview preserves embedded quotes and a newline.
- A generated three-second H.264 test clip was selected through the native file
  chooser. The video loads from a blob URL, duration 3, readyState 4. Capture-time
  works, a timestamp beyond the file duration is rejected and a valid local-video
  bookmark preserves the filename. Test rows were removed/restored to the three
  clean fictional sample entries.
- Exported CSV content was opened and inspected in the tool's readonly preview,
  and the shared serializer's output was read back with Python's CSV reader.
  The browser download helper timed out on blob URLs; the native save-to-disk
  handoff could not be independently confirmed. A normal download anchor and
  copyable CSV preview are both provided. No browser automation is required to use them.
- Asset revision hashes prevent stale scripts/charts after a rebuild. The static
  preview makes no external font, thumbnail, iframe or tracking requests.

## Scope of evidence

NFL conversion rates are observational. Soccer passage origins do not measure
immediate set-piece routines. IPL calibration snapshots are correlated within
matches. All pages state these limitations and link to source and denominators.
Detailed independent cricket scorecard verification remains limited to its original
one-match gate. No unpublished TSTV footage is fabricated or redistributed.

## Final bundle check

The ZIP was extracted into a fresh workspace directory. The local-only StatsBomb
cache was supplied on the same device for reproduction. Source-hash verification,
full pipeline, packaging and all 20 tests passed there. All 126 generated
CSV/JSON/SVG/HTML/CSS/JS artifacts matched byte for byte. All 136 local HTTP
link/asset targets returned 200, including every team map and demo dataset.
The ZIP integrity check confirms no soccer-local raw events or .tools binaries.

## GitHub Pages preparation

- Added a root HTML entry that opens `./site/` and an empty `.nojekyll` file.
  The local preview now serves that same entry instead of a server-only redirect.
- Added `/downloads/` to `.gitignore`, preserving `.tools/`, the local StatsBomb
  cache exclusion and all other existing patterns.
- All four ZIP links, including the legacy cricket page, use the
  `vansh2008s/sports-portfolio` main-branch GitHub source archive. Both page
  generators use the same archive URL, so rebuilding preserves the links.
- Rebuilt the presentation from stored results. All 20 Python tests pass,
  including JavaScript parity checks. Every one of 144 local HTTP targets returns
  200 both at the repository root and with a simulated `/sports-portfolio/`
  deployment prefix; these include all assets, results and linked source files.
- Browser checks confirm the root redirect, the updated GitHub ZIP link, the
  homepage Analytics filter and the soccer selector loading England's 94-shot
  summary. No browser warnings or errors were recorded during these checks.
- The public site and GitHub archive still require publishing the repository's
  `main` branch and enabling Pages from `/(root)`; live deployment was not part
  of this local verification.
