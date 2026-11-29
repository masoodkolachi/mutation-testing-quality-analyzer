from pathlib import Path
import pytest
from mutation_analyzer.java_pit import (parse_mutations_xml, operator_code, _inject_pit_plugin,
                                        _clean_test_id, detect_packages, detect_junit, analyze_java, STATUS_MAP)
from mutation_analyzer.runner import AnalyzerError
from mutation_analyzer.scoring import summarize

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "sample_java_project"
XML = ROOT / "tests" / "fixtures" / "mutations_sample.xml"
FAKE = str(ROOT / "tests" / "fixtures" / "fake_mvn.py")


def test_parse_pit_xml_statuses(ev):
    """TC-J01 | FR-J1 | Positive | PIT statuses are mapped to the analyzer's statuses
    Pre: hand-written mutations.xml with KILLED, SURVIVED, NO_COVERAGE, TIMED_OUT and RUN_ERROR entries
    Input: parse_mutations_xml
    Expected: killed, survived, survived (no coverage), timeout, error, killed
    """
    ms = parse_mutations_xml(XML, SAMPLE, [SAMPLE / "src/main/java"])
    got = [m.status for m in ms]
    ev(f"statuses={got}")
    assert got == ["killed", "survived", "survived", "timeout", "error", "killed"]


def test_parse_pit_xml_fields(ev):
    """TC-J02 | FR-J1 | Positive | File, line, function and original source line are filled in
    Pre: sample Maven project and mutations.xml
    Input: parse_mutations_xml
    Expected: relative path, class.method name, operator code and the real source line
    """
    m = parse_mutations_xml(XML, SAMPLE, [SAMPLE / "src/main/java"])[0]
    ev(f"{m.file}:{m.line} {m.function} {m.operator} | {m.original_line}")
    assert m.file == "src/main/java/com/shop/Pricing.java" and m.line == 6
    assert m.function == "Pricing.discount" and m.operator == "MATH"
    assert "total * 0.8" in m.original_line


def test_killing_test_ids_both_junit_styles(ev):
    """TC-J03 | FR-J1 | Positive | Killing test names from JUnit 4 and JUnit 5 are normalised
    Pre: none
    Input: one JUnit 5 style and one JUnit 4 style PIT test name
    Expected: both become 'package.Class::method'
    """
    a = _clean_test_id("[engine:junit-jupiter]/[class:com.shop.PricingTest]/[method:memberGets()]")
    b = _clean_test_id("com.shop.PricingTest.shippingHeavy(com.shop.PricingTest)")
    ev(f"{a} | {b}")
    assert a == "com.shop.PricingTest::memberGets" and b == "com.shop.PricingTest::shippingHeavy"


def test_parse_broken_xml(tmp_path, ev):
    """TC-J04 | FR-J1 | Negative | A damaged PIT report gives a clear error, not a crash
    Pre: file with invalid XML
    Input: parse_mutations_xml
    Expected: AnalyzerError
    """
    bad = tmp_path / "mutations.xml"
    bad.write_text("<mutations><mutation")
    with pytest.raises(AnalyzerError) as e:
        parse_mutations_xml(bad, tmp_path, [])
    ev(str(e.value)[:80])


def test_operator_codes(ev):
    """TC-J05 | FR-J1 | Positive | PIT mutator class names become short operator codes
    Pre: none
    Input: known, suffixed and unknown mutator names
    Expected: MATH, RC for the suffixed one, and initials for an unknown one
    """
    pre = "org.pitest.mutationtest.engine.gregor.mutators."
    got = [operator_code(pre + "MathMutator"), operator_code(pre + "rv.RemoveConditionalMutator_EQUAL_ELSE".split("rv.")[1]),
           operator_code(pre + "SomeNewThingMutator")]
    ev(str(got))
    assert got == ["MATH", "RC", "SNT"]


def test_pom_injection(ev):
    """TC-J06 | FR-J2 | Positive | The PIT plugin is added to a copy of the pom, once
    Pre: pom with an existing plugins block, one without a build section
    Input: _inject_pit_plugin
    Expected: plugin present exactly once, JUnit 5 adapter included, pluginManagement ignored
    """
    pom = (SAMPLE / "pom.xml").read_text()
    out = _inject_pit_plugin(pom, "1.15.3", 5)
    assert out.count("pitest-maven") == 1 and "pitest-junit5-plugin" in out
    assert _inject_pit_plugin(out, "1.15.3", 5) == out
    bare = "<project><modelVersion>4.0.0</modelVersion></project>"
    assert "<build><plugins>" in _inject_pit_plugin(bare, "1.15.3", 4)
    managed = "<project><build><pluginManagement><plugins></plugins></pluginManagement></build></project>"
    res = _inject_pit_plugin(managed, "1.15.3", 4)
    ev(res[:120])
    assert res.index("pitest-maven") > res.index("</pluginManagement>")


def test_detect_helpers(ev):
    """TC-J07 | FR-J2 | Positive | Packages and JUnit version are detected from the sources
    Pre: sample project uses package com.shop and JUnit 5
    Input: detect_packages, detect_junit
    Expected: ['com.shop.*'] and 5
    """
    p = detect_packages([SAMPLE / "src/main/java"])
    j = detect_junit([SAMPLE / "src/test/java"])
    ev(f"{p} junit{j}")
    assert p == ["com.shop.*"] and j == 5


def test_java_summary_uses_shared_scoring(ev):
    """TC-J08 | FR-J3 | Positive | PIT results flow through the shared scoring
    Pre: parsed sample report
    Input: summarize
    Expected: 2 killed, 2 survived, 1 timeout, 1 error -> score 2/5 = 40.0
    """
    ms = parse_mutations_xml(XML, SAMPLE, [SAMPLE / "src/main/java"])
    s = summarize({"mutants": ms, "all_tests": ["com.shop.PricingTest::neverFails()"], "baseline": {}})
    ev(str(s["overall"]))
    assert s["overall"]["killed"] == 2 and s["overall"]["survived"] == 2
    assert s["overall"]["timeout"] == 1 and s["overall"]["error"] == 1 and s["overall"]["score"] == 40.0
    assert s["survivors"][0]["hint"]


def test_analyze_java_with_fake_maven(ev):
    """TC-J09 | FR-J2 | Positive | Full Java pipeline with a stand-in Maven
    Pre: sample Maven project, fake mvn that writes a PIT report
    Input: analyze_java
    Expected: 6 mutants, language java, tests list from surefire, original project untouched
    """
    before = (SAMPLE / "pom.xml").read_text()
    r = analyze_java(SAMPLE, ["src/main/java"], ["src/test/java"], mvn=FAKE)
    ev(f"{len(r['mutants'])} mutants, tests={r['all_tests']}")
    assert len(r["mutants"]) == 6 and r["meta"]["language"] == "java"
    assert len(r["all_tests"]) == 3
    assert (SAMPLE / "pom.xml").read_text() == before and not (SAMPLE / "target").exists()


def test_analyze_java_failing_baseline(monkeypatch, ev):
    """TC-J10 | FR-J2 | Negative | Failing Maven tests stop the run with a clear message
    Pre: fake mvn exits 1 on 'test'
    Input: analyze_java
    Expected: AnalyzerError mentioning the baseline
    """
    monkeypatch.setenv("FAKE_MVN_FAIL", "1")
    with pytest.raises(AnalyzerError) as e:
        analyze_java(SAMPLE, ["src/main/java"], ["src/test/java"], mvn=FAKE)
    ev(str(e.value)[:90])
    assert "baseline" in str(e.value)


def test_missing_maven(monkeypatch, ev):
    """TC-J11 | FR-J2 | Negative | Missing Maven gives installation advice
    Pre: no mvn on PATH, MTQA_MVN unset
    Input: analyze_java
    Expected: AnalyzerError mentioning Maven
    """
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("MTQA_MVN", raising=False)
    with pytest.raises(AnalyzerError) as e:
        analyze_java(SAMPLE, ["src/main/java"], ["src/test/java"])
    ev(str(e.value)[:80])
    assert "Maven" in str(e.value)


def test_cli_java_end_to_end(tmp_path, ev):
    """TC-J12 | FR-J4 | Positive | CLI auto-detects Java and writes the dashboard
    Pre: sample Maven project, fake mvn
    Input: cli.main run --project sample_java_project ... --mvn fake
    Expected: exit 0, report.html and results.json written
    """
    from mutation_analyzer.cli import main
    out = tmp_path / "rep"
    rc = main(["run", "--project", str(SAMPLE), "--source", "src/main/java", "--tests", "src/test/java",
               "--out", str(out), "--mvn", FAKE, "--quiet"])
    ev(f"rc={rc} files={sorted(p.name for p in out.iterdir())}")
    assert rc == 0 and (out / "report.html").exists() and (out / "results.json").exists()
