"""Independent scorecard expectations and whole-dataset accounting checks."""
from .cricket import PHASES, TSK, deliveries, grouped, totals


def scorecard_check(match, expected):
    rows = deliveries(expected["match_id"], match)
    checks = []

    def check(scope, metric, computed, published):
        checks.append({"match_id": expected["match_id"], "scope": scope, "metric": metric,
                       "expected": published, "computed": computed,
                       "difference": computed - published, "passed": computed == published,
                       "scorecard_url": expected["scorecard_url"]})

    for innings in expected["innings"]:
        sample = [r for r in rows if r["batting_team"] == innings["team"]]
        t = totals(sample)
        for metric, key in [("runs", "team_runs"), ("wickets", "team_wickets"),
                            ("legal_balls", "legal_balls"), ("wides", "wides"),
                            ("noballs", "noballs"), ("byes", "byes"), ("legbyes", "legbyes")]:
            check(innings["team"], metric, t[key], innings[metric])
        pp = totals([r for r in sample if r["phase"] == "Powerplay"])
        for metric, key in [("powerplay_runs", "team_runs"), ("powerplay_wickets", "team_wickets"),
                            ("powerplay_legal_balls", "legal_balls")]:
            check(innings["team"], metric, pp[key], innings[metric])
    for bowler in expected["tsk_bowlers"]:
        t = totals([r for r in rows if r["bowler"] == bowler["bowler"] and r["bowling_team"] == TSK])
        for metric in ("legal_balls", "bowler_runs", "bowler_wickets"):
            check(bowler["bowler"], metric, t[metric], bowler[metric])
    failures = [c for c in checks if not c["passed"]]
    if failures:
        raise AssertionError(f"Published scorecard check failed: {failures}")
    return checks


def reconcile(matches, rows):
    """Check normalized innings against a separate direct traversal of raw JSON.

    These checks detect dropped/duplicated rows and incompatible run accounting.
    They are internal reconciliation, distinct from the independent scorecard.
    """
    output = []
    by_innings = grouped(rows, ["match_id", "innings"])
    for mid, match in matches.items():
        for number, innings in enumerate(match["innings"], 1):
            if innings.get("super_over"):
                continue
            sample = by_innings[(mid, number)]
            t = totals(sample)
            raw_balls = [d for o in innings["overs"] for d in o["deliveries"]]
            raw_runs = sum(d["runs"]["total"] for d in raw_balls)
            raw_legal = sum(not (d.get("extras", {}).get("wides", 0) or
                                 d.get("extras", {}).get("noballs", 0)) for d in raw_balls)
            raw_wickets = sum(w["kind"] != "retired hurt"
                              for d in raw_balls for w in d.get("wickets", []))
            assert (t["team_runs"], t["team_wickets"], t["legal_balls"]) == (raw_runs, raw_wickets, raw_legal)
            for key in ("team_runs", "team_wickets", "legal_balls"):
                assert sum(totals([r for r in sample if r["phase"] == p])[key] for p in PHASES) == t[key]
            assert t["bowler_runs"] + t["byes"] + t["legbyes"] + t["penalty"] == t["team_runs"]
            assert t["bowler_wickets"] <= t["team_wickets"]
            # In a non-DLS completed chase, the winning score must meet the recorded target.
            target = innings.get("target", {}).get("runs")
            if target and match["info"]["outcome"].get("winner") == innings["team"]:
                assert t["team_runs"] >= target
            output.append({"match_id": mid, "innings": number, "batting_team": innings["team"],
                           "runs": t["team_runs"], "wickets": t["team_wickets"],
                           "legal_balls": t["legal_balls"], "raw_runs": raw_runs,
                           "raw_wickets": raw_wickets, "raw_legal_balls": raw_legal, "passed": True})
    return output
