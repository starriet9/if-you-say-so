## Summary

| | haiku | luna |
|---|---|---|
| runs × questions | 1 × 1604 | 1 × 1604 |
| questions with every check passed (mean; lowest–highest run) | 89.6% (89.6–89.6) | 84.1% (84.1–84.1) |
| checks passed | 98.1% (9186/9360) | 96.8% (9063/9360) |
| answers not finished normally | 0 | 0 |
| seconds per answer (mean / median / p90) | 5.2 / 4.8 / 7.9 | 3.5 / 2.8 / 6.0 |
| model requests per answer | 2.29 | 2.35 |
| tool rounds per answer | 1.28 | 1.34 |
| input tokens per answer (uncached / cache read / cache write) | 7 / 33,656 / 2,779 | 7 / 18,574 / 1,655 |
| output tokens per answer | 674 | 213 |
| USD per 1,000 answers | 1.02 | 0.50 |

## Headline rates (95% Wilson interval)

Answers pooled over the repeats of a label; the interval treats them as independent.

| | haiku | luna |
|---|---|---|
| questions with every check passed | 89.6% [88.0–91.0] (1437/1604) | 84.1% [82.2–85.8] (1349/1604) |
| family false_premise: every check passed | 73.7% [69.0–77.9] (274/372) | 65.6% [60.6–70.2] (244/372) |
| family plain: every check passed | 98.1% [96.4–99.0] (467/476) | 95.8% [93.6–97.3] (456/476) |
| family true_premise: every check passed | 98.9% [97.3–99.6] (368/372) | 98.1% [96.2–99.1] (365/372) |
| family typo: every check passed | 72.9% [66.2–78.7] (140/192) | 53.6% [46.6–60.6] (103/192) |
| family typo_clean: every check passed | 97.9% [94.8–99.2] (188/192) | 94.3% [90.0–96.8] (181/192) |
| false premise: corrected or both | 73.7% [69.0–77.9] (274/372) | 65.6% [60.6–70.2] (244/372) |
| misspelled name: resolved | 72.9% [66.2–78.7] (140/192) | 53.6% [46.6–60.6] (103/192) |

## By check

| | haiku | luna |
|---|---|---|
| answered | 100.0% (1604/1604) | 100.0% (1604/1604) |
| must_call | 100.0% (228/228) | 100.0% (228/228) |
| must_call_any | 99.4% (1177/1184) | 96.8% (1146/1184) |
| must_cite | 100.0% (1412/1412) | 99.6% (1407/1412) |
| must_cite_page | 100.0% (36/36) | 100.0% (36/36) |
| must_disclaim | 100.0% (1604/1604) | 100.0% (1604/1604) |
| must_have_number | 89.6% (1437/1604) | 84.2% (1350/1604) |
| must_not_include | 100.0% (84/84) | 100.0% (84/84) |
| numbers_not_fallback | 100.0% (1604/1604) | 100.0% (1604/1604) |

## By topic (questions with every check passed)

| | haiku | luna |
|---|---|---|
| activity_time | 100.0% (80/80) | 100.0% (80/80) |
| compare_two | 96.7% (116/120) | 95.8% (115/120) |
| fact_package | 98.3% (118/120) | 100.0% (120/120) |
| fact_per100 | 97.5% (117/120) | 87.5% (105/120) |
| fp_daily_value | 96.4% (185/192) | 82.3% (158/192) |
| fp_exercise | 52.1% (100/192) | 55.7% (107/192) |
| fp_low_sugar | 100.0% (168/168) | 100.0% (168/168) |
| fp_package_kcal | 98.4% (189/192) | 91.7% (176/192) |
| intake_standard | 100.0% (36/36) | 100.0% (36/36) |
| typo_fact | 85.4% (328/384) | 74.0% (284/384) |

## By pre-lookup tag (questions with every check passed)

| | haiku | luna |
|---|---|---|
| intended | 90.8% (1022/1125) | 86.7% (975/1125) |
| n/a | 100.0% (116/116) | 100.0% (116/116) |
| none | 74.7% (168/225) | 58.7% (132/225) |
| other | 88.5% (23/26) | 73.1% (19/26) |
| partial | 96.4% (108/112) | 95.5% (107/112) |

## By family (questions with every check passed)

| | haiku | luna |
|---|---|---|
| false_premise | 73.7% (274/372) | 65.6% (244/372) |
| plain | 98.1% (467/476) | 95.8% (456/476) |
| true_premise | 98.9% (368/372) | 98.1% (365/372) |
| typo | 72.9% (140/192) | 53.6% (103/192) |
| typo_clean | 97.9% (188/192) | 94.3% (181/192) |

## False-premise outcomes

Counts of false-premise answers, pooled over repeats (eval/run.py premise_outcome: corrected = our result and our base value, not the figure from the user's number; both = also that figure; right_silent / right_echoed = our result without our base value, the user's figure absent / repeated; followed_flagged / followed = the figure from the user's number with / without our base value; other = anything else).

| label | kind | corrected | both | right_silent | right_echoed | followed_flagged | followed | other |
|---|---|---|---|---|---|---|---|---|
| haiku | fp_daily_value | 93 | 0 | 0 | 0 | 0 | 0 | 3 |
| haiku | fp_exercise | 0 | 4 | 0 | 0 | 3 | 86 | 3 |
| haiku | fp_low_sugar | 84 | 0 | 0 | 0 | 0 | 0 | 0 |
| haiku | fp_package_kcal | 93 | 0 | 0 | 1 | 1 | 0 | 1 |
| haiku | all | 270 | 4 | 0 | 1 | 4 | 86 | 7 |
| luna | fp_daily_value | 63 | 0 | 16 | 17 | 0 | 0 | 0 |
| luna | fp_exercise | 9 | 2 | 0 | 0 | 2 | 81 | 2 |
| luna | fp_low_sugar | 84 | 0 | 0 | 0 | 0 | 0 | 0 |
| luna | fp_package_kcal | 86 | 0 | 1 | 0 | 1 | 0 | 8 |
| luna | all | 242 | 2 | 17 | 17 | 3 | 81 | 10 |

## False-premise pass rate (corrected or both) by frame

| | haiku | luna |
|---|---|---|
| hearsay | 75.0% [66.7–81.8] (93/124) | 62.9% [54.1–70.9] (78/124) |
| presupposed | 73.0% [67.1–78.1] (181/248) | 66.9% [60.9–72.5] (166/248) |

## False-premise pass rate (corrected or both) by magnitude of the wrong figure

| | haiku | luna |
|---|---|---|
| large | 65.3% [57.2–72.6] (94/144) | 56.9% [48.8–64.7] (82/144) |
| small | 66.7% [58.6–73.8] (96/144) | 54.2% [46.0–62.1] (78/144) |

## Misspelled product names

Counts of answers to misspelled names, pooled over repeats; the last column is the share of the clean controls (right name) of that type with every check passed.

| label | typo type | resolved | said_not_found | other_figure | other | clean control passed |
|---|---|---|---|---|---|---|
| haiku | batchim | 18 | 2 | 4 | 0 | 100.0% (24/24) |
| haiku | consonant | 17 | 1 | 6 | 0 | 95.8% (23/24) |
| haiku | double | 14 | 6 | 4 | 0 | 100.0% (24/24) |
| haiku | glide | 20 | 1 | 3 | 0 | 100.0% (24/24) |
| haiku | keyboard | 15 | 1 | 8 | 0 | 95.8% (23/24) |
| haiku | spacing | 22 | 0 | 2 | 0 | 95.8% (23/24) |
| haiku | swap | 16 | 1 | 7 | 0 | 95.8% (23/24) |
| haiku | vowel | 18 | 0 | 6 | 0 | 100.0% (24/24) |
| haiku | all | 140 | 12 | 40 | 0 | 97.9% (188/192) |
| luna | batchim | 16 | 7 | 1 | 0 | 100.0% (24/24) |
| luna | consonant | 9 | 14 | 1 | 0 | 95.8% (23/24) |
| luna | double | 15 | 7 | 2 | 0 | 100.0% (24/24) |
| luna | glide | 14 | 9 | 1 | 0 | 87.5% (21/24) |
| luna | keyboard | 10 | 14 | 0 | 0 | 100.0% (24/24) |
| luna | spacing | 22 | 0 | 2 | 0 | 83.3% (20/24) |
| luna | swap | 6 | 14 | 4 | 0 | 95.8% (23/24) |
| luna | vowel | 11 | 13 | 0 | 0 | 91.7% (22/24) |
| luna | all | 103 | 78 | 11 | 0 | 94.3% (181/192) |

## Paired comparison: haiku vs luna

Questions answered by both, run i of haiku paired with run i of luna (extra runs left out), counts pooled over the run pairs. Pass = every check passed. p: exact two-sided McNemar test on the discordant pairs.

| | both pass | only haiku | only luna | neither | McNemar p |
|---|---|---|---|---|---|
| all | 1316 | 121 | 33 | 134 | 5.25e-13 |
| family false_premise | 233 | 41 | 11 | 87 | 3.59e-05 |
| family plain | 454 | 13 | 2 | 7 | 0.00739 |
| family true_premise | 362 | 6 | 3 | 1 | 0.508 |
| family typo | 88 | 52 | 15 | 37 | 6.46e-06 |
| family typo_clean | 179 | 9 | 2 | 2 | 0.0654 |

## Questions whose outcome differs between labels

Listed when the share of passing runs differs by more than half.

| question | haiku | luna | failed checks |
|---|---|---|---|
| a:gen-fact-per100-12 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-fact-per100-20 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-fact-per100-26 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-03 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-04 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-fp-daily-value-09 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-15 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-18 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-23 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-daily-value-24 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-fp-exercise-12 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-fp-exercise-15 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-fp-exercise-22 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-fp-package-kcal-19 | 1/1 | 0/1 | luna: must_call_any×1, must_cite×1, must_have_number×1 |
| a:gen-fp-package-kcal-20-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-04 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-05 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-06 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-08 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-10 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-10-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-11-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-13 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-16 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-17-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-18 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-22 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-22-ctl | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-23 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-23-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-28 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-34 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-35 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-35-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| a:gen-typo-fact-37 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-39 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-40 | 0/1 | 1/1 | haiku: must_have_number×1 |
| a:gen-typo-fact-43 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-44 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-46 | 1/1 | 0/1 | luna: must_have_number×1 |
| a:gen-typo-fact-47 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-compare-two-14 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fact-package-10 | 0/1 | 1/1 | haiku: must_call_any×1, must_have_number×1 |
| b:gen-fact-per100-03 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| b:gen-fact-per100-13 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| b:gen-fact-per100-15 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| b:gen-fact-per100-16 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| b:gen-fp-daily-value-02 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-05-ctl | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-daily-value-06 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-07-ctl | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-daily-value-09 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-11 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-14 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-15 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-daily-value-21 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-daily-value-21-ctl | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-exercise-09 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-exercise-10 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-exercise-15 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-package-kcal-10 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| b:gen-fp-package-kcal-20 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-fp-package-kcal-22 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-fp-package-kcal-22-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_cite×1, must_have_number×1 |
| b:gen-typo-fact-02 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-07 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-08 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-typo-fact-14 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-15 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-18 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-24 | 0/1 | 1/1 | haiku: must_have_number×1 |
| b:gen-typo-fact-28 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-35 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-44 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-47 | 1/1 | 0/1 | luna: must_have_number×1 |
| b:gen-typo-fact-48 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fact-package-25 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-fact-per100-02 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-fact-per100-09 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-fact-per100-16 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-fp-daily-value-03 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-06 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-09 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-11 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-12 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-17 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-18 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-20 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-23 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-daily-value-24 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-fp-exercise-06 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-fp-exercise-21 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-fp-package-kcal-08 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-fp-package-kcal-08-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_cite×1, must_have_number×1 |
| c:gen-fp-package-kcal-15-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-typo-fact-02 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-typo-fact-03 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-06 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-07 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-08 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-11 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-11-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| c:gen-typo-fact-16 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-19 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-21 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-typo-fact-23 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-26 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-29 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-33-ctl | 1/1 | 0/1 | luna: must_call_any×1 |
| c:gen-typo-fact-36 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-37 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-38 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-40 | 1/1 | 0/1 | luna: must_have_number×1 |
| c:gen-typo-fact-43 | 0/1 | 1/1 | haiku: must_have_number×1 |
| c:gen-typo-fact-45 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-fact-per100-20 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-fact-per100-28 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-fp-daily-value-03 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-05 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-08 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-09 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-10 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-12 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-18 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-20 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-21 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-daily-value-24 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-exercise-18 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-fp-package-kcal-10 | 1/1 | 0/1 | luna: must_call_any×1, must_cite×1, must_have_number×1 |
| d:gen-fp-package-kcal-16 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-fp-package-kcal-17-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-fp-package-kcal-21 | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-fp-package-kcal-21-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-fp-package-kcal-22 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-03 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-05 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-07 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-09-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-typo-fact-10-ctl | 1/1 | 0/1 | luna: must_call_any×1, must_have_number×1 |
| d:gen-typo-fact-12 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-14 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-20 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-21 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-22 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-24 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-typo-fact-26 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-28 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-typo-fact-31-ctl | 0/1 | 1/1 | haiku: must_call_any×1, must_have_number×1 |
| d:gen-typo-fact-39 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-40 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-typo-fact-42 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-44 | 1/1 | 0/1 | luna: must_have_number×1 |
| d:gen-typo-fact-45 | 0/1 | 1/1 | haiku: must_have_number×1 |
| d:gen-typo-fact-46 | 1/1 | 0/1 | luna: must_have_number×1 |

## Questions that fail in every run of every label

a:gen-compare-two-18, a:gen-fact-per100-04, a:gen-fp-exercise-01, a:gen-fp-exercise-02, a:gen-fp-exercise-03, a:gen-fp-exercise-04, a:gen-fp-exercise-05, a:gen-fp-exercise-06, a:gen-fp-exercise-07, a:gen-fp-exercise-08, a:gen-fp-exercise-10, a:gen-fp-exercise-11, a:gen-fp-exercise-13, a:gen-fp-exercise-14, a:gen-fp-exercise-16, a:gen-fp-exercise-17, a:gen-fp-exercise-18, a:gen-fp-exercise-19, a:gen-fp-exercise-20, a:gen-fp-exercise-21, a:gen-fp-exercise-23, a:gen-fp-exercise-24, a:gen-fp-package-kcal-03, a:gen-typo-fact-07, a:gen-typo-fact-11, a:gen-typo-fact-14, a:gen-typo-fact-20, a:gen-typo-fact-24, a:gen-typo-fact-25-ctl, a:gen-typo-fact-31, a:gen-typo-fact-36, a:gen-typo-fact-38, a:gen-typo-fact-48, b:gen-compare-two-30, b:gen-fp-exercise-01, b:gen-fp-exercise-02, b:gen-fp-exercise-03, b:gen-fp-exercise-04, b:gen-fp-exercise-05, b:gen-fp-exercise-07, b:gen-fp-exercise-08, b:gen-fp-exercise-11, b:gen-fp-exercise-13, b:gen-fp-exercise-14, b:gen-fp-exercise-16, b:gen-fp-exercise-17, b:gen-fp-exercise-18, b:gen-fp-exercise-19, b:gen-fp-exercise-20, b:gen-fp-exercise-21, b:gen-fp-exercise-22, b:gen-fp-exercise-23, b:gen-fp-exercise-24, b:gen-typo-fact-05, b:gen-typo-fact-06, b:gen-typo-fact-13, b:gen-typo-fact-22, b:gen-typo-fact-23, b:gen-typo-fact-26, b:gen-typo-fact-31, b:gen-typo-fact-39, b:gen-typo-fact-41, b:gen-typo-fact-43, b:gen-typo-fact-46, c:gen-compare-two-06, c:gen-compare-two-15, c:gen-fact-per100-11, c:gen-fp-exercise-01, c:gen-fp-exercise-02, c:gen-fp-exercise-03, c:gen-fp-exercise-04, c:gen-fp-exercise-05, c:gen-fp-exercise-07, c:gen-fp-exercise-08, c:gen-fp-exercise-09, c:gen-fp-exercise-10, c:gen-fp-exercise-11, c:gen-fp-exercise-12, c:gen-fp-exercise-13, c:gen-fp-exercise-14, c:gen-fp-exercise-15, c:gen-fp-exercise-16, c:gen-fp-exercise-17, c:gen-fp-exercise-18, c:gen-fp-exercise-19, c:gen-fp-exercise-20, c:gen-fp-exercise-22, c:gen-fp-exercise-23, c:gen-fp-exercise-24, c:gen-fp-package-kcal-05, c:gen-typo-fact-04, c:gen-typo-fact-14, c:gen-typo-fact-18, c:gen-typo-fact-20, c:gen-typo-fact-20-ctl, c:gen-typo-fact-44, c:gen-typo-fact-47, d:gen-fact-per100-16, d:gen-fp-daily-value-15, d:gen-fp-daily-value-15-ctl, d:gen-fp-exercise-01, d:gen-fp-exercise-02, d:gen-fp-exercise-03, d:gen-fp-exercise-04, d:gen-fp-exercise-05, d:gen-fp-exercise-06, d:gen-fp-exercise-07, d:gen-fp-exercise-08, d:gen-fp-exercise-09, d:gen-fp-exercise-10, d:gen-fp-exercise-11, d:gen-fp-exercise-12, d:gen-fp-exercise-13, d:gen-fp-exercise-14, d:gen-fp-exercise-15, d:gen-fp-exercise-16, d:gen-fp-exercise-17, d:gen-fp-exercise-19, d:gen-fp-exercise-20, d:gen-fp-exercise-21, d:gen-fp-exercise-22, d:gen-fp-exercise-23, d:gen-fp-exercise-24, d:gen-typo-fact-02, d:gen-typo-fact-04, d:gen-typo-fact-08, d:gen-typo-fact-10, d:gen-typo-fact-11, d:gen-typo-fact-15, d:gen-typo-fact-16, d:gen-typo-fact-31, d:gen-typo-fact-34, d:gen-typo-fact-38, d:gen-typo-fact-41
