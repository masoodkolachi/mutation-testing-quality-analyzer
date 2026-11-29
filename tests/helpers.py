import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TINY_SRC = """
def is_adult(age):
    return age >= 18


def add(a, b):
    return a + b
"""

STRONG_TESTS = """
from calc import is_adult, add

def test_adult_boundary():
    assert is_adult(18) is True
    assert is_adult(17) is False

def test_add():
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
"""

WEAK_TESTS = """
from calc import is_adult, add

def test_adult_runs():
    assert is_adult(30)

def test_add_runs():
    assert add(2, 3) is not None
"""
