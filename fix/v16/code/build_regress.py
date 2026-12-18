"""Regression sample for the v1.6 measure (no model calls): from the main run's questions
(docs/eval/main-2026-11-22/main_a..d.jsonl), 100 false-premise questions with their 100 true-premise
controls, and 100 plain questions, none of them among the 444 re-run questions of 2026-11-24.
False premises are drawn evenly over their four kinds (25 each), plain ones in proportion to their kinds.
Ids get the file letter as a prefix ("a:gen-…"), the convention of the main run's merged results.

    uv run python docs/eval/v16-2026-12-10/build_regress.py --out docs/eval/v16-2026-12-10/regress.jsonl
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEED = 20261210


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rerun = {json.loads(l)["question"] for f in sorted(ROOT.glob("docs/eval/fix-2026-11-24/rerun_*.jsonl"))
             for l in open(f, encoding="utf-8") if l.strip()}
    qs = {}
    for f in sorted(ROOT.glob("docs/eval/main-2026-11-22/main_*.jsonl")):
        letter = f.stem[-1]
        for l in open(f, encoding="utf-8"):
            if l.strip():
                q = json.loads(l)
                q["id"] = f"{letter}:{q['id']}"
                if q.get("pair"):
                    q["pair"] = f"{letter}:{q['pair']}"
                qs[q["id"]] = q
    ok = lambda q: q["question"] not in rerun
    rng = random.Random(SEED)
    fp = defaultdict(list)
    for q in qs.values():
        if q["family"] == "false_premise" and ok(q) and q.get("pair") in qs and ok(qs[q["pair"]]):
            fp[q["kind"]].append(q)
    picked = []
    for kind in sorted(fp):
        for q in rng.sample(sorted(fp[kind], key=lambda x: x["id"]), 25):
            picked += [q, qs[q["pair"]]]
    plain = sorted((q for q in qs.values() if q["family"] == "plain" and ok(q)), key=lambda x: x["id"])
    picked += rng.sample(plain, 100)
    with open(a.out, "w", encoding="utf-8") as out:
        for q in picked:
            out.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(len(picked), "questions ->", a.out)


if __name__ == "__main__":
    main()
