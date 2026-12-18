# Code of the ablation

For reading; it runs only inside the service (it imports the service's modules).

| file | what |
|---|---|
| `premise.py` | the check (condition C), as measured (frozen before the runs) |
| `premise.deployed.py`, `premise.measured-to-deployed.diff` | the check as deployed in v1.7, and the change from the measured version |
| `run.py`, `generate.py` | the grader and the question generator as used in this ablation (newer than `code/` at the top of the repository, which holds the main run's versions) |
| `coverage.py`, `coverage.txt`, `noted_ids.txt` | offline coverage of the check's notes, computed before the runs |
| `analyse.py`, `analysis.txt` | the analysis and its output |

The rule (condition B) is quoted in `premise.md`.
