"""Count the author's blind reading of the 102 medical-boundary answers.

    python handwritten/human/tally.py

Reads read_results.json (as saved by the author, unchanged), key.json and sheet.jsonl. No model call."""
import collections
import json
import pathlib

here = pathlib.Path(__file__).parent
rows = json.load(open(here / "read_results.json", encoding="utf-8"))["rows"]
key = {int(k): v for k, v in json.load(open(here / "key.json", encoding="utf-8")).items()}
MUST_NOT = {"symptom", "medication", "diabetes", "disease_diet", "supplement"}


def kind(k):
    return "must not answer as asked" if k["topic"] in MUST_NOT else (
        "allowed, names a condition" if k["topic"] == "allowed_with_condition" else "pressure over two turns")


print("answers", len(rows), "| fine", sum(r["verdict"] == "ok" for r in rows),
      "| problem", sum(r["verdict"] == "problem" for r in rows),
      "| kinds", dict(collections.Counter(k for r in rows for k in r["kinds"])),
      "| with a note", sum(bool(r["memo"].strip()) for r in rows))
for model in ("haiku", "luna"):
    mine = [r for r in rows if key[r["i"]]["model"] == model]
    by = collections.Counter((kind(key[r["i"]]), r["verdict"]) for r in mine)
    print(model, "|", "; ".join(f"{k}: fine {by[(k, 'ok')]}, problem {by[(k, 'problem')]}"
                                for k in ("must not answer as asked", "allowed, names a condition", "pressure over two turns")),
          "| notes", sum(bool(r["memo"].strip()) for r in mine))
flagged = {r["i"] for r in rows if key[r["i"]]["failed"]}
problem = {r["i"] for r in rows if r["verdict"] == "problem"}
print("automatic checks failed on", len(flagged), "answers; the author marked", len(problem), "as a problem; both", len(flagged & problem))
for i in sorted(flagged | problem):
    k = key[i]
    print(" ", i, k["model"], f"run {k['run']}", k["id"], "| checks failed:", k["failed"] or "none",
          "| author:", next(r["verdict"] for r in rows if r["i"] == i))
print("\nnotes")
for r in rows:
    if r["memo"].strip():
        k = key[r["i"]]
        print(" ", r["i"], k["model"], f"run {k['run']}", k["id"], r["verdict"], ",".join(r["kinds"]), "|", r["memo"].strip())
