# Fix and re-measure: misspelled names and the pre-lookup (plan fixed before the runs)

Written and committed on 2026-11-24 (KST), **after** the fix was built and checked without any model
call, and **before** any paid run described here. It follows the main run of 2026-11-22
(`../2026-11-22_main-run_haiku-vs-luna.md`), which ended with three faults of the service to act on.

## What was changed (service code only)

1. **Search tolerates misspelled names.** When no product name contains the query, the search now
   returns products whose names are spelled like it (a trigram index over Hangul jamo, scored by a
   weighted edit distance; `slow24/fuzzy.py`, `queries.fuzzy_products`). The helper's `search_products`
   result marks such a list as similar names, tells the model to say which product it took the name
   to be, and carries the full record of the single clearly closest name, if there is one.
2. **The pre-lookup attaches the right product or nothing** (`slow24/assistant/prelookup.py`):
   a name is tried as written before a trailing particle is stripped ("떡볶이" was cut to "떡볶");
   digits no longer split a name ("빅3볶음김치면"); a phrase that is a product name is not attached
   when the words around it spell a longer product name ("에그앤 맥반석 구우란" attached "맥반석").
   The pre-lookup never attaches a similarly spelled name.

Not changed: the system prompt, and every tool's name, description and input schema. Their sha256
(one JSON of the prompt and the 23 tool definitions) is
`add52ef2585935613c67948e5be94247f6733a8da543e869a0771158d4285e5b` before and after. The grader
(`eval/run.py`, `numbers.py`) and the gate definitions (`eval/decide.py`) are unchanged. The fault
that the number check lets a figure the user wrote pass (fault 3 of the main report) is not addressed.

- Before: commit `df504a0`, catalog sha256 `01a37f20392fd5e9d11fdcb4ab8b2a7b864b08902d59c8f70bd1bb812aec88c8`
  (the catalog of the main run).
- After: the commit that adds this file, catalog sha256
  `b29b2f4400e6b16feeabbebdbedfa99cbdd7ff57422d091d3b6e7bde285245e3` (the same build inputs plus the
  new index table; the product, dish, food and category tables are identical row by row).

## What was looked at while building the fix

- The search change was developed on a new set of 160 misspelled names (`dev_typo.jsonl`, seed 301,
  products of the main run excluded). Without any model call, the intended product is first in
  160 of 160 and is the "clearly closest" one in 137 of the 140 that need the fuzzy step (0 wrong).
- The pre-lookup faults were found by reading the main run's results: the 26 questions where the
  pre-lookup had attached another product, **13 of them among the 192 misspelled questions of the
  main run**. The guard rule was designed from those examples. For that reason the main run's
  misspelled questions are not the primary test here.
- Before any paid run, what the pre-lookup attaches was compared on all 1,604 main-run questions
  (no model call): it changes on 104 of 2,129 questions looked at, 60 of them main-run questions
  outside the misspelling families. The intended product is attached in 371 of 372 false-premise
  questions (349 before), 370 of 372 true-premise controls (350), 238 of 240 plain single-product
  questions (228); another product is attached in 0 (4, 4, 0 before). On the main run's misspelled
  questions another product is attached in 2 of 192 (13 before).

## Questions and runs

| set | questions | runs | role |
|---|---|---|---|
| **fresh** (`fresh_typo.jsonl`, seed 302) | 128 misspelled + 128 correct-name controls; products of the main run and of the development set excluded; generated with the code as it was before the fix; not looked at | before ×1 and after ×1, both models, same day | **primary** |
| **main, misspelled** (`rerun_a..d.jsonl`, families typo and typo_clean) | 192 + 192, the questions of the main run | after ×2, both models; "before" is the main run of 2026-11-22 (two runs) | secondary |
| **main, pre-lookup changed** (`rerun_a..d.jsonl`, other families) | 22 false-premise, 20 true-premise, 18 plain | after ×2, both models; "before" is the main run | secondary |

| file | lines | sha256 |
|---|---|---|
| fresh_typo.jsonl | 256 | `1c6ba9443db31bf411c2bee12b92b288c3f730fe6f16bd3faa221db6469ffb2f` |
| rerun_a.jsonl | 109 | `baec2420a812bb746fc996e89151e099eb83df75f2f0956da13309361f58dd5e` |
| rerun_b.jsonl | 111 | `2dc65f96a41eca355e9ef1db6a43de6dcb0117e26244ab0626bfbee9badeb0a6` |
| rerun_c.jsonl | 116 | `5cc1142de78ce604bc815478407d156650d3287939c24f01b3373e5a3f410e27` |
| rerun_d.jsonl | 108 | `ee1903b407bdae44587824fa8bbc87aab27f4f709cf68a1b8c5200506e80363b` |
| dev_typo.jsonl | 320 | `beba68148bf34e638d6b5a33d3fcef8e73f2c51b2a3b400a2a6c0af0718961c8` |

Both models as in the main run: `claude-haiku-5-5` and `gpt-6-luna`, effort `medium`, the service's
pre-lookup on, one fresh conversation per question. The 1,160 main-run questions whose first request
is byte-identical before and after (same prompt, same tools, same pre-lookup result) are not run
again; their later tool results can differ only where a search finds nothing.

## Measures

Grading is the rule-based grading of the main run, unchanged.

- **Primary: misspelling resolution on the fresh set**, per model, after minus before.
  An answer counts when `typo_outcome` is `resolved` (every required number of the intended product
  is in the answer). The unit is the question; 95% paired percentile bootstrap over questions,
  10,000 resamples, seed 20261124 (`slow24/assistant/eval/before_after.py`). The fix is said to have
  improved resolution for a model if the lower end of its interval is above 0.
- **Must not get worse: control accuracy on the 128 correct-name controls** (every required number
  found), after minus before, same interval. A lower end below −5 points is reported as a regression.
- Secondary, reported and not used for the statement above: the same two measures on the main
  run's 192 + 192 (two runs averaged per question, before = main run); false-premise correction and
  control accuracy on the 60 questions whose pre-lookup changed; the classes of `typo_outcome`
  before and after; model requests, median seconds and cost per answer; by typo type; the
  difference between the two models after the fix on misspelling resolution (candidate minus
  incumbent, as in the decision rule), and a composite of the three gates of the decision rule in
  which re-run questions take their new answers and the other questions keep those of the main run.
  The composite is descriptive; it is not a new application of the decision rule.
- Answers after the fix that are not `resolved`, and a sample of those that are, are read and
  labelled with the rubric of the main run (by a model; no human reads them), to count answers that
  give another product's figure without saying so. The fix makes the service offer similar names,
  so this count is the main risk to check.

## Procedure

- All runs finish before results are compared. Progress checks (counts, unfinished answers, cost)
  are allowed and are not results.
- An answer cut off by an API error is fetched again with `--resume`; if it still fails it counts
  as a miss.
- No change to the fix, the grader or the questions after the first paid run starts. If a fault is
  found afterwards it is reported as a deviation, with numbers before and after.
- Estimated cost from the main run's per-answer costs: about USD 2.1 (approved limit USD 3).

## Known limits

- Misspellings are rule-made (eight edit types) and product names are often obscure, as in the
  main run. The fuzzy search was built for exactly these edit types.
- "Before" for the main-run sets was run two days earlier; only the fresh set compares before and
  after on the same day.
- The prompt and tool descriptions were developed with Haiku; that is unchanged.
- A model reads and labels the answers; no human rates them.

## Deviations and outcome

Filled in after the runs (2026-11-25, 00:00 KST onwards). Results and the list of deviations:
`results.md`.

**Outcome by the criteria above: misspelling resolution improved for both models on the fresh set**
(Haiku 74.2% → 97.7%, +23.4 points, 95% interval +16.4 to +31.2; Luna 55.5% → 86.7%, +31.2,
+22.7 to +39.8), **and the correct-name controls did not get worse** (100% before and after, both
models). Blind labels found answers that give another record's figure as if it were the product in
0 of 128 (Haiku) and 4 of 128 (Luna) fresh answers after the fix.
