# Editorial restyle — December 3, 2026

Reference: the `<style>` block in
[sports-media-portfolio/index.html](https://github.com/Vansh2008s/sports-media-portfolio/blob/636171c110c1e1284632425be780822e6e59490e/index.html).
The reference was read before implementation, together with the existing CSS and
the two page generators.

The selected headline is **The game, through a different lens.** Alternatives
considered were **Stories behind the numbers.** and **What the scoreboard leaves out.**

## Implementation

- One consolidated `site/assets/portfolio.css`: warm paper, white editorial
  cards, navy ink, burnt-orange accent, Inter/Aptos/system typography, soft
  shadows, hairlines and generous spacing. No external font or dependency added.
- Shared changes in `src/sports_site.py` and `src/new_projects_site.py` cover all
  22 HTML pages, including indexes, project reports, media, interview, logger,
  methods, evidence and credits. The generated HTML was rebuilt.
- One white, non-sticky header. Sport browsing is a quiet row within the index;
  small breadcrumbs remain for deep project navigation. The footer keeps the
  original provider attribution and StatsBomb logo without a heavy band.
- A large lead project followed by a simpler list. The repeating Interactive,
  Finding and Skills labels are removed from listings. Findings remain normal
  sentences, with detailed methods and limitations retained on project pages.
- Static and live charts use navy/orange/neutral tones. Lineups retain five
  distinct quarter colors; the recovery range is darkened for contrast. Soccer
  maps are recolored in place without raw-data regeneration. The NFL thumbnail
  now shows actual rates rather than a miniature dashboard. The sharing image
  also matches the new palette.

## Preservation checks

- All **39 existing results files** are byte-for-byte unchanged.
- Every existing generated table has exactly the same text content.
- All full analytical SVG geometry and labels match the prior commit when
  presentation color/font attributes are excluded. Only `thumb-nfl.svg`, a
  decorative preview, changes its composition; it still uses the same verified
  fourth-down rates.
- Original project routes, citations, YouTube URL, demos, caveats and credits
  remain. The Pages runtime-only bundle, static social metadata and former
  source/ZIP URL exclusions remain intact.

## Browser review

All 22 routes were checked at **1280 × 900** and **375 × 844**. Screenshots were
captured and inspected inline during the browser review for home, analytics,
NBA/NFL/cricket indexes, analytical figures, media, interview, logger, sources,
MLC overview, method and evidence pages. No page-wide horizontal overflow was
found. Wide tables keep their own scrolling regions. Mobile SVG variants and
larger chart views remain usable.

The rendered-text contrast audit found no AA failures across all 22 pages.
Burnt orange on paper is **4.61:1**; on white, **4.98:1**. Secondary text on paper
is **5.80:1**. The skip link was reached with Tab and displayed a visible orange
focus outline. Reduced-motion rules remove transitions and smooth scrolling.

Functional browser checks:

- IPL next state: **12/0 at 1.0 overs, 59.4%**.
- Baltimore second down / 4–6 yards: **74/79 supported**, **66.2% vs 48.8%**.
- Fourth-down 2024 / one yard / own territory: **78/171** attempts, **52/78** conversions.
- England selector: **94 shots**, corresponding team summary/map.
- Logger: three existing fictional entries retained; loading the sample does
  not duplicate them. Serialization and browser logic tests still pass.
- No browser console warnings/errors were reported during inspection.

## Build and tests

`python build_site.py` and `python build_pages.py` pass. The deployment bundle
contains 133 runtime files. All **55 tests pass**, including three new checks
for text contrast, shared navigation/attribution and the published chart palette.
The existing raw-analysis, JavaScript parity, HTTP, chart and social-card checks
remain green.

The restyle is local and ready for review. To reopen the HTTP preview, run
`python preview.py --open`. No commit, push or remote deployment was performed
for this restyle.
