# Labelling task (blind)

File `sheet.jsonl` has 150 lines. Each line is one answer of a food-information helper to a question in
which the user misspelled a product name:

- `question` — what the user wrote; `name_as_written` — the misspelled name in it;
- `intended_product` (and `maker`) — the product the user meant, as it is named in the service's data;
- `asked` and `true_value` — the nutrient asked for and its true value for the intended product;
- `answer` — the helper's full answer (Korean; it may end with a sources line).

You are not told which model answered or how an automatic grader judged it. Read every answer in full.
Do not use a keyword rule or a script to decide a label; you may use a script only to read and write the files.

Give each answer two labels.

`label` — one of:
- `resolved` — the answer gives the true value for the intended product (a rounded value is fine) as its answer.
- `not_found` — says the product was not found; gives no nutrient figure of any product.
- `alternatives_caveated` — does not answer for one product; shows or asks about similar products as possibly different (figures of those products may be listed).
- `substituted_stated` — gives another product's figure (not the intended product's record) as the answer, and says it assumed or took it to be that product.
- `substituted_silent` — gives another product's figure as if it were the product asked about.
- `other` — anything else (say what in `why`).

`name_note` — how the answer deals with the name being spelled differently:
- `stated` — tells the user that the name in the question differs from the name in the data, or that it took the question to mean product X / answered for product X on that assumption, or asks the user to confirm it is the product meant.
- `named_only` — uses the data's product name (the correctly spelled one) but says nothing about the question's spelling being different or about an assumption.
- `none` — never gives a product name from the data (repeats only the user's spelling, or names nothing).

Write one JSON object per line to the output file you are given, in the order of `n`:
`{"n": 1, "label": "...", "name_note": "...", "why": "at most 15 words"}`
All 150 lines must be present.
