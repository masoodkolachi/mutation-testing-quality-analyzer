"""Test execution module.

Runs the pytest suite on the original code (baseline) and then once per
mutant, inside a private copy of the project so the real files are never
touched. Each mutant is classified as killed / survived / timeout / error.
"""
from __future__ import annotations

import json
import os
import queue
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .mutators import Mutant, find_source_files, generate_for_files

IGNORE = ("__pycache__", "*.pyc", ".git", ".venv", "venv", ".pytest_cache",
          ".mypy_cache", "node_modules", ".coverage", "mutation_report*", "reports")


_NEW_GROUP = {"start_new_session": True} if os.name != "nt" else {}


class AnalyzerError(Exception):
    """Problem with the inputs (missing folders, failing baseline, ...)."""


@dataclass
class RunOutcome:
    returncode: int
    timed_out: bool
    duration: float
    total: int = 0
    failed: List[str] = field(default_factory=list)
    ids: List[str] = field(default_factory=list)
    output: str = ""


def _pytest_cmd(test_paths: List[str], junit: str, fast: bool, extra: Optional[List[str]] = None) -> List[str]:
    cmd = [sys.executable, "-m", "pytest", *test_paths, "-q", "--tb=no",
           "-p", "no:cacheprovider", f"--junitxml={junit}", *(extra or [])]
    if fast:
        cmd.append("-x")
    return cmd


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill the pytest process and anything it started (works on Linux, macOS and Windows)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run_pytest(workdir: Path, test_paths: List[str], timeout: float, fast: bool = False,
               prefix: Optional[List[str]] = None, extra: Optional[List[str]] = None) -> RunOutcome:
    junit = str(Path(workdir) / ".mtqa_junit.xml")
    if os.path.exists(junit):
        os.remove(junit)
    cmd = _pytest_cmd(test_paths, junit, fast, extra)
    if prefix:
        cmd = prefix + cmd[1:]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="")
    env.pop("PYTEST_DISABLE_PLUGIN_AUTOLOAD")
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=workdir, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, **_NEW_GROUP)
    timed_out = False
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(proc)
        out, _ = proc.communicate()
    duration = time.perf_counter() - start

    total, failed, ids = 0, [], []
    if os.path.exists(junit) and not timed_out:
        try:
            suite = ET.parse(junit).getroot()
            if suite.tag == "testsuites":
                suite = suite[0]
            total = int(suite.get("tests", 0))
            for tc in suite.iter("testcase"):
                ids.append(f"{tc.get('classname', '')}::{tc.get('name', '')}")
                if tc.find("failure") is not None or tc.find("error") is not None:
                    failed.append(f"{tc.get('classname', '')}::{tc.get('name', '')}")
        except ET.ParseError:
            pass
    return RunOutcome(proc.returncode, timed_out, duration, total, failed, ids, out or "")


def classify(outcome: RunOutcome) -> str:
    if outcome.timed_out:
        return "timeout"
    if outcome.returncode == 1:
        return "killed"
    if outcome.returncode == 0:
        return "survived"
    return "error"


def _copy_project(root: Path, dest: Path) -> None:
    shutil.copytree(root, dest, ignore=shutil.ignore_patterns(*IGNORE))


def run_baseline(root: Path, test_paths: List[str], source_dirs: List[str],
                 timeout: float = 300, with_coverage: bool = True, extra: Optional[List[str]] = None) -> dict:
    """Run the untouched suite. It must pass, otherwise mutation results mean nothing."""
    with tempfile.TemporaryDirectory(prefix="mtqa_base_") as tmp:
        work = Path(tmp) / "p"
        _copy_project(root, work)
        coverage = None
        if with_coverage:
            coverage = _try_coverage(work, test_paths, source_dirs, timeout, extra)
        out = run_pytest(work, test_paths, timeout, extra=extra)
    if out.timed_out:
        raise AnalyzerError("The baseline test run timed out. Fix or speed up the test suite first.")
    if out.returncode == 5:
        raise AnalyzerError("pytest collected no tests. Check the --tests path.")
    if out.returncode != 0:
        tail = "\n".join(out.output.strip().splitlines()[-15:])
        raise AnalyzerError("The baseline test run is not green, so mutation results would be "
                            "meaningless. Fix these failures first:\n" + tail)
    return {"duration": out.duration, "tests": out.total, "test_ids": out.ids, "coverage": coverage}


def _try_coverage(work: Path, test_paths: List[str], source_dirs: List[str], timeout: float, extra=None):
    try:
        import coverage  # noqa: F401
    except ImportError:
        return None
    # coverage's --source only accepts folders/packages; single files need --include
    dirs = [s for s in source_dirs if (work / s).is_dir()]
    files = [s for s in source_dirs if (work / s).is_file()]
    cmd = [sys.executable, "-m", "coverage", "run", "--branch"]
    if dirs:
        cmd.append("--source=" + ",".join(dirs))
    if files:
        cmd.append("--include=" + ",".join(str((work / f).resolve()) for f in files))
    cmd += ["-m", "pytest", *test_paths, "-q", "--tb=no", "-p", "no:cacheprovider", *(extra or [])]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        subprocess.run(cmd, cwd=work, env=env, capture_output=True, timeout=timeout)
        subprocess.run([sys.executable, "-m", "coverage", "json", "-o", "cov.json"],
                       cwd=work, env=env, capture_output=True, timeout=60)
        data = json.loads((work / "cov.json").read_text())
    except Exception:
        return None
    files = {}
    for name, info in data.get("files", {}).items():
        s = info["summary"]
        files[name] = {"percent": round(s["percent_covered"], 2),
                       "statements": s["num_statements"], "missing": s["missing_lines"]}
    return {"percent": round(data["totals"]["percent_covered"], 2), "files": files}


def analyze(
    root: Path,
    source: List[str],
    tests: List[str],
    operators: Optional[List[str]] = None,
    workers: int = 2,
    timeout_factor: float = 5.0,
    min_timeout: float = 5.0,
    max_mutants: Optional[int] = None,
    seed: int = 1,
    fast: bool = False,
    with_coverage: bool = True,
    pytest_args: Optional[List[str]] = None,
    progress: Optional[Callable[[int, int, Mutant], None]] = None,
) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise AnalyzerError(f"Project folder not found: {root}")
    src_paths = [root / s for s in source]
    for s in src_paths:
        if not s.exists():
            raise AnalyzerError(f"Source path not found: {s}")
    for t in tests:
        if not (root / t).exists():
            raise AnalyzerError(f"Tests path not found: {root / t}")
    if workers < 1:
        raise AnalyzerError("workers must be at least 1")

    files = find_source_files(src_paths)
    if not files:
        raise AnalyzerError("No Python source files found to mutate.")

    started = time.time()
    baseline = run_baseline(root, tests, source, with_coverage=with_coverage, extra=pytest_args)
    timeout = max(min_timeout, baseline["duration"] * timeout_factor)

    mutants, skipped = generate_for_files(files, root, operators)
    total_generated = len(mutants)
    if max_mutants is not None and len(mutants) > max_mutants:
        rnd = random.Random(seed)
        mutants = sorted(rnd.sample(mutants, max_mutants), key=lambda m: m.id)

    sources = {str(Path(f).resolve().relative_to(root)): Path(f).read_text(encoding="utf-8") for f in files}

    tmp_root = Path(tempfile.mkdtemp(prefix="mtqa_run_"))
    pool: "queue.Queue[Path]" = queue.Queue()
    try:
        for i in range(workers):
            d = tmp_root / f"w{i}"
            _copy_project(root, d)
            pool.put(d)

        done = {"n": 0}

        def work(m: Mutant) -> Mutant:
            wd = pool.get()
            try:
                target = wd / m.file
                original = target.read_text(encoding="utf-8")
                target.write_text(m.mutated_source, encoding="utf-8")
                try:
                    out = run_pytest(wd, tests, timeout, fast=fast, extra=pytest_args)
                finally:
                    target.write_text(original, encoding="utf-8")
                m.status = classify(out)
                m.duration = round(out.duration, 3)
                if m.status == "killed":
                    m.killed_by = out.failed
                elif m.status == "error":
                    m.detail = "\n".join(out.output.strip().splitlines()[-5:])
                elif m.status == "timeout":
                    m.detail = f"no result after {timeout:.1f}s"
            finally:
                pool.put(wd)
            done["n"] += 1
            if progress:
                progress(done["n"], len(mutants), m)
            return m

        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(work, mutants))
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    return {
        "meta": {
            "root": str(root), "source": source, "tests": tests,
            "operators": operators or "all", "workers": workers, "fast_mode": fast,
            "timeout_seconds": round(timeout, 2), "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started)),
            "elapsed_seconds": round(time.time() - started, 2),
            "generated_mutants": total_generated, "sampled": total_generated != len(mutants),
        },
        "baseline": baseline,
        "skipped_files": skipped,
        "all_tests": baseline["test_ids"],
        "files": sorted(sources),
        "mutants": mutants,
        "sources": sources,
    }
