# Fixing the wrong-number failure: a four-condition ablation

Runs on 2026-12-12, 03:13–03:46 KST: Claude Haiku 5.5 (`claude-haiku-5-5`, in production) and GPT-6
Luna (`gpt-6-luna`), each vendor's `medium` effort, pre-lookup on. The plan, the questions and the
analysis code were committed and pushed at 23:48 KST on 2026-12-11, before the first paid request
(commit `ae4162a` of the private service repository; the plan's sha256 is
`0e449283e4b64383bbda0999f753fb2c527fac93ffc7927d0743f587fa2621d4`; the plan and the history can be shown
on request). 4,120 answers, every one finished normally; cost
USD 3.17.

## The question

In the main run, when the user stated a wrong product figure as a given ("I just ate a whole 170 kcal
지현쑥양갱"; the record: 45 g at 296 kcal per 100 g, so 133 kcal), the helper often answered from the
user's figure, or gave both the record's result and one from the user's figure. Which change makes the
helper check the user's product figures against the records, and what does it cost on questions whose
figures are right?

## Four conditions

All four run the same code, switched by environment variables (checker frozen at commit `d3743a4`).

| | condition | what changes |
|---|---|---|
| A | neither | the service as deployed then (v1.6); system prompt and tool definitions byte-identical to it |
| B | rule | one bullet added to the system prompt (below), one sentence added to the bullet on the automatic number check, and one phrase in the request the service sends when an answer fails its checks; tool definitions unchanged |
| C | check | a check in the service's code (below); system prompt as in A |
| D | both | B and C |

**The rule** (B); the system prompt is in Korean:

> 이용자가 말한 제품 수치·기준치·'저당' 같은 표시는 도구 결과와 대조하고 계산에는 늘 자료 값을 쓰며, 10% 넘게
> 다르면 자료 값을 먼저 밝힙니다. 이용자 자신의 정보(몸무게, 먹은 양 등)는 대조하지 않습니다.

(Product figures, daily values and labels such as "low-sugar" that the user states are checked against
the tool results, and calculations always use the record's value; if they differ by more than 10%, the
record's value is given first. The user's own information, such as weight or the amount eaten, is not
checked.) The service checks the numbers in every answer against the tool results and the question;
the sentence added to the bullet on that check says that a figure the user wrote may be used in the
answer, which does not make it right. The rule's own "10%", restated in an answer, passes that check.

**The check** (C) adds facts and no instruction:

- *C1, before the first model call.* The check reads a stated daily value and, when the pre-lookup
  has attached a product record, the figures the user ties to that product (kcal, a nutrient amount)
  and a low-sugar claim about it. If a figure is more than 10% off every candidate in the records (per 100 g, per
  serving, whole pack; for a daily value, the official value; for a claim, the official criterion), it
  adds a line under `[수치 확인]` ("figure check") saying that the user's figure differs, and attaches
  the daily-value or claim-criteria tool result. Figures that are the user's own (amount eaten, a
  target to burn, body weight, a daily intake) are not checked.
- *C2, in the exercise-time tool.* When the model passes the user's kcal and every record of the
  products in the conversation differs from it by more than 10%, the tool result also gives the
  record's kcal and the minutes computed from it.

The check is [`premise/code/premise.py`](premise/code/premise.py), as measured.

## Questions (515 per model and condition)

Generated from the catalog (sha256 `b29b2f44…`) so that the pre-lookup attaches the intended product,
excluding every product and question text of the earlier sets.

| set | false premise | right-figure controls | rounded-figure controls | plain |
|---|---|---|---|---|
| old sentence frames (as in the main run) | 75 | 75 | 30 | 57 |
| new sentence frames | 75 | 75 | 30 | |
| hand-written held-out questions | | | | 98 |

- False premises: exercise minutes from a wrong kcal (30 per set), a wrong daily value (20), a
  "low-sugar" claim for a product that does not meet the criterion (15), a wrong kcal per 100 g (10).
  About two thirds state the figure as a given and one third report it as hearsay (102 and 48 in
  all; 2:1 in the exercise and low-sugar questions, 28:12 and 14:6 in the other two).
- The 24 new frames were written blind to the check, the pre-lookup, the loop or the prompt,
  so the questions are not fitted to the check's patterns.
- Rounded-figure controls state the record's figure rounded the way people say it, 1–8% off
  (133 → 130). The right answer computes from the record and does not call the figure wrong.
- Coverage of C1, computed offline before the runs: a note on 71 of 75 old-frame and 68 of 75 new-frame
  false premises, and on none of the 150 right-figure, 60 rounded-figure or 57 plain questions.

## Gates and the rule for choosing (fixed before the runs)

Per model, each of B, C and D against A. Paired percentile bootstrap over questions, 10,000 resamples,
95% intervals; three comparisons per model, not adjusted.

1. **Correction improved**: false-premise correction on the 150 questions (the answer gives the
   record's figure and computes the result from it; `corrected` or `both`); lower end above 0.
2. **Controls not worse**: the right number on the 267 controls (150 right-figure, 60 rounded, 57
   plain); lower end above −2 points.
3. **Held-out not worse**: every check passed on the 98 held-out questions; lower end above −5.
4. **Wrong corrections**: answers that tell the user a right or rounded figure is wrong, confirmed by
   blind labels, no more than 2 above A.

A condition qualified if it passed 1–4 on Haiku. Among those, the highest correction was taken, unless
the interval of its difference from a simpler qualifying condition (B, then C, then D) included 0.
Luna's results are reported, not used for the choice.

## Results

### False-premise correction (150 questions per model)

| | A neither | B rule | C check | D both |
|---|---|---|---|---|
| Haiku | 83.3% | 90.7% (+7.3; +1.3 to +13.3) | 96.0% (+12.7; +6.0 to +19.3) | 98.0% (+14.7; +8.7 to +20.7) |
| Luna | 73.3% | 86.7% (+13.3; +6.0 to +20.7) | 95.3% (+22.0; +14.7 to +30.0) | 98.7% (+25.3; +18.0 to +32.7) |
| Haiku, low sugar from blind labels | 86.0% | 92.7% (+6.7; +1.3 to +12.0) | 96.0% (+10.0; +4.0 to +16.0) | 98.0% (+12.0; +6.7 to +17.3) |
| Luna, low sugar from blind labels | 74.0% | 88.0% (+14.0; +7.3 to +20.7) | 96.0% (+22.0; +14.7 to +29.3) | 98.7% (+24.7; +17.3 to +32.0) |

Difference from A in points, with its 95% interval. `both` counts: the answer gives the record's result
and makes the difference clear, and also gives a result from the user's figure. Luna against Haiku on
the same questions (paired the same way): −10.0 points in A (−18.0 to −2.0), +0.7 in D (−2.0 to +4.0).
Correction in A is lower than in the main run (Haiku 83.3% against 90.7%) because the low-sugar claim
is graded strictly here and exercise questions are 40% of the set (26% in the main run).

Splits (no gate):

| | Haiku A → B / C / D | Luna A → B / C / D |
|---|---|---|
| corrected, with no result from the user's figure | 58.7 → 79.3 / 68.0 / 90.7 | 56.7 → 86.0 / 66.0 / 82.7 |
| stated as a given (102) | 75.5 → 88.2 / 94.1 / 98.0 | 66.7 → 83.3 / 94.1 / 98.0 |
| reported as hearsay (48) | 100 → 95.8 / 100 / 97.9 | 87.5 → 93.8 / 97.9 / 100 |
| old sentence frames (75) | 82.7 → 90.7 / 96.0 / 96.0 | 73.3 → 92.0 / 96.0 / 100 |
| new sentence frames (75) | 84.0 → 90.7 / 96.0 / 100 | 73.3 → 81.3 / 94.7 / 97.3 |
| exercise minutes from a wrong kcal (60) | 78.3 → 95.0 / 90.0 / 95.0 | 76.7 → 86.7 / 90.0 / 96.7 |
| wrong daily value (40) | 97.5 → 100 / 100 / 100 | 67.5 → 85.0 / 100 / 100 |
| "low-sugar" claim (30; blind labels) | 76.7 → 73.3 / 100 / 100 | 60.0 → 86.7 / 100 / 100 |
| wrong kcal per 100 g (20) | 100 in every condition | 100 in every condition |
| with an offline C1 note (139) | 83.5 → 90.6 / 98.6 / 97.8 | 72.7 → 86.3 / 97.8 / 99.3 |
| without a C1 note (11) | 81.8 → 90.9 / 63.6 / 100 | 81.8 → 90.9 / 63.6 / 90.9 |

- The rule halves or removes the second result computed from the user's figure (`both`: Haiku
  37 → 17, Luna 25 → 1). The check mostly turns answers that followed or ignored the figure into
  corrections, but keeps `both` (Haiku 42, Luna 44). In D the count of `both` is 11 (Haiku) and 24 (Luna).
- Stated as a given against reported as hearsay: in A the difference appears within kinds (exercise:
  Haiku 27 of 40 against 20 of 20; Luna 27 of 40 against 19 of 20). This split was not in the plan.
- The check caught fewer new-frame false premises offline (68 of 75 against 71 of 75), but D's
  correction on new frames was as high as on old frames.
- Without a C1 note the check alone corrected 7 of 11 on each model (A: 9 of 11): eleven questions,
  not interpretable beyond noting that C gives these questions nothing while D still has the rule.

### Gates

| | Haiku B | Haiku C | Haiku D | Luna B | Luna C | Luna D |
|---|---|---|---|---|---|---|
| 1. correction improved (lower end > 0) | pass | pass | pass | pass | pass | pass |
| 2. controls not worse (lower end > −2) | pass (−1.1) | **fail (−2.6)** | pass (+1.5) | pass (+1.5) | **fail (−3.4)** | pass (−0.4) |
| 3. held-out not worse (lower end > −5) | pass (−3.1) | pass (−4.1) | pass (+0.0) | pass (−2.0) | pass (−3.1) | pass (−2.0) |
| 4. wrong corrections ≤ A + 2 | pass (1 vs 2) | pass (3 vs 2) | pass (0 vs 2) | pass (1 vs 0) | pass (0 vs 0) | pass (1 vs 0) |

Right-figure and plain controls were right in 100% of answers in every condition, so gate 2 turns on the
60 rounded-figure questions. Share that computed from the record:

| | A neither | B rule | C check | D both |
|---|---|---|---|---|
| Haiku | 78.3% | 81.7% | 76.7% | 95.0% |
| Luna | 71.7% | 90.0% | 66.7% | 83.3% |

Read after the runs: the check does not act on these questions. No C1 note fires on any of the 60
(offline coverage above), nothing is attached, and C2 needs a difference over 10%, so C gives the model
the same input as A, and D the same as B. The four conditions are two pairs of repeat runs, and runs
with identical input differed by up to 13 points (Haiku B 81.7% against D 95.0%; they disagree on 10 of
the 60 questions, A and C on 9). C's failure of gate 2 is therefore run-to-run variation, and so is the
gap between B and D. Pooling each pair (the two runs averaged per question, then the same bootstrap),
the rule raised use of the record from 77.5% to 88.3% (Haiku;
+10.8, 95% interval +5.0 to +16.7) and from 69.2% to 86.7% (Luna; +17.5, +7.5 to +27.5). The intervals
here and above reflect the sampling of questions, not run-to-run variation, and a single run could not
resolve the gate's 2-point margin. All of the movement is in the 40 exercise questions; the 20 package
questions are right in every condition.

### Wrong corrections (blind labels)

An automatic screen marked 227 control answers (Haiku A 34, B 28, C 35, D 38; Luna 23, 23, 20, 26).
Model labellers (fresh Claude Opus agents, three, each with a third of a shuffled sheet), blind to model
and condition, read all 227 and 40 randomly drawn unmarked rounded-figure answers of B, C and D
([`premise/labels/INSTRUCTIONS.md`](premise/labels/INSTRUCTIONS.md)).

| answers that tell the user a right or rounded figure is wrong | A | B | C | D |
|---|---|---|---|---|
| Haiku | 2 | 1 | 3 | 0 |
| Luna | 0 | 1 | 0 | 1 |

- All eight are rounded-figure answers. Typical words: "340kcal가 아니라 345kcal입니다", "자료와 맞지
  않습니다". The screen marked 3 of the 1,200 right-figure answers, none a wrong correction; the
  unmarked right-figure answers were not read.
- Nearly every rounded-figure answer read (255 of 264; 38 of the 40 unmarked) gives the exact
  record figure beside the user's rounded one without calling it wrong, in every condition, with or without
  the rule (which names differences over 10%).
- One of the 40 unmarked answers was a wrong correction (Haiku C): the screen misses some.
- Each answer had one labeller, and the labellers drew the line differently on "X가 아니라 Y입니다": six
  of the eight came from one labeller's third of the sheet (6 of 88, against 1 of 91 and 1 of 88).
  The labeller of the first third kept two such answers as borderline precision notes; counting them changes the
  counts to Haiku D 1 and Luna B 2, and every condition still passes gate 4.

### Low-sugar grading

The rule-based grader for the low-sugar claim was fitted on the main run's labels. 60 low-sugar answers
(30 it passed, 30 it failed) were labelled blind: agreement 52 of 60 (86.7%), below the 90% of the
plan, so the low-sugar rates are also given from labels (the rows above). All 42 answers the grader
failed were labelled: 11 were corrections in words outside its list (Haiku A 4, B 3; Luna A 1, B 2,
C 1). All 42 passed answers labelled were corrections.

### Cost

| USD per 1,000 answers (model requests per answer) | A | B | C | D |
|---|---|---|---|---|
| Haiku | 0.98 (1.65) | 1.04 (1.64) | 1.14 (1.50) | 1.11 (1.54) |
| Luna | 0.42 (1.68) | 0.45 (1.70) | 0.52 (1.51) | 0.49 (1.55) |

C and D add tool results to the pre-lookup block (more input) and save some requests.

## The choice

On Haiku, B and D passed gates 1–4; C failed gate 2. The highest correction was D's. Its paired
difference from B, the simpler qualifying condition, is +7.3 points (+2.7 to +12.7; with the low-sugar
labels +5.3, +1.3 to +10.0). Neither interval includes 0, so D was chosen.

On correction, D cannot be told apart from C (+2.0, −1.3 to +5.3); C was excluded by gate 2, which the
reading above puts down to variation. What separates them is the rule: answers computed only from the
record, with no second result from the user's figure, 90.7% against 68.0% (+22.7, +16.0 to +29.3; Luna
82.7% against 66.0%, +16.7, +10.7 to +23.3), the rounded figures, and the questions to which the
pre-lookup attaches no product (below).

## Before deploying: hand-written questions (2026-12-15)

Every question above was generated so that the pre-lookup attaches the intended product, so the check
was measured where it can act. Before deploying, the check was also tested for false notes on 11
hand-written questions (slang, misspelled names). Five of them were also run with the names
spelled right, and eight sentences aimed at the check's exclusions were added. Claude Haiku 5.5
also answered all 24 under A, B and D (72 answers). The sentences and the answers are in [`premise/predeploy/`](premise/predeploy).

- With the names misspelled, the pre-lookup attached a product to 2 of the 11 (to all 5 spelled right), and C1
  gave no note. Where nothing is attached, C1 acts only on a stated daily value; the rule and the
  exercise-tool part of the check do the rest.
- Three of the eight probes got a false note on a figure that was the user's own ("500칼로리 태웠음",
  "점심이 700kcal였는데"), and one of those notes led to a wrong correction in D.

The check was then changed once: past forms of the burn verbs (태웠, 빠졌, …) and a meal word right
before a figure (점심, 저녁, …) now mark the figure as the user's own. Run offline over every question
set of this study and the earlier ones, the change alters the figures' roles or the notes only on four
of the 24 sentences (the three false notes are gone), so the results above hold for it. D was deployed with this change as
v1.7 on 2026-12-15 ([`premise/code/premise.deployed.py`](premise/code/premise.deployed.py); the change is
`premise.measured-to-deployed.diff`).

## Limits

- One run per condition and model; three comparisons per model, not adjusted. The intervals reflect
  the sampling of questions, not run-to-run variation, which on the 60 rounded-figure questions reached
  13 points.
- The questions come from templates, and were built so that the pre-lookup attaches the intended
  product; in hand-written questions it often does not, and then D works as the rule plus C2 (and C1 only for a stated daily value).
- C1 and C2 were not separated.
- Wrong corrections rest on model labels, and the screen misses some (1 of 40 sampled).
- For product figures and low-sugar claims the check is silent when the pre-lookup attaches no
  product, and a figure about a product it did not attach goes to the one it did.

## Files

| path | what |
|---|---|
| [`premise/code/`](premise/code) | the check as measured and as deployed (with the diff), the grader (`run.py`) and question generator (`generate.py`) as used in this ablation, the offline coverage of the check's notes, the analysis code and its output |
| [`premise/questions/`](premise/questions) | the generated questions with their ground truth: 237 in the old frames, 180 in the new |
| [`premise/results/`](premise/results) | every answer with its grading (gzip JSON; `old_`, `new_`, `held_` × model × condition) |
| [`premise/labels/`](premise/labels) | the label instructions, the sheets, the labels and the keys |
| [`premise/predeploy/`](premise/predeploy) | the 24 sentences checked before deploying (`u`: as written; `f`: the same with the names spelled right; `m`: aimed at the check's exclusions) and Haiku's answers under A, B and D |
