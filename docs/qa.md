# Verification record

Performed November 28, 2026 on Windows with Python 3.15.2.

- Raw ZIP SHA-256 matches `data/source_manifest.json`.
- Fixture coverage: 34/34 overall, 30/30 regular. Regular dates, unordered
  teams and match numbers reconcile to the independent Wisden transcription.
- Published opening-match scorecard: 38/38 comparisons pass, including both
  phase subtotals, extras and all six TSK bowlers. Numeric discrepancies: zero.
- All 58 primary-sample innings reconcile to a separate traversal of raw JSON.
  Team/bowler runs and phase sums conserve totals. Bowling shares total 100%.
- Twelve standard-library tests pass: cricket edge cases, published evidence,
  pinned sample claims, CSV/JSON consistency, SVG validity and relative-link checks.
- In-app browser inspected at 1280×900 desktop and 390×844 mobile. Hero, navigation,
  chart labels and mobile chart variants render. All three mobile SVGs load.
- Tablet inspection at 768×1024 confirms the 480px-wide compact charts stay
  readable; the document width is 753px with no horizontal page overflow.
  Desktop assets also reload correctly after resizing back to 1280px.
- At 390px, document scroll width was 375px (remaining space includes the
  scrollbar), with no horizontal page overflow. Expanded tables scroll within
  their own regions rather than widening the page. A 895px scouting table stays
  within its 310px scroll container. Expand/collapse and evidence navigation work.
- Every local HTML link, anchor, chart, CSS and source/data path resolves. No
  external runtime assets are used. External citations were accessed during research.
- All 29 unique local link/asset targets returned HTTP 200 from the preview server.
- The portable ZIP was extracted into a fresh temporary directory. Download reuse,
  pipeline execution, packaging and all tests passed offline; all 25 generated
  CSV/JSON/SVG/HTML/CSS artifacts matched the original project byte for byte.
- A README economy-rounding mismatch was corrected to 6.12 (98×6/96 = 6.125,
  formatted with Python's standard two-decimal formatting, which uses ties-to-even).

Verification limit: only match 1528557 received a detailed independent scorecard
check. Other innings are internally reconciled. No public hosted deployment was
requested; preview is local and can be reopened with `python preview.py --open`.
