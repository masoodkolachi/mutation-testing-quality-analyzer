import json
import subprocess
import sys
from pathlib import Path

from helpers import TINY_SRC, STRONG_TESTS, WEAK_TESTS, ROOT


def cli(*args, cwd=None):
    return subprocess.run([sys.executable, "-m", "mutation_analyzer", *args], capture_output=True, text=True,
                          cwd=cwd or ROOT, timeout=300)


def proj(make_project, tests):
    return make_project({"calc.py": TINY_SRC, "tests/test_calc.py": tests})


def test_cli_run_writes_report(make_project, tmp_path, ev):
    """TC-I15 | FR-01 | Positive | One command produces the full report
    Pre: tiny project
    Input: run --project P --source calc.py --tests tests --out OUT
    Expected: exit code 0, summary printed, three report files created
    """
    out = tmp_path / "out"
    r = cli("run", "--project", str(proj(make_project, WEAK_TESTS)), "--source", "calc.py",
            "--tests", "tests", "--out", str(out), "--quiet", "--no-coverage")
    ev(f"exit={r.returncode}, files={sorted(p.name for p in out.iterdir())}")
    assert r.returncode == 0 and "MUTATION SCORE" in r.stdout
    assert (out / "report.html").exists() and (out / "results.json").exists()


def test_cli_fail_under(make_project, tmp_path, ev):
    """TC-I16 | FR-16 | BVA | --fail-under works as a quality gate
    Pre: weak project with a score below 100 and strong project with 100
    Input: --fail-under 100 on the weak project, then on the strong one
    Expected: exit code 3 for the weak project, 0 for the strong one
    """
    args = ["--source", "calc.py", "--tests", "tests", "--quiet", "--no-coverage", "--fail-under", "100"]
    weak = cli("run", "--project", str(proj(make_project, WEAK_TESTS)), "--out", str(tmp_path / "a"), *args)
    strong = cli("run", "--project", str(make_project({"calc.py": TINY_SRC, "tests/test_calc.py": STRONG_TESTS},
                                                       name="p2")), "--out", str(tmp_path / "b"), *args)
    ev(f"weak exit={weak.returncode}, strong exit={strong.returncode}")
    assert weak.returncode == 3 and strong.returncode == 0


def test_cli_bad_path_exit_2(make_project, tmp_path, ev):
    """TC-I17 | FR-17 | Negative | Wrong path gives exit code 2 and a readable message, not a traceback
    Pre: none
    Input: --source missing.py
    Expected: exit code 2, 'error:' on stderr, no Traceback
    """
    r = cli("run", "--project", str(proj(make_project, STRONG_TESTS)), "--source", "missing.py",
            "--tests", "tests", "--out", str(tmp_path / "o"), "--quiet")
    ev(f"exit={r.returncode} stderr={r.stderr.strip()[:80]}")
    assert r.returncode == 2 and "error:" in r.stderr and "Traceback" not in r.stderr


def test_cli_list_does_not_run_tests(make_project, ev):
    """TC-I18 | FR-01 | Positive | list shows mutants without running any tests
    Pre: tiny project
    Input: list --source calc.py
    Expected: exit 0, one line per mutant and a total line
    """
    r = cli("list", "--project", str(proj(make_project, STRONG_TESTS)), "--source", "calc.py")
    ev(r.stdout.strip().splitlines()[-1])
    assert r.returncode == 0 and "mutants in 1 file" in r.stdout and "[ROR]" in r.stdout


def test_cli_operator_filter(make_project, tmp_path, ev):
    """TC-I19 | FR-03 | EP | --operators limits the run to chosen operators
    Pre: tiny project
    Input: --operators ROR
    Expected: results.json contains only ROR mutants
    """
    out = tmp_path / "o"
    cli("run", "--project", str(proj(make_project, STRONG_TESTS)), "--source", "calc.py", "--tests", "tests",
        "--out", str(out), "--operators", "ROR", "--quiet", "--no-coverage")
    data = json.loads((out / "results.json").read_text())
    ops = {m["operator"] for m in data["mutants"]}
    ev(f"operators in report: {ops}")
    assert ops == {"ROR"}


def test_cli_version():
    """TC-I20 | FR-17 | Positive | --version prints the version
    Pre: none
    Input: --version
    Expected: exit 0 and a version number
    """
    r = cli("--version")
    assert r.returncode == 0 and r.stdout.strip()[0].isdigit()


def test_result_files_have_expected_content(make_project, tmp_path, ev):
    """TC-I21 | FR-14 | Positive | JSON and text outputs contain the agreed fields
    Pre: finished run on the tiny project
    Input: read results.json and summary.txt
    Expected: JSON has meta, baseline, summary and mutants with the required keys; text has score, by-file and by-operator sections
    """
    out = tmp_path / "o"
    cli("run", "--project", str(proj(make_project, WEAK_TESTS)), "--source", "calc.py", "--tests", "tests",
        "--out", str(out), "--quiet", "--no-coverage")
    d = json.loads((out / "results.json").read_text())
    txt = (out / "summary.txt").read_text()
    need = {"id", "file", "line", "function", "operator", "description", "original_line", "mutated_line", "status"}
    ev(f"top-level keys {sorted(d)}; mutant keys ok={need <= set(d['mutants'][0])}")
    assert {"meta", "baseline", "summary", "mutants"} <= set(d) and need <= set(d["mutants"][0])
    assert "MUTATION SCORE" in txt and "By file:" in txt and "By operator:" in txt


def test_runtime_uses_only_standard_library(ev):
    """TC-I22 | NFR-05 | Positive | The tool needs nothing beyond Python and pytest to run
    Pre: package source files
    Input: scan every import in mutation_analyzer
    Expected: only standard-library modules, other package modules, or the optional coverage package (inside try/except)
    """
    import ast
    import sys
    bad = []
    for f in (ROOT / "mutation_analyzer").glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text())):
            names = []
            if isinstance(n, ast.Import):
                names = [a.name.split(".")[0] for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                names = [n.module.split(".")[0]]
            bad += [(f.name, x) for x in names if x not in sys.stdlib_module_names and x != "coverage"]
    ev(f"non-stdlib imports: {bad}")
    assert bad == []


def test_cli_main_in_process(make_project, tmp_path, capsys, ev):
    """TC-I23 | FR-17 | Positive | main() returns the documented exit codes when called directly
    Pre: tiny project
    Input: main(["list", ...]), main(["run", ...]) and main(["run", ...]) with a missing source
    Expected: 0, 0 and 2
    """
    from mutation_analyzer.cli import main
    root = str(proj(make_project, STRONG_TESTS))
    a = main(["list", "--project", root, "--source", "calc.py"])
    b = main(["run", "--project", root, "--source", "calc.py", "--tests", "tests", "--out", str(tmp_path / "o"),
              "--quiet", "--no-coverage"])
    c = main(["run", "--project", root, "--source", "nope.py", "--tests", "tests", "--out", str(tmp_path / "o2"),
              "--quiet"])
    ev(f"exit codes: {a}, {b}, {c}")
    assert (a, b, c) == (0, 0, 2)
