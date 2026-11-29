# Defect log

Source for the GitHub issues. Full details are in D6.

## DEF-01: No source files found when the project sits under a folder named 'tests'

- Found by: TC-U21 (unit run 1)
- Severity / priority: Medium / Medium
- Status: Fixed and retested

**Steps to reproduce**

1. Create <tmp>/tests/myproj/lib/a.py.
2. Call find_source_files([<tmp>/tests/myproj/lib]).
3. Result is an empty list, so the analysis stops with 'No Python source files found'.

**Cause:** The filter looked for the word 'tests' in every part of the absolute path, not only below the folder the user gave.

**Fix:** mutators.find_source_files now checks only the path parts below the given folder.

**Retest:** TC-U21 passed in the next run (unit and integration: 66 passed, 0 failed).

## DEF-02: Coverage not reported when the source is a single .py file

- Found by: TC-I12 (integration run 1)
- Severity / priority: Low / Medium
- Status: Fixed and retested

**Steps to reproduce**

1. Run analyze(root, ['calc.py'], ['tests'], with_coverage=True).
2. summary['coverage_percent'] is None.
(Reproduced by hand: coverage run --source=calc.py prints 'Module calc.py was never imported' and collects no data.)

**Cause:** coverage's --source option accepts folders and packages, not file paths.

**Fix:** runner._try_coverage uses --source for folders and --include for single files.

**Retest:** TC-I12 passed in the next run (66 passed, 0 failed).

## DEF-03: Timeout handling uses POSIX-only calls (os.killpg, signal.SIGKILL) and would fail on Windows

- Found by: Code review of runner.py against the code checklist (not found by a test)
- Severity / priority: High / High
- Status: Fixed, Windows retest pending

**Steps to reproduce**

Found by reading the code, not by running it on Windows (no Windows machine was used for the test run).
Expected failure on Windows: a mutant that hangs reaches the timeout branch and raises AttributeError because os.killpg does not exist there.

**Cause:** The first version of run_pytest killed the process group with os.killpg(proc.pid, signal.SIGKILL) and always passed start_new_session=True.

**Fix:** Added runner._kill_tree: taskkill /F /T on Windows, killpg on Linux and macOS; start_new_session is only used on POSIX.

**Retest:** TC-U27 and TC-I07 (hanging test and hanging mutant) pass on Linux after the change. A run on a Windows machine is still needed to close this defect.

## DEF-04: Mutant generation is far too slow on large files (quadratic)

- Found by: TC-S11 (system run 1)
- Severity / priority: High / High
- Status: Fixed and retested

**Steps to reproduce**

1. Build a source file of 1,874 lines (375 small functions).
2. Call generate_mutants on it.
3. It took 552.2 s; the requirement NFR-03 allows 30 s.

**Cause:** For every mutant the code re-parsed the whole file, rebuilt the parent map and unparsed the whole tree again. Profiling a smaller file showed most time in ast.walk, iter_child_nodes and _parent_map.

**Fix:** The tree is parsed once. Each change is applied in place, only the affected top-level statement is unparsed, and the change is undone afterwards. Mutants store a small patch instead of a full copy of the source.

**Retest:** TC-S11 passed: 1874 lines -> 4500 mutants in 1.8s.

## DEF-05: Dashboard scrolls sideways on a phone-sized screen

- Found by: TC-S09 (system run 1)
- Severity / priority: Low / Medium
- Status: Fixed and retested

**Steps to reproduce**

1. Open report.html in a 375 px wide viewport.
2. document.scrollWidth is 553 px, so the page scrolls sideways.

**Cause:** Wide tables and a fixed minimum grid column width pushed the page wider than the screen.

**Fix:** Tables are wrapped in a horizontally scrollable container, grid columns use min(340px, 100%), long code wraps.

**Retest:** TC-S09 passed in the next run.

## DEF-06: Crash on any file that starts with a module docstring (regression caused by the DEF-04 fix)

- Found by: System suite fixture, when the CLI was run on sample_project (no unit test covered it)
- Severity / priority: Critical / High
- Status: Fixed and retested

**Steps to reproduce**

1. Run: python -m mutation_analyzer run --project sample_project --source shop --tests tests.
2. RuntimeError: internal error: cannot locate statement in unparsed source.

**Cause:** ast.unparse writes a module docstring with triple quotes when it is part of the module, but with single quotes when the statement is unparsed alone, so the text could not be located.

**Fix:** The module docstring statement is skipped when locating statements (it is never mutated). Two regression tests were added: TC-U29 (module docstring) and TC-U30 (identical statements are patched at the right place).

**Retest:** Full suite passed after the fix (85 passed), and again at the final run (94 passed).

## DEF-07: Dashboard test read the card label in upper case and failed with KeyError

- Found by: TC-S02 (system run 1)
- Severity / priority: Low / Low
- Status: Fixed and retested

**Steps to reproduce**

1. Run TC-S02.
2. KeyError: 'Mutation score'. The page itself was correct.

**Cause:** The test used inner_text(), which returns the text after CSS text-transform (MUTATION SCORE). Defect in the test script, not in the product.

**Fix:** The test now uses text_content().

**Retest:** TC-S02 passed in the next run.

## DEF-08: Changed line unreadable for long statements (a whole 400+ character dictionary shown as the diff)

- Found by: Exploratory: the tool was run on its own scoring.py (self-analysis), no test case existed
- Severity / priority: Medium / Medium
- Status: Fixed and retested

**Steps to reproduce**

1. Run the analyzer on mutation_analyzer/scoring.py.
2. For mutants inside the HINTS dictionary the report shows the full dictionary as both the original and the mutated line.

**Cause:** The mutant description used the complete unparsed statement, and ast.unparse writes a dictionary on one line.

**Fix:** mutators._shorten keeps only the changed part with about 30 characters of context on each side, marked with '...'. Test TC-U31 added.

**Retest:** TC-U31 passed; the second self-analysis report shows short diffs.
