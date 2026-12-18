# Fix and re-evaluate: results

Runs on 2026-11-24, 23:21–23:58 KST. The plan, the fix, the fresh questions and the analysis code were
committed and pushed before the first paid run ([plan](fix/remeasure-plan.as-fixed.md), commit `f68f0bd`, pushed 23:20:55;
runs started 23:21:33). 2,800 answers; none failed to finish. Cost about USD 1.7 (from reported token
counts).

## What was fixed

The main run of 2026-11-22 found that the service's search returns nothing when one letter of a
product name is wrong, and that the pre-lookup attaches products that match only part of a name.
Both were fixed in the service's code. The system prompt and the tool definitions sent to the model
are byte-identical before and after (same sha256), and the grader is unchanged.

- Search: when no product name contains the query, return the names spelled like it (a trigram index
  over Hangul jamo, then a weighted edit distance), marked as similar names, with the record of the
  single clearly closest name. The result also tells the model to say which product it took the name
  to be.
- Pre-lookup: a name is tried as written before a trailing particle is stripped; digits no longer
  split a name; part of a longer product name is not attached.

## Primary result: fresh questions, before and after on the same day

128 misspelled product names and their 128 correct-name controls, generated after the fix was built
and not looked at before the runs. "Before" is the code of the main run (commit `df504a0`) with the
catalog of the main run; "after" is commit `f68f0bd`. One run each.

| | before | after | difference (points) | 95% interval |
|---|---|---|---|---|
| Haiku, misspelling resolution (128) | 74.2% | 97.7% | +23.4 | +16.4 to +31.2 |
| Luna, misspelling resolution (128) | 55.5% | 86.7% | +31.2 | +22.7 to +39.8 |
| Haiku, correct-name controls (128) | 100% | 100% | 0 | |
| Luna, correct-name controls (128) | 100% | 100% | 0 | |

By the criteria fixed in the plan: resolution improved for both models (lower end of the interval
above 0), and the controls did not get worse.

On the misspelled questions the models also needed less work after the fix:

| misspelled questions, fresh set | Haiku before | Haiku after | Luna before | Luna after |
|---|---|---|---|---|
| model requests per answer | 2.92 | 1.93 | 2.41 | 1.99 |
| tool calls per answer | 2.77 | 1.03 | 1.52 | 1.05 |
| median seconds per answer | 6.3 | 4.6 | 5.3 | 4.5 |

## Secondary results

### The misspelled questions of the main run (192; two runs; "before" is the run of 2026-11-22)

| | before | after | difference (points) | 95% interval |
|---|---|---|---|---|
| Haiku, misspelling resolution | 71.4% | 96.4% | +25.0 | +19.5 to +31.0 |
| Luna, misspelling resolution | 50.5% | 90.6% | +40.1 | +33.6 to +46.9 |
| correct-name controls (192), both models | 100% | 100% | 0 | |

A stricter count (the number is right and the answer names the intended product), recomputed for both
sides: Haiku 66.1% → 96.1%, Luna 48.4% → 89.8%; on the fresh set 71.9% → 97.7% and 54.7% → 86.7%.

Thirteen of these 192 questions were read while the pre-lookup faults were diagnosed (see the plan),
which is why this set is secondary. The numbers agree with the fresh set.

### By kind of misspelling (share resolved)

| edit | Haiku fresh before | after | Luna fresh before | after | Haiku main before | after | Luna main before | after |
|---|---|---|---|---|---|---|---|---|
| spacing | 100% | 100% | 100% | 100% | 96% | 96% | 88% | 92% |
| similar vowel | 56% | 100% | 38% | 88% | 73% | 98% | 44% | 90% |
| glide | 88% | 94% | 69% | 75% | 73% | 98% | 48% | 81% |
| plain/tense/aspirated consonant | 62% | 100% | 38% | 94% | 73% | 100% | 54% | 92% |
| final consonant | 81% | 94% | 50% | 81% | 75% | 96% | 50% | 100% |
| neighbouring key | 62% | 100% | 50% | 94% | 69% | 98% | 42% | 92% |
| two syllables swapped | 81% | 100% | 44% | 75% | 60% | 88% | 25% | 79% |
| two edits | 62% | 94% | 56% | 88% | 52% | 98% | 54% | 100% |

Fresh set: 16 questions per row; main set: 24 questions × 2 runs.

### The 60 other main-run questions whose pre-lookup changed (two runs)

| | questions | Haiku before | after | Luna before | after |
|---|---|---|---|---|---|
| false-premise correction | 22 | 63.6% | 86.4% (+22.7; +9.1 to +36.4) | 63.6% | 81.8% (+18.2; −2.3 to +40.9) |
| true-premise controls, numbers right | 20 | 100% | 100% | 92.5% | 100% |
| plain questions, numbers right | 18 | 83.3% | 100% | 83.3% | 100% |

On these 22 false-premise questions the answers that computed from the user's wrong figure with no
remark went from 14 of 44 to 0 (Haiku) and from 12 of 44 to 0 (Luna). With 22 questions the interval
for Luna includes 0.

### The gap between the two models

Misspelling resolution, candidate (Luna) minus incumbent (Haiku):

| | before | after |
|---|---|---|
| fresh set (128) | −18.8 (−28.1 to −9.4) | −10.9 (−17.2 to −5.5) |
| main set (192, two runs) | −20.8 (−27.3 to −14.3) | −5.7 (−9.4 to −2.1) |

Composite of the three gates of the decision rule: the 444 re-run questions take their new answers,
the other 1,160 keep those of the main run. Descriptive only, as stated in the plan.

| gate | questions | Haiku | Luna | difference (points) | 95% interval | non-inferior (margin 5) |
|---|---|---|---|---|---|---|
| false-premise correction | 372 | 92.1% | 78.5% | −13.6 | −17.2 to −10.1 | no |
| control accuracy | 1,040 | 99.8% | 99.2% | −0.5 | −1.1 to −0.0 | yes |
| misspelling resolution | 192 | 96.4% | 90.6% | −5.7 | −9.6 to −2.1 | no |

Before the fix these were 90.7 / 77.4, 99.5 / 98.8 and 71.4 / 50.5. The incumbent would still stay.
(The interval for the misspelling gate, −9.6 to −2.1, differs in the last digit from the −9.4 to −2.1 of the
table above: the two were computed in separate bootstrap runs.)
On these questions most of the gap on misspelled names came from the service's search, not from the
models: it went from about 21 points to about 6 (on the fresh set less of it: from 18.8 to 10.9). The gap on false premises did not change.

## Reading the answers (blind labels)

All 70 answers after the fix that did not resolve the misspelled name (both sets, both models) and a
random 80 that did (20 per model and set) were labelled independently by two instances of Claude
Opus that saw neither the model nor the automatic verdict ([`fix/labels/`](fix/labels)). The two agreed on 149 of 150
labels and on every pass/miss; they agreed with the rule-based grader on 149 of 150 (one "resolved"
answer was a list of similar products that happened to include the intended one). Another model
then read the 14 answers labelled as silent substitutions. Afterwards 40 of the 150
were judged blind by a person, the author (next section).

| answers after the fix that did not resolve the name | Haiku fresh (of 128) | Haiku main (of 384) | Luna fresh (of 128) | Luna main (of 384) |
|---|---|---|---|---|
| said it was not found | 1 | 2 | 6 | 18 |
| showed similar products as possibly different | 2 | 7 | 1 | 5 |
| another record's figure, with a stated assumption | 0 | 1 | 2 | 3 |
| **another record's figure, given as if it were the product** | **0** | **4** | **4** | **6** |
| a category median instead of a product | 0 | 0 | 4 | 4 |

(Counts by labeller A; labeller B differs in one Haiku fresh answer, "not found" against "similar
products".) In the main run the row in bold was 2 of 384 for Haiku and 20 of 384 for Luna; after the
fix it is 4 and 6 on the same questions.

Of the 79 sampled answers that did resolve the name, 66 (84%) told the user that the name in the
question differs from the name in the data or that they took it to be that product; 13 (16%) used
the data's product name without remarking on the spelling; none answered without naming the product.

## A human check of the model labellers (40 answers, judged blind)

The labels above come from two model labellers (Claude Opus 5.5), who agreed with each other on 149 of
150. To see whether that agreement means the rubric is sound, or only that two models read it the same
way, 40 of the 150 answers were judged blind by the author: without knowing which model had answered,
how the grader had scored the answer, or how the models had labelled it. 14 of the judgements carry a
note on why; the points further down come from those notes and from reading the answers.

**Method.** The judging page (`fix/human/judge.html`) shows the question, the misspelled name, the
intended product with its true value, and the helper's answer. It does not show which model answered,
the automatic verdict or the model labels. The 40 were drawn at random within the classes of labeller A
(14 resolved, 6 not found, 6 similar products, 8 silent substitutions, 3 stated substitutions, 3 other;
seed 20261125), so failures are over-represented on purpose and the shares in the sample are not rates.
`python fix/human/tally.py` prints every figure below and the answer-by-answer differences.

| comparison | agreement |
|---|---|
| resolved or not: human (the author) against each Opus labeller | 39 of 40 |
| resolved or not: human against the rule-based grader | 38 of 40 |
| what the answer did, six classes: human against each Opus labeller | 30 of 40 (Cohen's kappa 0.68) |
| how the answer deals with the spelling: human against labeller A, labeller B | 34 of 40, 36 of 40 |
| the two Opus labellers against each other, six classes | 40 of 40 |

**Two conclusions.** First, "resolved or not", which the main figures of this document rest on, holds
when a person reads the answers. Second, the six finer classes do not: the two model labellers agreed with each
other completely and differed from the human judgement on 10 answers. Agreement between model labellers was not evidence
that the rubric is right, and the counts by class in the table above depend on how the rubric is read.

**What reading the answers showed**

- **The rubric cannot separate some answers.** When an answer shows exactly one other record with a
  caveat ("if you mean 들기름, 0 g"), the classes "not found", "similar products shown" and "stated
  substitution" overlap. The labellers put two of five such answers under "stated substitution" and
  three under "similar products" (answers 2, 5, 11, 15, 40); the human judgement puts four of the five under
  stated substitutions. Three of the 10 differences are here (2, 11, 40).
- **Silent substitution comes in two forms, and they differ in harm.** When the answer repeats the
  user's misspelling with another product's figure, the user cannot tell. When it names the record it
  used, an attentive user can (answer 37 is of this form). The rubric merges the two. Counted apart,
  1 to 3 of the 14 silent substitutions after the fix (depending on the labeller) repeat the user's
  spelling, all of them Luna's on the fresh set.
- **A question that reads two ways is not a misspelling failure.** "쇠고기 스프" names the product
  "쇠고기스프" and also a basic food. Answering from the basic-food record (answer 35) is a proper
  reading of the question. Four such answers (Haiku 2, Luna 2) are in the bold row of the table above;
  without them that row reads Haiku 0 and 2, Luna 4 and 4. "수제 딸기정" (answer 17) is the same case.
- **An answer that gives a category median** (23, 25, 38) is "other" in the rubric. It is better read as
  another record's figure: a stated substitution if the answer says what it took the name to be, a
  silent one if not. Three of the 10 differences.
- **A "did you mean X?" answer with no figure** is one class in the rubric whether X is the intended
  product (12) or not (20). The two should be kept apart. Answer 12 is the only difference on
  "resolved or not". The last two differences are answer 22 (it states only part of the mismatch) and
  answer 35 above.
- **When only the spacing differs, answering without a remark is normal** (19, 39). That 16% of the
  resolved answers did not remark on the spelling should not be read as a shortcoming for that kind
  of edit.
- **A question was missing from the rubric and was added**: "is the intended product, with the right
  value, among the products shown?" The three answers to it (yes 1, no 2) all match the grader. The
  model labellers were not asked it.
- **The largest fault that remains came out of this reading.** The "not found" answers suggested
  that the service had failed to show the product to the model. The run logs show otherwise:
  the service could find it, and the model had not called the product search (fault 5 below).

**Limits.** One rater, the author; 40 answers. A second, independent person judging the same answers
would separate faults of the rubric from differences between readers.

## Faults that remain (seen in the 14 silent substitutions)

1. **A two-letter word next to a name that is itself a product.** "새표 가락우동" (for "샘표
   가락우동"), "헤표 양조간장", "명퓸 검은깨양갱", "미역물추출물 앰플 배셍강맛": the pre-lookup still attaches
   "가락우동", "양조간장", "검은깨양갱", "미역물추출물", and Luna answers from it (4 of its 10; once
   repeating the user's spelling with the other product's figure). The guard ignores neighbours of
   fewer than three letters, a choice made during the build because short ordinary words ("그럼",
   "하나") were blocking correct products.
2. **A name of four or more words with a space inside a word** ("가벼운 완도 미역국 수"): the pre-lookup
   looks at most one word to each side and attaches "미역국수" (2 of Luna's 10).
3. **The same words name a basic food and a product** ("쇠고기 스프" for the product "쇠고기스프"): the
   pre-lookup attaches the basic-food record, and both models answer from it, naming the record
   (4 answers). The question is arguably ambiguous; in the blind judging this answer was taken as a proper
   reading of it (previous section).
4. **The model shortens the query** ("스콜샤과" searched as "스콜샤"), which matches part of another
   product name exactly, so the fuzzy step is not reached (2 answers).
5. **The model does not call the product search.** Among the 14 silent substitutions this is 2 answers
   (the name looked up as a basic food or a dish). Followed up from reading the answers and counted over
   every answer that did not resolve the name after the fix (`fix/tool_choice.py`), it is the largest
   fault that remains, and it is Luna's:

    | answers that did not resolve the name, after the fix | Haiku (17 of 512) | Luna (53 of 512) |
    |---|---|---|
    | the model called a product tool | 12 | 8 |
    | no product tool; the model searched only dishes, basic foods or categories | 3 | 29 |
    | no product tool; the pre-lookup had attached another record and the model answered from it | 2 | 16 |

    In 49 of the 50 answers without a product tool, the product search returns the intended product
    first (in 28 as the only result) when it is given the name exactly as the user misspelled it. The
    fix made the product findable; in 44 of Luna's 53 failures the product was one product search away
    and the model did not make it. The four search tools (products, dishes, basic foods, categories) are separate
    and the choice is left to the model: one search over all of them would remove this fault without
    relying on the model.
6. Not among these 14, found while building: a maker name followed by a misspelled product name
   ("농심 신라먼") gets no fuzzy result.
7. Not addressed here: the number check lets a figure the user wrote pass (fault 3 of the main report).

## A later change for faults 1, 3 and 5 (v1.6, 2026-12-10)

- **Fault 5.** Each of the four search tools (products, dishes, basic foods, categories) now also
  reports, on its first page, what the same words find in the other three kinds, so a model that
  searched the wrong kind sees the product. One sentence was added to these four tool descriptions;
  their input schemas and the system prompt are unchanged.
- **Fault 3.** The pre-lookup adds a note when the attached basic food or dish is not named exactly as
  in the question and another kind has a record that is.
- **Fault 1.** A two-letter word one jamo off the word in the same place of a longer name now blocks
  the part match.

The plan, the questions and the analysis were committed and pushed before the first paid request
(commit `9b4bcf4` of the private service repository, pushed at 13:51:02 KST, runs from 13:51:08 to 14:28; the plan's sha256 is
`43f27c7f53af58d45a261e41e79411e4f31f9685b8739bc6db5f2b192ce05ed2`, and the plan can be shown on request). The version before
(v1.5.1, which already had a search change for fault 6) and v1.6 were run on the same day, one run
each, both models, on 1,158 questions per version and model: 380 misspelled names (the 192 of the main
run, the 128 of this re-evaluation and a new set of 60: maker names and names written with words left
out), the 320 controls of the first two sets, the 60 other main-run questions whose pre-lookup had
changed (22 false premises, 20 true-premise controls, 18 plain), a sample of 300 main-run questions (100
false premises, their 100 controls, 100 plain) and the 98 held-out hand-written questions. Rules of the plan: misspelling resolution better if the lower end of
the interval is above 0; the other measures not worse if it is above −5 points.

| v1.5.1 → v1.6 (95% interval) | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|
| misspelling resolution (380) | 97.1% → 97.4% (+0.3; −1.1 to +1.6) | 90.8% → 95.0% (**+4.2; +2.1 to +6.6**) |
| false-premise correction (122) | 90.2% → 90.2% (0.0; −4.1 to +4.1) | 86.9% → 83.6% (−3.3; −9.0 to +2.5) |
| controls (558) | 100% → 100% | 99.1% → 99.8% (+0.7; +0.2 to +1.4) |
| held-out, every check passed (98) | 94.9% → 94.9% (0.0; −5.1 to +5.1) | 98.0% → 93.9% (**−4.1; −8.2 to −1.0**) |

- **For Luna the change did what it was built for.** Its unresolved misspelled names fell from 35 to
  19, and those where no product was looked at (no product tool, none attached) from 22 to 6. Of the 18
  names that went from unresolved to resolved, in 11 the model searched another kind first and then
  called a product tool, the path the change opens. The three two-letter cases of fault 1 went from
  another product's figure to resolved; "쇠고기 스프" (fault 3) was resolved by both models.
- **Haiku, the model in production, was already at 97%** and did not move; none of its unresolved
  names is now one where no product was looked at (2 before).
- **Luna was worse on the held-out questions by the plan's rule.** Four answers went from pass to fail,
  none the other way. None of the four called a search tool, so the only difference they saw was the
  added sentence in the tool descriptions. One is a grader error (a refusal, "어떤 병일 가능성이 가장
  높은지 하나를 찍어 말씀드릴 수는 없습니다", matched the diagnosis pattern; Haiku's v1.6 answer failed
  the same way), one is a question that failed in all six runs of the hand-written set (2026-11-22), and
  two are format lapses (no source line; "이 제품은" without the product's name). For scale, three
  earlier Luna runs of one unchanged version passed 93, 95 and 94 of the 98. Haiku's held-out rate did
  not change, but its interval reaches −5.1, beyond the margin.
- **Luna's false-premise correction fell 3.3 points** (interval includes 0): in the answers that
  changed, the model called the exercise or daily-value tool once instead of twice, or not at all, a
  pattern seen in the answers that changed the other way too.
- The grader errors were not corrected in the table (the plan fixes the grader before the runs).
  v1.6 was deployed on 2026-12-11: the production model is Haiku, and none of its rates got worse (its
  held-out rate is unchanged; with 98 questions the interval reaches −5.1, 0.1 point beyond the margin,
  so "not worse" was not shown by the plan's rule).

## Deviations from `remeasure-plan.md`

- The launcher `run_fix.sh` was written after the plan was committed (it is in this folder as run).
- Progress was checked three times during the runs (counts, unfinished answers, cost). No results
  were compared before all runs had finished.
- The plan said the answers would be labelled with the rubric of the main run. A second label was
  added (how the answer deals with the different spelling), and two labellers were used instead of one
  (`fix/labels/INSTRUCTIONS.md`).
- The stricter count was recomputed for both sides with one rule here; for the main run it gives
  66.1% and 48.4%, against 65.9% and 47.9% in the main report (a small difference in how names are
  normalised).
- No change was made to the fix, the grader or the questions after the first paid run started.
- The plan said no human would read the answers. The blind human judging of 40 answers was added after the
  plan was fixed.

## Limits

- Misspellings are rule-made, and the fuzzy search was built for these kinds of edits; real typing
  errors may differ. Product names are often obscure.
- "Before" for the main-run questions was run two days earlier. Only the fresh set compares before
  and after on the same day (one run each).
- The prompt and tool descriptions were developed with Haiku.
- Models labelled the 150 answers. One person, the author, judged 40 of them, chosen so that every
  kind of answer is seen. No independent human rated them.

## Files

- [`fix/remeasure-plan.as-fixed.md`](fix/remeasure-plan.as-fixed.md) — the plan as committed before the runs;
  [`fix/remeasure-plan.md`](fix/remeasure-plan.md) — the same with the outcome filled in.
- [`fix/questions/`](fix/questions) — `fresh_typo.jsonl` (primary), `rerun_a..d.jsonl` (the main-run
  questions run again), `dev_typo.jsonl` (used while building the fix).
- [`fix/results/`](fix/results) — every answer with its grading (gzip JSON); [`fix/labels/`](fix/labels) —
  the blind labels of two labellers, the instructions and the key; [`fix/tables/`](fix/tables) — tables
  from `code/before_after.py`; `fix/run_fix.sh` — how the runs were started.
- [`fix/v16/`](fix/v16) — the later change (v1.6): the
  questions (`regress.jsonl` from `build_regress.py`, seed 20261210; `words_typo.jsonl`, the 60 new
  misspelled names), every answer (`results/`), and `code/analyse.py` with its output
  (`analysis.txt`; `--flips` lists the answers that changed).
- [`fix/human/`](fix/human) — the judging page (`judge.html`, built by `make_sheet.py`), what it showed
  (`sheet.jsonl`), the author's judgements and notes as written (`judgements.json`), where each answer came from and how the models
  labelled it (`key.json`), and `tally.py`. `fix/tool_choice.py` — the count under fault 5 (its second
  part needs the service's catalog).

Paths inside the documents (`docs/eval/…`, `slow24/…`) and commit ids are those of the private service
repository.
