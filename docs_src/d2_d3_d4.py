from common import *

HDR = "Mutation Testing Quality Analyzer | SQE Project | Fall 2026"
m = req_to_tcs()

# =================================================================== D2 SRS
d = new_doc(HDR + " | Software Requirements Specification")
cover(d, "Software Requirements Specification", "Deliverable 2")

h1(d, "1. Introduction")
h2(d, "1.1 Purpose")
p(d, "This document states what the Mutation Testing Quality Analyzer must do and how well it must do it. It is the reference for design, for the test plan (Deliverable 5) and for the acceptance checks in the final demonstration. Every requirement has an identifier so that each one can be traced to at least one test case.")
h2(d, "1.2 Scope")
p(d, "The product is a command-line tool with an HTML dashboard. It measures how well an automated pytest suite detects faults in Python code. It makes small deliberate changes to the source (mutants), runs the existing tests against each one, and reports which changes the tests caught and which they missed.")
p(d, "Out of scope, as agreed in the proposal: languages other than Python, automatic generation of new tests, and integration with enterprise CI/CD systems. The tool only shows where tests are weak. It does not write the missing tests.")
h2(d, "1.3 Definitions")
table(d, ["Term", "Meaning"], [
    ["Mutant", "A copy of the source code with exactly one small change."],
    ["Killed", "At least one test failed on the mutant, so the tests noticed the change."],
    ["Survived", "All tests still passed on the mutant. Either the tests are weak or the change did not alter behaviour (an equivalent mutant)."],
    ["Timeout", "The test run on a mutant did not finish within the time limit, for example because the change made a loop endless."],
    ["Error", "The mutant broke the program before the tests could run properly (for example an import fails). Not counted in the score."],
    ["Baseline run", "A run of the tests on the unchanged code. It must be green before mutation starts."],
    ["Mutation score", "Killed mutants divided by valid mutants, as a percentage. Valid = killed + survived + timeout."],
    ["AOR, ROR, LOR, CNO, RVR, CRP", "The six operators: arithmetic, relational, logical, condition negation, return value and constant replacement."],
], [4.2, 12.4])
h2(d, "1.4 References")
bullets(d, ["Project proposal, Mutation Testing Quality Analyzer (Deliverable 1), submitted earlier in this course.",
            "SQE Project Requirements description from the course instructor.",
            "Python documentation: the ast module. pytest documentation: usage and exit codes.",
            "DeMillo, Lipton and Sayward (1978), Hints on Test Data Selection: Help for the Practicing Programmer. IEEE Computer 11(4)."])

h1(d, "2. Overall Description")
h2(d, "2.1 Problem and product perspective")
p(d, "Developers often judge their tests by code coverage. Coverage only shows which lines ran, not whether the tests check the results. A suite can reach very high coverage and still miss real bugs. The analyzer closes that gap by measuring fault detection directly. It is a stand-alone tool: it reads a project folder, runs pytest, and writes a report. It does not need a server or an internet connection.")
h2(d, "2.2 User classes")
table(d, ["User", "What they need from the product"], [
    ["Software developer", "Check whether unit tests really catch bugs and find the exact line a test is missing."],
    ["QA / test engineer", "Judge the quality of a test suite and find gaps that coverage numbers do not show."],
    ["Student or educator", "Learn and teach mutation testing: see what each mutant changed and which operator created it."],
    ["Project manager / team lead", "Read a single quality figure and use it as a threshold before a release."],
], [4.6, 12.0])
h2(d, "2.3 Operating environment")
bullets(d, ["Python 3.10 or newer (uses ast.unparse), pytest 8 or newer. coverage is optional.",
            "Linux, macOS or Windows with a command line. The dashboard opens in any current browser.",
            "The tool was developed and tested on Python 3.13 on Linux. See the limitations in the final report."])
h2(d, "2.4 Constraints and assumptions")
bullets(d, ["The analysed project must use pytest and its tests must pass on the unchanged code.",
            "The tool runs the user's own code and tests many times. It must only be used on code the user trusts.",
            "Tests are assumed to be deterministic. Flaky tests can make a mutant look killed or survived by chance.",
            "Equivalent mutants cannot be detected automatically, so a score of 100 percent is not always reachable."])

h1(d, "3. Use Cases and User Stories")
figure(d, DIA / "usecase.png", 14.5, "Figure 1. Use-case diagram")
table(d, ["ID", "Use case", "Main flow (short)"], [
    ["UC1", "Run mutation analysis", "User gives project, source and test paths. System runs the baseline, generates mutants, runs tests on each, writes the report."],
    ["UC2", "Choose operators or sample", "User limits the operators or asks for a seeded random sample of mutants to save time."],
    ["UC3", "View score and survivors", "User opens report.html and reads the mutation score, weakest functions and surviving mutants with hints."],
    ["UC4", "Filter and inspect mutants", "User filters by status, operator, file or text and opens a row to see the code change."],
    ["UC5", "Use the score as a release gate", "User runs with --fail-under N. Exit code 3 tells the pipeline the suite is not good enough."],
    ["UC6", "Compare coverage and score", "User reads coverage and mutation score side by side to see how much coverage overstates test quality."],
], [1.5, 4.5, 10.6])
h2(d, "3.1 User stories")
table(d, ["ID", "As a", "I want", "So that", "Requirements"],
      [[a, b, c, e, f] for a, b, c, e, f in USER_STORIES], [1.2, 2.9, 5.0, 4.9, 2.6], size=9)

h1(d, "4. Functional Requirements")
p(d, "Priority: High means the product is not usable without it. Each requirement has an acceptance criterion that can be checked by a test.")
table(d, ["ID", "Requirement", "Priority", "Acceptance criterion"],
      [[a, b, c, e] for a, b, c, e in FR], [1.4, 7.0, 1.6, 6.6], size=9, bold_first=True)

h1(d, "5. Non-Functional Requirements")
table(d, ["ID", "Quality attribute", "Requirement", "How it is measured"],
      [[a, b, c, e] for a, b, c, e in NFR], [1.5, 2.3, 7.2, 5.6], size=9, bold_first=True)

h1(d, "6. External Interfaces")
h2(d, "6.1 Command line")
table(d, ["Command / option", "Meaning"], [
    ["run --project P --source S... --tests T...", "Run a full analysis. --project defaults to the current folder."],
    ["list --project P --source S...", "Show the mutants that would be created, without running tests."],
    ["--out DIR", "Output folder (default mutation_report)."],
    ["--operators AOR ROR ...", "Use only these operators."],
    ["--workers N", "Number of parallel pytest runs (default 2)."],
    ["--max-mutants N --seed S", "Run a random sample of N mutants, reproducible with the seed."],
    ["--timeout-factor F", "Mutant time limit = baseline time x F (default 5, minimum 5 seconds)."],
    ["--fast", "Stop at the first failing test for each mutant (faster, less detail on killing tests)."],
    ["--no-coverage", "Skip the coverage measurement."],
    ["--fail-under X", "Exit with code 3 if the mutation score is below X."],
    ["Exit codes", "0 success, 2 invalid input or failing baseline, 3 score below --fail-under."],
], [6.2, 10.4], size=9.5)
h2(d, "6.2 Output files")
table(d, ["File", "Content"], [
    ["report.html", "Self-contained dashboard: summary cards, outcome chart, score by file and by operator, weakest functions, tests that killed nothing, filterable table of all mutants."],
    ["results.json", "All data: run information, baseline, summary, and every mutant with status and killing tests."],
    ["summary.txt", "Readable text summary printed to the console at the end of a run."],
], [3.2, 13.4])
h2(d, "6.3 Mutation operators")
table(d, ["Code", "Operator", "Changes", "Example"], [
    ["AOR", "Arithmetic", "+ and - swap; * becomes /; / becomes *; // becomes /; % and ** become *; also for += style operators", "a + b becomes a - b"],
    ["ROR", "Relational", "< gives <= and >=; <= gives < and >; > gives >= and <=; >= gives > and <; == and != swap", "x >= 10 becomes x > 10"],
    ["LOR", "Logical", "and and or swap", "a and b becomes a or b"],
    ["CNO", "Condition negation", "if, while and conditional expressions get 'not' in front of the condition", "if c: becomes if not c:"],
    ["RVR", "Return value", "return x becomes return None; True and False swap; a bare return None is left alone", "return total becomes return None"],
    ["CRP", "Constant", "int and float +1; bool flipped; non-empty string wrapped in 'XX'; docstrings and f-string text excluded", "100 becomes 101"],
], [1.5, 3.0, 8.0, 4.1], size=9)

h1(d, "7. Traceability: Requirements to Test Cases")
p(d, "Each requirement is covered by at least one test case. The full test cases are in the Test Plan (Deliverable 5) and the results are in the Test Execution Report (Deliverable 6). The result column below is taken from the final test run on " + RUN_DATE.split()[0] + ".")
rows = []
for rid in [r[0] for r in FR] + [r[0] for r in NFR]:
    ids = m[rid]
    ok = all(TC[i]["failed"] == 0 for i in ids)
    rows.append([rid, ", ".join(i.replace("TC-", "") for i in ids), str(len(ids)), "Passed" if ok else "Failed"])
table(d, ["Requirement", "Test cases (TC- prefix omitted)", "Count", "Final result"], rows, [2.6, 10.2, 1.6, 2.2], size=9, status_col=3)
save(d, "D2_Software_Requirements_Specification.docx")

# =================================================================== D3 Design
d = new_doc(HDR + " | Software Design")
cover(d, "Software Design and GitHub Repository", "Deliverable 3")
h1(d, "1. Overview")
p(d, "The analyzer is a small pipeline of five modules. The command line reads the options, the runner executes the tests, the mutator creates the mutants, the scoring module turns results into numbers, and the report module writes the dashboard. The modules only exchange plain Python data (lists, dictionaries and one Mutant class), so each one can be tested alone.")
h1(d, "2. Architecture")
figure(d, DIA / "arch.png", 16.2, "Figure 1. Component diagram")
table(d, ["Module", "Responsibility", "Owner"], [
    ["mutators.py", "Parse source with ast, find every place an operator applies, create one mutant per change, remove duplicates, skip docstrings, f-string text and marked lines.", "Zunair Ali"],
    ["runner.py", "Run the baseline (with coverage), make private project copies, write each mutant into a copy, run pytest with a timeout in parallel, classify the result, collect killing tests.", "Masood Ahmed"],
    ["scoring.py", "Count statuses, calculate the mutation score per file, operator and function, list survivors with hints, weak functions and tests that killed nothing.", "Masood Ahmed"],
    ["report.py", "Write report.html (self-contained dashboard with charts and filters), results.json and summary.txt.", "Deepa Kumari"],
    ["cli.py", "Command line options, progress display, exit codes (0, 2, 3).", "Masood Ahmed"],
], [2.8, 10.8, 3.0], size=9.5)
h2(d, "2.1 Pipeline sequence")
figure(d, DIA / "seq.png", 15.5, "Figure 2. Sequence of one analysis run")

h1(d, "3. Design Decisions")
table(d, ["Decision", "Reason"], [
    ["Own AST-based mutation engine instead of calling mutmut", "The proposal named mutmut as an example of an existing library. A custom engine gives full control over the six required operators, the classification rules and the data needed for the dashboard (killing tests, functions, hints). It also keeps the code small enough for every member to explain in the viva."],
    ["Change the syntax tree, not the text", "A text replace could change the wrong place or produce invalid code. Editing the tree and unparsing always gives valid Python."],
    ["Only the changed top-level statement is unparsed", "The first version unparsed the whole file for every mutant and took 552 s for a 1,874-line file (defect DEF-04). Patching one statement takes 1.8 s for the same file."],
    ["Each mutant runs in a private copy of the project", "The user's files are never touched, so a crash or a kill signal cannot leave the project in a mutated state. Workers reuse their own copy and restore the file after every mutant."],
    ["Baseline must be green", "If the normal tests already fail, every mutant would look killed and the score would be meaningless."],
    ["Timeout = max(5 s, baseline time x 5)", "A change such as n -= 1 to n += 1 can create an endless loop. The limit is based on the real speed of the suite instead of a fixed number."],
    ["Errors are not valid mutants", "A mutant that cannot even be imported says nothing about test quality. Timeouts are valid but counted as not killed, which is the strict choice; the JSON also stores the score with timeouts counted as killed."],
    ["Dashboard is one HTML file with inline JavaScript and no libraries", "It opens offline, can be e-mailed or attached to a report, and does not depend on a CDN."],
    ["All text from the analysed code is escaped before display", "The report shows code from outside. It is inserted as text only, and the embedded JSON replaces '</' so a string in the code cannot close the data block."],
], [5.6, 11.0], size=9.5)

h1(d, "4. Data Model")
p(d, "The tool has no database. All data lives in one result dictionary which is written to results.json. Figure 3 shows the structures and Figure 4 the life of a single mutant.")
figure(d, DIA / "er.png", 13.0, "Figure 3. Data structures")
figure(d, DIA / "state.png", 13.0, "Figure 4. Mutant status transitions")
h2(d, "4.1 Mutant fields")
table(d, ["Field", "Type", "Meaning"], [
    ["id", "int", "Number in generation order. Stable for the same input."],
    ["file, line, function", "str, int, str", "Where the change is. function is the qualified name (for example Inventory.remove) or <module>."],
    ["operator, description", "str", "AOR, ROR, ... and a sentence such as 'replace >= with >'."],
    ["original_line, mutated_line", "str", "The changed code, shortened to the changed part for long statements."],
    ["status", "str", "pending, killed, survived, timeout or error."],
    ["killed_by", "list of str", "Names of the tests that failed on this mutant."],
    ["duration, detail", "float, str", "Seconds for the pytest run; last output lines for errors; time limit for timeouts."],
], [4.2, 2.8, 9.6], size=9.5)

h1(d, "5. User Interface")
p(d, "The tool has two interfaces: the terminal summary printed at the end of a run, and the HTML dashboard. The screenshots below were taken from real runs of the finished tool on the bundled sample project.")
figure(d, SCR / "cli_before.png", 15.0, "Figure 5. Terminal summary (sample project with the weak test suite)")
figure(d, SCR / "dash_before_top.png", 16.0, "Figure 6. Dashboard: summary cards, outcome chart, score by file and by operator")
figure(d, SCR / "dash_before_table_crop.png", 15.5, "Figure 7. Dashboard: mutant table filtered to 'survived', first row opened to show the change and the suggestion")
figure(d, SCR / "dash_mobile.png", 6.5, "Figure 8. Dashboard at 375 px width")

h1(d, "6. GitHub Repository")
p(d, "The complete source is in one repository. The folder layout and the purpose of each folder:")
code(d, """mutation_analyzer/   the tool (mutators, runner, scoring, report, cli)
sample_project/      example target code with weak (tests/) and improved (tests_extra/) test suites
tests/               unit, integration, system and acceptance tests of the tool
docs/                design notes, diagrams, GitHub workflow
evidence/            test run logs, screenshots, coverage output
reports/             real analyzer output (sample before and after, tool self-analysis)
.github/             CI workflow (runs all tests on every push) and defect issue template
README.md            what it is, quick start, options, layout, limitations
requirements.txt     pytest, coverage, playwright (dashboard tests only)""", 9)
bullets(d, ["**README:** explains the idea, the mutation score formula, installation, every option, the operators and known limitations.",
            "**Issue tracking:** every defect in the Test Execution Report (DEF-01 to DEF-08) is meant to be opened as a GitHub issue with the Defect report template and closed by the fixing commit. The template asks for ID, severity, priority, steps to reproduce, expected and actual result.",
            "**Branches and commits:** each member works on a feature branch for their own module (see docs/GITHUB_WORKFLOW.md), writes small commits with a message that says what changed and why, and opens a pull request that another member reviews with the checklist from the SQA Plan.",
            "**Continuous integration:** .github/workflows/ci.yml installs the dependencies and runs the full test suite on every push and pull request."])
save(d, "D3_Software_Design_and_GitHub_Repository.docx")

# =================================================================== D4 SQA plan
d = new_doc(HDR + " | Software Quality Assurance Plan")
cover(d, "Software Quality Assurance Plan", "Deliverable 4")
h1(d, "1. Purpose and Scope")
p(d, "This plan describes how the team makes sure the Mutation Testing Quality Analyzer meets its quality requirements. It covers the product (the tool and its dashboard) and the process (reviews, testing, defect handling and measurement). A tool that judges other people's tests has to be trustworthy itself, so the quality bar is set on correctness of the score first.")

h1(d, "2. Quality Objectives and Attributes")
table(d, ["Attribute", "Objective", "Measure", "Target"], [
    ["Correctness", "Mutants and scores are exactly what the rules say.", "Requirements-based test pass rate; hand-checked score cases", "100% of test cases pass at release; every FR has a passing test"],
    ["Reliability", "Never damage the user's project; deterministic output.", "File hash check; repeatability test; leftover temp folders", "0 changed files, 0 leftover folders"],
    ["Performance", "Quick enough to use on a student project.", "Wall time on the sample project; generation time on a large file", "< 60 s; < 30 s"],
    ["Usability", "One command, readable output, works on a small screen.", "Acceptance scenarios; dashboard checks at 375 px", "All acceptance scenarios pass"],
    ["Security", "Code shown in the report cannot run or break the page.", "Hostile-input test on the dashboard", "No script execution"],
    ["Maintainability", "Modules small and separate, readable by every member.", "Module size, unit-test coverage, review checklist", "Tool statement + branch coverage of at least 80%"],
    ["Portability", "Runs without extra libraries.", "Import scan", "Only standard library (coverage optional)"],
    ["Test effectiveness", "The tool's own tests are good enough to catch faults.", "Mutation score of the tool's own tests (self-analysis)", "Measured and improved; no fixed target for the first run"],
], [2.6, 5.0, 5.0, 4.0], size=9)

h1(d, "3. Standards and Coding Conventions")
table(d, ["Area", "Rule"], [
    ["Style", "PEP 8: 4 spaces, snake_case for functions and variables, CapWords for classes, UPPER_CASE for constants. Lines should stay readable (about 100 characters)."],
    ["Documentation", "Every module has a docstring that says what it does. Every public function has a one-line docstring. Comments explain why, not what."],
    ["Type hints", "Used on public function signatures where they help the reader."],
    ["Structure", "One responsibility per module. No module imports the dashboard code except cli and report. No third-party import in the tool except the optional coverage package."],
    ["Error handling", "Input problems raise AnalyzerError with a clear message. The command line turns it into 'error: ...' and exit code 2. No raw tracebacks for user mistakes."],
    ["Tests", "Every test has an ID header in its docstring: 'TC-U01 | FR-03 | Positive | title', followed by Pre, Input and Expected lines. The test report is generated from these headers, so documents and tests cannot drift apart."],
    ["Git", "Feature branch per module, small commits, messages in the form 'module: what changed' (for example 'runner: kill process tree on timeout'). No direct pushes of unfinished work to main. Pull request needs one review."],
    ["Defects", "Every defect gets an ID (DEF-nn), severity, priority, reproduction steps and is retested before closing."],
], [3.0, 13.6], size=9.5)

h1(d, "4. Review Checklists")
p(d, "Reviews are done with these checklists before a deliverable or a pull request is accepted. A review finding that turns out to be a real fault goes into the defect log.")
h2(d, "4.1 Requirements review")
table(d, ["#", "Check", ""], [[str(i + 1), t, "[ ]"] for i, t in enumerate([
    "Each requirement has a unique ID and says only one thing.",
    "The requirement is measurable: a test can say pass or fail.",
    "Acceptance criteria are written for every high-priority requirement.",
    "No two requirements contradict each other.",
    "Each requirement is traceable to at least one test case.",
    "Non-functional requirements have numbers (time, size, count), not words like 'fast'."])], [0.9, 14.7, 1.0], size=9.5)
h2(d, "4.2 Design review")
table(d, ["#", "Check", ""], [[str(i + 1), t, "[ ]"] for i, t in enumerate([
    "Every requirement is handled by a named module.",
    "Modules have one clear job and few dependencies on each other.",
    "Failure cases are designed (bad input, hanging tests, broken mutants).",
    "The user's files are never written to.",
    "Data from the analysed code is treated as untrusted when it is displayed."])], [0.9, 14.7, 1.0], size=9.5)
h2(d, "4.3 Code review")
table(d, ["#", "Check", ""], [[str(i + 1), t, "[ ]"] for i, t in enumerate([
    "Follows the coding conventions in section 3.",
    "No code that only works on one operating system without a fallback (paths, signals, shell commands).",
    "All external commands have a timeout and their errors are handled.",
    "Temporary files and processes are cleaned up, also on failure (try/finally).",
    "No duplicated logic that should be one function.",
    "Edge cases considered: empty input, one item, very large input, unusual names.",
    "New behaviour has a test with an ID and a requirement."])], [0.9, 14.7, 1.0], size=9.5)
h2(d, "4.4 Test review")
table(d, ["#", "Check", ""], [[str(i + 1), t, "[ ]"] for i, t in enumerate([
    "The test asserts on a concrete result, not only that nothing crashed.",
    "Boundaries are tested on both sides of the limit.",
    "Negative cases (bad input) exist next to positive cases.",
    "The test does not depend on another test or on the order of tests.",
    "The test cleans up after itself."])], [0.9, 14.7, 1.0], size=9.5)
h2(d, "4.5 Review record")
table(d, ["Review", "Item reviewed", "Result"], [
    ["Code review pass 1 (before the first test run)", "runner.py against checklist 4.3, point 2 (operating-system differences)", "1 finding: POSIX-only process kill. Logged as DEF-03."],
], [4.4, 7.0, 5.2], size=9.5)

h1(d, "5. Risk Identification and Mitigation")
table(d, ["ID", "Risk", "Likelihood", "Impact", "Mitigation", "What happened"], [
    ["R1", "Equivalent mutants make a perfect score unreachable and confuse users.", "High", "Medium", "State clearly in the report and docs that survivors need a human look. Provide # pragma: no mutate.", "Remaining survivors in the sample run were inspected (see Metrics report)."],
    ["R2", "Long run time on big test suites (every mutant runs the whole suite).", "High", "High", "Parallel workers, --max-mutants sampling, --fast mode, timeout based on the baseline.", "Sample project: 17 to 19 s for 94 mutants. Generation slowness (DEF-04) was found and fixed."],
    ["R3", "Flaky tests give random kills or survivors.", "Medium", "High", "Baseline must be green; document the assumption; recommend fixing flaky tests first.", "Not observed in this project."],
    ["R4", "Hanging mutant (endless loop) blocks the run.", "Medium", "High", "Timeout and kill of the whole process tree.", "Tested (TC-I07). Windows variant found in review (DEF-03)."],
    ["R5", "Different behaviour on Windows, where the team works.", "Medium", "High", "Avoid POSIX-only calls; review checklist point; test on Windows before the demo.", "DEF-03 found. Windows run still to be done by the team."],
    ["R6", "Tool damages the user's project if it crashes mid-run.", "Low", "High", "Work only in private copies; restore in finally; hash test.", "TC-I06 passes."],
    ["R7", "Running untrusted code many times.", "Low", "High", "Document that the tool must be used only on trusted projects.", "Documented in the SRS."],
    ["R8", "Scope creep (new languages, test generation).", "Medium", "Medium", "Keep the out-of-scope list from the proposal; park ideas under 'future work'.", "Kept."],
    ["R9", "A fix introduces a new defect.", "Medium", "Medium", "Full regression run after every fix.", "Happened once (DEF-06); caught by the system suite and a regression test added."],
    ["R10", "Team member unavailable near deadline.", "Medium", "Medium", "Each member owns a module but all three have read the whole tool; viva preparation notes provided.", "No impact recorded."],
], [0.9, 3.6, 1.6, 1.4, 4.9, 4.2], size=8.5)

h1(d, "6. Testing Strategy")
h2(d, "6.1 Levels and techniques")
table(d, ["Level", "Purpose", "Tools", "Techniques"], [
    ["Unit", "Each function of the mutator, scoring and runner in isolation.", "pytest", "Equivalence partitioning (operator classes, exit codes), boundary values (empty input, zero valid mutants), positive and negative cases."],
    ["Integration", "Modules together: runner + mutators + scoring + report, and the command line.", "pytest, subprocess", "Tiny projects with known outcomes (strong and weak tests), failure injection (hanging mutant, import-breaking mutant, failing baseline)."],
    ["System", "The whole product through the command line and the dashboard in a real browser; performance.", "pytest, Playwright (Chromium)", "End-to-end on the sample project, filter checks, hostile input, small screen, timing."],
    ["User acceptance", "Scenarios written from the point of view of each user group in the proposal.", "pytest on real analyzer output", "Scenario checks against the acceptance criteria."],
], [2.6, 5.0, 3.0, 6.0], size=9)
h2(d, "6.2 Entry and exit criteria")
bullets(d, ["**Entry:** requirements reviewed, module committed, tests written with IDs and requirement links.",
            "**Exit:** all test cases pass, every requirement has at least one passing test, no open defect of Critical or High severity (a defect that cannot be retested in the team's environment is listed as a limitation), metrics report written from real data."])
h2(d, "6.3 Defect handling")
table(d, ["Severity", "Meaning"], [
    ["Critical", "The tool crashes or gives wrong results for normal input."],
    ["High", "A requirement is clearly not met or a main feature fails in a common situation."],
    ["Medium", "A feature works but with a clear problem; a workaround exists."],
    ["Low", "Cosmetic or minor; no effect on results."],
], [2.6, 14.0], size=9.5)
p(d, "Priority (High, Medium, Low) says how soon it is fixed. Lifecycle: New, Confirmed, Fixed, Retested and closed (or reopened if the retest fails). A defect found in a test script rather than in the product is recorded and classified as a test-script defect.")
h2(d, "6.4 Responsibilities")
table(d, ["Member", "Quality responsibilities"], [
    ["Masood Ahmed (Lead)", "Runner, scoring and command-line tests; defect log; metrics calculation; final test run."],
    ["Zunair Ali", "Mutation engine unit tests (operators, edge cases); review of runner code."],
    ["Deepa Kumari", "Dashboard system tests (browser, filters, small screen, hostile input); SQA plan upkeep; presentation."],
    ["All", "Requirements and design reviews, test plan and test cases, user acceptance scenarios, retesting of fixes."],
], [4.0, 12.6], size=9.5)
h2(d, "6.5 Schedule (from the proposal)")
table(d, ["Phase", "Planned dates", "Quality activities"], [
    ["Phase 1", "28 Oct to 3 Nov", "SRS, design, SQA plan, requirement and design reviews."],
    ["Phase 2", "4 Nov to 10 Nov", "Code reviews, test plan and test cases, unit and integration tests written alongside the code."],
    ["Phase 3", "11 Nov to 21 Nov", "Test execution, defect log, fixes and retests, metrics report, final report and presentation."],
    ["Phase 4", "Week 4", "Final demonstration and viva."],
], [2.4, 3.6, 10.6], size=9.5)

h1(d, "7. Configuration, Version Control and Metrics")
bullets(d, ["All source, tests, documents and evidence are kept in the GitHub repository. Releases are tagged.",
            "Test results and documents are generated from the test run, so a document always matches the code it describes.",
            "Metrics collected (see Deliverable 7): test pass rate, requirements test coverage, defect density, retest effectiveness, performance timings, tool code coverage, mutation score of the tool's own tests."])
save(d, "D4_Software_Quality_Assurance_Plan.docx")
print("ok")
