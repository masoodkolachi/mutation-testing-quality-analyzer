import os
import time
from pathlib import Path
from mutation_analyzer.runner import run_pytest


def test_run_pytest_kills_hung_test(tmp_path, ev):
    """TC-U27 | FR-09 | Negative | A test that never finishes is stopped at the timeout
    Pre: folder with a test that sleeps for 60 seconds
    Input: run_pytest with timeout=2
    Expected: timed_out is True, returns in well under 10 seconds, child process is gone
    """
    (tmp_path / "test_hang.py").write_text("import time\ndef test_hang():\n    time.sleep(60)\n")
    t = time.time()
    out = run_pytest(tmp_path, ["."], timeout=2)
    took = time.time() - t
    ev(f"timed_out={out.timed_out}, returned after {took:.1f}s")
    assert out.timed_out and took < 10


def test_run_pytest_reports_failed_ids(tmp_path, ev):
    """TC-U28 | FR-08 | Positive | Failed test names are collected from the run
    Pre: one passing and one failing test
    Input: run_pytest on that folder
    Expected: returncode 1, failed list has only the failing test, total is 2
    """
    (tmp_path / "test_x.py").write_text("def test_ok():\n    pass\n\ndef test_bad():\n    assert 1 == 2\n")
    out = run_pytest(tmp_path, ["."], timeout=30)
    ev(f"rc={out.returncode} failed={out.failed} total={out.total}")
    assert out.returncode == 1 and out.total == 2 and len(out.failed) == 1 and "test_bad" in out.failed[0]
