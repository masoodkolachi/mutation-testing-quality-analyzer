"""Scoring and weak-test analysis."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, Iterable, List

from .mutators import OPERATOR_NAMES

HINTS = {
    "AOR": "Check the exact arithmetic result with a value where + and - (or * and /) give different answers.",
    "ROR": "Add boundary tests: the value just below, exactly on, and just above the comparison limit.",
    "LOR": "Add a case where only one of the two conditions is true, and one where only the other is true.",
    "CNO": "Add a test that takes the other branch of this condition and asserts on what happens there.",
    "RVR": "Assert on the returned value itself, not only that the call did not crash.",
    "MATH": "Assert the exact arithmetic result using values where the operators give different answers.",
    "CB": "Add boundary tests: the value just below, exactly on, and just above the limit.",
    "NC": "Add a test for the branch not taken and assert on what happens there.",
    "VMC": "Assert on the side effect of the removed call (state change, output, interaction).",
    "NVC": "Assert on the value that the removed call would have produced.",
    "INC": "Assert the value after the increment or decrement.",
    "RV": "Assert on the returned value itself, not only that the call did not fail.",
    "EOR": "Assert that the result is not empty and check its contents.",
    "TR": "Add a case where the method should return false and assert it.",
    "FR": "Add a case where the method should return true and assert it.",
    "NR": "Assert that the returned object is not null and check its fields.",
    "PR": "Assert the exact returned number, using inputs that do not give 0.",
    "RC": "Add tests where the condition is true and false and check the outcome of each.",
    "CC": "Assert on the object created by the removed constructor call.",
    "RI": "Assert the value of the variable after the increment that was removed.",
    "AP": "Use arguments where returning the input unchanged would give a different result.",
    "NRM": "Assert on the result of the call, not only on the receiver object.",
    "SW": "Add a test for each switch case and the default, and check the outcome of each.",
    "MV": "Assert on the field value that the removed assignment would have set.",
    "INV": "Assert the sign of the result using a negative and a positive input.",
    "ICM": "Use inputs that depend on this constant so a changed value gives a different result.",
    "CRP": "Use inputs that depend on this constant so a changed value gives a different result.",
}


def score(killed: int, survived: int, timeout: int) -> float:
    """Mutation score (%) = killed / valid mutants * 100. Errors are not valid mutants."""
    valid = killed + survived + timeout
    if valid == 0:
        return 0.0
    return round(100.0 * killed / valid, 2)


def _counts(mutants: Iterable) -> dict:
    c = Counter(m.status for m in mutants)
    killed, survived, timeout, error = c["killed"], c["survived"], c["timeout"], c["error"]
    valid = killed + survived + timeout
    return {
        "total": killed + survived + timeout + error + c["pending"],
        "valid": valid, "killed": killed, "survived": survived,
        "timeout": timeout, "error": error,
        "score": score(killed, survived, timeout),
        "score_timeouts_as_killed": score(killed + timeout, survived, 0),
    }


def summarize(result: dict) -> dict:
    mutants = result["mutants"]
    overall = _counts(mutants)

    by_file, by_op, by_func = {}, {}, {}
    groups = defaultdict(list)
    for m in mutants:
        groups[("f", m.file)].append(m)
        groups[("o", m.operator)].append(m)
        groups[("fn", f"{m.file}::{m.function}")].append(m)
    for (kind, key), ms in groups.items():
        c = _counts(ms)
        if kind == "f":
            by_file[key] = c
        elif kind == "o":
            c["name"] = OPERATOR_NAMES.get(key, key)
            by_op[key] = c
        else:
            by_func[key] = c

    cov = (result.get("baseline") or {}).get("coverage")
    if cov:
        for f, c in by_file.items():
            for cf, info in cov["files"].items():
                if cf.replace("\\", "/").endswith(f.replace("\\", "/")) or f.endswith(cf):
                    c["coverage"] = info["percent"]

    # test effectiveness
    kills = Counter()
    for m in mutants:
        for t in m.killed_by:
            kills[t] += 1
    tests_seen = set(kills)
    weak_tests = []
    all_tests = result.get("all_tests") or []
    for t in all_tests:
        if kills[t] == 0:
            weak_tests.append(t)

    survivors = []
    for m in mutants:
        if m.status in ("survived", "timeout"):
            survivors.append({
                "id": m.id, "file": m.file, "line": m.line, "function": m.function,
                "operator": m.operator, "description": m.description,
                "original": m.original_line, "mutated": m.mutated_line,
                "status": m.status, "hint": HINTS.get(m.operator, ""),
            })

    weak_funcs = sorted(
        ({"function": k, **v} for k, v in by_func.items() if v["valid"] > 0 and v["score"] < 100),
        key=lambda d: (d["score"], -d["survived"]),
    )

    return {
        "overall": overall,
        "by_file": by_file,
        "by_operator": by_op,
        "by_function": by_func,
        "weak_functions": weak_funcs,
        "test_kills": dict(kills.most_common()),
        "tests_that_killed_nothing": weak_tests,
        "survivors": survivors,
        "coverage_percent": cov["percent"] if cov else None,
    }
