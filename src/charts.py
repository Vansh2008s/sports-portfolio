"""Small SVG chart writer. No chart libraries, fonts, or CDN are required.

Every chart has title/description text and a dedicated mobile rendering.
The figures are generated directly from the analysis objects used for CSVs.
"""
import re
from html import escape
from .cricket import PHASES, PHASE_OVERS, TSK

INK = "#1a2330"
MUTED = "#566173"
# Retain the exported names used by existing analyses; all marks use the editorial palette.
TEAL = "#1a2330"
BLUE = "#b9500e"
PALE = "#d9dddf"
ORANGE = "#b9500e"
# System sans stack. SVGs loaded through <img>/<picture> cannot use page CSS or web fonts.
HALO = ' stroke="#fff" stroke-width="4" stroke-linejoin="round" paint-order="stroke"'
FONT = 'Inter,Aptos,system-ui,-apple-system,Arial,sans-serif'
SHORT = {"AF Milne": "A. Milne", "AJ Hosein": "A. Hosein", "AR Lamba": "A. Lamba",
         "Amshi de Silva": "A. de Silva", "D Ferreira": "D. Ferreira", "D Forrester": "D. Forrester",
         "GC Viljoen": "G. Viljoen", "Milind Kumar": "Milind Kumar", "Mohammad Mohsin": "M. Mohsin",
         "N Burger": "N. Burger", "PWA Mulder": "W. Mulder", "Shubham Ranjane": "S. Ranjane"}


def slug(*parts):
    return re.sub(r"[^A-Za-z0-9]+", "-", "-".join(str(p) for p in parts)).strip("-")


class SVG:
    """Chart canvas. Chart code keeps its original coordinates; this class applies one type scale
    (smaller, uniform sans text) and can crop an in-image headline that the page already supplies."""

    def __init__(self, width, height, title, description):
        self.width, self.height, self.dy = width, height, 0
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
                      f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
                      f'<style>text{{font-family:{FONT};font-variant-numeric:tabular-nums}}</style>',
                      f'<rect width="{width}" height="{height}" fill="#fff"/>']

    def begin(self, mark_id, kind="pt", **attrs):
        """Open a selectable mark. The kit finds marks by data-mark; ids are stable semantic ids."""
        extra = "".join(f' data-{k.replace("_", "-")}="{escape(str(v))}"' for k, v in attrs.items())
        self.parts.append(f'<g class="mk" data-mark="{escape(mark_id)}" data-kind="{kind}"{extra}>')

    def end(self):
        self.parts.append("</g>")

    def shift(self, dy):
        """Crop dy units from the top (used after removing a redundant in-image headline)."""
        self.dy = dy

    def scaled(self, size):
        mobile = self.width <= 480
        return round(max(size * (0.92 if mobile else 0.84), 14 if mobile else 12.5), 1)

    def text(self, x, y, value, size=18, fill=INK, weight=400, anchor="start", halo=False):
        size = self.scaled(size)
        weight = 600 if weight >= 700 else weight
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}"{HALO if halo else ""}>{escape(str(value))}</text>')

    def rect(self, x, y, width, height, fill, radius=0):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>')

    def line(self, x1, y1, x2, y2, stroke=PALE, dash=""):
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-dasharray="{dash}"/>')

    def circle(self, x, y, radius, fill):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>')

    def save(self, path):
        head, body = self.parts[:4], self.parts[4:]
        if self.dy:
            new_height = self.height - self.dy
            head[0] = head[0].replace(f'0 0 {self.width} {self.height}"', f'0 0 {self.width} {new_height}"')
            head[3] = head[3].replace(f'height="{self.height}"', f'height="{new_height}"')
            body = [f'<g transform="translate(0,{-self.dy})">'] + body + ["</g>"]
        path.write_text("\n".join(head + body + ["</svg>"]), encoding="utf-8")


def batting_chart(data, path, mobile=False):
    width, height = (400, 640) if mobile else (940, 460)
    description = "Pooled team runs per six legal balls; TSK versus all other eligible teams. "
    for phase in PHASES:
        a, b = [r for r in data["batting"] if r["phase"] == phase]
        description += f'{phase}: {a["runs_per_over"]:.2f} versus {b["runs_per_over"]:.2f}. '
    s = SVG(width, height, "TSK scoring by innings phase — MLC 2026", description)
    if mobile:
        s.rect(16, 49, 14, 14, TEAL); s.text(38, 63, "TSK", 20)
        s.rect(124, 49, 14, 14, BLUE); s.text(146, 63, "Other teams", 20)
        for i, phase in enumerate(PHASES):
            a, b = [r for r in data["batting"] if r["phase"] == phase]
            y = 110 + i * 166
            s.begin(slug("bat", phase), "bar")
            s.text(16, y, f"{phase} · overs {PHASE_OVERS[phase]}", 22, weight=700)
            s.text(16, y + 111, f'Δ {a["tsk_minus_benchmark_rpo"]:+.2f} R/over · n={a["innings_reached"]} / {b["innings_reached"]}', 19, MUTED)
            s.end()
            for j, row in enumerate((a, b)):
                barwidth = row["runs_per_over"] / 12 * 288
                s.begin(slug("bat", phase, "tsk" if j == 0 else "rest"), "bar")
                s.rect(16, y + 16 + j * 37, barwidth, 25, [TEAL, BLUE][j], 3)
                s.text(25 + barwidth, y + 36 + j * 37, f'{row["runs_per_over"]:.2f}', 21, weight=700)
                s.end()
        s.text(16, 621, "n = innings reaching each phase", 19, MUTED)
    else:
        s.rect(28, 56, 14, 14, TEAL); s.text(52, 69, "Texas Super Kings", 18)
        s.rect(270, 56, 14, 14, BLUE); s.text(294, 69, "Rest of league (excludes TSK)", 18)
        x, scale = 185, 45
        for tick in (0, 2, 4, 6, 8, 10, 12):
            s.line(x + tick * scale, 94, x + tick * scale, 382)
            s.text(x + tick * scale, 408, tick, 17, MUTED, anchor="middle")
        for i, phase in enumerate(PHASES):
            a, b = [r for r in data["batting"] if r["phase"] == phase]
            y = 110 + i * 96
            s.begin(slug("bat", phase), "bar")
            s.text(28, y + 21, phase, 21, weight=700)
            s.text(28, y + 47, f"Overs {PHASE_OVERS[phase]}", 17, MUTED)
            s.end()
            for j, row in enumerate((a, b)):
                s.begin(slug("bat", phase, "tsk" if j == 0 else "rest"), "bar")
                s.rect(x, y + j * 29, row["runs_per_over"] * scale, 21, [TEAL, BLUE][j], 3)
                s.text(x + row["runs_per_over"] * scale + 10, y + j * 29 + 17, f'{row["runs_per_over"]:.2f}', 18, weight=700)
                s.end()
            s.begin(slug("bat", phase), "bar")
            s.text(918, y + 19, f'Δ {a["tsk_minus_benchmark_rpo"]:+.2f}', 22, ORANGE if i == 1 else INK, 700, "end")
            s.text(918, y + 47, f'n={a["innings_reached"]} / {b["innings_reached"]}', 17, MUTED, anchor="end")
            s.end()
        s.text(185, 441, "Team runs per over (6 × runs / legal balls)", 18, MUTED)
        s.text(918, 441, "n = innings reached", 17, MUTED, anchor="end")
    s.shift(28)
    s.save(path)


def bowling_chart(data, path, mobile=False):
    bowlers = sorted({r["bowler"] for r in data["bowling"]})
    width, height = (400, 996) if mobile else (940, 694)
    s = SVG(width, height, "TSK bowling workload by phase — MLC 2026, ten innings",
            "Alphabetical bowlers; cell shading and percentages show shares of TSK legal balls in each phase. Second line gives legal-ball sample. Asterisk means fewer than 24 legal balls. Performance is in the linked table.")
    left, cell, rowheight, top = (133, 85, 66, 144) if mobile else (246, 218, 42, 140)
    lookup = {(r["bowler"], r["phase"]): r for r in data["bowling"]}
    for j, phase in enumerate(PHASES):
        x = left + j * cell + cell / 2
        total = next(r["phase_team_legal_balls"] for r in data["bowling"] if r["phase"] == phase)
        s.text(x, 99, "PP" if mobile and phase == "Powerplay" else phase, 20, weight=700, anchor="middle")
        s.text(x, 126, f'{total} balls', 17 if mobile else 18, MUTED, anchor="middle")
    for i, bowler in enumerate(bowlers):
        y = top + i * rowheight
        s.begin(slug("bow", bowler), "bar", group=slug(bowler))
        s.text(14 if mobile else 28, y + (33 if mobile else 26), SHORT.get(bowler, bowler) if mobile else bowler, 19, weight=500)
        s.end()
        for j, phase in enumerate(PHASES):
            row = lookup.get((bowler, phase))
            x = left + j * cell
            share = row["workload_share_pct"] if row else 0
            s.begin(slug("bow", bowler, phase), "cell", group=slug(bowler), missing="0" if row else "1")
            if share >= 20: fill, textcolor = TEAL, "#fff"
            elif share >= 10: fill, textcolor = "#d7c1aa", INK
            else: fill, textcolor = "#f3efe9", INK
            s.rect(x + 2, y, cell - 5, rowheight - 4, fill, 4)
            s.text(x + cell / 2, y + (26 if mobile else 19), f'{share:.1f}%' if row else '—', 21 if mobile else 19, textcolor, 700, "middle")
            if row:
                s.text(x + cell / 2, y + (51 if mobile else 36), f'{row["legal_balls"]} b' + ("*" if row["legal_balls"] < 24 else ""), 18 if mobile else 15, textcolor, anchor="middle")
            s.end()
    s.text(16 if mobile else 28, height - 29, "* <24 legal balls; small sample. b = legal balls.", 17 if mobile else 18, MUTED)
    s.shift(52)
    s.save(path)


def scouting_chart(data, path, mobile=False):
    """Seattle Orcas powerplay BATTING, one row per match, against the named bowling opponent."""
    seattle, other = data["scouting"]
    matches = sorted(data["scouting_matches"], key=lambda r: r["date"])
    rates = [r["dot_ball_pct"] for r in matches]
    width, height = (400, 830) if mobile else (940, 610)
    s = SVG(width, height, "Seattle Orcas: powerplay batting dot-ball rate by match, MLC 2026",
            f"Each row is one Seattle Orcas batting powerplay of {seattle['legal_balls'] // seattle['innings']} legal balls, labeled by date and the bowling opponent. "
            f"Seattle pooled dot-ball rate {seattle['dot_ball_pct']:.2f}%; other teams, including Texas Super Kings, {other['dot_ball_pct']:.2f}%. "
            f"Match rates range from {min(rates):.2f}% to {max(rates):.2f}%. Lower means fewer scoreless legal deliveries.")
    left, plotwidth = (16, 368) if mobile else (262, 600)
    top, gap = (74, 58) if mobile else (62, 38)
    rows_end = top + gap * len(matches)
    scale = plotwidth / 80
    if mobile:
        s.text(16, 26, "Match date (local) · bowling opponent", 15, MUTED, 600)
    else:
        s.text(28, 30, "Match date (local) · bowling opponent", 15, MUTED, 600)
        s.text(left, 30, "Seattle dot balls in the powerplay (%)", 15, MUTED, 600)
    for tick in (0, 20, 40, 60, 80):
        x = left + tick * scale
        s.line(x, top - 6, x, rows_end - 4)
        s.text(x, rows_end + 20, f"{tick}%", 15, MUTED, anchor="middle")
    for value, color, label, dash, ly in ((other["dot_ball_pct"], BLUE, f'Other teams {other["dot_ball_pct"]:.1f}%', "6 5", rows_end + 46),
                                         (seattle["dot_ball_pct"], TEAL, f'Seattle pooled {seattle["dot_ball_pct"]:.1f}%', "2 4", rows_end + 46)):
        x = left + value * scale
        s.line(x, top - 6, x, rows_end - 4, color, dash)
    ox, sx = left + other["dot_ball_pct"] * scale, left + seattle["dot_ball_pct"] * scale
    lx = left if mobile else left
    s.line(lx, rows_end + 52, lx + 22, rows_end + 52, BLUE, "6 5"); s.text(lx + 30, rows_end + 57, f'Other teams, excluding Seattle: {other["dot_ball_pct"]:.1f}%', 15, MUTED)
    s.line(lx, rows_end + 74, lx + 22, rows_end + 74, TEAL, "2 4"); s.text(lx + 30, rows_end + 79, f'Seattle pooled: {seattle["dot_ball_pct"]:.1f}%', 15, MUTED)
    for i, row in enumerate(matches):
        y = top + i * gap
        s.begin(slug("sc", row["match_id"]), "bar")
        s.parts.append(f'<rect x="0" y="{y - 6}" width="{width}" height="{gap - 4}" fill="#000" fill-opacity="0"/>')
        month, day = row["date"][5:].split("-")
        label = f'{month}/{day} · v {row["opponent"]}'
        value = row["dot_ball_pct"]
        x = left + value * scale
        if mobile:
            s.text(16, y + 14, label, 15, halo=True)
            ly = y + 34
        else:
            s.text(28, y + 19, label, 16)
            ly = y + 14
        s.line(left, ly, x, ly, "#c4b3a2")
        s.circle(x, ly, 6, TEAL)
        s.text(x + 12, ly + 5, f"{value:.1f}%", 15, weight=700)
        s.end()
    bench = f"{other['innings']} other-team innings ({other['legal_balls']:,} balls)"
    lines = (["Every row is Seattle batting; the named opponent", "is the bowling side. Each powerplay is 36 legal balls.",
              f"Benchmark: {bench}", "excluding Seattle, including Texas Super Kings.", "Lower = fewer scoreless legal deliveries."] if mobile else
             ["Every row is Seattle Orcas batting; the named opponent is the bowling side. Each powerplay is 36 legal balls.",
              f"Benchmark: {bench} excluding Seattle, including Texas Super Kings. Lower = fewer scoreless legal deliveries."])
    for k, line in enumerate(lines):
        s.text(16 if mobile else 28, rows_end + 108 + k * 22, line, 14, MUTED)
    s.save(path)


def build_charts(data, assets):
    assets.mkdir(parents=True, exist_ok=True)
    for name, builder in [("batting", batting_chart), ("bowling", bowling_chart), ("scouting", scouting_chart)]:
        builder(data, assets / f"{name}.svg")
        builder(data, assets / f"{name}-mobile.svg", mobile=True)
