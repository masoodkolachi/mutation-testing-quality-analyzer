"""Acceptance scenarios written from the point of view of each target user in the proposal."""
import json
import subprocess
import sys
from helpers import ROOT


def load(run):
    return json.loads((run["out"] / "results.json").read_text())


def test_developer_sees_hidden_weakness(before, ev):
    """TC-A01 | FR-14 | Positive | Developer: coverage looks great but the report exposes weak tests
    Pre: sample project with 97 percent coverage
    Input: run the analyzer with one command
    Expected: coverage above 90 percent while mutation score is more than 25 points lower
    """
    s = load(before)["summary"]
    ev(f"coverage={s['coverage_percent']}% mutation score={s['overall']['score']}%")
    assert s["coverage_percent"] > 90 and s["coverage_percent"] - s["overall"]["score"] > 25


def test_qa_engineer_finds_dead_tests_and_weak_functions(before, ev):
    """TC-A02 | FR-11 | Positive | QA engineer: report points to specific weak places
    Pre: finished run on the weak suite
    Input: results.json
    Expected: weak functions are listed, survivors have hints, discount_rate boundaries are among them
    """
    s = load(before)["summary"]
    names = [f["function"] for f in s["weak_functions"]]
    ev(f"weakest: {names[:4]}")
    assert any(n.endswith("discount_rate") for n in names)
    assert all(x["hint"] for x in s["survivors"])


def test_student_improves_tests_and_score_rises(before, after, ev):
    """TC-A03 | FR-10 | Positive | Student: writing tests for survivors raises the mutation score
    Pre: weak suite run and improved suite run (extra tests written from the first report)
    Input: compare the two results
    Expected: more mutants killed, fewer survivors, higher score, same mutants generated
    """
    a, b = load(before)["summary"]["overall"], load(after)["summary"]["overall"]
    ev(f"before {a['score']}% ({a['survived']} survived) -> after {b['score']}% ({b['survived']} survived)")
    assert b["total"] == a["total"] and b["score"] > a["score"] and b["survived"] < a["survived"]


def test_team_lead_uses_threshold_as_release_gate(before, after, ev):
    """TC-A04 | FR-16 | BVA | Team lead: score threshold blocks weak suites and passes strong ones
    Pre: both runs finished
    Input: apply threshold 80 to both scores using the CLI rule (exit 3 when below)
    Expected: weak suite fails the gate, improved suite passes
    """
    a, b = load(before)["summary"]["overall"]["score"], load(after)["summary"]["overall"]["score"]
    ev(f"weak {a}% < 80 -> blocked; improved {b}% >= 80 -> passes")
    assert a < 80 <= b


def test_educator_can_read_a_mutant(before, ev):
    """TC-A05 | FR-12 | Positive | Educator: each mutant shows what changed and where
    Pre: results.json
    Input: inspect first mutants
    Expected: each has file, line, function, operator, description and original/mutated lines that differ
    """
    ms = load(before)["mutants"]
    assert ms and all(m["original_line"] != m["mutated_line"] and m["line"] > 0 and m["function"] for m in ms)
    ev(f"{len(ms)} mutants all described")
