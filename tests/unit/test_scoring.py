import pytest
from types import SimpleNamespace as NS
from mutation_analyzer.scoring import score, summarize, HINTS
from mutation_analyzer.runner import classify, RunOutcome


def M(i, status, op="ROR", file="a.py", func="f", killed_by=()):
    return NS(id=i, status=status, operator=op, file=file, function=func, line=i, description="d",
              original_line="o", mutated_line="m", killed_by=list(killed_by))


def test_score_formula(ev):
    """TC-U22 | FR-10 | Positive | Mutation score formula
    Pre: none
    Input: killed=8, survived=2, timeout=0
    Expected: 80.0
    """
    ev(f"score(8,2,0) = {score(8, 2, 0)}")
    assert score(8, 2, 0) == 80.0


@pytest.mark.parametrize("k,s,t,exp", [(0, 0, 0, 0.0), (10, 0, 0, 100.0), (0, 10, 0, 0.0), (1, 2, 0, 33.33)])
def test_score_boundaries(k, s, t, exp, ev):
    """TC-U23 | FR-10 | BVA | Mutation score boundaries
    Pre: none
    Input: (0,0,0) (10,0,0) (0,10,0) (1,2,0)
    Expected: 0.0, 100.0, 0.0, 33.33 and no division by zero
    """
    assert score(k, s, t) == exp


def test_errors_excluded_timeouts_not_killed(ev):
    """TC-U24 | FR-10 | Positive | Errors are not valid mutants, timeouts count as not killed
    Pre: mutants with all four statuses
    Input: 6 killed, 2 survived, 1 timeout, 3 error
    Expected: valid=9, score=66.67
    """
    ms = [M(i, "killed") for i in range(6)] + [M(10, "survived"), M(11, "survived"), M(12, "timeout")] + \
         [M(20 + i, "error") for i in range(3)]
    o = summarize({"mutants": ms, "baseline": {}})["overall"]
    ev(f"valid={o['valid']} score={o['score']} total={o['total']}")
    assert o["valid"] == 9 and o["score"] == 66.67 and o["total"] == 12


@pytest.mark.parametrize("rc,timed,exp", [(0, False, "survived"), (1, False, "killed"), (2, False, "error"),
                                         (5, False, "error"), (1, True, "timeout"), (0, True, "timeout")])
def test_classify(rc, timed, exp):
    """TC-U25 | FR-08 | EP | Mapping of pytest exit codes to mutant status
    Pre: none
    Input: exit codes 0, 1, 2, 5 and a timeout flag
    Expected: survived, killed, error, error, timeout
    """
    assert classify(RunOutcome(rc, timed, 0.1)) == exp


def test_summarize_groups_and_weak_tests(ev):
    """TC-U26 | FR-11 | Positive | Grouping by file/operator/function, weak tests and hints
    Pre: mutants spread over two files and two operators
    Input: 4 mutants, tests t1 t2 t3 where t3 kills nothing
    Expected: per-file and per-operator scores, t3 listed as weak, survivors carry a hint
    """
    ms = [M(1, "killed", "ROR", "a.py", "f", ["t1"]), M(2, "survived", "ROR", "a.py", "f"),
          M(3, "killed", "CRP", "b.py", "g", ["t1", "t2"]), M(4, "survived", "CRP", "b.py", "g")]
    s = summarize({"mutants": ms, "baseline": {}, "all_tests": ["t1", "t2", "t3"]})
    ev(f"by_file={ {k: v['score'] for k, v in s['by_file'].items()} } weak={s['tests_that_killed_nothing']}")
    assert s["by_file"]["a.py"]["score"] == 50.0
    assert s["by_operator"]["CRP"]["killed"] == 1
    assert s["tests_that_killed_nothing"] == ["t3"]
    assert s["test_kills"]["t1"] == 2
    assert all(x["hint"] == HINTS[x["operator"]] for x in s["survivors"])
    assert s["weak_functions"][0]["score"] == 50.0


def test_hints_cover_every_operator():
    """TC-U32 | FR-11 | EP | Every mutation operator has an improvement hint
    Pre: none
    Input: HINTS and ALL_OPERATORS
    Expected: every Python operator and every named PIT operator has a hint, every hint is a non-empty sentence without placeholder text
    """
    from mutation_analyzer.mutators import ALL_OPERATORS
    from mutation_analyzer.java_pit import PIT_OPERATORS
    assert set(ALL_OPERATORS) <= set(HINTS)
    assert {c for c, _ in PIT_OPERATORS.values()} <= set(HINTS)
    assert all(h.endswith(".") and len(h) > 30 and "XX" not in h for h in HINTS.values())


def test_summary_counts_exact(ev):
    """TC-U33 | FR-10 | Positive | Overall counts are exactly the numbers that went in
    Pre: 4 killed, 3 survived, 2 timeout, 1 error
    Input: summarize
    Expected: total 10, valid 9, score 44.44, score with timeouts as killed 66.67, each count correct
    """
    ms = [M(i, "killed") for i in range(4)] + [M(10 + i, "survived") for i in range(3)] + \
         [M(20, "timeout"), M(21, "timeout"), M(30, "error")]
    o = summarize({"mutants": ms, "baseline": {}})["overall"]
    ev(o)
    assert o == {"total": 10, "valid": 9, "killed": 4, "survived": 3, "timeout": 2, "error": 1,
                 "score": 44.44, "score_timeouts_as_killed": 66.67}


def test_summary_weak_function_order_and_coverage_match(ev):
    """TC-U34 | FR-11 | BVA | Weakest functions come first, fully killed functions are left out, coverage is attached to the right file
    Pre: functions with 0 percent, 50 percent and 100 percent
    Input: mutants plus a baseline coverage block
    Expected: weak list is [zero, half], 100 percent function absent, a.py coverage 80.0
    """
    ms = [M(1, "survived", func="zero"), M(2, "killed", func="half"), M(3, "survived", func="half"),
          M(4, "killed", func="full")]
    cov = {"percent": 80.0, "files": {"pkg/a.py": {"percent": 80.0, "statements": 10, "missing": []}}}
    s = summarize({"mutants": ms, "baseline": {"coverage": cov}})
    names = [f["function"] for f in s["weak_functions"]]
    ev(names)
    assert names == ["a.py::zero", "a.py::half"]
    assert s["by_file"]["a.py"]["coverage"] == 80.0 and s["coverage_percent"] == 80.0
