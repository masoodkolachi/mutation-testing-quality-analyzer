"""Command line interface.

    python -m mutation_analyzer run --project sample_project --source shop --tests tests
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .mutators import ALL_OPERATORS
from .report import write_reports, text_summary
from .runner import AnalyzerError, analyze


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mutation_analyzer",
                                description="Mutation Testing Quality Analyzer for Python (pytest) and Java (JUnit, via PIT) projects")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="generate mutants, run the tests, write the report")
    r.add_argument("--project", default=".", help="project root folder (default: current folder)")
    r.add_argument("--source", nargs="+", required=True, help="source file(s) or folder(s), relative to --project")
    r.add_argument("--tests", nargs="+", required=True, help="tests folder(s) or file(s), relative to --project")
    r.add_argument("--out", default="mutation_report", help="output folder for the report")
    r.add_argument("--operators", nargs="+", choices=ALL_OPERATORS, help="only use these operators")
    r.add_argument("--workers", type=int, default=2, help="parallel pytest runs (default 2)")
    r.add_argument("--timeout-factor", type=float, default=5.0,
                   help="mutant timeout = baseline time x this factor (default 5)")
    r.add_argument("--max-mutants", type=int, help="run a random sample of this many mutants")
    r.add_argument("--seed", type=int, default=1, help="seed for --max-mutants sampling")
    r.add_argument("--fast", action="store_true", help="stop at first failing test per mutant (faster, less detail)")
    r.add_argument("--no-coverage", action="store_true", help="skip the coverage measurement")
    r.add_argument("--fail-under", type=float, help="exit with code 3 if the mutation score is below this value")
    r.add_argument("--no-addopts", action="store_true",
                   help="ignore 'addopts' from pytest.ini (use when it contains --cov or --cov-fail-under)")
    r.add_argument("--pytest-args", default="", help='extra pytest arguments, written as --pytest-args="-k fast -x"')
    r.add_argument("--language", choices=["auto", "python", "java"], default="auto",
                   help="project language (default: auto-detect from pom.xml / .java files)")
    r.add_argument("--target-classes", nargs="+", help="Java: classes to mutate, e.g. com.shop.* (default: detected from the source)")
    r.add_argument("--target-tests", nargs="+", help="Java: test classes to run (default: same as target classes)")
    r.add_argument("--pit-mutators", default="DEFAULTS", help="Java: PIT mutator group or list (DEFAULTS, STRONGER, ALL)")
    r.add_argument("--pit-version", default=None, help="Java: PIT version to use")
    r.add_argument("--maven-args", default="", help='Java: extra Maven arguments, written as --maven-args="-o"')
    r.add_argument("--mvn", default=None, help="Java: path to the mvn executable")
    r.add_argument("--quiet", action="store_true")
    u = sub.add_parser("ui", help="open the web interface in your browser")
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--no-browser", action="store_true")
    l = sub.add_parser("list", help="show the mutants that would be generated, without running tests")
    l.add_argument("--project", default=".")
    l.add_argument("--source", nargs="+", required=True)
    l.add_argument("--operators", nargs="+", choices=ALL_OPERATORS)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "ui":
            from .ui import serve
            serve(args.port, not args.no_browser)
            return 0
        if args.cmd == "list":
            return _list(args)
        return _run(args)
    except AnalyzerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def _list(args) -> int:
    from .mutators import find_source_files, generate_for_files
    root = Path(args.project).resolve()
    if (root / "pom.xml").is_file():
        raise AnalyzerError("'list' only works for Python. For Java, PIT chooses the mutants when it runs.")
    files = find_source_files([root / s for s in args.source])
    if not files:
        raise AnalyzerError("No Python source files found to mutate.")
    mutants, skipped = generate_for_files(files, root, args.operators)
    for m in mutants:
        print(f"#{m.id:<4} {m.file}:{m.line:<4} [{m.operator}] {m.function}: {m.original_line}  ->  {m.mutated_line}")
    print(f"\n{len(mutants)} mutants in {len(files)} file(s)")
    for f, why in skipped:
        print(f"skipped {f}: {why}")
    return 0


def _detect_language(args) -> str:
    if args.language != "auto":
        return args.language
    root = Path(args.project).resolve()
    if (root / "pom.xml").is_file():
        return "java"
    for sp in args.source:
        p = root / sp
        if p.is_file():
            return "java" if p.suffix == ".java" else "python"
        if p.is_dir():
            if any(p.rglob("*.java")) and not any(p.rglob("*.py")):
                return "java"
    return "python"


def _run_java(args) -> int:
    import shlex
    from .java_pit import analyze_java, PIT_VERSION
    if not args.quiet:
        print("Java project detected: running PIT (this can take a few minutes)...")
    kw = {}
    if args.timeout_factor != 5.0:
        kw["timeout_factor"] = args.timeout_factor
    result = analyze_java(
        Path(args.project), args.source, args.tests, workers=args.workers, max_mutants=args.max_mutants,
        seed=args.seed, target_classes=args.target_classes, target_tests=args.target_tests,
        pit_version=args.pit_version or PIT_VERSION, pit_mutators=args.pit_mutators,
        mvn=args.mvn, maven_args=shlex.split(args.maven_args), **kw)
    return _finish(args, result)


def _finish(args, result) -> int:
    out = Path(args.out)
    data = write_reports(result, out)
    print(text_summary(data))
    print(f"Dashboard written to {out / 'report.html'}")
    if args.fail_under is not None and data["summary"]["overall"]["score"] < args.fail_under:
        print(f"Mutation score is below the required {args.fail_under}%.", file=sys.stderr)
        return 3
    return 0


def _run(args) -> int:
    if _detect_language(args) == "java":
        return _run_java(args)
    def progress(done, total, m):
        if not args.quiet:
            print(f"\r[{done}/{total}] mutant #{m.id} {m.status:<8}", end="", flush=True)

    import shlex
    extra = shlex.split(args.pytest_args)
    if args.no_addopts:
        extra = ["-o", "addopts="] + extra
    result = analyze(
        Path(args.project), args.source, args.tests, operators=args.operators,
        workers=args.workers, timeout_factor=args.timeout_factor, max_mutants=args.max_mutants,
        seed=args.seed, fast=args.fast, with_coverage=not args.no_coverage, pytest_args=extra or None, progress=progress,
    )
    if not args.quiet:
        print()
    return _finish(args, result)


if __name__ == "__main__":
    sys.exit(main())
