"""Java support: runs PIT (pitest) and feeds its results into the same scoring and report.

PIT does the Java-specific work (mutating bytecode, running JUnit). This module
prepares the project copy, calls Maven, and converts PIT's mutations.xml into the
same Mutant objects the Python engine produces, so scoring and the dashboard are shared.
"""
from __future__ import annotations

import os
import random
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable, List, Optional

from .mutators import Mutant, OPERATOR_NAMES
from .runner import AnalyzerError

PIT_VERSION = "1.15.3"
JUNIT5_PLUGIN_VERSION = "1.2.1"
IGNORE = (".git", "target", "build", ".gradle", ".idea", "mutation_report*", "reports", "out")

# PIT mutator class -> short code + readable name
PIT_OPERATORS = {
    "MathMutator": ("MATH", "Arithmetic operator"),
    "ConditionalsBoundaryMutator": ("CB", "Conditionals boundary"),
    "NegateConditionalsMutator": ("NC", "Negate conditionals"),
    "VoidMethodCallMutator": ("VMC", "Void method call removed"),
    "NonVoidMethodCallMutator": ("NVC", "Non-void method call removed"),
    "IncrementsMutator": ("INC", "Increments"),
    "InvertNegsMutator": ("INV", "Invert negatives"),
    "ReturnValsMutator": ("RV", "Return values"),
    "EmptyObjectReturnValsMutator": ("EOR", "Empty object return"),
    "BooleanTrueReturnValsMutator": ("TR", "Boolean true return"),
    "BooleanFalseReturnValsMutator": ("FR", "Boolean false return"),
    "NullReturnValsMutator": ("NR", "Null return"),
    "PrimitiveReturnsMutator": ("PR", "Primitive return"),
    "ConstructorCallMutator": ("CC", "Constructor call removed"),
    "InlineConstantMutator": ("ICM", "Inline constant"),
    "RemoveConditionalMutator": ("RC", "Remove conditional"),
    "RemoveIncrementsMutator": ("RI", "Remove increments"),
    "ArgumentPropagationMutator": ("AP", "Argument propagation"),
    "NakedReceiverMutator": ("NRM", "Naked receiver"),
    "SwitchMutator": ("SW", "Switch"),
    "MemberVariableMutator": ("MV", "Member variable"),
}
for _code, _name in PIT_OPERATORS.values():
    OPERATOR_NAMES.setdefault(_code, _name)

STATUS_MAP = {
    "KILLED": "killed",
    "SURVIVED": "survived",
    "NO_COVERAGE": "survived",   # no test reaches the line; PIT also counts it as not killed
    "TIMED_OUT": "timeout",
    "MEMORY_ERROR": "timeout",
    "RUN_ERROR": "error",
    "NON_VIABLE": "error",
    "NOT_STARTED": "error",
    "STARTED": "error",
}


def operator_code(mutator: str) -> str:
    cls = mutator.rsplit(".", 1)[-1]
    base = cls.split("_", 1)[0]
    if base in PIT_OPERATORS:
        return PIT_OPERATORS[base][0]
    letters = re.sub(r"Mutator$", "", base)
    return "".join(c for c in letters if c.isupper()) or letters[:4].upper()


def _text(el, tag, default=""):
    child = el.find(tag)
    return (child.text or default).strip() if child is not None and child.text else default


def _find_source(source_roots: List[Path], root: Path, package_dir: str, name: str) -> Optional[Path]:
    for s in source_roots:
        base = s if s.is_dir() else s.parent
        for cand in (base / package_dir / name, base / name):
            if cand.is_file():
                return cand
    for s in source_roots:
        if s.is_dir():
            hits = list(s.rglob(name))
            if hits:
                return hits[0]
    return None


def parse_mutations_xml(xml_path: Path, root: Path, source_roots: List[Path]) -> List[Mutant]:
    """Convert PIT's mutations.xml into Mutant objects."""
    try:
        tree = ET.parse(xml_path)
    except (ET.ParseError, OSError) as e:
        raise AnalyzerError(f"Could not read the PIT report {xml_path}: {e}")
    cache = {}
    mutants: List[Mutant] = []
    for i, el in enumerate(tree.getroot().iter("mutation"), start=1):
        status = el.get("status", "")
        cls = _text(el, "mutatedClass")
        sf = _text(el, "sourceFile")
        line = int(_text(el, "lineNumber", "0") or 0)
        pkg_dir = cls.rsplit(".", 1)[0].replace(".", "/") if "." in cls else ""
        found = _find_source(source_roots, root, pkg_dir, sf)
        rel = str(found.resolve().relative_to(root)).replace("\\", "/") if found else (f"{pkg_dir}/{sf}".lstrip("/"))
        if found and found not in cache:
            cache[found] = found.read_text(encoding="utf-8", errors="replace").splitlines()
        lines = cache.get(found, [])
        original = lines[line - 1].strip() if found and 0 < line <= len(lines) else ""
        desc = _text(el, "description")
        simple = cls.rsplit(".", 1)[-1].split("$")[0]
        method = _text(el, "mutatedMethod")
        m = Mutant(
            id=i, file=rel, line=line, function=f"{simple}.{method}",
            operator=operator_code(_text(el, "mutator")), description=desc,
            original_line=original, mutated_line=desc,
        )
        m.status = STATUS_MAP.get(status, "error")
        killer = _text(el, "killingTest")
        if m.status == "killed" and killer:
            m.killed_by = [_clean_test_id(killer)]
        if status == "NO_COVERAGE":
            m.detail = "No test executes this line."
        elif m.status == "error":
            m.detail = f"PIT status: {status}"
        elif m.status == "timeout":
            m.detail = f"PIT status: {status}"
        mutants.append(m)
    return mutants


def _clean_test_id(raw: str) -> str:
    """PIT writes 'pkg.Class.method(pkg.Class)' (JUnit4) or '[engine:...]/[class:..]/[method:..]' (JUnit5)."""
    if raw.startswith("[engine"):
        cls = re.search(r"\[class:([^\]]+)\]", raw)
        meth = re.search(r"\[(?:method|test-template):([^\]]+)\]", raw)
        if cls and meth:
            return f"{cls.group(1)}::{meth.group(1).split('(')[0]}"
    m = re.match(r"(.+)\.([^.(]+)\(([^)]+)\)$", raw)
    if m:
        return f"{m.group(3)}::{m.group(2)}"
    return raw


def parse_surefire(report_dir: Path) -> List[str]:
    ids, total = [], 0
    for f in sorted(report_dir.glob("TEST-*.xml")):
        try:
            suite = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        for tc in suite.iter("testcase"):
            ids.append(f"{tc.get('classname', '')}::{tc.get('name', '').split('(')[0]}")
    return ids


def detect_packages(source_roots: List[Path]) -> List[str]:
    """Class filters for PIT. Packaged code -> 'pkg.*'. Default-package code -> exact class names
    (a bare '*' would match PIT's own classes, which PIT refuses)."""
    pkgs, names = set(), set()
    for s in source_roots:
        for f in ([s] if s.is_file() else s.rglob("*.java")):
            m = re.search(r"^\s*package\s+([\w.]+)\s*;", f.read_text(encoding="utf-8", errors="replace"), re.M)
            if m:
                pkgs.add(m.group(1))
            else:
                names.update({f.stem, f.stem + "$*"})
    tops = sorted({".".join(p.split(".")[:2]) if p.count(".") else p for p in pkgs})
    return [t + ".*" for t in tops] + sorted(names)


def detect_junit(test_roots: List[Path]) -> int:
    for t in test_roots:
        for f in ([t] if t.is_file() else t.rglob("*.java")):
            if "org.junit.jupiter" in f.read_text(encoding="utf-8", errors="replace"):
                return 5
    return 4


def _generated_pom(src: str, tst: str, junit: int) -> str:
    dep = ("<dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId>"
           "<version>5.10.2</version><scope>test</scope></dependency>") if junit == 5 else (
           "<dependency><groupId>junit</groupId><artifactId>junit</artifactId>"
           "<version>4.13.2</version><scope>test</scope></dependency>")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>mtqa</groupId><artifactId>generated</artifactId><version>1</version>
  <properties>
    <maven.compiler.source>17</maven.compiler.source><maven.compiler.target>17</maven.compiler.target>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>
  <dependencies>{dep}</dependencies>
  <build>
    <sourceDirectory>{src}</sourceDirectory><testSourceDirectory>{tst}</testSourceDirectory>
    <plugins><plugin><artifactId>maven-surefire-plugin</artifactId><version>3.2.5</version></plugin></plugins>
  </build>
</project>
"""


def _inject_pit_plugin(pom: str, pit_version: str, junit: int) -> str:
    if "pitest-maven" in pom:
        return pom
    deps = (f"<dependencies><dependency><groupId>org.pitest</groupId><artifactId>pitest-junit5-plugin</artifactId>"
            f"<version>{JUNIT5_PLUGIN_VERSION}</version></dependency></dependencies>") if junit == 5 else ""
    plugin = (f"<plugin><groupId>org.pitest</groupId><artifactId>pitest-maven</artifactId>"
              f"<version>{pit_version}</version>{deps}</plugin>")
    stripped = re.sub(r"<pluginManagement>.*?</pluginManagement>", "", pom, flags=re.S)
    if "</plugins>" in stripped:
        idx = pom.rfind("</plugins>")
        return pom[:idx] + plugin + pom[idx:]
    if "</build>" in pom:
        idx = pom.rfind("</build>")
        return pom[:idx] + f"<plugins>{plugin}</plugins>" + pom[idx:]
    idx = pom.rfind("</project>")
    return pom[:idx] + f"<build><plugins>{plugin}</plugins></build>" + pom[idx:]


def _run(cmd, cwd, timeout, env=None):
    kw = {"start_new_session": True} if os.name != "nt" else {}
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **kw)
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        from .runner import _kill_tree
        _kill_tree(proc)
        out, _ = proc.communicate()
        return 124, out or ""
    return proc.returncode, out or ""


def find_mvn(explicit: Optional[str] = None) -> str:
    cand = explicit or os.environ.get("MTQA_MVN") or shutil.which("mvn") or shutil.which("mvn.cmd")
    if not cand:
        raise AnalyzerError("Maven (mvn) was not found. Install Apache Maven and a JDK, add mvn to PATH, "
                            "or set the MTQA_MVN environment variable to its full path.")
    return cand


def analyze_java(
    root: Path,
    source: List[str],
    tests: List[str],
    workers: int = 2,
    timeout_factor: float = 1.25,
    max_mutants: Optional[int] = None,
    seed: int = 1,
    target_classes: Optional[List[str]] = None,
    target_tests: Optional[List[str]] = None,
    pit_version: str = PIT_VERSION,
    pit_mutators: str = "DEFAULTS",
    mvn: Optional[str] = None,
    maven_args: Optional[List[str]] = None,
    overall_timeout: float = 3600,
    progress: Optional[Callable] = None,
) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise AnalyzerError(f"Project folder not found: {root}")
    src_roots = [root / s for s in source]
    test_roots = [root / t for t in tests]
    for p in src_roots + test_roots:
        if not p.exists():
            raise AnalyzerError(f"Path not found: {p}")
    java_files = [f for s in src_roots for f in ([s] if s.is_file() else s.rglob("*.java"))]
    if not java_files:
        raise AnalyzerError("No .java source files found to mutate.")
    mvn = find_mvn(mvn)
    started = time.time()
    junit = detect_junit(test_roots)
    classes = target_classes or detect_packages(src_roots)
    ttests = target_tests or detect_packages(test_roots)
    extra = maven_args or []
    has_pom = (root / "pom.xml").is_file()

    tmp = Path(tempfile.mkdtemp(prefix="mtqa_java_"))
    try:
        work = tmp / "p"
        shutil.copytree(root, work, ignore=shutil.ignore_patterns(*IGNORE))
        if has_pom:
            pom = (work / "pom.xml").read_text(encoding="utf-8")
        else:
            if len(src_roots) != 1 or len(test_roots) != 1 or not src_roots[0].is_dir() or not test_roots[0].is_dir():
                raise AnalyzerError("Projects without a pom.xml need exactly one --source folder and one --tests folder.")
            pom = _generated_pom(source[0], tests[0], junit)
        (work / "pom.xml").write_text(_inject_pit_plugin(pom, pit_version, junit), encoding="utf-8")

        t0 = time.perf_counter()
        rc, out = _run([mvn, "-B", "-q", "test", *extra], work, overall_timeout)
        base_dur = time.perf_counter() - t0
        if rc != 0:
            tail = "\n".join(out.strip().splitlines()[-20:])
            raise AnalyzerError("The Maven build or the baseline tests failed, so mutation results would be "
                                "meaningless. Fix this first:\n" + tail)
        test_ids = parse_surefire(work / "target" / "surefire-reports")

        report_dir = work / "target" / "pit-reports"
        cmd = [mvn, "-B", f"org.pitest:pitest-maven:{pit_version}:mutationCoverage",
               "-DoutputFormats=XML", "-DtimestampedReports=false", f"-DreportsDirectory={report_dir}",
               f"-DtargetClasses={','.join(classes)}", f"-DtargetTests={','.join(ttests)}",
               f"-Dthreads={workers}", f"-DtimeoutFactor={timeout_factor}", f"-Dmutators={pit_mutators}",
               "-DfailWhenNoMutations=false", *extra]
        rc, out = _run(cmd, work, overall_timeout)
        xml = report_dir / "mutations.xml"
        if not xml.is_file():
            tail = "\n".join(out.strip().splitlines()[-20:])
            raise AnalyzerError("PIT did not produce a report. Last output:\n" + tail)
        mutants = parse_mutations_xml(xml, root, src_roots)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    total_generated = len(mutants)
    if max_mutants is not None and len(mutants) > max_mutants:
        mutants = sorted(random.Random(seed).sample(mutants, max_mutants), key=lambda m: m.id)
    sources = {}
    for f in java_files:
        sources[str(f.resolve().relative_to(root)).replace("\\", "/")] = f.read_text(encoding="utf-8", errors="replace")
    return {
        "meta": {
            "root": str(root), "source": source, "tests": tests, "language": "java", "engine": f"PIT {pit_version}",
            "operators": pit_mutators, "workers": workers, "fast_mode": False,
            "timeout_seconds": round(base_dur * timeout_factor, 2),
            "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started)),
            "elapsed_seconds": round(time.time() - started, 2),
            "generated_mutants": total_generated, "sampled": total_generated != len(mutants),
        },
        "baseline": {"duration": base_dur, "tests": len(test_ids), "test_ids": test_ids, "coverage": None},
        "skipped_files": [],
        "all_tests": test_ids,
        "files": sorted(sources),
        "mutants": mutants,
        "sources": sources,
    }
