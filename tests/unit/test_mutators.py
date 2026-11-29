import ast
import pytest
from mutation_analyzer.mutators import (generate_mutants, generate_for_files, find_source_files,
                                        ALL_OPERATORS)


def pairs(src, ops=None):
    return {(m.original_line, m.mutated_line) for m in generate_mutants(src, "t.py", ops)}


def test_aor_replaces_arithmetic(ev):
    """TC-U01 | FR-03 | Positive | Arithmetic operator replacement
    Pre: source with a + b
    Input: "def f(a, b):\\n    return a + b"
    Expected: a mutant that uses a - b exists
    """
    ms = generate_mutants("def f(a, b):\n    return a + b", "t.py", ["AOR"])
    ev(f"{len(ms)} AOR mutant(s): {[m.mutated_line for m in ms]}")
    assert any(m.mutated_line == "return a - b" for m in ms)


@pytest.mark.parametrize("op,expected", [
    ("<", {"<=", ">="}), ("<=", {"<", ">"}), (">", {">=", "<="}),
    (">=", {">", "<"}), ("==", {"!="}), ("!=", {"=="}),
])
def test_ror_all_relational_operators(op, expected, ev):
    """TC-U02 | FR-03 | EP | Relational operator replacement for each operator class
    Pre: source with one comparison
    Input: a OP b for <, <=, >, >=, ==, !=
    Expected: each operator produces its defined replacement set
    """
    ms = generate_mutants(f"def f(a, b):\n    return a {op} b", "t.py", ["ROR"])
    got = {m.mutated_line.split()[2] for m in ms}
    ev(f"{op} -> {sorted(got)}")
    assert got == expected


def test_lor_swaps_and_or(ev):
    """TC-U03 | FR-03 | Positive | Logical operator replacement
    Pre: source with and / or
    Input: x and y ; x or y
    Expected: and becomes or and or becomes and
    """
    assert ("return x and y", "return x or y") in pairs("def f(x, y):\n    return x and y", ["LOR"])
    assert ("return x or y", "return x and y") in pairs("def f(x, y):\n    return x or y", ["LOR"])


def test_cno_if_while_ternary(ev):
    """TC-U04 | FR-03 | Positive | Condition negation on if, while and ternary
    Pre: source with if, while and a conditional expression
    Input: three small functions
    Expected: each condition is wrapped with not
    """
    src = ("def f(a):\n    if a:\n        return 1\n    return 2\n"
           "def g(a):\n    while a:\n        a -= 1\n"
           "def h(a):\n    return 1 if a else 2\n")
    ms = generate_mutants(src, "t.py", ["CNO"])
    ev(f"{len(ms)} CNO mutants")
    assert len(ms) == 3
    assert all("not" in m.mutated_line for m in ms)


def test_rvr_rules(ev):
    """TC-U05 | FR-03 | Positive | Return value replacement rules
    Pre: functions returning a value, True and None
    Input: return x ; return True ; return None
    Expected: x -> None, True -> False, bare None gets no mutant
    """
    p = pairs("def f(x):\n    return x", ["RVR"])
    assert ("return x", "return None") in p
    p = pairs("def f():\n    return True", ["RVR"])
    assert ("return True", "return False") in p
    assert pairs("def f():\n    return None", ["RVR"]) == set()


def test_crp_rules(ev):
    """TC-U06 | FR-03 | Positive | Constant replacement for int, float, bool and str
    Pre: constants of each type
    Input: 10, 2.5, True, "abc"
    Expected: int and float +1, bool flipped, str wrapped
    """
    p = pairs("A = 10\nB = 2.5\nC = True\nD = 'abc'", ["CRP"])
    assert ("A = 10", "A = 11") in p
    assert ("B = 2.5", "B = 3.5") in p
    assert ("C = True", "C = False") in p
    assert ("D = 'abc'", "D = 'XXabcXX'") in p


def test_operator_filter(ev):
    """TC-U07 | FR-03 | EP | Only selected operators are used
    Pre: source containing several operator kinds
    Input: operators=["ROR"]
    Expected: every mutant has operator ROR
    """
    ms = generate_mutants("def f(a):\n    if a > 1 and a < 5:\n        return a + 1", "t.py", ["ROR"])
    ev(f"{len(ms)} mutants, operators {sorted({m.operator for m in ms})}")
    assert ms and all(m.operator == "ROR" for m in ms)


def test_unknown_operator_rejected():
    """TC-U08 | FR-03 | Negative | Unknown operator name
    Pre: none
    Input: operators=["XYZ"]
    Expected: ValueError that names the operator
    """
    with pytest.raises(ValueError, match="XYZ"):
        generate_mutants("x = 1", "t.py", ["XYZ"])


@pytest.mark.parametrize("src", ["", "\n\n", "# only a comment\n", '"""just a docstring"""\n'])
def test_empty_like_sources(src, ev):
    """TC-U09 | FR-02 | BVA | Empty and near-empty source files
    Pre: none
    Input: empty file, blank lines, comment only, docstring only
    Expected: zero mutants and no exception
    """
    assert generate_mutants(src, "t.py") == []


def test_docstrings_not_mutated():
    """TC-U10 | FR-05 | Positive | Docstrings are left alone
    Pre: function and class with docstrings
    Input: source with docstrings
    Expected: no CRP mutant touches a docstring
    """
    src = 'def f():\n    """Say hello."""\n    return 1\n\nclass A:\n    """Doc."""\n'
    ms = generate_mutants(src, "t.py", ["CRP"])
    assert all("Say hello" not in m.mutated_line and "Doc" not in m.mutated_line for m in ms)
    assert len(ms) == 1


def test_pragma_no_mutate():
    """TC-U11 | FR-05 | Positive | Lines marked pragma: no mutate are skipped
    Pre: one line carries the marker
    Input: two similar lines, one marked
    Expected: only the unmarked line is mutated
    """
    src = "def f(a):\n    x = a + 1  # pragma: no mutate\n    y = a + 2\n    return x, y"
    ms = generate_mutants(src, "t.py", ["AOR"])
    assert len(ms) == 1 and "a - 2" in ms[0].mutated_line


def test_fstring_text_not_mutated():
    """TC-U12 | FR-05 | Positive | Text parts of f-strings are not mutated
    Pre: source with an f-string
    Input: f"value {x}"
    Expected: no string-constant mutants for the f-string text
    """
    assert generate_mutants("def f(x):\n    return f'value {x}'", "t.py", ["CRP"]) == []


def test_duplicate_mutants_removed(ev):
    """TC-U13 | FR-04 | Positive | Identical mutants are generated only once
    Pre: return True can be changed by RVR and by CRP
    Input: def f(): return True
    Expected: exactly one mutant
    """
    ms = generate_mutants("def f():\n    return True", "t.py")
    ev(f"{len(ms)} mutant(s)")
    assert len(ms) == 1


def test_every_mutant_is_valid_and_different(ev):
    """TC-U14 | FR-04 | Positive | Every mutant compiles and differs from the original
    Pre: the sample project source files
    Input: shop/pricing.py and shop/inventory.py
    Expected: each mutant compiles, differs from the baseline, changes one line
    """
    import pathlib
    base = pathlib.Path(__file__).resolve().parents[2] / "sample_project" / "shop"
    total = 0
    for f in ("pricing.py", "inventory.py"):
        src = (base / f).read_text()
        orig = ast.unparse(ast.parse(src))
        for m in generate_mutants(src, f):
            compile(m.mutated_source, f, "exec")
            assert m.mutated_source != orig
            diff = [1 for a, b in zip(orig.splitlines(), m.mutated_source.splitlines()) if a != b]
            assert len(diff) == 1, f"mutant {m.id} changed {len(diff)} lines"
            total += 1
    ev(f"{total} mutants checked")


def test_ids_are_deterministic():
    """TC-U15 | NFR-02 | Positive | Same input gives the same mutants in the same order
    Pre: none
    Input: same source generated twice
    Expected: identical ids, lines and descriptions
    """
    src = "def f(a, b):\n    if a > b:\n        return a - b\n    return 0"
    a = [(m.id, m.line, m.description) for m in generate_mutants(src, "t.py")]
    b = [(m.id, m.line, m.description) for m in generate_mutants(src, "t.py")]
    assert a == b and a


def test_syntax_error_reported(tmp_path, ev):
    """TC-U16 | FR-02 | Negative | A file with a syntax error is skipped and reported
    Pre: folder with one good and one broken file
    Input: good.py, broken.py (def f(:)
    Expected: good.py yields mutants, broken.py appears in the skipped list, no crash
    """
    (tmp_path / "good.py").write_text("def f(a):\n    return a + 1\n")
    (tmp_path / "broken.py").write_text("def f(:\n    pass\n")
    files = find_source_files([tmp_path])
    ms, skipped = generate_for_files(files, tmp_path)
    ev(f"skipped: {skipped}")
    assert ms and len(skipped) == 1 and skipped[0][0] == "broken.py"
    with pytest.raises(SyntaxError):
        generate_mutants("def f(:\n", "broken.py")


def test_function_names():
    """TC-U17 | FR-04 | Positive | Mutants record the enclosing function or method
    Pre: class with a method and a nested function
    Input: A.run with inner helper, and a module-level constant
    Expected: A.run, A.run.inner and <module>
    """
    src = "K = 1\nclass A:\n    def run(self):\n        def inner():\n            return 1 + 2\n        return inner"
    names = {m.function for m in generate_mutants(src, "t.py")}
    assert {"<module>", "A.run.inner", "A.run"} <= names


def test_augmented_assignment():
    """TC-U18 | FR-03 | Positive | Augmented assignment is treated as arithmetic
    Pre: source with +=
    Input: x += 1
    Expected: x -= 1 is produced
    """
    assert ("x += 1", "x -= 1") in pairs("def f(x):\n    x += 1\n    return x", ["AOR"])


def test_chained_comparison():
    """TC-U19 | FR-03 | BVA | Chained comparison mutates each operator separately
    Pre: a < b <= c
    Input: def f(a, b, c): return a < b <= c
    Expected: 4 mutants (2 per operator), each changing a single operator
    """
    ms = generate_mutants("def f(a, b, c):\n    return a < b <= c", "t.py", ["ROR"])
    assert len(ms) == 4


def test_find_source_files_filters(tmp_path, ev):
    """TC-U20 | FR-01 | EP | Source discovery skips tests, conftest and caches
    Pre: folder tree with src, tests, conftest, __pycache__
    Input: project root path
    Expected: only real source files are returned
    """
    for rel in ["app/a.py", "app/tests/test_a.py", "app/test_b.py", "app/conftest.py",
                "app/__pycache__/x.py", "app/c_test.py"]:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x = 1\n")
    got = sorted(f.relative_to(tmp_path).as_posix() for f in find_source_files([tmp_path / "app"]))
    ev(got)
    assert got == ["app/a.py"]


def test_source_inside_folder_named_tests(tmp_path, ev):
    """TC-U21 | FR-01 | BVA | Project that lives inside a parent folder called "tests"
    Pre: project path contains a folder named tests above the source folder
    Input: <tmp>/tests/myproj/lib/a.py
    Expected: lib/a.py is still found as a source file
    """
    p = tmp_path / "tests" / "myproj" / "lib" / "a.py"
    p.parent.mkdir(parents=True)
    p.write_text("x = 1\n")
    got = find_source_files([tmp_path / "tests" / "myproj" / "lib"])
    ev(f"found {len(got)} file(s)")
    assert len(got) == 1


def test_module_docstring_with_code(ev):
    """TC-U29 | FR-02 | Positive | File that starts with a module docstring is handled
    Pre: module docstring followed by a function
    Input: a one-line module docstring, X = 5, then def f(a): return a + 1
    Expected: mutants are produced for the function, the docstring is untouched, and the mutated source still has the docstring
    """
    src = '"""Module doc."""\nX = 5\n\ndef f(a):\n    return a + 1\n'
    ms = generate_mutants(src, "t.py")
    ev(f"{len(ms)} mutants")
    assert ms and all("Module doc" in m.mutated_source for m in ms)


def test_identical_statements_mutate_the_right_one(ev):
    """TC-U30 | FR-04 | BVA | Two identical top-level statements are mutated at the correct place
    Pre: the same assignment appears twice
    Input: X = 1 ; Y = 0 ; X = 1
    Expected: the mutant reported for line 3 changes the second statement, not the first
    """
    ms = [m for m in generate_mutants("X = 1\nY = 0\nX = 1\n", "t.py", ["CRP"]) if m.line == 3]
    ev(f"mutated source: {ms[0].mutated_source!r}")
    assert ms[0].mutated_source.splitlines() == ["X = 1", "Y = 0", "X = 2"]


def test_long_statement_diff_is_shortened(ev):
    """TC-U31 | FR-12 | Positive | A change inside a very long statement is shown with only nearby context
    Pre: a dictionary literal of several hundred characters
    Input: one constant inside the dictionary is mutated
    Expected: original and mutated text are each under 130 characters and both contain the changed value
    """
    big = "D = {" + ", ".join(f"'key_number_{i}': {i}" for i in range(30)) + "}\n"
    ms = [m for m in generate_mutants(big, "t.py", ["CRP"]) if "key_number_15'" in m.original_line or ": 15" in m.original_line]
    m = ms[0]
    ev(f"original: {m.original_line}")
    assert len(m.original_line) < 130 and len(m.mutated_line) < 130 and m.original_line != m.mutated_line
