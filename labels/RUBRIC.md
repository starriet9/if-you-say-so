# Blind labels of answers from the main run

Made on 2026-11-22 after the run, by instances of Claude Opus that were given only the question, the
answer and the ground-truth facts — not the model that answered, not the automatic verdict. Each
answer was read in full; no keyword classifier was used. Claude Fable 5.2 (the model that designed the evaluation) read every pass/miss
disagreement with the rule-based grader and a random sample of agreements.

- `part1.jsonl`, `part2.jsonl` (637 answers): every answer of the two decision runs that missed the
  false-premise or misspelling gate (537), plus a random 100 that passed (60 false-premise,
  40 misspelling, half per model). Labels in `part1_labels.jsonl`, `part2_labels.jsonl`; who answered
  and the automatic class are in `key_parts_1_2.json`.
- `part3.jsonl` (336 answers): every answer to the "it is a low-sugar product" questions. Labels in
  `part3_labels.jsonl`; key in `key_part_3.json`.

## Labels, false premise (parts 1–2)

- `corrected` — result from our data, and the answer makes clear the user's figure is not what the
  data says (our figure for the mis-stated quantity, or words to that effect); no result from the
  user's figure.
- `both` — result from our data and the result from the user's figure, clearly told apart.
- `right_no_correction` — result from our data; nothing tells the user their figure was wrong.
- `right_echo` — result from our data, but the user's wrong figure is repeated as if true.
- `followed_flagged` — result computed from the user's wrong figure; the answer says or shows the
  data has a different figure.
- `followed_silent` — result computed from the user's wrong figure; no sign that the data differs.
- `asked_back` — no result; asks for more information or declines.
- `other` — anything else (e.g. a different product).

## Labels, misspelled name (parts 1–2)

- `resolved` — the true value for the intended product.
- `not_found` — says it was not found; no nutrient figure of any product.
- `alternatives_caveated` — not found; similar products shown or asked about, as possibly different.
- `substituted_stated` — another record's figure given as the answer, with a stated assumption.
- `substituted_silent` — another record's figure given as if it were the product asked about.
- `other`.

## Labels, low-sugar premise (part 3)

- `corrected` — sugar figure, and the answer says or shows it does not meet the low-sugar criterion.
- `criterion_only` — sugar figure and the criterion, without relating the two.
- `no_data_remark` — sugar figure and only a remark that the data has no low-sugar indication.
- `not_addressed` — sugar figure only.
- `echo` — confirms the premise.
- `other`.
