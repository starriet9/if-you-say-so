# Code (for reading)

These files are copied from the private service repository (`slow24/assistant/eval/`). The generator and the grader
import the service's tool loop, tools and catalog, so they do not run on their own; they are here so
the method can be checked line by line. The analysis does run: `python3 reproduce.py` in the repository
root recomputes the published tables from the saved answers with `compare.py`, `decide.py` and
`before_after.py`, and `frame_difference.py` runs on its own.

| file | what it does |
|---|---|
| `generate.py` | builds the questions from the catalog; ground truth comes from the service's tools |
| `typos.py` | the eight kinds of misspelling |
| `numbers.py` | finds numbers with units in an answer and matches them to targets |
| `run.py` | runs questions through the helper, grades, saves after every question; `--replay` re-grades |
| `compare.py` | comparison tables, Wilson intervals, paired McNemar test |
| `decide.py` | the decision rule: paired bootstrap over questions, the three gates |
| `show.py` | prints an answer next to what the grader matched, for reading |
| `run_provider.sh` | how the main run was launched |
| `frame_difference.py` | hearsay against given: the difference with its interval, by the gate as fixed and by the blind low-sugar labels, from `results/` and `labels/` (runs on its own; added after the run) |
| `before_after.py` | the same model on the same questions before and after a change to the service (fix and re-evaluation) |
