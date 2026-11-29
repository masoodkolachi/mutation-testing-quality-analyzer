from common import *
from d9_script import SCRIPT

HDR = "Mutation Testing Quality Analyzer | SQE Project | Fall 2026"
d = new_doc(HDR + " | Demo Plan, Script and Viva Preparation")
cover(d, "Demonstration Plan, Presentation Script and Viva Preparation", "Deliverable 9")

h1(d, "1. Plan for the Session")
table(d, ["Part", "Who", "Time"], [
    ["Presentation (14 slides, D9_Presentation.pptx)", "Masood, Zunair, Deepa as in the script", "about 8 minutes"],
    ["Live demonstration (section 3)", "Masood runs, Deepa shows the dashboard, Zunair explains the mutants", "about 6 minutes"],
    ["Selected test cases and defect handling (section 4)", "Masood", "about 4 minutes"],
    ["Metrics and results", "Masood (slides 10 to 12)", "included above"],
    ["Individual viva", "Each member answers about their own module and the whole project", "as the instructor decides"],
], [7.6, 6.2, 2.8], size=9.5)

h1(d, "2. Presentation Script (Roman Urdu)")
p(d, "Slide numbers match D9_Presentation.pptx. The same text is in the speaker notes of each slide. Technical words stay in English on purpose.", italic=True, size=10)
for n, who, txt in SCRIPT:
    h3(d, f"Slide {n}: {who}")
    p(d, txt)

h1(d, "3. Live Demonstration")
p(d, "Prepare before the session: open a terminal in the project folder, check that python -m pytest tests/unit -q passes, and keep reports/sample_before and reports/sample_after open in a browser tab as a backup in case the live run fails.")
table(d, ["Step", "What to do", "What to say or show"], [
    ["1", "python -m mutation_analyzer list --project sample_project --source shop", "94 mutants are listed, one line each, with file, line, operator and the change. Nothing has been run yet."],
    ["2", "python -m mutation_analyzer run --project sample_project --source shop --tests tests --out reports/demo", "Takes about 17 seconds. Point out the baseline (20 tests), the final score 55.32% and coverage 97.33%."],
    ["3", "Open reports/demo/report.html", "Cards, donut, score by file and operator. Weakest functions: Inventory.low_stock and discount_rate are at the top."],
    ["4", "Filter status = survived, open the first row", "Show the removed and added line and the suggestion. Say why this survived: no test asserts the returned value."],
    ["5", "python -m mutation_analyzer run --project sample_project --source shop --tests tests tests_extra --out reports/demo2", "The tests written from the report. Score 96.81%, 3 survivors left (error messages)."],
    ["6", "python -m mutation_analyzer run ... --fail-under 80; echo $?  (PowerShell: $LASTEXITCODE)", "Weak suite returns exit code 3, the improved suite returns 0: a release gate."],
], [1.2, 7.4, 8.0], size=9)

h1(d, "4. Selected Test Cases and Defect Handling")
table(d, ["Show", "Command", "Point to make"], [
    ["Boundary and score maths", "python -m pytest tests/unit/test_scoring.py -v", "TC-U22 to U24: 8 killed and 2 survived gives 80.0; zero valid mutants gives 0.0, no division by zero."],
    ["Hanging mutant", "python -m pytest tests/integration/test_pipeline.py -k hanging -v", "TC-I07: an endless loop mutant is classified as timeout and the run still finishes."],
    ["Failing baseline", "python -m pytest tests/integration/test_pipeline.py -k baseline -v", "TC-I03: the tool refuses to run when the normal tests fail."],
    ["Hostile code in the report", "python -m pytest tests/system/test_dashboard.py -k hostile -v", "TC-S07: a script in the analysed code is shown as text and never runs."],
    ["Defect log", "Open D6, section 5", "DEF-04: 552 s became 1.8 s. DEF-06: a regression caused by our own fix, caught by the full run, then a regression test (TC-U29) was added. DEF-03: Windows retest still open, and we say so."],
    ["Full run", "python -m pytest tests -v", "94 passed, about 75 seconds (needs Chromium installed for the dashboard tests)."],
], [3.6, 6.4, 6.6], size=9)

h1(d, "5. Viva Preparation")
p(d, "Each member should be able to answer the questions about their own module and the general questions. Answers are short on purpose: say it in your own words.")
h2(d, "5.1 General questions (everyone)")
table(d, ["Question", "Answer"], [
    ["What is mutation testing?", "We make one small deliberate change to the code (a mutant) and run the tests. If a test fails the mutant is killed. If all tests pass it survived, which shows a gap in the tests."],
    ["Why is coverage not enough?", "Coverage shows a line ran. A test with no assertion gives coverage and catches nothing. In our sample, 97.33% coverage but only 55.32% of mutants killed."],
    ["What is your mutation score formula?", "Killed / (killed + survived + timeout) x 100. Errors are not valid mutants. Timeouts count as not killed."],
    ["What is an equivalent mutant?", "A change that does not change behaviour, so no test can fail. It survives for a good reason. We cannot detect them automatically; this is a known limitation."],
    ["What were your main results?", "Sample project 55.32% to 96.81% after writing tests for survivors. 75 test cases, 94 executions, all passing. 8 defects logged, 7 verified fixed."],
    ["What is still open?", "DEF-03: the Windows process-kill fix has to be retested on a Windows machine. Also: no real-user usability study."],
    ["Which techniques did you use for test design?", "Positive, negative, boundary value analysis and equivalence partitioning. Example BVA: zero valid mutants, folder named 'tests', 375 px screen. Example EP: one case for each relational operator."],
    ["How do you trace requirements to tests?", "Each test has an ID header with the requirement, for example TC-U01 | FR-03. The traceability matrix in D2 and D5 is generated from those headers: 22 of 22 requirements covered."],
    ["Why did you write your own engine instead of using mutmut?", "Control over the six operators, the classification rules and the data the dashboard needs. The proposal named mutmut as an example of a library, not a requirement."],
], [5.2, 11.4], size=9)
h2(d, "5.2 Masood Ahmed: runner, scoring, cli")
table(d, ["Question", "Answer"], [
    ["Why must the baseline pass?", "If the original tests already fail, every mutant looks killed and the score means nothing. The tool stops with exit code 2."],
    ["How is a mutant classified?", "pytest exit code 1 is killed, 0 is survived, a timeout is timeout, any other code (for example a collection error) is error."],
    ["How do you protect the user's files?", "Each worker runs in a private copy of the project. The mutant is written into the copy and the original file is restored after every run. A test checks file hashes before and after."],
    ["How is the timeout chosen and what happens at the limit?", "max(5 s, baseline time x 5). At the limit the whole process tree is killed (killpg on Linux, taskkill on Windows)."],
    ["How does it find the tests that killed a mutant?", "pytest writes a JUnit XML file. We read the failed test cases from it."],
    ["What is DEF-03 and how did you find it?", "Code review: the first version used os.killpg and signal.SIGKILL, which do not exist on Windows. Fixed with a taskkill branch; the Windows retest is still pending."],
    ["Why can parallel workers give the same results?", "Each worker has its own copy of the project and only one mutant at a time, so runs do not touch each other. Test TC-I11 compares 1 and 2 workers."],
    ["What do the exit codes mean?", "0 success, 2 bad input or failing baseline, 3 score below --fail-under."],
], [5.2, 11.4], size=9)
h2(d, "5.3 Zunair Ali: mutation engine")
table(d, ["Question", "Answer"], [
    ["Why use the AST and not text replacement?", "Text replacement can hit the wrong place or produce invalid code. Changing the tree and unparsing always gives valid Python."],
    ["Explain one operator.", "ROR: x >= 10 gives x > 10 and x < 10. These test the boundary. A test that checks only a value far from the limit lets them survive."],
    ["How do you make sure each mutant has one change?", "The change is applied to one node in place, the statement is unparsed, then the node is restored. Test TC-U14 checks that every mutant compiles and differs in exactly one line."],
    ["Why are some mutants not generated?", "Docstrings, f-string text and lines with '# pragma: no mutate' are skipped. Duplicates are removed, for example return True would be created by both RVR and CRP."],
    ["What was DEF-04 and how did you fix it?", "Generation took 552 s for 1,874 lines because the whole file was parsed and unparsed for every mutant. Now the file is parsed once and only the changed top-level statement is unparsed: 1.8 s."],
    ["What was DEF-06?", "After the DEF-04 fix a module docstring could not be located, because unparse writes it differently on its own. Any file starting with a docstring crashed. We skip that statement and added TC-U29 and TC-U30."],
    ["Are mutant ids stable?", "Yes. The same input gives the same ids in the same order (TC-U15), so reports can be compared."],
], [5.2, 11.4], size=9)
h2(d, "5.4 Deepa Kumari: dashboard and report")
table(d, ["Question", "Answer"], [
    ["How does the dashboard work without a server?", "report.py puts all results as JSON into one HTML file. A small JavaScript reads it and draws the charts and the table. No libraries and no network."],
    ["How do you stop code from the analysed project running in the page?", "All text is inserted as text, never as HTML, and the JSON replaces '</' so a string cannot close the data block. TC-S07 and TC-I14 test it with an img tag and a closing script tag."],
    ["What can the user filter?", "Status, operator, file and a text search. TC-S04 and TC-S05 check the row counts against results.json."],
    ["What was DEF-05?", "The page scrolled sideways at 375 px width (553 px wide). Tables are now in a scrolling container and the grid uses min(340px, 100%)."],
    ["What does the report tell a developer to do?", "It lists survivors with the changed line and a hint per operator, the weakest functions, and tests that killed nothing."],
    ["What does the SQA plan contain?", "Quality objectives with measures, coding conventions, four review checklists, ten risks with mitigation, test strategy, defect severity definitions, schedule."],
    ["Why does the report show coverage too?", "To show the gap. It only appears when the coverage package is installed."],
], [5.2, 11.4], size=9)
save(d, "D9_Demo_Plan_Script_and_Viva_Prep.docx")
print("ok")
