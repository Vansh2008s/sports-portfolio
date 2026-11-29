"""Small SVG chart writer. No chart libraries, fonts, or CDN are required.

Every chart has title/description text and a dedicated mobile rendering.
The figures are generated directly from the analysis objects used for CSVs.
"""
from html import escape
from .cricket import PHASES, PHASE_OVERS, TSK

INK = "#142c3c"
MUTED = "#4c6270"
TEAL = "#08766c"
BLUE = "#4965a1"
PALE = "#e8eef1"
ORANGE = "#ab421c"
SHORT = {"AF Milne": "A. Milne", "AJ Hosein": "A. Hosein", "AR Lamba": "A. Lamba",
         "Amshi de Silva": "A. de Silva", "D Ferreira": "D. Ferreira", "D Forrester": "D. Forrester",
         "GC Viljoen": "G. Viljoen", "Milind Kumar": "Milind Kumar", "Mohammad Mohsin": "M. Mohsin",
         "N Burger": "N. Burger", "PWA Mulder": "W. Mulder", "Shubham Ranjane": "S. Ranjane"}


class SVG:
    def __init__(self, width, height, title, description):
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
                      f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
                      '<style>text{font-family:Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}</style>',
                      f'<rect width="{width}" height="{height}" fill="#fff"/>']

    def text(self, x, y, value, size=18, fill=INK, weight=400, anchor="start"):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def rect(self, x, y, width, height, fill, radius=0):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>')

    def line(self, x1, y1, x2, y2, stroke=PALE, dash=""):
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-dasharray="{dash}"/>')

    def circle(self, x, y, radius, fill):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>')

    def save(self, path):
        path.write_text("\n".join(self.parts + ["</svg>"]), encoding="utf-8")


def batting_chart(data, path, mobile=False):
    width, height = (400, 640) if mobile else (940, 460)
    description = "Pooled team runs per six legal balls; TSK versus all other eligible teams. "
    for phase in PHASES:
        a, b = [r for r in data["batting"] if r["phase"] == phase]
        description += f'{phase}: {a["runs_per_over"]:.2f} versus {b["runs_per_over"]:.2f}. '
    s = SVG(width, height, "TSK scoring by innings phase — MLC 2026", description)
    if mobile:
        s.text(16, 30, "Runs per over · pooled", 22, weight=700)
        s.rect(16, 49, 14, 14, TEAL); s.text(38, 63, "TSK", 20)
        s.rect(124, 49, 14, 14, BLUE); s.text(146, 63, "Other teams", 20)
        for i, phase in enumerate(PHASES):
            a, b = [r for r in data["batting"] if r["phase"] == phase]
            y = 110 + i * 166
            s.text(16, y, f"{phase} · overs {PHASE_OVERS[phase]}", 22, weight=700)
            for j, row in enumerate((a, b)):
                barwidth = row["runs_per_over"] / 12 * 288
                s.rect(16, y + 16 + j * 37, barwidth, 25, [TEAL, BLUE][j], 3)
                s.text(25 + barwidth, y + 36 + j * 37, f'{row["runs_per_over"]:.2f}', 21, weight=700)
            s.text(16, y + 111, f'Δ {a["tsk_minus_benchmark_rpo"]:+.2f} R/over · n={a["innings_reached"]} / {b["innings_reached"]}', 19, MUTED)
        s.text(16, 621, "n = innings reaching each phase", 19, MUTED)
    else:
        s.text(28, 34, "TSK scored slowest relative to the league in overs 7–15", 25, weight=700)
        s.rect(28, 56, 14, 14, TEAL); s.text(52, 69, "Texas Super Kings", 18)
        s.rect(270, 56, 14, 14, BLUE); s.text(294, 69, "Rest of league (excludes TSK)", 18)
        x, scale = 185, 45
        for tick in (0, 2, 4, 6, 8, 10, 12):
            s.line(x + tick * scale, 94, x + tick * scale, 382)
            s.text(x + tick * scale, 408, tick, 17, MUTED, anchor="middle")
        for i, phase in enumerate(PHASES):
            a, b = [r for r in data["batting"] if r["phase"] == phase]
            y = 110 + i * 96
            s.text(28, y + 21, phase, 21, weight=700)
            s.text(28, y + 47, f"Overs {PHASE_OVERS[phase]}", 17, MUTED)
            for j, row in enumerate((a, b)):
                s.rect(x, y + j * 29, row["runs_per_over"] * scale, 21, [TEAL, BLUE][j], 3)
                s.text(x + row["runs_per_over"] * scale + 10, y + j * 29 + 17, f'{row["runs_per_over"]:.2f}', 18, weight=700)
            s.text(918, y + 19, f'Δ {a["tsk_minus_benchmark_rpo"]:+.2f}', 22, ORANGE if i == 1 else INK, 700, "end")
            s.text(918, y + 47, f'n={a["innings_reached"]} / {b["innings_reached"]}', 17, MUTED, anchor="end")
        s.text(185, 441, "Team runs per over (6 × runs / legal balls)", 18, MUTED)
        s.text(918, 441, "n = innings reached", 17, MUTED, anchor="end")
    s.save(path)


def bowling_chart(data, path, mobile=False):
    bowlers = sorted({r["bowler"] for r in data["bowling"]})
    width, height = (400, 996) if mobile else (940, 694)
    s = SVG(width, height, "TSK bowling workload by phase — MLC 2026, ten innings",
            "Alphabetical bowlers; cell shading and percentages show shares of TSK legal balls in each phase. Second line gives legal-ball sample. Asterisk means fewer than 24 legal balls. Performance is in the linked table.")
    left, cell, rowheight, top = (133, 85, 66, 144) if mobile else (246, 218, 42, 140)
    s.text(16 if mobile else 28, 30, "Who bowled which phase?", 23 if mobile else 27, weight=700)
    s.text(16 if mobile else 28, 61, "Share of TSK legal balls · 10 innings", 19 if mobile else 19, MUTED)
    lookup = {(r["bowler"], r["phase"]): r for r in data["bowling"]}
    for j, phase in enumerate(PHASES):
        x = left + j * cell + cell / 2
        total = next(r["phase_team_legal_balls"] for r in data["bowling"] if r["phase"] == phase)
        s.text(x, 99, "PP" if mobile and phase == "Powerplay" else phase, 20, weight=700, anchor="middle")
        s.text(x, 126, f'{total} balls', 17 if mobile else 18, MUTED, anchor="middle")
    for i, bowler in enumerate(bowlers):
        y = top + i * rowheight
        s.text(14 if mobile else 28, y + (33 if mobile else 26), SHORT.get(bowler, bowler) if mobile else bowler, 19, weight=500)
        for j, phase in enumerate(PHASES):
            row = lookup.get((bowler, phase))
            x = left + j * cell
            share = row["workload_share_pct"] if row else 0
            if share >= 20: fill, textcolor = TEAL, "#fff"
            elif share >= 10: fill, textcolor = "#b5dcd5", INK
            else: fill, textcolor = "#edf4f3", INK
            s.rect(x + 2, y, cell - 5, rowheight - 4, fill, 4)
            s.text(x + cell / 2, y + (26 if mobile else 19), f'{share:.1f}%' if row else '—', 21 if mobile else 19, textcolor, 700, "middle")
            if row:
                s.text(x + cell / 2, y + (51 if mobile else 36), f'{row["legal_balls"]} b' + ("*" if row["legal_balls"] < 24 else ""), 18 if mobile else 15, textcolor, anchor="middle")
    s.text(16 if mobile else 28, height - 29, "* <24 legal balls; small sample. b = legal balls.", 17 if mobile else 18, MUTED)
    s.save(path)


def scouting_chart(data, path, mobile=False):
    width, height = (400, 820) if mobile else (940, 650)
    baseline = data["scouting"][1]["dot_ball_pct"]
    pooled = data["scouting"][0]["dot_ball_pct"]
    s = SVG(width, height, "Seattle powerplay dot-ball rate by match — MLC 2026",
            f"Ten matches, 36 legal balls in each powerplay. Seattle pooled dot-ball rate {pooled:.2f}%; other teams {baseline:.2f}%. Match rates range from 19.44% to 63.89%. Lower means fewer scoreless legal deliveries.")
    left, plotwidth, top, gap = (100, 230, 146, 57) if mobile else (219, 588, 147, 40)
    s.text(16 if mobile else 28, 31, "Seattle: fewer dots overall,", 22 if mobile else 27, weight=700)
    s.text(16 if mobile else 28, 61, "but large match-to-match swings", 22 if mobile else 25, weight=700)
    s.text(16 if mobile else 28, 93, f'Seattle {pooled:.1f}% · other teams {baseline:.1f}%', 19 if mobile else 20, MUTED)
    for tick in (0, 20, 40, 60, 80):
        x = left + tick / 80 * plotwidth
        s.line(x, top - 8, x, top + gap * 10 - 7)
        s.text(x, top + gap * 10 + 24, f"{tick}", 19 if mobile else 18, MUTED, anchor="middle")
    baseline_x = left + baseline / 80 * plotwidth
    s.line(baseline_x, top - 8, baseline_x, top + gap * 10 - 7, BLUE, "6 5")
    for i, row in enumerate(data["scouting_matches"]):
        y = top + i * gap
        date = row["date"][5:].replace("-", "/")
        abbreviation = {TSK: "TSK", "Washington Freedom": "WF", "Los Angeles Knight Riders": "LAKR",
                        "San Francisco Unicorns": "SFU", "MI New York": "MINY"}[row["opponent"]]
        label = f'{date} · {abbreviation}'
        s.text(14 if mobile else 28, y + 17, date if mobile else label, 20 if mobile else 19)
        if mobile:
            s.text(14, y + 40, f'v {abbreviation}', 18, MUTED)
        x = left + row["dot_ball_pct"] / 80 * plotwidth
        s.line(left, y + 14, x, y + 14, "#98c7bd")
        s.circle(x, y + 14, 6, TEAL)
        s.text(x + 13, y + 20, f'{row["dot_ball_pct"]:.1f}%', 19 if mobile else 18, weight=700)
    y = height - 61
    s.text(16 if mobile else 219, y, "Powerplay legal balls with zero team runs (%)", 17 if mobile else 19, MUTED)
    s.text(16 if mobile else 219, y + 31, "Dashed line: other teams · 48 innings, 1,728 balls", 16 if mobile else 18, MUTED)
    s.save(path)


def build_charts(data, assets):
    assets.mkdir(parents=True, exist_ok=True)
    for name, builder in [("batting", batting_chart), ("bowling", bowling_chart), ("scouting", scouting_chart)]:
        builder(data, assets / f"{name}.svg")
        builder(data, assets / f"{name}-mobile.svg", mobile=True)
