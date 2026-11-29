# Mutation Testing Quality Analyzer

A Software Quality Engineering project (BS-V Software Engineering, Fall 2026, Sukkur IBA University).

Code coverage tells you which lines ran. It does not tell you whether the tests would notice a bug.
This tool checks that. It makes small deliberate changes (mutants) to your Python code, runs your
pytest suite against every mutant, and reports which changes the tests caught (killed) and which they
missed (survived). The share of killed mutants is the **mutation score**.

```
Mutation Score (%) = killed / (killed + survived + timeout) x 100        (errors are not counted)
```

## Quick start

Requirements: Python 3.10 or newer and pytest. `coverage` is optional (adds a coverage figure to the report).

```bash
pip install -r requirements.txt

# try it on the bundled sample project (weak tests first)
python -m mutation_analyzer run --project sample_project --source shop --tests tests --out reports/demo

# same code, improved tests
python -m mutation_analyzer run --project sample_project --source shop --tests tests tests_extra --out reports/demo2
```

Open `reports/demo/report.html` in a browser. It works offline.

Windows PowerShell uses the same commands. If `python` is not found, try `py`.

## Using it on your own project

```bash
python -m mutation_analyzer run --project path/to/project --source src --tests tests --out report
```

| Option | Meaning |
|---|---|
| `--source` | files or folders to mutate (relative to `--project`) |
| `--tests` | test files or folders |
| `--operators AOR ROR ...` | only use these operators |
| `--workers N` | parallel pytest runs (default 2) |
| `--max-mutants N --seed S` | run a reproducible random sample |
| `--fast` | stop at the first failing test per mutant |
| `--fail-under 80` | exit code 3 if the score is below 80 (quality gate) |
| `--no-coverage` | skip coverage measurement |

`python -m mutation_analyzer list --project P --source src` shows the mutants without running tests.

Exit codes: 0 ok, 2 bad input (missing path, failing baseline), 3 score below `--fail-under`.

Add `# pragma: no mutate` to a line to leave it alone.

### Operators

| Code | Operator | Example |
|---|---|---|
| AOR | arithmetic | `a + b` becomes `a - b` |
| ROR | relational | `x >= 10` becomes `x > 10` |
| LOR | logical | `a and b` becomes `a or b` |
| CNO | condition negation | `if c:` becomes `if not c:` |
| RVR | return value | `return x` becomes `return None` |
| CRP | constant | `100` becomes `101` |

### Mutant statuses

- **killed**: at least one test failed
- **survived**: all tests still passed (a gap in the tests, or an equivalent mutant)
- **timeout**: the tests did not finish in time (for example an infinite loop)
- **error**: the mutant broke the program before tests could run; not scored

## Project layout

```
mutation_analyzer/   the tool
  mutators.py        mutant generation (AST)               - Zunair Ali
  runner.py          baseline + pytest execution           - Masood Ahmed
  scoring.py         classification summary, mutation score - Masood Ahmed
  report.py          HTML dashboard, JSON, text            - Deepa Kumari
  cli.py             command line
sample_project/      example code with weak (tests/) and improved (tests_extra/) suites
tests/               the tool's own tests: unit, integration, system, acceptance
docs/                design notes and GitHub workflow
evidence/            test run logs, screenshots, defect log source data
reports/             real analyzer output for the sample project and for the tool itself
```

## Running the tool's own tests

```bash
pip install -r requirements.txt
python -m playwright install chromium     # only needed for the dashboard tests
python -m pytest tests -v
```

Without Playwright, run `python -m pytest tests/unit tests/integration tests/acceptance`.
System and acceptance tests run the analyzer on `sample_project` (about 20 seconds each time).

## Known limitations

- Equivalent mutants (changes that do not alter behaviour) cannot be detected automatically.
- Python and pytest only. Each mutant runs the whole suite (no test selection).
- Tested on Python 3.13 on Linux. The Windows timeout path is written but not yet verified on Windows.

## Java projects (JUnit, via PIT)

The same command also analyses Java projects. For Java the analyzer drives
[PIT](https://pitest.org) through Maven and converts its report into the same score and dashboard.

Requirements: JDK 17+, Apache Maven on PATH (or set `MTQA_MVN`), internet on the first run (to download PIT).

```
python -m mutation_analyzer run --project C:\path\to\java-project --source src/main/java --tests src/test/java --out mutation_report
```

- Language is detected automatically (`pom.xml` or `.java` files). Force it with `--language java`.
- Projects without a `pom.xml` (plain `src` and `test` folders) work too: a temporary pom is generated in a private copy. They need exactly one `--source` and one `--tests` folder. JUnit 4 or 5 is detected from the imports.
- The original project is never modified; everything runs in a temporary copy.
- Useful options: `--target-classes com.shop.*`, `--pit-mutators STRONGER`, `--workers 4`, `--max-mutants 200`, `--maven-args="-o"`, `--mvn <path>`.
- `NO_COVERAGE` mutants (no test reaches the line) count as survivors, like PIT's own score. `list`, `--operators`, `--fast` and `--no-addopts` are Python-only.
- Java tests in this repository use a fixture PIT report and a fake Maven, so they run without internet. A real PIT run needs a machine with Maven Central access.

## Web interface (no terminal options needed)

```
python -m mutation_analyzer ui
```

Opens http://127.0.0.1:8765 in your browser. Type the project folder, pick the language (or leave it on auto-detect), source and tests folders, press **Run analysis**, then open the dashboard. It works for Python and Java projects and runs only on your own computer.
