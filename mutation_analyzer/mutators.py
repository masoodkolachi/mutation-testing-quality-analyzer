"""Mutation generation module.

Parses Python source with the ast module and produces mutants.
Each mutant is one small change (one operator, one place).

Operators (as listed in the proposal):
    AOR  arithmetic operator replacement   a + b  ->  a - b
    ROR  relational operator replacement   a < b  ->  a <= b
    LOR  logical operator replacement      a and b -> a or b
    CNO  condition negation                if c:  ->  if not c:
    RVR  return value replacement          return x -> return None
    CRP  constant replacement              10 -> 11
"""
from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Tuple

ALL_OPERATORS = ("AOR", "ROR", "LOR", "CNO", "RVR", "CRP")

OPERATOR_NAMES = {
    "AOR": "Arithmetic operator",
    "ROR": "Relational operator",
    "LOR": "Logical operator",
    "CNO": "Condition negation",
    "RVR": "Return value",
    "CRP": "Constant replacement",
}

NO_MUTATE_MARK = "pragma: no mutate"

_ARITH = {
    ast.Add: [ast.Sub],
    ast.Sub: [ast.Add],
    ast.Mult: [ast.Div],
    ast.Div: [ast.Mult],
    ast.FloorDiv: [ast.Div],
    ast.Mod: [ast.Mult],
    ast.Pow: [ast.Mult],
}

_REL = {
    ast.Lt: [ast.LtE, ast.GtE],
    ast.LtE: [ast.Lt, ast.Gt],
    ast.Gt: [ast.GtE, ast.LtE],
    ast.GtE: [ast.Gt, ast.Lt],
    ast.Eq: [ast.NotEq],
    ast.NotEq: [ast.Eq],
}

_LOGIC = {ast.And: ast.Or, ast.Or: ast.And}

_SYMBOL = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
    ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**",
    ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
    ast.Eq: "==", ast.NotEq: "!=", ast.And: "and", ast.Or: "or",
}


@dataclass
class Mutant:
    id: int
    file: str
    line: int
    function: str
    operator: str
    description: str
    original_line: str
    mutated_line: str
    base_text: str = field(repr=False, default="")
    patch: tuple = field(repr=False, default=None)  # (start, end, replacement) applied to base_text
    status: str = "pending"
    killed_by: List[str] = field(default_factory=list)
    duration: float = 0.0
    detail: str = ""

    @property
    def mutated_source(self) -> str:
        start, end, new = self.patch
        return self.base_text[:start] + new + self.base_text[end:]

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("base_text", None)
        d.pop("patch", None)
        return d


# ---------------------------------------------------------------------------
# site discovery
# ---------------------------------------------------------------------------

Variant = Tuple[str, str, Callable[[], None]]  # operator, description, apply()


def _is_docstring_node(node: ast.AST, parents: dict) -> bool:
    p = parents.get(node)
    if not isinstance(p, ast.Expr):
        return False
    gp = parents.get(p)
    if isinstance(gp, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return gp.body and gp.body[0] is p
    return False


def _inside(node: ast.AST, parents: dict, kinds: tuple) -> bool:
    p = parents.get(node)
    while p is not None:
        if isinstance(p, kinds):
            return True
        p = parents.get(p)
    return False


def _variants(node: ast.AST, parents: dict, enabled: set) -> List[Variant]:
    out: List[Variant] = []

    if "AOR" in enabled and isinstance(node, (ast.BinOp, ast.AugAssign)):
        old = type(node.op)
        for new in _ARITH.get(old, []):
            def apply(n=node, new=new):
                n.op = new()
            out.append(("AOR", f"replace {_SYMBOL[old]} with {_SYMBOL[new]}", apply))

    if "ROR" in enabled and isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            for new in _REL.get(type(op), []):
                def apply(n=node, i=i, new=new):
                    n.ops[i] = new()
                out.append(("ROR", f"replace {_SYMBOL[type(op)]} with {_SYMBOL[new]}", apply))

    if "LOR" in enabled and isinstance(node, ast.BoolOp):
        old = type(node.op)
        new = _LOGIC[old]

        def apply(n=node, new=new):
            n.op = new()
        out.append(("LOR", f"replace {_SYMBOL[old]} with {_SYMBOL[new]}", apply))

    if "CNO" in enabled and isinstance(node, (ast.If, ast.While, ast.IfExp)):
        def apply(n=node):
            n.test = ast.UnaryOp(op=ast.Not(), operand=n.test)
        out.append(("CNO", "negate the condition", apply))

    if "RVR" in enabled and isinstance(node, ast.Return) and node.value is not None:
        v = node.value
        if isinstance(v, ast.Constant) and v.value is None:
            pass
        elif isinstance(v, ast.Constant) and isinstance(v.value, bool):
            def apply(n=node):
                n.value = ast.Constant(value=not n.value.value)
            out.append(("RVR", f"return {not v.value} instead of {v.value}", apply))
        else:
            def apply(n=node):
                n.value = ast.Constant(value=None)
            out.append(("RVR", "return None instead of the computed value", apply))

    if "CRP" in enabled and isinstance(node, ast.Constant):
        if not _is_docstring_node(node, parents) and not _inside(node, parents, (ast.JoinedStr,)):
            v = node.value
            if isinstance(v, bool):
                def apply(n=node):
                    n.value = not n.value
                out.append(("CRP", f"change {v} to {not v}", apply))
            elif isinstance(v, (int, float)):
                new = v + 1
                def apply(n=node, new=new):
                    n.value = new
                out.append(("CRP", f"change constant {v} to {new}", apply))
            elif isinstance(v, str) and v != "":
                def apply(n=node):
                    n.value = "XX" + n.value + "XX"
                out.append(("CRP", f"change string {v!r} to 'XX...XX'", apply))

    return out


def _parent_map(tree: ast.AST) -> dict:
    parents = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            parents[c] = p
    return parents


def _function_name(node: ast.AST, parents: dict) -> str:
    names = []
    p = node
    while p is not None:
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(p.name)
        p = parents.get(p)
    return ".".join(reversed(names)) if names else "<module>"


def _lines_with_pragma(source: str) -> set:
    return {i for i, line in enumerate(source.splitlines(), start=1) if NO_MUTATE_MARK in line}


def generate_mutants(
    source: str,
    file: str = "<memory>",
    operators: Optional[Iterable[str]] = None,
    start_id: int = 1,
) -> List[Mutant]:
    """Return all unique mutants for one source file.

    Raises SyntaxError if the source cannot be parsed.
    """
    enabled = set(operators) if operators else set(ALL_OPERATORS)
    unknown = enabled - set(ALL_OPERATORS)
    if unknown:
        raise ValueError(f"Unknown mutation operator(s): {', '.join(sorted(unknown))}")

    tree = ast.parse(source)
    base_text = ast.unparse(tree)
    base_lines = base_text.splitlines()
    skip_lines = _lines_with_pragma(source)

    parents = _parent_map(tree)

    # Locate every top-level statement inside the unparsed text, so a mutant only needs
    # to re-unparse the one statement it touches (a full unparse per mutant is too slow).
    spans = []
    cursor = 0
    for i, stmt in enumerate(tree.body):
        if i == 0 and isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) \
                and isinstance(stmt.value.value, str):
            continue  # module docstring: never mutated, and unparse writes it differently here
        piece = ast.unparse(stmt)
        start = base_text.find(piece, cursor)
        if start < 0:
            raise RuntimeError("internal error: cannot locate statement in unparsed source")
        spans.append((stmt, piece, start, start + len(piece)))
        cursor = start + len(piece)

    mutants: List[Mutant] = []
    seen = set()
    next_id = start_id
    for stmt, piece, start, end in spans:
        for node in ast.walk(stmt):
            lineno = getattr(node, "lineno", None)
            if lineno is None or lineno in skip_lines:
                continue
            variants = _variants(node, parents, enabled)
            if not variants:
                continue
            func = _function_name(node, parents)
            for op, desc, apply in variants:
                # Change this one node in place, unparse its statement, then put it back.
                saved = {f: (list(v) if isinstance(v, list) else v)
                         for f, v in ((f, getattr(node, f, None)) for f in node._fields)}
                apply()
                try:
                    new_piece = ast.unparse(stmt)
                finally:
                    for k, v in saved.items():
                        setattr(node, k, v)
                if new_piece == piece:
                    continue
                key = (start, new_piece)
                if key in seen:
                    continue
                seen.add(key)
                text = base_text[:start] + new_piece + base_text[end:]
                orig_line, mut_line = _changed_line(base_lines, text.splitlines())
                mutants.append(Mutant(
                    id=next_id, file=file, line=lineno, function=func, operator=op,
                    description=desc, original_line=orig_line, mutated_line=mut_line,
                    base_text=base_text, patch=(start, end, new_piece),
                ))
                next_id += 1
    return mutants


def _changed_line(a: List[str], b: List[str]) -> Tuple[str, str]:
    """The lines that differ between two versions (common start and end are skipped)."""
    i = 0
    while i < len(a) and i < len(b) and a[i] == b[i]:
        i += 1
    ja, jb = len(a), len(b)
    while ja > i and jb > i and a[ja - 1] == b[jb - 1]:
        ja -= 1
        jb -= 1
    return _shorten("\n".join(a[i:ja]).strip(), "\n".join(b[i:jb]).strip())


def _shorten(a: str, b: str, context: int = 30, limit: int = 120) -> Tuple[str, str]:
    """Long statements (big dicts, long returns) are cut down to the changed part plus some context."""
    if len(a) <= limit and len(b) <= limit:
        return a, b
    i = 0
    while i < len(a) and i < len(b) and a[i] == b[i]:
        i += 1
    ja, jb = len(a), len(b)
    while ja > i and jb > i and a[ja - 1] == b[jb - 1]:
        ja -= 1
        jb -= 1
    start = max(0, i - context)
    ea, eb = min(len(a), ja + context), min(len(b), jb + context)
    pre = "..." if start > 0 else ""
    return (pre + a[start:ea] + ("..." if ea < len(a) else ""),
            pre + b[start:eb] + ("..." if eb < len(b) else ""))


def baseline_source(source: str) -> str:
    """The unparsed form of the source (what unmutated code looks like to the runner)."""
    return ast.unparse(ast.parse(source))


# ---------------------------------------------------------------------------
# project level
# ---------------------------------------------------------------------------

def find_source_files(paths: Iterable[Path], exclude_tests: bool = True) -> List[Path]:
    files: List[Path] = []
    for p in paths:
        p = Path(p)
        if p.is_file() and p.suffix == ".py":
            files.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*.py")):
                parts = set(f.relative_to(p).parts)  # only look below the folder we were given
                if "__pycache__" in parts or ".venv" in parts or "venv" in parts:
                    continue
                if exclude_tests and (f.name.startswith("test_") or f.name.endswith("_test.py")
                                      or f.name == "conftest.py" or "tests" in parts):
                    continue
                files.append(f)
    return files


def generate_for_files(files: Iterable[Path], root: Path, operators=None) -> Tuple[List[Mutant], List[Tuple[str, str]]]:
    """Generate mutants for many files. Returns (mutants, skipped) where skipped = [(file, reason)]."""
    all_mutants: List[Mutant] = []
    skipped: List[Tuple[str, str]] = []
    next_id = 1
    for f in files:
        rel = str(Path(f).resolve().relative_to(Path(root).resolve()))
        try:
            src = Path(f).read_text(encoding="utf-8")
            ms = generate_mutants(src, rel, operators, start_id=next_id)
        except SyntaxError as e:
            skipped.append((rel, f"syntax error: {e.msg} (line {e.lineno})"))
            continue
        all_mutants.extend(ms)
        next_id += len(ms)
    return all_mutants, skipped
