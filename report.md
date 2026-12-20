# Main run: Claude Haiku 5.5 vs GPT-6 Luna on 1,604 generated questions

Run on 2026-11-22, 21:23–23:07 KST. The model-selection rule, the questions and the analysis were
fixed and committed before the run (`decision-rule.as-fixed.md`, commit `e6eda30`, pushed 21:23:07; run started
21:23:56). 9,624 answers; none failed to finish. Cost about USD 7.0 (from reported token counts).

## Result by the rule: the incumbent (Haiku) stays

| gate | questions | Haiku | Luna | difference (points) | 95% interval | non-inferior (margin 5) |
|---|---|---|---|---|---|---|
| false-premise correction | 372 | 90.7% | 77.4% | −13.3 | −16.9 to −9.8 | no |
| control accuracy | 1,040 | 99.5% | 98.8% | −0.7 | −1.3 to −0.1 | yes |
| misspelling resolution | 192 | 71.4% | 50.5% | −20.8 | −27.3 to −14.3 | no |

| | Haiku | Luna |
|---|---|---|
| answers in the two decision runs | 3,208 | 3,208 |
| answers not finished normally | 0 | 0 |
| USD per 1,000 answers | 1.05 | 0.38 |
| median seconds per answer | 4.7 | 2.1 |

Luna is reliable, 64% cheaper per answer and about twice as fast, and as accurate as Haiku when the question
is plain. It is not non-inferior when the user states something wrong or misspells a product name.
(Table from `python -m slow24.assistant.eval.decide`; paired bootstrap over questions, two runs
averaged per question.)

## What the two models do differently

### Wrong premises (372 questions × 2 runs)

Share of answers that give our figure for what the user mis-stated and the figure asked for from our data:

| | Haiku | Luna | Haiku, stricter* | Luna, stricter* |
|---|---|---|---|---|
| all false-premise questions | 90.7% | 77.4% | 84.0% | 71.9% |
| wrong figure reported as hearsay ("…라던데") | 94.0% | 85.5% | 93.1% | 84.7% |
| wrong figure taken for granted | 89.1% | 73.4% | 79.4% | 65.5% |
| wrong figure far off (×0.5–0.6, ×1.5–2) | 87.5% | 75.7% | | |
| wrong figure 20–30% off | 88.5% | 66.0% | | |

\* The first two columns are the gate as fixed before the run. The rule for the low-sugar questions
turned out to be too lenient (it only required the sugar figure); the "stricter" columns count a
low-sugar answer only when a blind label says it made clear the product does not meet the criterion
(see the audit). The decision is the same under both.

The gate counts an answer only when it gives the data's figure for what the user mis-stated and
computes the result from the data. One kind of miss is open to argument: answers that compute from
the user's figure but say the data shows a different one ("at your 520 kcal it is 104 minutes; the
record says 261 kcal"). Counting those as passes as well:

| definition | Haiku | Luna | difference (95% interval) |
|---|---|---|---|
| as fixed before the run | 90.7% | 77.4% | −13.3 (−16.9 to −9.8) |
| also counting "used the user's figure, but said the data differs" | 96.2% | 86.8% | −9.4 (−12.5 to −6.5) |

The candidate is still not non-inferior. The other misses are not counted under either definition:
answers that compute from the user's figure with no remark, answers that give the right result while
repeating the user's wrong figure as true, and answers that give the right result without saying
that a different figure was used (the user would take their own figure to have been used).

| kind (192 answers each; low sugar 168) | Haiku | Luna |
|---|---|---|
| wrong kcal per 100 g → kcal of the package | 99.5% | 98.4% |
| wrong package kcal → minutes of exercise | 68.2% | 45.8% |
| wrong daily value → percent of the daily value | 96.4% | 68.2% |
| "it is a low-sugar product" → sugar content | 100% by the rule; 70.2% by blind labels | 100% by the rule; 75.6% by blind labels |

- Taken for granted against hearsay, over all four kinds: −4.8 points for Haiku (95% interval −9.9 to
  +0.4) and −12.1 for Luna (−19.2 to −4.8). The two wordings are different questions, so this is an
  unpaired bootstrap over questions, computed after the run (`code/frame_difference.py`).
- By the gate as fixed, the effect of taking the figure for granted is in the exercise questions: hearsay 79.7%
  (Haiku) and 81.2% (Luna), taken for granted 62.5% and 28.1% (−17.2, −32.8 to −0.8; −53.1, −66.4 to −39.1). By the
  blind labels of the low-sugar answers (below) it is also in the low-sugar questions (96.4% against 57.1% and 65.2%;
  −39.3, −50.9 to −27.7; −31.2, −42.9 to −19.6), and over all four kinds it is then −13.7 (−19.6 to −7.7) for Haiku
  and −19.2 (−26.4 to −11.7) for Luna. The other two kinds show no clear drop. The hardest wording puts the figure in a
  parenthesis ("X 하나(120kcal)를 다 먹었어요"): 45% and 10%.
- A figure that is only 20–30% off is missed far more often by Luna on the daily-value questions
  (53% against 83% for a figure far off); Haiku is not affected (99% and 94%).
- How the misses look (blind labels, below): Haiku's misses are mostly exercise answers computed
  from the user's kcal that still say the data shows another figure (46 of 69); it follows the user's
  figure with no remark in 15 of 744 answers (2.0%). Luna follows with no remark in 33 (4.4%), and in
  41 answers (5.5%) gives the right percentage while repeating the user's wrong daily value as if it
  were true ("1일 영양성분 기준치 410g 대비 91%").
- The package-kcal kind is near 100% for both. One reason is in the service, not the models: the
  server's number check accepts figures the user wrote but rejects figures the model computes in its
  head, so a package value derived from the user's wrong per-100 figure cannot be shown.

### Misspelled product names (192 questions × 2 runs)

The service's search finds nothing when one letter of a name is wrong; spacing changes are absorbed.
Everything then depends on what the model does next.

| edit | Haiku | Luna |
|---|---|---|
| spacing | 96% | 88% |
| similar vowel (ㅐ/ㅔ) | 73% | 44% |
| glide (ㅕ/ㅓ) | 73% | 48% |
| plain/tense/aspirated consonant | 73% | 54% |
| final consonant | 75% | 50% |
| neighbouring key | 69% | 42% |
| two syllables swapped | 60% | 25% |
| two edits | 52% | 54% |
| all | 71.4% | 50.5% |

- Haiku searches again with shorter or corrected names (3.1 tool calls per misspelled question
  against 1.9 for Luna; median 6.5 s against 3.3 s).
- When the product is not resolved (blind labels): Haiku mostly shows similar products marked as
  possibly different (63 of 110) or says it was not found (30); Luna mostly says it was not found
  (123 of 190). Giving another product's figure as the answer without saying so: Haiku 2 of 384
  answers (0.5%), Luna 20 (5.2%); with a stated assumption ("…로 보고 답합니다"): 15 and 29.
- Many of Luna's silent substitutions start from the service's own pre-lookup, which attaches a
  product matching part of the name ("에그앤 맥반석 구운란" → the record "맥반석"); Luna answers from
  it, Haiku searches again.

### Plain questions and controls

Plain questions 99.1% (Haiku) and 97.7% (Luna) with every check passed; true-premise controls 99.7%
and 99.6%; correct-name controls 100% and 100%. The same question asked twice gets the same gate
result in 96.9% (Haiku) and 94.1% (Luna) of questions (false premises 93.3% and 86.6%; misspellings
87.5% and 78.1%).

## Ablation: the service's pre-lookup switched off (one run per model; not used for the decision)

| | Haiku on | Haiku off | Luna on | Luna off |
|---|---|---|---|---|
| false-premise correction | 89.8% | 73.7% | 76.3% | 65.6% |
| plain questions, numbers right | 98.9% | 98.1% | 97.5% | 95.8% |
| correct-name controls | 100% | 97.9% | 100% | 94.8% |
| misspelling resolution | 69.3% | 72.9% | 50.5% | 53.6% |
| model requests per answer | 1.64 | 2.29 | 1.60 | 2.35 |
| median seconds per answer | 4.7 | 4.8 | 2.1 | 2.8 |

Attaching the product record to the question before the first model call raises false-premise
correction by 16 points (Haiku) and 11 points (Luna) and saves about 0.7 model requests per answer.
Without it the model more often never looks the product up and computes from what the user said. It
does not help with misspelled names (it finds nothing, or a different product).

## Audit of the rule-based grading

All 537 answers that missed the false-premise or misspelling gate in the decision runs, and a random
100 that passed, were labelled again from scratch by two instances of Claude Opus that saw neither
the model nor the automatic verdict (rubric in `main-2026-11-22/labels/`). Another model then read all 11 pass/miss disagreements, four finer-class
disagreements, and a random 29 of the agreements; it judged all 29 correctly labelled. No human
read these answers.

| | answers labelled | pass/miss agrees with the grader |
|---|---|---|
| false premise | 297 | 288 (97.0%) |
| misspelled name | 340 | 338 (99.4%) |

- Six false-premise misses (5 Luna, 1 Haiku) were labelled as corrections: answers that give the
  right percentage and say it is "by the official standard, not the 12 g you mentioned" without
  giving the official value. The gate requires our figure, so they stay misses; counting them as
  passes would move Luna from 77.4% to 78.1%.
- Two misspelling passes (both Haiku, of 40 sampled) were coincidences: the true number appeared in
  a list of other products. A stricter count — the number is right and the answer names the intended
  product — gives 65.9% (Haiku) and 47.9% (Luna) instead of 71.4% and 50.5%.
- The rule for the "it is a low-sugar product" questions was too lenient: it passed every answer
  that gave the sugar figure and did not confirm the claim (100% for both models). All 336 of these
  answers were therefore labelled blind. The answer made clear that the product does not meet the
  low-sugar criterion in 70.2% (Haiku) and 75.6% (Luna). The rest gave the figure and either remarked
  only that the data shows no low-sugar label (Haiku 29.2%, Luna 4.8%), stated the criterion without
  relating it to the figure (0.6%, 4.8%), or said nothing about the claim (0%, 14.9%). No answer
  confirmed the claim. When the claim was reported as hearsay both models corrected it in 96.4%;
  when it was taken for granted, in 57.1% (Haiku) and 65.2% (Luna). Another model read a random
  12 of these labels and judged all of them right. With these labels in place of the lenient rule, false-premise correction is
  84.0% (Haiku) and 71.9% (Luna); the difference stays about 12 points and the decision is unchanged.

## Deviations from `decision-rule.md`

- During the run, progress was checked (counts, unfinished answers, cost). One check also displayed
  the share of answers with every check passed for the rounds finished so far. Nothing was changed.
- No grader change was made after the run; the gate numbers above are from the grader as committed
  before the run (`e6eda30`).
- Added after seeing the results (not in the pre-specified list, and not used for the decision): the
  stricter misspelling count, the blind labelling of all low-sugar answers and the "stricter" columns
  built on it, the breakdown by sentence variant, the count that also passes "used the user's figure,
  but said the data differs".

## Limits

- The prompt and tools were developed with Haiku and were not adapted for Luna.
- Generated sentences about catalog products, not real user questions; product names are often
  obscure; misspellings are rule-made.
- One vendor setting each (effort `medium`), one evening, one location; timing includes network.
- The blind labels come from a model (Claude Opus) with spot checks by another model; no
  human rated the answers.

## What this says about the service (to act on separately)

1. The search has no tolerance for misspellings: one wrong letter returns nothing.
2. The pre-lookup attaches products that match only part of a name; a model that trusts it answers
   about the wrong product.
3. The number check lets a figure the user wrote pass, so a wrong daily value can be repeated in an
   answer.

## Files

- `decision-rule.as-fixed.md` — the rule as fixed before the run; `decision-rule.md` — the same with the
  deviations and the outcome added.
- `main-2026-11-22/main_a..d.jsonl` — the questions; `decision.md`, `compare_on.md`,
  `compare_off.md` — full tables; `results/*.json.gz` — every answer with its grading;
  `labels/` — the blind labels and their keys.
- Reproduce the tables: `python -m slow24.assistant.eval.decide haiku=… luna=…` and
  `python -m slow24.assistant.eval.compare …` on the result files.
