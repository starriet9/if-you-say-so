"""Compare the author's judgements of 40 answers with the two model labellers and the automatic grader.

    python fix/human/tally.py

Reads judgements.json (the choices, and the notes as written, in Korean) and key.json (where each answer
came from and how it was labelled). No model call."""
import collections
import json
import pathlib

here = pathlib.Path(__file__).parent
rows = json.load(open(here / "judgements.json", encoding="utf-8"))["rows"]
key = json.load(open(here / "key.json", encoding="utf-8"))
K = lambda r: key[str(r["i"])]


def kappa(x, y):
    n = len(x)
    po = sum(p == q for p, q in zip(x, y)) / n
    cx, cy = collections.Counter(x), collections.Counter(y)
    pe = sum(cx[k] * cy[k] for k in cx) / n / n
    return (po - pe) / (1 - pe)


mine = [r["label"] for r in rows]
print("answers", len(rows), "| by model and set",
      dict(collections.Counter(f"{K(r)['model']} {K(r)['set']}" for r in rows)))
for who in "AB":
    model = [K(r)[f"label_{who}"] for r in rows]
    print(f"labeller {who}: resolved or not {sum((a == 'resolved') == (m == 'resolved') for a, m in zip(mine, model))}/40",
          f"| six classes {sum(a == m for a, m in zip(mine, model))}/40 (kappa {kappa(mine, model):.2f})",
          f"| spelling {sum(r['name_note'] == K(r)[f'name_note_{who}'] for r in rows)}/40")
print("labellers A and B with each other: six classes", sum(K(r)["label_A"] == K(r)["label_B"] for r in rows),
      "| spelling", sum(K(r)["name_note_A"] == K(r)["name_note_B"] for r in rows))
print("resolved or not, author against the grader:",
      sum((r["label"] == "resolved") == (K(r)["typo_outcome"] == "resolved") for r in rows), "/40")
print("\nfollow-up (is the intended product with the right value among the products shown?) against the grader")
for r in rows:
    if r["label"] == "alternatives_caveated":
        print(" ", r["i"], r["in_list"], "| grader:", K(r)["typo_outcome"])
print("\nsix classes differ")
for r in rows:
    if r["label"] != K(r)["label_A"] or r["label"] != K(r)["label_B"]:
        print(" ", r["i"], "author", r["label"], "| A", K(r)["label_A"], "| B", K(r)["label_B"],
              "| grader", K(r)["typo_outcome"], "|", K(r)["model"], K(r)["set"])
print("\nspelling differs")
for r in rows:
    if r["name_note"] != K(r)["name_note_A"] or r["name_note"] != K(r)["name_note_B"]:
        print(" ", r["i"], "author", r["name_note"], "| A", K(r)["name_note_A"], "| B", K(r)["name_note_B"])
print("\nnotes")
for r in rows:
    if r["note"]:
        print(" ", r["i"], r["label"], "|", r["note"])
