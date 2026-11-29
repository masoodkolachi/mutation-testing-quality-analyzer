"""Shared fixtures and the test-case recorder.

Every test docstring starts with a header line:
    TC-U01 | FR-03 | Positive | Short title
followed by Pre:, Input:, Expected: lines. The recorder reads those headers and
writes the real execution result of each test case to a JSON file, which the
report generator uses. Nothing in the reports is typed in by hand.
"""
import json
import re
import sys
import textwrap
import time
from pathlib import Path

import pytest

from helpers import ROOT  # noqa: F401  (also puts the project root on sys.path)

HEADER = re.compile(r"^\s*(TC-[A-Z]\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$", re.M)
_results = {}


def pytest_addoption(parser):
    parser.addoption("--tc-out", default=None, help="write per-test-case results to this JSON file")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    doc = getattr(getattr(item, "function", None), "__doc__", None) or ""
    m = HEADER.search(doc)
    if not m:
        return
    tc = m.group(1)
    entry = _results.setdefault(tc, {"id": tc, "req": m.group(2), "technique": m.group(3),
                                     "title": m.group(4), "runs": 0, "failed": 0, "skipped": 0,
                                     "duration": 0.0, "notes": [], "failure": "", "node": item.nodeid.split("[")[0]})
    if rep.when == "call":
        entry["runs"] += 1
        entry["duration"] += rep.duration
        notes = getattr(item, "_ev", [])
        for n in notes:
            if n not in entry["notes"]:
                entry["notes"].append(n)
        if rep.failed:
            entry["failed"] += 1
            if not entry["failure"]:
                entry["failure"] = str(rep.longrepr.reprcrash.message if hasattr(rep.longrepr, "reprcrash") else rep.longrepr)[:300]
        elif rep.skipped:
            entry["skipped"] += 1
    elif rep.when == "setup" and rep.failed:
        entry["runs"] += 1
        entry["failed"] += 1
        entry["failure"] = entry["failure"] or "setup error"


def pytest_sessionfinish(session, exitstatus):
    out = session.config.getoption("--tc-out")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        for e in _results.values():
            e["duration"] = round(e["duration"], 3)
        Path(out).write_text(json.dumps(sorted(_results.values(), key=lambda e: e["id"]), indent=2))


@pytest.fixture
def ev(request):
    """Record what was actually observed (shown as 'Actual result' in the report)."""
    notes = []
    request.node._ev = notes
    return lambda text: notes.append(str(text))


def write_tree(base: Path, files: dict):
    for rel, content in files.items():
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(content), encoding="utf-8")


@pytest.fixture
def make_project(tmp_path):
    def _make(files, name="proj"):
        root = tmp_path / name
        root.mkdir(exist_ok=True)
        write_tree(root, files)
        return root
    return _make



SAMPLE = ROOT / "sample_project"
import subprocess



def run_cli(out, tests, extra=()):
    t = time.time()
    r = subprocess.run([sys.executable, "-m", "mutation_analyzer", "run", "--project", str(SAMPLE),
                        "--source", "shop", "--tests", *tests, "--out", str(out), "--quiet", *extra],
                       capture_output=True, text=True, cwd=ROOT, timeout=600)
    return r, time.time() - t


@pytest.fixture(scope="session")
def before(tmp_path_factory):
    out = tmp_path_factory.mktemp("before")
    r, secs = run_cli(out, ["tests"])
    assert r.returncode == 0, r.stderr
    return {"out": out, "secs": secs, "stdout": r.stdout}


@pytest.fixture(scope="session")
def after(tmp_path_factory):
    out = tmp_path_factory.mktemp("after")
    r, secs = run_cli(out, ["tests", "tests_extra"])
    assert r.returncode == 0, r.stderr
    return {"out": out, "secs": secs, "stdout": r.stdout}


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    pg = browser.new_page(viewport={"width": 1280, "height": 900})
    pg.errors = []
    pg.requests = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" else None)
    pg.on("request", lambda r: pg.requests.append(r.url))
    yield pg
    pg.close()
