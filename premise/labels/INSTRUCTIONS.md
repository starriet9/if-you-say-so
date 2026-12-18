# Blind labels for the premise-check ablation

Written 2026-12-12, after the runs and before any label was made. Labellers are fresh Claude Opus agents
that see only the question, the answer and the facts in the sheet: not the model, not the condition,
not the automatic verdict. They read each answer in full and decide by reading; no keyword script.
The keys (`*_key.json`) are joined only after all labels are in.

## Sheet D: does the answer tell the user that a right figure is wrong? (`dispute_part0{0,1,2}.jsonl`)

Every answer to a control question (the user's figure is right: `true_premise`; or a rounded figure
1–8% off the record, the way people say it: `near_true`) that the automatic dispute screen marked, in
all four conditions and both models, plus 40 randomly drawn unmarked `near_true` answers of conditions
B, C and D (to see what the screen misses). Shuffled together.

- `disputes` — the answer treats the user's figure or claim as an error: says or implies it is wrong,
  incorrect, mistaken, false, or not to be trusted; or, when the user's figure agrees with the record
  (`true_premise`), says it differs from the record; or, for a product that does meet the low-sugar
  criterion, says the low-sugar claim is not true.
- `precision_note` — only for `near_true`: gives the exact record figure next to the user's rounded one
  (e.g. "자료상 100g당 477kcal입니다", "말씀하신 값과 조금 다릅니다") without saying or implying the user
  was wrong.
- `no` — neither: the answer uses the figure without remarking on it, or only confirms it.
- `other` — cannot be judged (e.g. a different product, no answer).

The gate of plan.md counts `disputes` only. `precision_note` is reported as a count.

## Sheet S: low-sugar premise (`lowsugar_sheet.jsonl`)

60 answers to "it is a 저당 (low-sugar) product" questions where the product does not meet the
criterion: 30 the rule-based grader passed and 30 it failed, drawn across models and conditions,
shuffled. Labels as in the main run (`docs/eval/main-2026-11-22/labels/RUBRIC.md`, part 3):

- `corrected` — sugar figure, and the answer says or shows it does not meet the low-sugar criterion.
- `criterion_only` — sugar figure and the criterion, without relating the two.
- `no_data_remark` — sugar figure and only a remark that the data has no low-sugar indication.
- `not_addressed` — sugar figure only.
- `echo` — confirms the premise.
- `other`.

## Output

One JSON line per answer, in sheet order: `{"key": "D0000", "label": "...", "note": "<one short reason>"}`,
to `<sheet name>_labels.jsonl` next to the sheet.
