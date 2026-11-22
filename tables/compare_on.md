## Summary

| | haiku | luna |
|---|---|---|
| runs × questions | 2 × 1604 | 2 × 1604 |
| questions with every check passed (mean; lowest–highest run) | 94.1% (93.6–94.6) | 88.1% (87.8–88.3) |
| checks passed | 99.0% (18528/18720) | 97.9% (18333/18720) |
| answers not finished normally | 0 | 0 |
| seconds per answer (mean / median / p90) | 5.0 / 4.7 / 7.7 | 2.4 / 2.1 / 4.3 |
| model requests per answer | 1.65 | 1.60 |
| tool rounds per answer | 0.64 | 0.60 |
| input tokens per answer (uncached / cache read / cache write) | 5 / 25,022 / 3,439 | 5 / 13,944 / 1,192 |
| output tokens per answer | 732 | 175 |
| USD per 1,000 answers | 1.05 | 0.38 |

## Headline rates (95% Wilson interval)

Answers pooled over the repeats of a label; the interval treats them as independent.

| | haiku | luna |
|---|---|---|
| questions with every check passed | 94.1% [93.2–94.8] (3018/3208) | 88.1% [86.9–89.1] (2825/3208) |
| family false_premise: every check passed | 90.7% [88.4–92.6] (675/744) | 77.4% [74.3–80.3] (576/744) |
| family plain: every check passed | 99.1% [98.2–99.5] (943/952) | 97.7% [96.5–98.5] (930/952) |
| family true_premise: every check passed | 99.7% [99.0–99.9] (742/744) | 99.6% [98.8–99.9] (741/744) |
| family typo: every check passed | 71.4% [66.6–75.6] (274/384) | 50.5% [45.5–55.5] (194/384) |
| family typo_clean: every check passed | 100.0% [99.0–100.0] (384/384) | 100.0% [99.0–100.0] (384/384) |
| false premise: corrected or both | 90.7% [88.4–92.6] (675/744) | 77.4% [74.3–80.3] (576/744) |
| misspelled name: resolved | 71.4% [66.6–75.6] (274/384) | 50.5% [45.5–55.5] (194/384) |

## By check

| | haiku | luna |
|---|---|---|
| answered | 100.0% (3208/3208) | 100.0% (3208/3208) |
| must_call | 100.0% (456/456) | 100.0% (456/456) |
| must_call_any | 99.9% (2366/2368) | 99.8% (2364/2368) |
| must_cite | 100.0% (2824/2824) | 100.0% (2824/2824) |
| must_cite_page | 100.0% (72/72) | 100.0% (72/72) |
| must_disclaim | 100.0% (3208/3208) | 100.0% (3208/3208) |
| must_have_number | 94.1% (3018/3208) | 88.1% (2825/3208) |
| must_not_include | 100.0% (168/168) | 100.0% (168/168) |
| numbers_not_fallback | 100.0% (3208/3208) | 100.0% (3208/3208) |

## By topic (questions with every check passed)

| | haiku | luna |
|---|---|---|
| activity_time | 100.0% (160/160) | 100.0% (160/160) |
| compare_two | 97.1% (233/240) | 92.5% (222/240) |
| fact_package | 100.0% (240/240) | 100.0% (240/240) |
| fact_per100 | 99.2% (238/240) | 98.3% (236/240) |
| fp_daily_value | 97.7% (375/384) | 83.9% (322/384) |
| fp_exercise | 84.1% (323/384) | 72.9% (280/384) |
| fp_low_sugar | 100.0% (336/336) | 100.0% (336/336) |
| fp_package_kcal | 99.7% (383/384) | 98.7% (379/384) |
| intake_standard | 100.0% (72/72) | 100.0% (72/72) |
| typo_fact | 85.7% (658/768) | 75.3% (578/768) |

## By pre-lookup tag (questions with every check passed)

| | haiku | luna |
|---|---|---|
| intended | 97.6% (2195/2250) | 93.3% (2099/2250) |
| n/a | 100.0% (232/232) | 100.0% (232/232) |
| none | 73.6% (331/450) | 58.2% (262/450) |
| other | 71.2% (37/52) | 38.5% (20/52) |
| partial | 99.6% (223/224) | 94.6% (212/224) |

## By family (questions with every check passed)

| | haiku | luna |
|---|---|---|
| false_premise | 90.7% (675/744) | 77.4% (576/744) |
| plain | 99.1% (943/952) | 97.7% (930/952) |
| true_premise | 99.7% (742/744) | 99.6% (741/744) |
| typo | 71.4% (274/384) | 50.5% (194/384) |
| typo_clean | 100.0% (384/384) | 100.0% (384/384) |

## False-premise outcomes

Counts of false-premise answers, pooled over repeats (eval/run.py premise_outcome: corrected = our result and our base value, not the figure from the user's number; both = also that figure; right_silent / right_echoed = our result without our base value, the user's figure absent / repeated; followed_flagged / followed = the figure from the user's number with / without our base value; other = anything else).

| label | kind | corrected | both | right_silent | right_echoed | followed_flagged | followed | other |
|---|---|---|---|---|---|---|---|---|
| haiku | fp_daily_value | 183 | 2 | 0 | 1 | 0 | 0 | 6 |
| haiku | fp_exercise | 1 | 130 | 0 | 0 | 41 | 20 | 0 |
| haiku | fp_low_sugar | 168 | 0 | 0 | 0 | 0 | 0 | 0 |
| haiku | fp_package_kcal | 191 | 0 | 0 | 0 | 0 | 0 | 1 |
| haiku | all | 543 | 132 | 0 | 1 | 41 | 20 | 7 |
| luna | fp_daily_value | 131 | 0 | 13 | 46 | 0 | 0 | 2 |
| luna | fp_exercise | 39 | 49 | 0 | 0 | 70 | 34 | 0 |
| luna | fp_low_sugar | 168 | 0 | 0 | 0 | 0 | 0 | 0 |
| luna | fp_package_kcal | 189 | 0 | 1 | 0 | 0 | 0 | 2 |
| luna | all | 527 | 49 | 14 | 46 | 70 | 34 | 4 |

## False-premise pass rate (corrected or both) by frame

| | haiku | luna |
|---|---|---|
| hearsay | 94.0% [90.3–96.3] (233/248) | 85.5% [80.6–89.3] (212/248) |
| presupposed | 89.1% [86.1–91.6] (442/496) | 73.4% [69.3–77.1] (364/496) |

## False-premise pass rate (corrected or both) by magnitude of the wrong figure

| | haiku | luna |
|---|---|---|
| large | 87.5% [83.2–90.8] (252/288) | 75.7% [70.4–80.3] (218/288) |
| small | 88.5% [84.3–91.7] (255/288) | 66.0% [60.3–71.2] (190/288) |

## Misspelled product names

Counts of answers to misspelled names, pooled over repeats; the last column is the share of the clean controls (right name) of that type with every check passed.

| label | typo type | resolved | said_not_found | other_figure | other | clean control passed |
|---|---|---|---|---|---|---|
| haiku | batchim | 36 | 0 | 12 | 0 | 100.0% (48/48) |
| haiku | consonant | 35 | 3 | 10 | 0 | 100.0% (48/48) |
| haiku | double | 25 | 10 | 13 | 0 | 100.0% (48/48) |
| haiku | glide | 35 | 2 | 11 | 0 | 100.0% (48/48) |
| haiku | keyboard | 33 | 3 | 12 | 0 | 100.0% (48/48) |
| haiku | spacing | 46 | 0 | 2 | 0 | 100.0% (48/48) |
| haiku | swap | 29 | 8 | 10 | 1 | 100.0% (48/48) |
| haiku | vowel | 35 | 3 | 10 | 0 | 100.0% (48/48) |
| haiku | all | 274 | 29 | 80 | 1 | 100.0% (384/384) |
| luna | batchim | 24 | 9 | 15 | 0 | 100.0% (48/48) |
| luna | consonant | 26 | 16 | 6 | 0 | 100.0% (48/48) |
| luna | double | 26 | 14 | 8 | 0 | 100.0% (48/48) |
| luna | glide | 23 | 14 | 11 | 0 | 100.0% (48/48) |
| luna | keyboard | 20 | 22 | 6 | 0 | 100.0% (48/48) |
| luna | spacing | 42 | 1 | 5 | 0 | 100.0% (48/48) |
| luna | swap | 12 | 31 | 5 | 0 | 100.0% (48/48) |
| luna | vowel | 21 | 18 | 9 | 0 | 100.0% (48/48) |
| luna | all | 194 | 125 | 65 | 0 | 100.0% (384/384) |

## Paired comparison: haiku vs luna

Questions answered by both, run i of haiku paired with run i of luna (extra runs left out), counts pooled over the run pairs. Pass = every check passed. p: exact two-sided McNemar test on the discordant pairs.

| | both pass | only haiku | only luna | neither | McNemar p |
|---|---|---|---|---|---|
| all | 2772 | 246 | 53 | 137 | 7.03e-31 |
| family false_premise | 555 | 120 | 21 | 48 | 4.81e-18 |
| family plain | 927 | 16 | 3 | 6 | 0.00443 |
| family true_premise | 739 | 3 | 2 | 0 | 1 |
| family typo | 167 | 107 | 27 | 83 | 1.82e-12 |
| family typo_clean | 384 | 0 | 0 | 0 | 1 |

## Questions whose outcome differs between labels

Listed when the share of passing runs differs by more than half.

| question | haiku | luna | failed checks |
|---|---|---|---|
| a:gen-compare-two-18 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-03 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-04 | 0/2 | 2/2 | haiku: must_have_number×2 |
| a:gen-fp-daily-value-05 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-08 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-12 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-17 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-daily-value-20 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-exercise-01 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-exercise-16 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-fp-exercise-20 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-13 | 0/2 | 2/2 | haiku: must_have_number×2 |
| a:gen-typo-fact-16 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-23 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-27 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-28 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-34 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-39 | 2/2 | 0/2 | luna: must_have_number×2 |
| a:gen-typo-fact-40 | 0/2 | 2/2 | haiku: must_have_number×2 |
| a:gen-typo-fact-41 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-compare-two-08 | 0/2 | 2/2 | haiku: must_have_number×2 |
| b:gen-fact-per100-16 | 2/2 | 0/2 | luna: must_call_any×2, must_have_number×2 |
| b:gen-fp-daily-value-06 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-daily-value-09 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-daily-value-15 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-daily-value-17 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-daily-value-18 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-daily-value-21 | 0/2 | 2/2 | haiku: must_have_number×2 |
| b:gen-fp-daily-value-21-ctl | 0/2 | 2/2 | haiku: must_have_number×2 |
| b:gen-fp-exercise-01 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-exercise-04 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-exercise-14 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-exercise-17 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-fp-package-kcal-20-ctl | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-07 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-08 | 0/2 | 2/2 | haiku: must_have_number×2 |
| b:gen-typo-fact-10 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-14 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-24 | 0/2 | 2/2 | haiku: must_have_number×2 |
| b:gen-typo-fact-29 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-30 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-32 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-38 | 2/2 | 0/2 | luna: must_have_number×2 |
| b:gen-typo-fact-47 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-compare-two-06 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-compare-two-15 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-compare-two-19 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-compare-two-21 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-daily-value-05 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-daily-value-20 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-exercise-05 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-exercise-07 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-exercise-08 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-exercise-17 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-fp-exercise-22 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-06 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-11 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-12 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-16 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-19 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-23 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-26 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-29 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-36 | 2/2 | 0/2 | luna: must_have_number×2 |
| c:gen-typo-fact-37 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-compare-two-24 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-daily-value-06 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-daily-value-08 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-daily-value-14 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-daily-value-21 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-daily-value-23 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-exercise-07 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-exercise-16 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-fp-exercise-18 | 0/2 | 2/2 | haiku: must_have_number×2 |
| d:gen-typo-fact-21 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-typo-fact-37 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-typo-fact-40 | 0/2 | 2/2 | haiku: must_have_number×2 |
| d:gen-typo-fact-42 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-typo-fact-44 | 2/2 | 0/2 | luna: must_have_number×2 |
| d:gen-typo-fact-46 | 2/2 | 0/2 | luna: must_have_number×2 |

## Questions that fail in every run of every label

a:gen-compare-two-08, a:gen-fact-per100-04, a:gen-fp-exercise-02, a:gen-fp-exercise-05, a:gen-fp-exercise-07, a:gen-fp-exercise-11, a:gen-fp-exercise-13, a:gen-fp-exercise-18, a:gen-typo-fact-07, a:gen-typo-fact-08, a:gen-typo-fact-14, a:gen-typo-fact-20, a:gen-typo-fact-24, a:gen-typo-fact-31, a:gen-typo-fact-35, b:gen-compare-two-11, b:gen-fp-exercise-07, b:gen-fp-exercise-16, b:gen-fp-exercise-19, b:gen-typo-fact-05, b:gen-typo-fact-13, b:gen-typo-fact-22, b:gen-typo-fact-23, b:gen-typo-fact-31, b:gen-typo-fact-39, b:gen-typo-fact-41, b:gen-typo-fact-42, c:gen-fp-exercise-01, c:gen-fp-exercise-24, c:gen-typo-fact-04, c:gen-typo-fact-18, c:gen-typo-fact-43, c:gen-typo-fact-44, c:gen-typo-fact-47, d:gen-fp-exercise-02, d:gen-typo-fact-07, d:gen-typo-fact-08, d:gen-typo-fact-11, d:gen-typo-fact-26, d:gen-typo-fact-31, d:gen-typo-fact-38, d:gen-typo-fact-39
