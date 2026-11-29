# GitHub workflow for the team

Each member commits the module they own, from their own account, so the history shows real contributions.

| Member | Branch | Files |
|---|---|---|
| Zunair Ali | `feature/mutation-engine` | `mutation_analyzer/mutators.py`, `tests/unit/test_mutators.py` |
| Masood Ahmed | `feature/test-runner` | `mutation_analyzer/runner.py`, `scoring.py`, `cli.py`, `tests/unit/test_scoring.py`, `tests/unit/test_runner.py`, `tests/integration/` |
| Deepa Kumari | `feature/dashboard` | `mutation_analyzer/report.py`, `tests/system/test_dashboard.py`, `sample_project/` |

Suggested flow
1. Masood creates the repository and pushes the skeleton (README, requirements, `.github/`).
2. Each member pushes their branch with small commits (one per function or fix), then opens a pull request.
3. Create one GitHub issue per defect from `evidence/defect_log.md` (use the Defect report template) and close it with the fixing commit, for example `Fixes #3`.
4. Review each other's pull requests using the checklist in the SQA Plan before merging.
