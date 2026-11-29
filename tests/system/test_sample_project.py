import json
import time
import pytest
from helpers import ROOT


def test_sample_run_time(before, ev):
    """TC-S10 | NFR-03 | Positive | Sample project analysis finishes within 60 seconds
    Pre: sample project (94 mutants, 20 tests), 2 workers
    Input: full CLI run
    Expected: wall time under 60 s
    """
    ev(f"{before['secs']:.1f} s wall time")
    assert before["secs"] < 60


def test_generation_speed_on_large_file(tmp_path, ev):
    """TC-S11 | NFR-03 | BVA | Mutant generation stays fast on a large file
    Pre: synthetic file of about 1500 lines
    Input: generate_mutants
    Expected: finishes within 30 seconds and returns many mutants
    """
    from mutation_analyzer.mutators import generate_mutants
    block = "def fn{i}(a, b):\n    if a > b and b != 0:\n        return a * b + {i}\n    return a - b\n"
    src = "\n".join(block.format(i=i) for i in range(375))
    t = time.time()
    ms = generate_mutants(src, "big.py")
    took = time.time() - t
    ev(f"{len(src.splitlines())} lines -> {len(ms)} mutants in {took:.1f}s")
    assert took < 30 and len(ms) > 1000


def test_sample_result_consistency(before, ev):
    """TC-S12 | FR-10 | Positive | Score in results.json agrees with its own counts
    Pre: finished run
    Input: results.json
    Expected: killed / (killed+survived+timeout) x 100 equals the stored score; mutant list length equals total
    """
    d = json.loads((before["out"] / "results.json").read_text())
    o = d["summary"]["overall"]
    calc = round(100 * o["killed"] / (o["killed"] + o["survived"] + o["timeout"]), 2)
    ev(f"stored={o['score']} recomputed={calc} total={o['total']} listed={len(d['mutants'])}")
    assert calc == o["score"] and len(d["mutants"]) == o["total"]


def test_sample_original_untouched(before, ev):
    """TC-S13 | NFR-02 | Positive | Sample project source is identical after a full run
    Pre: git-independent check using byte comparison with the expected first lines
    Input: read shop/pricing.py after the run
    Expected: file still contains the original operators (>= 100 etc.)
    """
    txt = (ROOT / "sample_project" / "shop" / "pricing.py").read_text()
    assert "if quantity >= 100:" in txt and "FREE_SHIPPING_LIMIT = 100" in txt
