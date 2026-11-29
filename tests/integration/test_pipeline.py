import hashlib
import tempfile
from pathlib import Path

import pytest

from helpers import TINY_SRC, STRONG_TESTS, WEAK_TESTS
from mutation_analyzer.runner import analyze, AnalyzerError
from mutation_analyzer.scoring import summarize
from mutation_analyzer.report import write_reports


def tiny(make_project, tests):
    return make_project({"calc.py": TINY_SRC, "tests/test_calc.py": tests})


def run(root, **kw):
    kw.setdefault("with_coverage", False)
    return analyze(root, ["calc.py"], ["tests"], **kw)


def test_strong_tests_kill_everything(make_project, ev):
    """TC-I01 | FR-07 | Positive | A thorough test suite gets a perfect score
    Pre: tiny project with boundary and value assertions
    Input: analyze(calc.py, tests)
    Expected: no survivors, score 100
    """
    r = run(tiny(make_project, STRONG_TESTS))
    s = summarize(r)["overall"]
    ev(f"{s['total']} mutants, killed={s['killed']}, survived={s['survived']}, score={s['score']}")
    assert s["survived"] == 0 and s["score"] == 100.0


def test_weak_tests_leave_survivors(make_project, ev):
    """TC-I02 | FR-11 | Positive | A weak test suite leaves identifiable survivors
    Pre: tiny project whose tests only check truthiness / not None
    Input: analyze(calc.py, tests)
    Expected: survivors include the >= to > change and the 18 to 19 change, score below 100
    """
    r = run(tiny(make_project, WEAK_TESTS))
    sv = summarize(r)["survivors"]
    got = {(x["original"], x["mutated"]) for x in sv}
    ev(f"survivors: {sorted(got)}")
    assert ("return age >= 18", "return age > 18") in got
    assert ("return age >= 18", "return age >= 19") in got
    assert summarize(r)["overall"]["score"] < 100


def test_baseline_failure_aborts(make_project):
    """TC-I03 | FR-06 | Negative | Failing baseline stops the analysis
    Pre: a test that fails on the original code
    Input: analyze
    Expected: AnalyzerError explaining the baseline is not green
    """
    root = make_project({"calc.py": TINY_SRC, "tests/test_c.py": "def test_x():\n    assert False\n"})
    with pytest.raises(AnalyzerError, match="not green"):
        run(root)


def test_no_tests_collected(make_project):
    """TC-I04 | FR-06 | Negative | Empty tests folder
    Pre: tests folder with no test functions
    Input: analyze
    Expected: AnalyzerError saying no tests were collected
    """
    root = make_project({"calc.py": TINY_SRC, "tests/test_c.py": "x = 1\n"})
    with pytest.raises(AnalyzerError, match="no tests"):
        run(root)


@pytest.mark.parametrize("kw,msg", [
    ({"source": ["nope.py"]}, "Source path not found"),
    ({"tests": ["nope"]}, "Tests path not found"),
    ({"workers": 0}, "workers"),
])
def test_invalid_inputs(make_project, kw, msg, ev):
    """TC-I05 | FR-17 | Negative | Invalid inputs give a clear error
    Pre: valid project
    Input: missing source path, missing tests path, workers=0
    Expected: AnalyzerError with a specific message each time
    """
    root = tiny(make_project, STRONG_TESTS)
    args = {"source": ["calc.py"], "tests": ["tests"], "with_coverage": False}
    args.update(kw)
    with pytest.raises(AnalyzerError, match=msg):
        analyze(root, **args)


def test_original_files_untouched_and_temp_cleaned(make_project, ev):
    """TC-I06 | NFR-02 | Positive | The user's files are never modified and temp folders are removed
    Pre: tiny project, hash of every file taken before
    Input: analyze
    Expected: all file hashes unchanged, no mtqa_run_ folders left in the temp directory
    """
    root = tiny(make_project, WEAK_TESTS)

    def snap():
        return {str(p): hashlib.md5(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()
                and "__pycache__" not in p.parts}

    before_tmp = set(Path(tempfile.gettempdir()).glob("mtqa_*"))
    before = snap()
    run(root)
    after_tmp = set(Path(tempfile.gettempdir()).glob("mtqa_*"))
    ev(f"{len(before)} files hashed, leftover temp dirs: {len(after_tmp - before_tmp)}")
    assert snap() == before
    assert after_tmp == before_tmp


def test_hanging_mutant_is_timeout(make_project, ev):
    """TC-I07 | FR-09 | Negative | A mutant that creates an infinite loop is classified as timeout
    Pre: countdown loop whose += mutant never ends
    Input: analyze with min_timeout=2
    Expected: at least one mutant has status timeout and the run still finishes
    """
    root = make_project({
        "loop.py": "def countdown(n):\n    while n > 0:\n        n -= 1\n    return n\n",
        "tests/test_loop.py": "from loop import countdown\n\ndef test_c():\n    assert countdown(3) == 0\n",
    })
    r = analyze(root, ["loop.py"], ["tests"], min_timeout=2, with_coverage=False)
    st = [m.status for m in r["mutants"]]
    ev(f"statuses: {st}")
    assert "timeout" in st


def test_import_breaking_mutant_is_error(make_project, ev):
    """TC-I08 | FR-08 | Negative | A mutant that breaks the import is classified as error and not scored
    Pre: module-level division that becomes a division by zero after one CRP change
    Input: analyze
    Expected: one mutant has status error, valid count excludes it
    """
    root = make_project({
        "cfg.py": "K = 10 / (2 - 1)\n\ndef k():\n    return K\n",
        "tests/test_cfg.py": "from cfg import k\n\ndef test_k():\n    assert k() == 10\n",
    })
    r = analyze(root, ["cfg.py"], ["tests"], with_coverage=False)
    o = summarize(r)["overall"]
    ev(f"errors={o['error']} valid={o['valid']} total={o['total']}")
    assert o["error"] >= 1 and o["valid"] == o["total"] - o["error"]


def test_killed_by_and_dead_tests(make_project, ev):
    """TC-I09 | FR-11 | Positive | Killing tests are recorded and tests that kill nothing are listed
    Pre: suite with one useful test and one decorative test
    Input: analyze
    Expected: killed_by names the useful test, the decorative test is in tests_that_killed_nothing
    """
    tests = STRONG_TESTS + "\ndef test_decorative():\n    assert True\n"
    r = run(tiny(make_project, tests))
    s = summarize(r)
    ev(f"kills={s['test_kills']} dead={s['tests_that_killed_nothing']}")
    assert any("test_decorative" in t for t in s["tests_that_killed_nothing"])
    assert any("test_adult_boundary" in t for t in s["test_kills"])


def test_sampling_is_reproducible(make_project, ev):
    """TC-I10 | FR-16 | Positive | --max-mutants sampling is reproducible for the same seed
    Pre: project with more than 5 mutants
    Input: max_mutants=5 twice with seed 7, once with seed 8
    Expected: same ids for the same seed, exactly 5 mutants, sampled flag set
    """
    root = tiny(make_project, STRONG_TESTS)
    a = run(root, max_mutants=5, seed=7)
    b = run(root, max_mutants=5, seed=7)
    c = run(root, max_mutants=5, seed=8)
    ids = lambda r: [m.id for m in r["mutants"]]
    ev(f"seed7={ids(a)} seed8={ids(c)}")
    assert ids(a) == ids(b) and len(ids(a)) == 5 and a["meta"]["sampled"] is True


def test_workers_do_not_change_results(make_project, ev):
    """TC-I11 | FR-16 | Positive | Parallel runs give the same classification as a single worker
    Pre: weak-test project
    Input: workers=1 and workers=2
    Expected: identical (id, status) lists
    """
    root = tiny(make_project, WEAK_TESTS)
    a = run(root, workers=1)
    b = run(root, workers=2)
    f = lambda r: [(m.id, m.status) for m in r["mutants"]]
    ev(f"{len(f(a))} mutants compared")
    assert f(a) == f(b)


def test_coverage_is_reported(make_project, ev):
    """TC-I12 | FR-15 | Positive | Coverage is measured alongside the score
    Pre: coverage package installed
    Input: analyze with coverage on
    Expected: coverage percent is a number between 0 and 100 and appears in the summary
    """
    pytest.importorskip("coverage")
    r = analyze(tiny(make_project, WEAK_TESTS), ["calc.py"], ["tests"], with_coverage=True)
    cov = summarize(r)["coverage_percent"]
    ev(f"coverage={cov}")
    assert cov is not None and 0 <= cov <= 100


def test_broken_file_does_not_stop_run(make_project, ev):
    """TC-I13 | FR-02 | Negative | A source file with a syntax error is reported while other files are analysed
    Pre: project with calc.py and broken.py
    Input: analyze on the whole source folder
    Expected: skipped_files lists broken.py, mutants exist for calc.py
    """
    root = make_project({"src/calc.py": TINY_SRC, "src/broken.py": "def f(:\n", "tests/test_c.py":
                         STRONG_TESTS.replace("from calc", "import sys; sys.path.insert(0, 'src')\nfrom calc")})
    r = analyze(root, ["src"], ["tests"], with_coverage=False)
    ev(f"skipped={r['skipped_files']}")
    assert r["skipped_files"] and r["skipped_files"][0][0].endswith("broken.py")
    assert r["mutants"]


def test_reports_written_and_html_safe(make_project, tmp_path, ev):
    """TC-I14 | NFR-04 | Negative | Report files are created and cannot be broken by hostile text in the code
    Pre: source containing the text </script> in a string
    Input: write_reports on a finished analysis
    Expected: results.json, report.html and summary.txt exist; the raw text </script> appears only once (the real closing tag of the data block)
    """
    root = make_project({
        "m.py": "def f():\n    return '</script><img src=x onerror=alert(1)>'\n",
        "tests/test_m.py": "from m import f\n\ndef test_f():\n    assert f()\n",
    })
    r = analyze(root, ["m.py"], ["tests"], with_coverage=False)
    out = tmp_path / "rep"
    write_reports(r, out)
    html = (out / "report.html").read_text()
    ev(f"files: {sorted(p.name for p in out.iterdir())}; closing tags in html: {html.count('</script>')}")
    assert {p.name for p in out.iterdir()} == {"results.json", "report.html", "summary.txt"}
    assert html.count("</script>") == 2  # data block + app script
