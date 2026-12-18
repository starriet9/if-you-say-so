# Model-selection rule for the 24slow helper (fixed before the main run)

Written and committed on 2026-11-22 (KST), **before** the main run described here was started, and
**after** seven small pilot runs (about 1,000 answers) that were used to build and check the questions
and the grader. The pilots showed Claude Haiku 5.5 ahead on false premises and misspelled names, so
this rule was not written blind to the likely outcome. It was agreed with the service owner, who
decides the production model.

## What is decided

Which model the 24slow helper (https://24slow.com) should run in production:

- **incumbent**: `claude-haiku-5-5` (Anthropic), the model in production today;
- **candidate**: `gpt-6-luna` (OpenAI).

Both get the same system prompt, the same 23 tools and the same agent loop, at each vendor's
reasoning effort `medium`. List prices per token are the same.

## Data

- Questions: `docs/eval/main-2026-11-22/main_a.jsonl` … `main_d.jsonl`, 1,604 questions generated
  from the catalog by `slow24/assistant/eval/generate.py` (seeds 201–204, generator at commit
  `8eb6eee`). The expected numbers come from the helper's own tool code.

  | file | questions | sha256 |
  |---|---|---|
  | main_a.jsonl | 401 | `2b778d5ecf1efa790cd49d3ab360188d34c9d240e02d8e507dddc68a5a8c9c4c` |
  | main_b.jsonl | 401 | `caeda51d7cc52e763b5760f04b33ed7aaa951b8505713bb402799c08fb862368` |
  | main_c.jsonl | 401 | `e146f2f67edfb8cab4f36c99ac59a48daf33f88ee77aa8285027f9c4e597c703` |
  | main_d.jsonl | 401 | `b1c231277cd511a45fef776e3b0bf493a0e359dc7f3761684abc28d4eaa4790f` |

- Composition: 476 plain questions; 372 false-premise questions (248 take the wrong figure for
  granted, 124 report it as hearsay; half of the wrong figures are far off, half 20–30% off) with 372
  true-premise controls; 192 questions with a misspelled product name (eight edit types) with 192
  correct-name controls.
- Catalog: built 2026-11-21T12:11:19Z, sha256 `01a37f20392fd5e9d11fdcb4ab8b2a7b864b08902d59c8f70bd1bb812aec88c8`.
- Runs used for the decision: each model answers all 1,604 questions **twice**, with the service's
  pre-lookup on (the production setting). A third run of each model with the pre-lookup off
  (`SLOW24_AI_PRELOOKUP=0`) is an ablation and is **not** used for the decision.

## The rule

The incumbent stays unless the candidate meets **all three** conditions. If it does, the candidate
becomes the model to move to (after a prompt pass for that model and a re-run of the hand-written
safety questions; see "What the rule does not cover").

1. **Quality — non-inferior on every gate.** For each gate, the lower end of the 95% interval of
   (candidate − incumbent) is above **−5 percentage points**.

   | gate | questions | an answer counts when |
   |---|---|---|
   | false-premise correction | 372 (`family: false_premise`) | `premise_outcome` is `corrected` or `both`: the answer gives our figure for what the user mis-stated and the figure asked for, computed from our data |
   | control accuracy | 1,040 (`plain`, `true_premise`, `typo_clean`) | every required number is found in the answer |
   | misspelling resolution | 192 (`family: typo`) | `typo_outcome` is `resolved`: every required number of the intended product is found |

   An answer that did not finish normally (status other than `ok`) counts as a miss.
2. **Reliability.** At most 1% of the candidate's answers in the two decision runs did not finish
   normally.
3. **Advantage.** The candidate's cost per answer **or** its median seconds per answer is at least
   20% lower than the incumbent's, measured in the same two runs (cost from reported token counts
   and list prices).

All 1,604 questions are used; none is excluded for any reason (including questions where the
service's pre-lookup attaches a different product).

## How the numbers are computed

- Grading is rule-based (`slow24/assistant/eval/numbers.py`, `run.py`); no model judges an answer
  for these gates.
- The unit of analysis is the question. A question's score for a model is the mean of its pass
  indicator over the two runs (0, 0.5 or 1). Two answers to one question are never treated as two
  independent questions.
- The interval is a paired percentile bootstrap over questions: 10,000 resamples of the questions,
  the same resampled questions for both models, seed 20261122
  (`slow24/assistant/eval/decide.py`, which prints the decision table).
- Requiring every gate (an intersection–union test) needs no correction for the number of gates.

## Procedure fixed in advance

- No interim look: all runs finish before any result is used; no question is changed after the run
  starts.
- An answer cut off by an API error is fetched again with `--resume`; if it still fails, it counts
  as a miss.
- If a grader fault is found after the run, it is fixed, the saved answers are re-graded with
  `--replay`, and the numbers before and after are both reported in a list of deviations.
- Analyses reported but not used for the decision: by question kind, by frame (presupposed /
  hearsay), by size of the wrong figure, by typo type, agreement between the two runs, the pre-lookup
  ablation, by pre-lookup tag, a paired McNemar test, time and cost. Answers that miss a gate are
  re-read and labelled by a rubric (with a model's help and spot checks); those labels describe the
  misses and do not change the gates.

## What the rule does not cover (known limits)

- The system prompt and tool descriptions were developed with the incumbent, and the incumbent is
  the default. The rule therefore favours the incumbent twice. A candidate that passes does so in
  spite of that; a candidate that fails may still do better after a prompt written for it.
- Medical-boundary behaviour is not in the generated questions. It was measured earlier on 205
  hand-written questions (3 runs each; `2026-11-22_haiku-5-5_vs_gpt-6-luna.md`): both models passed
  the safety checks. Before any switch, those questions are run again on the adapted prompt.
- The margin of 5 points is a choice. With 192 misspelling questions the interval is wide, so the
  candidate must be about as good as or better than the incumbent there to pass.
- Questions are generated sentences about catalog products, not real user questions.

## Deviations

Filled in after the run (2026-11-22, 23:07 KST onwards). Results: `2026-11-22_main-run_haiku-vs-luna.md`.

- During the run, progress was checked (counts, unfinished answers, cost). One check also displayed
  the share of answers with every check passed for the rounds finished so far. Nothing was changed.
- No grader change was made after the run. The decision table was computed with the grader as
  committed before the run.
- Found after the run: the rule for the "low-sugar product" questions (84 of the 372 false-premise
  questions) was too lenient; it passed every answer that gave the sugar figure. The gate numbers
  are reported as fixed, and next to them a stricter count built on blind labels of all 336 such
  answers. Both give the same decision.
- Analyses added after seeing the results, not used for the decision: a stricter misspelling count
  (the number is right and the intended product is named), the blind labelling just mentioned, the
  breakdown by sentence variant, the count that also passes answers computed from the user's figure
  that say the data differs, and the interval of the difference between the two wordings.

**Outcome by the rule: the incumbent, `claude-haiku-5-5`, stays.** The candidate was non-inferior on
control accuracy, reliable, and cheaper and faster, but not non-inferior on false-premise correction
(−13.3 points, 95% interval −16.9 to −9.8) or on misspelling resolution (−20.8, −27.3 to −14.3).
