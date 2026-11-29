"""One delivery parser and one phase definition, shared by all three projects.

Cricsheet over numbers start at zero. Never infer the over from ball counts:
an illegal delivery or an umpire miscount must not shift a phase boundary.
"""
from collections import defaultdict

TSK = "Texas Super Kings"
PHASES = ("Powerplay", "Middle", "Death")
PHASE_OVERS = {"Powerplay": "1–6", "Middle": "7–15", "Death": "16–20"}
NON_TEAM_WICKETS = {"retired hurt"}
BOWLER_WICKETS = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
KNOWN_DISMISSALS = BOWLER_WICKETS | NON_TEAM_WICKETS | {
    "run out", "retired out", "obstructing the field", "hit the ball twice",
    "handled the ball", "timed out",
}


def phase_for_over(over):
    """Map recorded zero-based over to the requested fixed innings phases."""
    if not 0 <= over < 20:
        raise ValueError(f"Unexpected normal T20 over: {over}")
    return "Powerplay" if over < 6 else "Middle" if over < 15 else "Death"


def exclusion_reason(match):
    """Use scheduled allocations, not actual innings length, to find rain cuts."""
    info = match["info"]
    if not info.get("event", {}).get("match_number"):
        return "playoff"
    if info.get("overs") != 20:
        return "shortened allocation"
    if info.get("outcome", {}).get("method"):
        return "adjusted-target match"
    if info.get("outcome", {}).get("result") in {"no result", "abandoned"}:
        return "no result or abandoned"
    if any(i.get("target", {}).get("overs", 20) != 20
           for i in match["innings"] if not i.get("super_over")):
        return "shortened allocation"
    if info.get("missing"):
        return "missing data requires review"
    return "included"


def deliveries(match_id, match):
    """Return normal-innings deliveries with explicit team/bowler accounting.

    Innings-level pre/post penalty awards have no recorded over. Fail loudly
    rather than silently distribute them into phases; none occur in this sample.
    Delivery-level penalty runs stay with the team, never the bowler.
    """
    info = match["info"]
    assert info["balls_per_over"] == 6
    rows = []
    for number, innings in enumerate(match["innings"], 1):
        if innings.get("super_over"):
            continue
        if any(innings.get("penalty_runs", {}).values()):
            raise ValueError(f"{match_id}: unphased innings penalty needs manual review")
        batting = innings["team"]
        bowling = next(t for t in info["teams"] if t != batting)
        for over in innings["overs"]:
            for sequence, ball in enumerate(over["deliveries"], 1):
                extras = ball.get("extras", {})
                wickets = ball.get("wickets", [])
                kinds = [w["kind"] for w in wickets]
                unknown = set(kinds) - KNOWN_DISMISSALS
                if unknown:
                    raise ValueError(f"Unknown dismissal(s): {unknown}")
                assert ball["runs"]["total"] == ball["runs"]["batter"] + ball["runs"]["extras"]
                assert ball["runs"]["extras"] == sum(extras.values())
                legal = not (extras.get("wides", 0) or extras.get("noballs", 0))
                rows.append({
                    "match_id": match_id, "date": info["dates"][0],
                    "innings": number, "batting_team": batting, "bowling_team": bowling,
                    "venue": info["venue"], "over_zero_based": over["over"],
                    "delivery_in_over": sequence, "phase": phase_for_over(over["over"]),
                    "bowler": ball["bowler"], "batter": ball["batter"],
                    "team_runs": ball["runs"]["total"], "batter_runs": ball["runs"]["batter"],
                    "legal_balls": int(legal),
                    "team_wickets": sum(k not in NON_TEAM_WICKETS for k in kinds),
                    "bowler_wickets": sum(k in BOWLER_WICKETS for k in kinds),
                    "bowler_runs": ball["runs"]["batter"] + extras.get("wides", 0) + extras.get("noballs", 0),
                    "wides": extras.get("wides", 0), "noballs": extras.get("noballs", 0),
                    "byes": extras.get("byes", 0), "legbyes": extras.get("legbyes", 0),
                    "penalty": extras.get("penalty", 0),
                    "team_dot": int(legal and ball["runs"]["total"] == 0),
                    "dismissals": ";".join(kinds),
                })
    return rows


def grouped(rows, keys):
    """Small alternative to a dataframe groupby; inspect groups in a debugger."""
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return groups


def rate(numerator, denominator, scale=6):
    return scale * numerator / denominator if denominator else None


def totals(rows):
    return {key: sum(r[key] for r in rows) for key in (
        "team_runs", "team_wickets", "legal_balls", "bowler_runs", "bowler_wickets",
        "wides", "noballs", "byes", "legbyes", "penalty", "team_dot")}


def phase_summary(rows, label):
    output = []
    for phase in PHASES:
        sample = [r for r in rows if r["phase"] == phase]
        t = totals(sample)
        reached = len({(r["match_id"], r["innings"]) for r in sample})
        output.append({"side": label, "phase": phase, "runs": t["team_runs"],
                       "wickets": t["team_wickets"], "innings_reached": reached,
                       "legal_balls": t["legal_balls"],
                       "runs_per_over": rate(t["team_runs"], t["legal_balls"]),
                       "wickets_per_innings_reached": rate(t["team_wickets"], reached, 1)})
    return output


def bowling_summary(rows):
    tsk_bowling = [r for r in rows if r["bowling_team"] == TSK]
    phase_balls = {p: sum(r["legal_balls"] for r in tsk_bowling if r["phase"] == p) for p in PHASES}
    output = []
    for (bowler, phase), sample in sorted(grouped(tsk_bowling, ["bowler", "phase"]).items()):
        t = totals(sample)
        output.append({"bowler": bowler, "phase": phase,
                       "innings_bowled": len({r["match_id"] for r in sample}),
                       "legal_balls": t["legal_balls"], "phase_team_legal_balls": phase_balls[phase],
                       "workload_share_pct": rate(t["legal_balls"], phase_balls[phase], 100),
                       "bowler_runs": t["bowler_runs"],
                       "economy": rate(t["bowler_runs"], t["legal_balls"]),
                       "bowler_wickets": t["bowler_wickets"],
                       "wickets_per_24_balls": rate(t["bowler_wickets"], t["legal_balls"], 24),
                       "sample_note": "small sample (<24 legal balls)" if t["legal_balls"] < 24 else "24+ legal balls"})
    return output


def scouting_summary(rows, opponent):
    powerplay = [r for r in rows if r["phase"] == "Powerplay"]
    summary = []
    for label, sample in [(opponent, [r for r in powerplay if r["batting_team"] == opponent]),
                          ("Rest of league", [r for r in powerplay if r["batting_team"] != opponent])]:
        t = totals(sample)
        summary.append({"side": label, "matches": len({r["match_id"] for r in sample}),
                        "innings": len({(r["match_id"], r["innings"]) for r in sample}),
                        "legal_balls": t["legal_balls"], "team_dot_balls": t["team_dot"],
                        "dot_ball_pct": rate(t["team_dot"], t["legal_balls"], 100),
                        "runs": t["team_runs"], "runs_per_over": rate(t["team_runs"], t["legal_balls"]),
                        "wickets": t["team_wickets"]})
    matches = []
    for (mid,), sample in sorted(grouped([r for r in powerplay if r["batting_team"] == opponent], ["match_id"]).items()):
        t = totals(sample)
        matches.append({"match_id": mid, "date": sample[0]["date"], "opponent": sample[0]["bowling_team"],
                        "venue": sample[0]["venue"], "innings": sample[0]["innings"],
                        "runs": t["team_runs"], "wickets": t["team_wickets"],
                        "legal_balls": t["legal_balls"], "team_dot_balls": t["team_dot"],
                        "dot_ball_pct": rate(t["team_dot"], t["legal_balls"], 100),
                        "runs_per_over": rate(t["team_runs"], t["legal_balls"])})
    return summary, matches
