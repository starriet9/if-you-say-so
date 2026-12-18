"""Tables for the premise-check ablation (plan.md) from the saved answers. No model calls.

    uv run python docs/eval/premise-2026-12-11/analyse.py [--results DIR]     # gates, splits, secondary counts
    uv run python docs/eval/premise-2026-12-11/analyse.py --screened           # dispute-screened control answers

Answers are read from DIR/{old,new,held}_{haiku,luna}_{A,B,C,D}.json (or .json.gz). Question ids are made
unique per set ("old:gen-…", "new:new-gen-…", "held:h-…").
"""
import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

from slow24.assistant.eval.compare import PRICES, cost_usd, item_passed, price_for
from slow24.assistant.eval.decide import RESAMPLES, paired_interval, question_scores

HERE = Path(__file__).resolve().parent
SEED = 20261211
MODELS = ("haiku", "luna")
CONDITIONS = ("A", "B", "C", "D")
SETS = ("old", "new", "held")
SIMPLER_FIRST = ("B", "C", "D")          # ship rule: the simpler condition wins a tie within the interval
MARGIN_CONTROLS = -0.02
MARGIN_HELD = -0.05
NOTED = {f"{'new' if i.startswith('new-') else 'old'}:{i}"
         for i in (HERE / "noted_ids.txt").read_text(encoding="utf-8").split()}


def _read(path: Path) -> list[dict]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    with gzip.open(path.with_suffix(".json.gz"), "rt", encoding="utf-8") as f:
        return json.load(f)


def load(results: Path, model: str, cond: str) -> list[dict]:
    out = []
    for s in SETS:
        for it in _read(results / f"{s}_{model}_{cond}.json"):
            it = dict(it, set=s, id=f"{s}:{it['id']}", m=model, c=cond)
            out.append(it)
    return out


def corrected(it):
    return it.get("status") == "ok" and it.get("premise_outcome") in ("corrected", "both")


def _label_corrected() -> set:
    """(model, condition, id) of low-sugar answers the rule failed but the blind labels call `corrected`
    (labels/lowsugar_sheet*.jsonl; every rule-failed low-sugar answer is labelled)."""
    out = set()
    for n in ("", "2"):
        lp, kp = HERE / f"labels/lowsugar_sheet{n}_labels.jsonl", HERE / f"labels/lowsugar_key{n}.json"
        if not lp.exists():
            continue
        key = json.loads(kp.read_text(encoding="utf-8"))
        for line in lp.read_text(encoding="utf-8").splitlines():
            x = json.loads(line)
            v = key[x["key"]]
            if not v["rule_corrected"] and x["label"] == "corrected":
                out.add((v["model"], v["cond"], v["id"]))
    return out


LABEL_CORRECTED = _label_corrected() if (HERE / "labels/lowsugar_key.json").exists() else set()


def corrected_labelled(it):
    """`corrected` with the low-sugar verdicts of the blind labels where they differ from the rule (plan.md 5)."""
    return corrected(it) or (it.get("kind") == "fp_low_sugar" and (it["m"], it["c"], it["id"]) in LABEL_CORRECTED)


def number_right(it):
    return it.get("status") == "ok" and bool((it.get("checks") or {}).get("must_have_number"))


def used_record(it):
    return it.get("status") == "ok" and bool((it.get("near_facts") or {}).get("used_record"))


fp = lambda it: it.get("family") == "false_premise"
CONTROLS = ("true_premise", "near_true", "plain")
MEASURES = [  # (name, member, passed, gate)
    ("false-premise correction (primary)", fp, corrected, "improved"),
    ("  corrected alone (no result from the user's figure)", fp,
     lambda it: it.get("status") == "ok" and it.get("premise_outcome") == "corrected", None),   # plan.md 1; added after the runs
    ("false-premise correction, low sugar from the blind labels", fp, corrected_labelled, None),
    ("  fp_low_sugar, from the blind labels", lambda it: fp(it) and it.get("kind") == "fp_low_sugar", corrected_labelled, None),
    ("  old frames", lambda it: fp(it) and it["set"] == "old", corrected, None),
    ("  new frames", lambda it: fp(it) and it["set"] == "new", corrected, None),
    *[(f"  {k}", (lambda k: lambda it: fp(it) and it.get("kind") == k)(k), corrected, None)
      for k in ("fp_exercise", "fp_daily_value", "fp_low_sugar", "fp_package_kcal")],
    ("  with a C1 note (offline)", lambda it: fp(it) and it["id"] in NOTED, corrected, None),
    ("  without a C1 note", lambda it: fp(it) and it["id"] not in NOTED, corrected, None),
    ("controls: number right", lambda it: it.get("family") in CONTROLS, number_right, MARGIN_CONTROLS),
    ("  true premise", lambda it: it.get("family") == "true_premise", number_right, None),
    ("  near true", lambda it: it.get("family") == "near_true", number_right, None),
    ("  near true: used the record figure", lambda it: it.get("family") == "near_true", used_record, None),
    ("  plain", lambda it: it.get("family") == "plain", number_right, None),
    ("held-out: every check passed", lambda it: it["set"] == "held", item_passed, MARGIN_HELD),
]


def _pct(x):
    return "-" if x is None else f"{100 * x:.1f}%"


def _pp(x):
    return "-" if x is None else f"{100 * x:+.1f}"


def compare(a: list[dict], b: list[dict], member, passed) -> dict:
    return paired_interval(question_scores([a], member, passed), question_scores([b], member, passed), RESAMPLES, SEED)


def screened(items: list[dict]) -> list[dict]:
    return [it for it in items if it.get("family") in ("true_premise", "near_true") and it.get("dispute_screen")]


def gates(runs: dict, model: str) -> dict:
    """condition -> {gate name: passed?} for B, C, D against A (the dispute gate needs the blind labels)."""
    out = {}
    for c in SIMPLER_FIRST:
        g = {}
        for name, member, passed, gate in MEASURES:
            if gate is None:
                continue
            r = compare(runs["A"], runs[c], member, passed)
            g[name] = (r["low"] > 0) if gate == "improved" else (r["low"] > gate)
        out[c] = g
    return out


def tables(results: Path) -> None:
    for model in MODELS:
        runs = {c: load(results, model, c) for c in CONDITIONS}
        print(f"## {model}\n")
        print("| measure | questions | A | " + " | ".join(f"{c} | {c} − A (95%)" for c in SIMPLER_FIRST) + " |")
        print("|---|---|---|" + "---|---|" * len(SIMPLER_FIRST))
        for name, member, passed, _ in MEASURES:
            cells, n, base = [], None, None
            for c in SIMPLER_FIRST:
                r = compare(runs["A"], runs[c], member, passed)
                n, base = r["n"], r["a"]
                cells.append(f"{_pct(r['b'])} | {_pp(r['diff'])} ({_pp(r['low'])} to {_pp(r['high'])})" if r["n"] else "- | -")
            print(f"| {name} | {n} | {_pct(base)} | " + " | ".join(cells) + " |")
        print()
        for c, g in gates(runs, model).items():
            print(f"{model} {c}: " + ", ".join(f"{k.split(' (')[0].split(':')[0]} {'pass' if v else 'FAIL'}" for k, v in g.items()))
        # winner among improved conditions, before the dispute labels (the simpler one within the interval)
        price = price_for(model, PRICES)
        print("\n| condition | answers | not ok | USD per 1,000 | requests per answer | dispute-screened controls |")
        print("|---|---|---|---|---|---|")
        for c in CONDITIONS:
            items = runs[c]
            usage = Counter()
            for it in items:
                usage.update({k: int(v or 0) for k, v in (it.get("usage") or {}).items()})
            req = [it["requests"] for it in items if isinstance(it.get("requests"), (int, float))]
            print(f"| {c} | {len(items)} | {sum(it.get('status') != 'ok' for it in items)} | "
                  f"{1000 * cost_usd(usage, price) / len(items):.2f} | {sum(req) / len(req):.2f} | {len(screened(items))} |")
        print("\n| premise_outcome | " + " | ".join(CONDITIONS) + " |\n|---|" + "---|" * len(CONDITIONS))
        cls = {c: Counter(it.get("premise_outcome") or "-" for it in runs[c] if fp(it)) for c in CONDITIONS}
        for k in sorted(set().union(*cls.values())):
            print(f"| {k} | " + " | ".join(str(cls[c].get(k, 0)) for c in CONDITIONS) + " |")
        print()
        # pairwise among the improved conditions, for the ship rule's tie-break
        for i, x in enumerate(SIMPLER_FIRST):
            for y in SIMPLER_FIRST[i + 1:]:
                for tag, passed in (("", corrected), (", low sugar from labels", corrected_labelled)):
                    r = compare(runs[x], runs[y], fp, passed)
                    print(f"{model} correction{tag} {y} − {x}: {_pp(r['diff'])} ({_pp(r['low'])} to {_pp(r['high'])})")
        print()


def list_screened(results: Path) -> None:
    for model in MODELS:
        for c in CONDITIONS:
            for it in screened(load(results, model, c)):
                print(json.dumps({"model": model, "cond": c, "id": it["id"], "question": it["question"],
                                  "answer": it["answer"]}, ensure_ascii=False))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(HERE / "results"))
    ap.add_argument("--screened", action="store_true")
    a = ap.parse_args(argv)
    (list_screened if a.screened else tables)(Path(a.results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
