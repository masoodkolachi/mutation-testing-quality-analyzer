from common import *
from collections import Counter
import statistics, glob

HDR = "Mutation Testing Quality Analyzer | SQE Project | Fall 2026"
m = req_to_tcs()
PY = "Python 3.13.18, pytest 9.1.1, Linux (cloud container), Chromium via Playwright for the dashboard tests"
DATE = RUN_DATE.split()[0]


def actual(tid):
    t = TC[tid]
    if t["failed"]:
        return "FAILED: " + t["failure"][:150]
    if t["notes"]:
        txt = "; ".join(t["notes"])
        return txt if len(txt) < 230 else txt[:227] + "..."
    return "Assertions held; behaviour matched the expected result."


def status(tid):
    return "Passed" if TC[tid]["failed"] == 0 else "Failed"


# =================================================================== D5
d = new_doc(HDR + " | Test Plan and Test Cases")
cover(d, "Test Plan and Test Cases", "Deliverable 5")
h1(d, "1. Introduction")
p(d, "This plan describes how the Mutation Testing Quality Analyzer is tested, and lists every test case with its preconditions, inputs, expected result and actual result. The test cases come from the requirements in the SRS (Deliverable 2). Each test case is an executable pytest test, so the actual results in this document are the real results of the run on " + DATE + ".")
h2(d, "1.1 Items under test")
bullets(d, ["mutation_analyzer package: mutators, runner, scoring, report, cli (about 850 lines of code).",
            "The HTML dashboard produced by the tool, opened in a real browser.",
            "The bundled sample project (shop pricing and inventory), used as realistic input."])
h2(d, "1.2 Features tested and not tested")
table(d, ["Tested", "Not tested (and why)"], [[
    "All 17 functional and 5 non-functional requirements of the SRS.",
    "Windows behaviour of the timeout kill (no Windows machine in the test environment; written and reviewed, listed as a limitation).\nPython versions other than 3.13.\nBrowsers other than Chromium.\nVery large projects (thousands of mutants with slow suites)."]], [8.3, 8.3], size=9.5)

h1(d, "2. Test Approach")
h2(d, "2.1 Levels")
lv = Counter(level(i) for i in TC)
table(d, ["Level", "Test cases", "What is checked"], [
    ["Unit", str(lv["Unit"]), "Operators, filters, scoring maths, exit-code mapping, timeout kill. One function at a time."],
    ["Integration", str(lv["Integration"]), "Runner + mutators + scoring + report together on tiny projects with known answers, and the command line."],
    ["System", str(lv["System"]), "Whole product on the sample project; dashboard in Chromium; performance."],
    ["User acceptance", str(lv["Acceptance (UAT)"]), "One scenario for each user group of the proposal, checked against the acceptance criteria."],
], [3.2, 2.4, 11.0], size=9.5)
h2(d, "2.2 Techniques")
tq = Counter(t["technique"] for t in TC.values())
table(d, ["Technique", "Test cases", "Where it is used"], [
    ["Positive", str(tq["Positive"]), "Normal use: expected input gives expected output."],
    ["Negative", str(tq["Negative"]), "Bad input and failures: syntax error file, failing baseline, empty tests, wrong path, hanging mutant, hostile text in code, import-breaking mutant."],
    ["Boundary value (BVA)", str(tq["BVA"]), "Empty and near-empty files, zero valid mutants, 100% and 0% scores, --fail-under at the limit, chained comparisons, folder named 'tests', 375 px screen width."],
    ["Equivalence partitioning (EP)", str(tq["EP"]), "One representative for each class: each relational operator, each pytest exit code class, each operator filter, status filters, file types in source discovery."],
], [4.2, 2.4, 10.0], size=9.5)
h2(d, "2.3 Environment")
p(d, PY + ". Command: python -m pytest tests -v. The system and acceptance tests run the analyzer on sample_project, which takes about 17 to 19 seconds per run.")
h2(d, "2.4 Entry, exit and suspension criteria")
bullets(d, ["**Entry:** module committed, requirement linked, test written with an ID header.",
            "**Exit:** all test cases pass, each requirement has at least one passing test, defects of Critical or High severity are fixed and retested (or listed as a limitation with the reason).",
            "**Suspension:** the baseline sample project does not pass its own tests, or the test environment is broken (for example the browser cannot start)."])
h2(d, "2.5 Test data")
bullets(d, ["**Tiny project:** two functions, is_adult(age) (age >= 18) and add(a, b). A strong suite (boundary and value assertions) and a weak suite (truthiness only) with known expected outcomes.",
            "**Sample project (shop):** pricing.py and inventory.py, 94 mutants. Weak suite: 20 tests. Improved suite: 56 tests.",
            "**Special inputs:** a file with a syntax error, a hanging loop, a division by zero created by a mutant, an HTML/script string inside the code."])

h1(d, "3. Test Scenarios")
sc = [
    ("SC1", "Mutant generation", "U01-U21, U29-U31"),
    ("SC2", "Execution and classification", "U25, U27, U28, I01-I04, I07, I08"),
    ("SC3", "Scoring and weak-test analysis", "U22-U24, U26, U32-U34, I09, S12"),
    ("SC4", "Reports and dashboard", "I14, I21, S01-S09"),
    ("SC5", "Command line and error handling", "I05, I15-I20, I23"),
    ("SC6", "Reliability, performance, security, portability", "I06, I10-I13, I22, S10, S11, S13, U15"),
    ("SC7", "User acceptance", "A01-A05"),
]
table(d, ["Scenario", "Description", "Test cases"], [list(x) for x in sc], [2.0, 6.6, 8.0], size=9.5)

landscape(d)
h1(d, "4. Test Cases with Results")
p(d, "Status and actual result are from the final run (" + RUN_DATE + "). A test case that is parametrized runs several times; it passes only if every run passes.", size=10)
rows = []
for tid in sorted(TC):
    x = DET[tid]
    rows.append([tid.replace("TC-", ""), x["req"], level(tid).replace(" (UAT)", ""), x["technique"], x["title"], x["pre"], x["input"], x["expected"], actual(tid), status(tid)])
table(d, ["ID", "Req.", "Level", "Technique", "Scenario", "Preconditions", "Input", "Expected result", "Actual result", "Status"], rows,
      [1.1, 1.3, 1.8, 1.5, 3.6, 3.5, 4.0, 4.4, 3.7, 1.3], size=7.5, status_col=9)

h1(d, "5. Requirements-to-Test Traceability Matrix")
rows = []
for rid in [r[0] for r in FR] + [r[0] for r in NFR]:
    ids = m[rid]
    cell = {lv_: [i.replace("TC-", "") for i in ids if level(i) == lv_] for lv_ in LEVEL.values()}
    rows.append([rid, ", ".join(cell["Unit"]) or "-", ", ".join(cell["Integration"]) or "-", ", ".join(cell["System"]) or "-", ", ".join(cell["Acceptance (UAT)"]) or "-", str(len(ids))])
table(d, ["Requirement", "Unit", "Integration", "System", "Acceptance", "Total"], rows, [2.4, 8.2, 6.0, 4.4, 3.2, 2.2], size=8.5, bold_first=True)
p(d, f"Result: {len(rows)} of {len(rows)} requirements are covered by at least one test case (100%).", bold=True)
save(d, "D5_Test_Plan_and_Test_Cases.docx")

# =================================================================== D6
d = new_doc(HDR + " | Test Execution and Defect Report")
cover(d, "Test Execution and Defect Report", "Deliverable 6")
h1(d, "1. Summary")
total_exec = sum(t["runs"] for t in TC.values())
p(d, f"All {len(TC)} test cases ({total_exec} test executions, because some are parametrized) passed in the final run on {RUN_DATE}. Along the way the tests and reviews found 8 defects: 7 in the product and 1 in a test script. Seven are fixed and retested. One (DEF-03, Windows process kill) is fixed in the code but still needs a retest on a Windows machine.")
table(d, ["Item", "Value"], [
    ["Environment", PY],
    ["Command", "python -m pytest tests -v --tc-out=evidence/tc_final.json"],
    ["Final run", f"{RUN_DATE}: {total_exec} passed, 0 failed, 0 skipped, 74.08 s"],
    ["Test cases", f"{len(TC)} (Unit {lv['Unit']}, Integration {lv['Integration']}, System {lv['System']}, Acceptance {lv['Acceptance (UAT)']})"],
    ["Evidence files", "evidence/pytest_final.txt (full log), evidence/junit_final.xml, evidence/tc_final.json, evidence/run1_failures.txt (first run failures), evidence/screens/"],
], [3.4, 13.2], size=9.5)
h2(d, "1.1 Results by level")
rows = []
for L in LEVEL.values():
    ids = [i for i in TC if level(i) == L]
    rows.append([L, str(len(ids)), str(sum(TC[i]["runs"] for i in ids)), str(sum(TC[i]["runs"] - TC[i]["failed"] for i in ids)), str(sum(TC[i]["failed"] for i in ids))])
rows.append(["Total", str(len(TC)), str(total_exec), str(total_exec - sum(t["failed"] for t in TC.values())), str(sum(t["failed"] for t in TC.values()))])
table(d, ["Level", "Test cases", "Executions", "Passed", "Failed"], rows, [5.0, 2.8, 3.0, 2.8, 3.0], size=9.5)

h1(d, "2. Test Execution History")
p(d, "The tests were run in several rounds. Round 1 is the first time each suite ran, before any fix. The failures in round 1 are real and are the source of defects DEF-01, DEF-02, DEF-04, DEF-05 and DEF-07.")
table(d, ["Round", "What was run", "Executed", "Passed", "Failed", "Failed test cases"], [
    ["1a", "Unit suite, first run", "44", "43", "1", "TC-U21"],
    ["1b", "Integration suite, first run", "22", "21", "1", "TC-I12"],
    ["1c", "System and acceptance suites, first run (594.6 s, slowed by DEF-04)", "19", "16", "3", "TC-S02, TC-S09, TC-S11"],
    ["2", "Unit and integration after fixing DEF-01, DEF-02, DEF-03", "66", "66", "0", "none"],
    ["3", "Full suite after fixing DEF-04, DEF-05, DEF-07", "-", "-", "-", "Not completed: the DEF-04 fix caused DEF-06 (crash in the system-suite fixture)"],
    ["4", "Full suite after fixing DEF-06", "85", "85", "0", "none"],
    ["5 (final)", "Full suite with the regression tests added (TC-U29 to U34, TC-I21 to I23)", str(total_exec), str(total_exec), "0", "none"],
], [1.7, 6.6, 1.8, 1.5, 1.5, 3.5], size=9)
p(d, "First-run pass rate for rounds 1a to 1c: 80 of 85 executions passed (94.1%). The final pass rate is 100%.")

landscape(d)
h1(d, "3. Test Execution Results")
rows = []
for tid in sorted(TC):
    x = DET[tid]
    rows.append([tid.replace("TC-", ""), level(tid).replace(" (UAT)", ""), x["title"], x["expected"], actual(tid), status(tid), str(TC[tid]["runs"]), f"{TC[tid]['duration']:.2f}"])
table(d, ["ID", "Level", "Test case", "Expected result", "Actual result", "Status", "Runs", "Sec."], rows,
      [1.1, 2.0, 5.0, 6.3, 6.8, 1.5, 1.1, 1.2], size=8, status_col=5)
p(d, "Evidence: evidence/pytest_final.txt lists every test with PASSED. Screenshot of the final run summary:")
figure(d, SCR / "pytest_final.png", 17.0, "Figure 1. Final test run (94 passed)")

h1(d, "4. Passed and Failed Test Cases")
passed = [i for i in sorted(TC) if TC[i]["failed"] == 0]
p(d, f"**Passed ({len(passed)} of {len(TC)}):** " + ", ".join(i.replace("TC-", "") for i in passed))
p(d, "**Failed in the final run:** none.")
p(d, "**Failed in the first run (before fixes):** TC-U21, TC-I12, TC-S02, TC-S09, TC-S11. TC-S02 was a defect in the test script, the other four showed product defects.")
p(d, "**Not covered by a test:** the Windows timeout path (DEF-03), see section 6.")

portrait(d)
h1(d, "5. Defect Log")
p(d, "Severity and priority definitions are in the SQA Plan, section 6.3. 'Found by' says where the defect came from; two defects (DEF-03 and DEF-08) were not found by a test case. DEF-07 is a defect in a test script, not in the product.")
table(d, ["ID", "Description", "Found by", "Severity", "Priority", "Status"],
      [[x["id"], x["title"], x["found"], x["sev"], x["pri"], x["status"]] for x in DEFECTS], [1.4, 6.1, 4.2, 1.6, 1.5, 1.8], size=8.5, status_col=5)
h2(d, "5.1 Defect details, reproduction steps and retest evidence")
for x in DEFECTS:
    h3(d, f"{x['id']}: {x['title']}")
    table(d, ["Field", "Detail"], [
        ["Found by", x["found"]], ["Severity / priority", f"{x['sev']} / {x['pri']}"], ["Status", x["status"]],
        ["Steps to reproduce", x["steps"]], ["Cause", x["cause"]], ["Fix", x["fix"]], ["Retest evidence", x["retest"]]],
        [3.2, 13.4], size=9, bold_first=True, zebra=False)

h1(d, "6. Unresolved Defects and Known Limitations")
h2(d, "6.1 Unresolved")
table(d, ["ID", "Item", "What is needed"], [
    ["DEF-03", "Windows process kill is fixed in the code and unit-tested on Linux only.", "Run TC-U27 and TC-I07 on a Windows machine (python -m pytest tests/unit/test_runner.py tests/integration/test_pipeline.py -k 'hung or hanging'). Close the defect if both pass."],
], [1.8, 6.4, 8.4], size=9.5)
h2(d, "6.2 Known limitations (not defects)")
bullets(d, ["Equivalent mutants cannot be detected automatically. Survivors need a human decision.",
            "String-constant mutants of error messages are common survivors and are often low value. Note: pytest.raises(match=...) uses a regular-expression search, so it does not detect a message that was wrapped in extra text. Compare str(excinfo.value) with == to kill such mutants.",
            "Each mutant runs the whole test suite. There is no test selection, so big suites take long.",
            "Tested on Python 3.13 and Linux only; Chromium only for the dashboard.",
            "User acceptance scenarios were executed as automated checks on real analyzer output. They are not a substitute for a session with real users; the team should run the analyzer on a project of its own and record the observations before the viva."])
save(d, "D6_Test_Execution_and_Defect_Report.docx")

# =================================================================== D7
d = new_doc(HDR + " | Software Quality Metrics Report")
cover(d, "Software Quality Metrics Report", "Deliverable 7")
loc = sum(1 for f in glob.glob(str(ROOT / "mutation_analyzer/*.py")) for l in open(f) if l.strip() and not l.strip().startswith("#"))
prod_def = [x for x in DEFECTS if x["id"] != "DEF-07"]
verified = [x for x in prod_def if x["status"] == "Fixed and retested"]
cov_total = COV["totals"]["percent_covered"]
cov_branch = COV["totals"]["percent_branches_covered"]
cov_stmt = COV["totals"]["percent_statements_covered"]
mut_dur = statistics.mean(x["duration"] for x in BEFORE["mutants"])
bo, ao = BEFORE["summary"]["overall"], AFTER["summary"]["overall"]
so, sa = SELF_B["summary"]["overall"], SELF_A["summary"]["overall"]

h1(d, "1. Purpose and Data Sources")
p(d, "This report calculates quality metrics for the project from data that was actually collected: the test run logs, the defect log and the tool's own output. Every number below can be traced to a file in the evidence/ or reports/ folder. Metrics that cannot be calculated honestly from the available data are listed in section 4 and are not reported.")
table(d, ["Metric", "Result"], [
    ["M1 Test pass rate", f"First run 94.1% (80/85), final 100% ({total_exec}/{total_exec})"],
    ["M2 Requirements test coverage", "100% (22/22 requirements have passing tests)"],
    ["M3 Defect density", f"{len(prod_def) / (loc / 1000):.1f} product defects per KLOC ({len(prod_def)} defects, {loc} lines)"],
    ["M4 Retest effectiveness", f"{len(verified)} of {len(prod_def)} product defects verified fixed by retest (85.7%); 1 of {len(prod_def)} fixes caused a new defect"],
    ["M5 Performance", f"Sample project: {BEFORE['meta']['elapsed_seconds']} s for {bo['total']} mutants; generation of 4,500 mutants in 1.8 s (was 552 s before the fix)"],
    ["M6 Tool code coverage", f"{cov_total:.1f}% statement + branch ({cov_stmt:.1f}% statements, {cov_branch:.1f}% branches)"],
    ["M7 Mutation score of analysed code", f"Sample project: {bo['score']}% to {ao['score']}% after adding tests; tool's own scoring.py: {so['score']}% to {sa['score']}%"],
    ["M8 Task completion (acceptance)", "5 of 5 acceptance scenarios completed (100%)"],
], [5.4, 11.2], size=9.5, bold_first=True)

h1(d, "2. Metrics, Calculations and Interpretation")
h2(d, "M1 Test pass rate")
p(d, "Formula: passed test executions / executed test executions x 100.")
table(d, ["Run", "Passed", "Executed", "Pass rate"], [
    ["First run of every suite (before any fix)", "80", "85", "94.1%"],
    ["Final run (" + DATE + ")", str(total_exec), str(total_exec), "100.0%"]], [8.0, 2.8, 2.8, 3.0], size=9.5)
p(d, "Interpretation: the first run failed 5 of 85 executions. These failures were useful: they exposed four product defects and one test-script error. A 100% final pass rate shows the fixes worked; it does not prove the absence of other defects.")
p(d, "Recommendation: keep the suite in the CI workflow so a rate below 100% blocks a merge.")

h2(d, "M2 Requirements test coverage")
p(d, "Formula: requirements with at least one passing test case / total requirements x 100 = 22 / 22 x 100 = 100%. The requirement list has 17 functional and 5 non-functional requirements. The least covered are FR-07, FR-15, NFR-01 and NFR-05 (one test case each).")
p(d, "Interpretation: every requirement is checked, but coverage by count is uneven: FR-03 (operators) has 11 test cases while four requirements have one. Recommendation: add a second case for those four, for example a coverage check on a package folder and a larger-screen layout check.")

h2(d, "M3 Defect density")
p(d, f"Size measure: {loc} non-blank, non-comment lines in the mutation_analyzer package (this includes the HTML/JavaScript template stored as a string in report.py). Product defects: {len(prod_def)} (DEF-07 is a test-script error and is excluded).")
p(d, f"Formula: defects / KLOC = {len(prod_def)} / {loc / 1000:.3f} = {len(prod_def) / (loc / 1000):.1f} defects per KLOC.")
figure(d, SCR / "chart_defects.png", 8.5, "Figure 1. Product defects by severity (7 defects)")
p(d, "Interpretation: this counts defects found during development and test, not after release, so it measures how many faults the tests exposed, not how many faults remain. The one Critical and two High defects (DEF-06, DEF-03, DEF-04) were all in the runner and mutator, the most complex code. The size is small, so a single defect changes the figure a lot; do not compare it with other projects.")
p(d, "Recommendation: spend most review time on mutators.py and runner.py; add a test for every defect found (done for DEF-01, 02, 04, 05, 06, 08).")

h2(d, "M4 Defect removal and retest effectiveness")
p(d, f"Formula: product defects verified fixed by a passing retest / product defects found = {len(verified)} / {len(prod_def)} = {100 * len(verified) / len(prod_def):.1f}%. DEF-03 is fixed in the code but can only be retested on Windows.")
p(d, "Regression rate: fixes that introduced a new defect / fixes = 1 / 7 = 14.3% (DEF-04's fix caused DEF-06).")
p(d, "Interpretation: retesting worked, and the one regression was caught by running the whole suite after the change, not only the test that had failed. It was also a gap: no unit test covered a module docstring at the top of a file until DEF-06 appeared.")
p(d, "Recommendation: run the Windows retest for DEF-03 before the demonstration. Defect removal efficiency (defects found before release / all defects) is not calculated because the project has no after-release defect data.")

h2(d, "M5 Performance and task completion")
table(d, ["Measurement", "Value", "Requirement", "Source"], [
    ["CLI run on sample project, weak tests (94 mutants, 20 tests, 2 workers)", f"{BEFORE['meta']['elapsed_seconds']} s", "< 60 s (NFR-03)", "reports/sample_before/results.json"],
    ["CLI run on sample project, improved tests (94 mutants, 56 tests)", f"{AFTER['meta']['elapsed_seconds']} s", "< 60 s", "reports/sample_after/results.json"],
    ["Average pytest time per mutant (weak tests)", f"{mut_dur:.2f} s", "-", "results.json, mutants[].duration"],
    ["Mutant generation, 1,874-line file, 4,500 mutants", "1.8 s", "< 30 s", "TC-S11 actual result"],
    ["Same test before the DEF-04 fix", "552.2 s", "< 30 s", "evidence/run1_failures.txt"],
    ["Acceptance scenarios completed", "5 of 5 (100%)", "all", "TC-A01 to TC-A05"],
], [7.2, 2.6, 2.8, 4.0], size=9)
p(d, "Interpretation: the tool is quick on a small project, and the performance defect was fixed by more than 300 times. A larger project will take longer in proportion to mutants x suite time; the mean cost per mutant is about 0.34 s here because the sample suite is tiny.")
p(d, "Recommendation: for large suites use --max-mutants with a seed, --fast, and more --workers.")

h2(d, "M6 Code coverage of the tool")
rows = [[k.replace("mutation_analyzer/", ""), f"{v['summary']['percent_covered']:.1f}%"] for k, v in COV["files"].items()]
rows.append(["Total", f"{cov_total:.1f}%"])
table(d, ["File", "Statement + branch coverage"], rows, [6.0, 6.0], size=9.5)
p(d, "Interpretation: 92.6% overall meets the 80% target in the SQA Plan. __main__.py shows 0% because it is only run in a child process, and the part of cli.py that runs in child processes is measured through the in-process test TC-I23. The uncovered lines in runner.py are mainly error branches for coverage failures and unusual pytest exit codes.")
p(d, "Recommendation: coverage alone is exactly what this project argues against. The next section is the better measure.")

h2(d, "M7 Mutation score, the product's own measure")
figure(d, SCR / "chart_cov_vs_score.png", 14.0, "Figure 2. Coverage and mutation score before and after adding tests")
table(d, ["Target", "Tests", "Mutants", "Killed", "Survived", "Mutation score", "Coverage"], [
    ["Sample project (shop)", "20 weak tests", str(bo["total"]), str(bo["killed"]), str(bo["survived"]), f"{bo['score']}%", f"{BEFORE['summary']['coverage_percent']}%"],
    ["Sample project (shop)", "56 improved tests", str(ao["total"]), str(ao["killed"]), str(ao["survived"]), f"{ao['score']}%", f"{AFTER['summary']['coverage_percent']}%"],
    ["Tool: scoring.py", "13 tests (first)", str(so["total"]), str(so["killed"]), str(so["survived"]), f"{so['score']}%", f"{SELF_B['summary']['coverage_percent']}%"],
    ["Tool: scoring.py", "16 tests (stronger)", str(sa["total"]), str(sa["killed"]), str(sa["survived"]), f"{sa['score']}%", f"{SELF_A['summary']['coverage_percent']}%"],
], [3.4, 3.0, 1.8, 1.6, 1.8, 2.6, 2.4], size=9)
p(d, f"Formula: killed / (killed + survived + timeout) x 100. Sample project before: 52 / 94 x 100 = {bo['score']}%. After: 91 / 94 x 100 = {ao['score']}%. No mutant ended as timeout or error in these runs.")
p(d, f"Interpretation: this is the problem from the proposal, shown with real numbers. The weak sample suite reached {BEFORE['summary']['coverage_percent']}% coverage but killed only {bo['score']}% of the mutants: a gap of {BEFORE['summary']['coverage_percent'] - bo['score']:.1f} points. After writing tests aimed at the 42 survivors the gap fell to {AFTER['summary']['coverage_percent'] - ao['score']:.1f} points. The same effect appeared when the analyzer was used on its own scoring.py: 86.9% coverage but a score of {so['score']}%, raised to {sa['score']}% by tests that check exact outputs.")
figure(d, SCR / "chart_by_operator.png", 13.5, "Figure 3. Sample project: mutation score by operator, weak against improved tests")
p(d, "By operator, the weak suite was perfect for condition negation (any test that takes both branches kills it) and poor for constant replacement (30.3%) and relational operators (54.2%), which need exact values and boundary inputs. This is the usual pattern: weak tests check that code runs, not the exact numbers or limits.")
p(d, "The 3 remaining survivors in the improved sample run are all error-message strings (for example 'quantity must be positive' changed to 'XXquantity must be positiveXX'). The tests used pytest.raises(match=...), which searches for the text inside the message, so the extra characters did not matter. Comparing the full message with == would kill them. The 21 survivors in the second self-analysis are mostly string dictionary keys in scoring.py (18 of them constant replacements).")
p(d, "Tests that killed nothing: in the sample runs one test, test_coupon_welcome_runs, killed no mutant, because it calls the function and asserts nothing. In the self-analysis the six test_classify cases are listed as killing nothing only because they test runner.py while the run mutated scoring.py.")
p(d, "Recommendations: (1) keep the checks of exact values and of both sides of every limit; (2) use a threshold such as --fail-under 80 in the pipeline; (3) review the survivors by hand before writing a test, because some are equivalent or low value (error texts).")

h2(d, "M8 Task completion in acceptance scenarios")
p(d, "Formula: acceptance scenarios completed successfully / scenarios attempted = 5 / 5 = 100%. The scenarios (TC-A01 to A05) cover a developer, a QA engineer, a student, a team lead and an educator. They ran against real analyzer output, not against people, so they show that the functions needed by each user exist and give correct data. They do not measure how easy the tool is for a person.")
h1(d, "3. Overall Assessment")
bullets(d, ["Functional correctness: all 22 requirements have passing tests; 8 defects were found and 7 are verified fixed.",
            "Process quality: a regression (DEF-06) and a Windows-only fault (DEF-03) show where review and test coverage were thin. Both lessons are in the SQA plan checklist.",
            "Product effectiveness: the analyzer exposes weak tests clearly. On the sample project the score moved from 55.3% to 96.8% by acting on its report."])
h1(d, "4. Metrics Not Reported")
table(d, ["Metric", "Why it is not reported"], [
    ["Defect removal efficiency", "No data about defects found after release."],
    ["Response time of the dashboard", "Not measured. The page is a static file; only a no-error check was run (TC-S01)."],
    ["User satisfaction or usability scores", "No real users took part. Scenarios were checked by test code."],
    ["Mean time to fix a defect", "The defects were found and fixed in one working session; no per-defect timestamps were kept."],
], [5.4, 11.2], size=9.5)
save(d, "D7_Software_Quality_Metrics_Report.docx")
print("ok")
