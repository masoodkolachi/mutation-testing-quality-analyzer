from common import *
import glob
from collections import Counter

HDR = "Mutation Testing Quality Analyzer | SQE Project | Fall 2026"
m = req_to_tcs()
bo, ao = BEFORE["summary"]["overall"], AFTER["summary"]["overall"]
so, sa = SELF_B["summary"]["overall"], SELF_A["summary"]["overall"]
total_exec = sum(t["runs"] for t in TC.values())
loc = sum(1 for f in glob.glob(str(ROOT / "mutation_analyzer/*.py")) for l in open(f) if l.strip() and not l.strip().startswith("#"))

d = new_doc(HDR + " | Final Report")
cover(d, "Final Project Report", "Deliverable 8")

h1(d, "Abstract")
p(d, f"The Mutation Testing Quality Analyzer measures how well a pytest test suite detects faults. It creates small changes (mutants) in Python code, runs the existing tests against each one, and reports how many the tests caught. On the bundled sample project the weak test suite had {BEFORE['summary']['coverage_percent']}% code coverage but a mutation score of only {bo['score']}%. After writing tests for the surviving mutants the score rose to {ao['score']}%. The tool was tested with {len(TC)} test cases ({total_exec} executions, all passing), eight defects were found and recorded, and the quality metrics in this report come from real measurements.")

h1(d, "1. Introduction")
h2(d, "1.1 Problem")
p(d, "Developers often use code coverage to judge their tests. Coverage shows which lines were executed, not whether the tests would notice a wrong result. A test that calls a function and asserts nothing gives full coverage and no protection. Teams need a way to measure fault detection directly, find the weak tests, and see the result in a form that is easy to read.")
h2(d, "1.2 Solution")
p(d, "The analyzer applies six mutation operators to Python source through the ast module, runs pytest on every mutant in an isolated copy of the project, classifies each mutant as killed, survived, timeout or error, calculates the mutation score and produces an HTML dashboard with charts, filters and improvement hints.")
h2(d, "1.3 Objectives and what was achieved")
table(d, ["Objective (from the proposal)", "Result"], [
    ["Generate mutants automatically from Python source", "Done. Six operators, 94 mutants for the sample project, 4,500 for a 1,874-line synthetic file in 1.8 s."],
    ["Run the pytest suite against each mutant", "Done. Isolated copies, parallel workers, timeout, baseline check."],
    ["Classify as killed, survived, timeout or error", "Done. Rules in SRS FR-08; tested with each outcome (TC-U25, TC-I07, TC-I08)."],
    ["Calculate the mutation score", "Done. Overall and per file, operator and function."],
    ["Identify weak tests and poorly tested code", "Done. Surviving mutants with hints, weakest functions, tests that killed nothing."],
    ["Quality reports and a visual dashboard", "Done. Self-contained HTML dashboard, JSON and text summary."],
], [6.8, 9.8], size=9.5)

h1(d, "2. Requirements")
p(d, "The full SRS is Deliverable 2. In short, the product has 17 functional and 5 non-functional requirements.")
table(d, ["Group", "Requirements", "Examples"], [
    ["Input and generation", "FR-01 to FR-05", "Command line, AST parsing, six operators, one change per mutant, skip docstrings and marked lines"],
    ["Execution", "FR-06 to FR-09", "Green baseline, isolated copies, classification, timeout"],
    ["Analysis", "FR-10, FR-11, FR-15", "Mutation score, survivors with hints, weak tests, coverage next to score"],
    ["Reporting", "FR-12 to FR-14", "Dashboard, filters, JSON and text"],
    ["Control", "FR-16, FR-17", "Workers, sampling, threshold, clear errors and exit codes"],
    ["Quality attributes", "NFR-01 to NFR-05", "Usability, reliability, performance, security, portability"],
], [3.6, 3.4, 9.6], size=9.5)

h1(d, "3. Design")
p(d, "The design is in Deliverable 3. The tool is five modules: mutators (Zunair Ali), runner, scoring and cli (Masood Ahmed) and report (Deepa Kumari).")
figure(d, DIA / "arch.png", 16.0, "Figure 1. Component diagram")
p(d, "Main design choices: an AST-based engine written for the project (full control of operators and data), private project copies for every worker, a green baseline as a precondition, a timeout derived from the baseline speed, and a single-file offline dashboard that treats all analysed code as untrusted text.")

h1(d, "4. Quality Assurance Activities")
p(d, "The SQA Plan (Deliverable 4) set quality objectives, coding conventions, four review checklists, a risk list and the test strategy. Activities actually carried out:")
bullets(d, ["Requirements written with IDs and acceptance criteria, then linked to test cases (traceability matrix in the SRS and Test Plan).",
            "Code review of the runner against the checklist. It found the Windows-only process kill (DEF-03) before any test could.",
            "Test cases written with an ID header in each test, so the documents are generated from the tests and cannot drift from them.",
            "Full regression run after each fix. This caught the regression DEF-06.",
            "The analyzer was used on its own code (self-analysis), which led to a usability fix (DEF-08) and stronger tests."])

h1(d, "5. Testing")
lv = Counter(level(i) for i in TC)
tq = Counter(t["technique"] for t in TC.values())
table(d, ["Level", "Test cases", "Technique", "Test cases"], [
    ["Unit", str(lv["Unit"]), "Positive", str(tq["Positive"])],
    ["Integration", str(lv["Integration"]), "Negative", str(tq["Negative"])],
    ["System", str(lv["System"]), "Boundary value", str(tq["BVA"])],
    ["Acceptance (UAT)", str(lv["Acceptance (UAT)"]), "Equivalence partitioning", str(tq["EP"])],
], [4.0, 3.0, 5.6, 3.0], size=9.5)
p(d, f"All {len(TC)} test cases pass in the final run ({total_exec} executions). In the first run, 5 of 85 executions failed. Every requirement has at least one test case. Details: Deliverables 5 and 6.")
figure(d, SCR / "pytest_final.png", 16.5, "Figure 2. Final test run")

h1(d, "6. Defects")
table(d, ["ID", "Defect", "Severity", "Status"], [[x["id"], x["title"], x["sev"], x["status"]] for x in DEFECTS], [1.5, 10.0, 1.8, 3.3], size=9, status_col=3)
p(d, "Eight defects were logged: seven in the product and one in a test script. Two were not found by test cases (a code review finding and an exploratory finding during self-analysis). One fix caused a new defect, which was caught by the full regression run. The only open item is the Windows retest of DEF-03.")

h1(d, "7. Quality Metrics")
table(d, ["Metric", "Result"], [
    ["Test pass rate", f"94.1% first run, 100% final ({total_exec} of {total_exec})"],
    ["Requirements test coverage", "100% (22 of 22)"],
    ["Defect density", f"7 product defects in {loc} lines = {7 / (loc / 1000):.1f} per KLOC"],
    ["Retest effectiveness", "6 of 7 product defects verified fixed (85.7%); 1 awaiting a Windows retest"],
    ["Tool code coverage", f"{COV['totals']['percent_covered']:.1f}% statement + branch"],
    ["Analysis time, sample project", f"{BEFORE['meta']['elapsed_seconds']} s for 94 mutants"],
    ["Mutation score, sample project", f"{bo['score']}% with weak tests, {ao['score']}% with improved tests"],
    ["Mutation score, tool's own scoring.py", f"{so['score']}% first, {sa['score']}% after stronger tests"],
], [6.0, 10.6], size=9.5, bold_first=True)
figure(d, SCR / "chart_cov_vs_score.png", 13.5, "Figure 3. Coverage against mutation score")
p(d, "The most important result is the gap in the first two bars. High coverage did not mean good tests. The report pointed to the weak places (boundaries of discount_rate, exact amounts in line_total, the coupon rules) and writing tests for them closed most of the gap.")

h1(d, "8. Screenshots of the Product")
figure(d, SCR / "cli_before.png", 14.5, "Figure 4. Terminal summary for the sample project with weak tests")
figure(d, SCR / "dash_before_top.png", 15.5, "Figure 5. Dashboard, weak test suite")
figure(d, SCR / "dash_after_top.png", 15.5, "Figure 6. Dashboard after the improved tests were added")
figure(d, SCR / "dash_before_table_crop.png", 15.0, "Figure 7. Mutant table with one surviving mutant opened")

h1(d, "9. Setup and User Guide")
h2(d, "9.1 Install")
numbered(d, ["Install Python 3.10 or newer from python.org. On Windows tick 'Add Python to PATH'.",
             "Get the code: git clone https://github.com/masoodkolachi/mutation-testing-quality-analyzer, then open a terminal in the project folder.",
             "Install the packages: pip install -r requirements.txt. This installs pytest, coverage and Playwright.",
             "Only for the dashboard tests: python -m playwright install chromium."])
h2(d, "9.2 Run the analyzer on the sample project")
code(d, """python -m mutation_analyzer run --project sample_project --source shop --tests tests --out reports/demo
python -m mutation_analyzer run --project sample_project --source shop --tests tests tests_extra --out reports/demo2""")
p(d, "On Windows PowerShell the commands are the same; if 'python' is not recognised use 'py'. Open reports/demo/report.html in a browser.")
h2(d, "9.3 Run it on your own project")
code(d, "python -m mutation_analyzer run --project path\\to\\project --source src --tests tests --out report")
p(d, "Useful options: --operators ROR AOR (choose operators), --max-mutants 100 --seed 1 (quick sample), --workers 4, --fast, --fail-under 80 (exit code 3 below the limit), list (show the mutants only). Add '# pragma: no mutate' to a line to skip it.")
h2(d, "9.4 Read the report")
bullets(d, ["**Mutation score:** killed divided by valid mutants. Higher means the tests catch more faults.",
            "**Survived** mutants are the gaps. Open a row to see the changed line and a suggestion. Write a test that fails on that change.",
            "**Weakest functions** show where to start. **Tests that killed no mutant** are candidates for stronger assertions.",
            "Some survivors are equivalent mutants (the change does not alter behaviour) and need no test."])
h2(d, "9.5 Run the project's tests")
code(d, "python -m pytest tests -v\npython -m pytest tests/unit tests/integration tests/acceptance   # without a browser")

h1(d, "10. Individual Contributions")
p(d, "Responsibilities are those agreed in the proposal. Each member owns a module, its tests and the matching sections of the documents.")
table(d, ["Member", "Code owned", "Tests owned", "Documents and other work"], [
    ["Masood Ahmed (Team Lead) 053-24-0011", "runner.py (baseline, isolated copies, pytest execution, timeout, classification), scoring.py (mutation score, survivors, weak tests), cli.py", "tests/unit/test_runner.py, test_scoring.py, tests/integration/", "Defect log, test execution, metrics report (D7), final test run, repository setup"],
    ["Zunair Ali 053-24-0027", "mutators.py (AST parsing, six operators, deduplication, skipping rules, per-statement patching)", "tests/unit/test_mutators.py", "Design decisions for the mutation engine, review of runner code"],
    ["Deepa Kumari 053-24-0032", "report.py (HTML/CSS/JavaScript dashboard, charts, filters, JSON and text output), sample_project/", "tests/system/test_dashboard.py, tests/acceptance/", "SQA Plan upkeep (D4), UI screenshots, presentation (D9)"],
    ["All members", "-", "-", "SRS, design, test plan and test cases, user acceptance scenarios, retesting, final report"],
], [3.6, 5.2, 3.8, 4.0], size=9)

h1(d, "11. Limitations")
bullets(d, ["Equivalent mutants cannot be recognised automatically, so a perfect score is not always possible.",
            "Every mutant runs the whole test suite. Large suites need sampling (--max-mutants) or more workers.",
            "Tested on Python 3.13 and Linux. The Windows timeout code is written and reviewed but not yet retested on Windows (DEF-03).",
            "Mutations of string constants, especially error messages, produce many low-value survivors.",
            "Acceptance scenarios were executed as automated checks on real output; no usability session with people was held.",
            "Flaky tests can give misleading kills or survivors. The baseline check only guards against a failing suite."])

h1(d, "12. Future Improvements")
bullets(d, ["Run only the tests that cover the mutated line (coverage-based test selection) to cut run time sharply.",
            "Cache results per mutant so a re-run only handles changed code.",
            "Detect some equivalent mutants (for example, mutations of unreachable code or of messages) and let the user ignore categories.",
            "Option to skip string constants and logging calls.",
            "A diff between two reports to show which survivors were fixed.",
            "A GitHub Actions summary and a pull-request comment with the score.",
            "More operators (remove a statement, swap function arguments, change a loop bound).",
            "Support for unittest as well as pytest, then other languages."])

h1(d, "13. Conclusion")
p(d, f"The project shows with real numbers why coverage is not enough: {BEFORE['summary']['coverage_percent']}% coverage with a {bo['score']}% mutation score. The analyzer finds the gap, names the functions and lines, and suggests what to test. Following its report raised the sample score to {ao['score']}%. The quality process (requirements, reviews, traceable tests, a defect log with retests, and metrics) found and fixed eight defects and gave an honest picture of what is and is not verified.")

h1(d, "References")
bullets(d, ["DeMillo, R. A., Lipton, R. J. and Sayward, F. G. (1978). Hints on test data selection: Help for the practicing programmer. IEEE Computer, 11(4), 34-41.",
            "Jia, Y. and Harman, M. (2011). An analysis and survey of the development of mutation testing. IEEE Transactions on Software Engineering, 37(5), 649-678.",
            "Python Software Foundation. The ast module, Python 3 documentation.",
            "pytest documentation, docs.pytest.org.",
            "Coverage.py documentation, coverage.readthedocs.io."])

h1(d, "Appendix A. Deliverables and Where to Find Them")
table(d, ["No.", "Deliverable", "File / location"], [
    ["1", "Project proposal", "Submitted earlier"],
    ["2", "Software Requirements Specification", "D2_Software_Requirements_Specification.docx"],
    ["3", "Software design and GitHub repository", "D3_Software_Design_and_GitHub_Repository.docx; repository folder mutation-testing-quality-analyzer"],
    ["4", "Software Quality Assurance Plan", "D4_Software_Quality_Assurance_Plan.docx"],
    ["5", "Test plan and test cases", "D5_Test_Plan_and_Test_Cases.docx"],
    ["6", "Test execution and defect report", "D6_Test_Execution_and_Defect_Report.docx"],
    ["7", "Software quality metrics report", "D7_Software_Quality_Metrics_Report.docx"],
    ["8", "Final product and report", "This report and the repository"],
    ["9", "Presentation, demonstration and viva", "D9_Presentation.pptx, D9_Demo_Plan_Script_and_Viva_Prep.docx"],
], [1.2, 6.0, 9.4], size=9.5)
save(d, "D8_Final_Project_Report.docx")
print("ok")
