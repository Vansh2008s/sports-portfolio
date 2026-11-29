"""Offline-first pipeline: pinned input -> verification gate -> three analyses."""
import csv
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path

from .cricket import (PHASES, TSK, bowling_summary, deliveries, exclusion_reason,
                      grouped, phase_summary, rate, scouting_summary, totals)
from .verification import reconcile, scorecard_check

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_csv(path, rows):
    assert rows, f"No rows for {path}"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()})


def run_analysis():
    manifest = json.loads((ROOT / "data/source_manifest.json").read_text(encoding="utf-8"))
    archive = ROOT / "data/raw/mlc_json.zip"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != manifest["sha256"]:
        raise ValueError("Archive differs from pinned snapshot. Restore the included ZIP; review new data before updating its hash.")
    with zipfile.ZipFile(archive) as z:
        all_matches = {Path(n).stem: json.loads(z.read(n)) for n in sorted(z.namelist()) if n.endswith(".json")}
    season = manifest["selected_season"]
    selected = {mid: m for mid, m in all_matches.items() if str(m["info"]["season"]) == season}

    # This gate is intentionally before any pooled analysis or reuse of the parser.
    expected = json.loads((ROOT / "data/reference/scorecard_expected.json").read_text(encoding="utf-8"))
    scorecard = scorecard_check(selected[expected["match_id"]], expected)
    write_csv(ROOT / "results/scorecard_check.csv", scorecard)

    # Independent schedule transcription: match dates and unordered teams, not just a count.
    with (ROOT / "data/reference/fixtures_2026.csv").open(newline="", encoding="utf-8") as f:
        fixtures = list(csv.DictReader(f))
    regular = {m["info"]["event"]["match_number"]: (mid, m) for mid, m in selected.items()
               if m["info"]["event"].get("match_number")}
    assert len(selected) == len(fixtures) == 34
    assert set(regular) == set(range(1, 31))
    for fixture in fixtures[:30]:
        mid, match = regular[int(fixture["fixture"])]
        assert match["info"]["dates"][0] == fixture["date"], mid
        assert set(match["info"]["teams"]) == {fixture["team1"], fixture["team2"]}, mid
    assert Counter(m["info"]["dates"][0] for m in selected.values() if not m["info"]["event"].get("match_number")) == Counter(f["date"] for f in fixtures[30:])

    inventory = []
    for mid, match in all_matches.items():
        info = match["info"]
        event = info["event"]
        inventory.append({"match_id": mid, "season": info["season"], "date": info["dates"][0],
                          "team1": info["teams"][0], "team2": info["teams"][1],
                          "match_number": event.get("match_number", ""), "stage": event.get("stage", "regular")})
    write_csv(ROOT / "results/archive_inventory.csv", inventory)
    decisions = []
    for mid, match in selected.items():
        info = match["info"]
        decisions.append({"match_id": mid, "date": info["dates"][0],
                          "match_number": info["event"].get("match_number", ""),
                          "stage": info["event"].get("stage", "regular"),
                          "team1": info["teams"][0], "team2": info["teams"][1],
                          "decision": exclusion_reason(match)})
    write_csv(ROOT / "results/match_manifest.csv", decisions)
    eligible = {mid: m for mid, m in selected.items() if exclusion_reason(m) == "included"}
    rows = [r for mid, match in eligible.items() for r in deliveries(mid, match)]
    reconciliations = reconcile(eligible, rows)
    write_csv(ROOT / "results/innings_reconciliation.csv", reconciliations)
    write_csv(ROOT / "results/deliveries.csv", rows)

    tsk_rows = [r for r in rows if r["batting_team"] == TSK]
    rest_rows = [r for r in rows if r["batting_team"] != TSK]
    tsk = phase_summary(tsk_rows, TSK)
    rest = phase_summary(rest_rows, "Rest of league (excludes TSK)")
    for a, b in zip(tsk, rest):
        difference = a["runs_per_over"] - b["runs_per_over"]
        a["tsk_minus_benchmark_rpo"] = difference
        b["tsk_minus_benchmark_rpo"] = difference
    batting = [r for pair in zip(tsk, rest) for r in pair]
    write_csv(ROOT / "results/tsk_batting_phases.csv", batting)
    # Audit changing innings composition separately for first innings and chases.
    composition = []
    for label, side_rows in [(TSK, tsk_rows), ("Rest of league", rest_rows)]:
        for number in (1, 2):
            for item in phase_summary([r for r in side_rows if r["innings"] == number], label):
                composition.append({"innings_number": number, **item})
    write_csv(ROOT / "results/phase_composition.csv", composition)

    bowling = bowling_summary(rows)
    write_csv(ROOT / "results/tsk_bowling_phases.csv", bowling)
    # Shares must partition the team's legal-ball workload in every phase.
    for phase in PHASES:
        assert abs(sum(r["workload_share_pct"] for r in bowling if r["phase"] == phase) - 100) < 1e-8
    opponent = manifest["scouting_opponent"]
    scouting, scout_matches = scouting_summary(rows, opponent)
    write_csv(ROOT / "results/scouting_summary.csv", scouting)
    write_csv(ROOT / "results/scouting_matches.csv", scout_matches)
    baseline = scouting[1]["dot_ball_pct"]
    above = sum(m["dot_ball_pct"] > baseline for m in scout_matches)
    below = sum(m["dot_ball_pct"] < baseline for m in scout_matches)
    leave_one_out = [rate(scouting[0]["team_dot_balls"] - m["team_dot_balls"],
                          scouting[0]["legal_balls"] - m["legal_balls"], 100) - baseline for m in scout_matches]
    workload_leaders = {p: max((b for b in bowling if b["phase"] == p), key=lambda b: b["legal_balls"]) for p in PHASES}
    coverage = {"archive_sha256": digest, "retrieval_date": manifest["retrieval_date"],
                "seasons_available": dict(sorted(Counter(str(m["info"]["season"]) for m in all_matches.values()).items())),
                "season": season, "expected_matches": 34, "available_matches": len(selected),
                "expected_regular_matches": 30, "available_regular_matches": len(regular),
                "eligible_matches": len(eligible), "eligible_innings": len(reconciliations),
                "excluded": [d for d in decisions if d["decision"] != "included"],
                "scorecard_checks_passed": len(scorecard), "reconciled_innings": len(reconciliations),
                "super_overs_excluded": sum(bool(i.get("super_over")) for m in eligible.values() for i in m["innings"]),
                "innings_penalty_awards": sum(sum(i.get("penalty_runs", {}).values()) for m in eligible.values() for i in m["innings"]),
                "delivery_penalty_runs": sum(r["penalty"] for r in rows),
                "dismissals": dict(Counter(k for r in rows for k in r["dismissals"].split(";") if k)),
                "miscounted_overs": [{"match_id": mid, "innings": j, "details": i["miscounted_overs"]}
                                     for mid, m in eligible.items() for j, i in enumerate(m["innings"], 1) if i.get("miscounted_overs")]}
    write_json(ROOT / "results/coverage.json", coverage)
    analysis = {"coverage": coverage, "batting": batting, "bowling": bowling,
                "composition": composition, "scouting": scouting, "scouting_matches": scout_matches,
                "workload_leaders": workload_leaders,
                "scouting_above_baseline_matches": above, "scouting_below_baseline_matches": below,
                "scouting_leave_one_out_difference_pp": [min(leave_one_out), max(leave_one_out)]}
    write_json(ROOT / "results/analysis.json", analysis)
    print(f"Scorecard: {len(scorecard)}/{len(scorecard)} checks passed. Coverage: 34/34; regular: 30/30.")
    print(f"Primary sample: {len(eligible)} matches, {len(reconciliations)} innings; every innings reconciles.")
    return analysis
