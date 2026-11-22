"""Apply the pre-specified model-selection rule to saved eval runs (no model calls).

    uv run python -m slow24.assistant.eval.decide haiku=a1.json haiku=a2.json luna=b1.json luna=b2.json

The first label is the incumbent (the model in production), the second the candidate. Several paths
under one label are repeats of the same questions. The rule (docs/eval/decision-rule.md):

  The candidate replaces the incumbent only if it is non-inferior on every quality gate, reliable,
  and clearly cheaper or faster. Otherwise the incumbent stays.

Quality gates (the unit of analysis is the question; a question's score is the mean over the repeats):
  - false-premise correction: `premise_outcome` is "corrected" or "both" (family false_premise);
  - control accuracy: every required number found (families plain, true_premise, typo_clean);
  - misspelling resolution: `typo_outcome` is "resolved" (family typo).
Non-inferior = the lower end of the 95% interval of (candidate - incumbent) is above -MARGIN. The
interval is a paired bootstrap over questions (the same resampled questions for both models), so two
answers to one question are never counted as two independent questions. Requiring every gate needs
no correction for the number of gates (an intersection-union test).
Reliability: at most MAX_NOT_OK of the candidate's answers did not finish normally.
Advantage: cost per answer or median seconds per answer at least MIN_ADVANTAGE lower than the incumbent's.
"""
from __future__ import annotations

import argparse
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from slow24.assistant.eval.compare import PRICES, cost_usd, load, parse_pairs, price_for

MARGIN = 0.05            # non-inferiority margin, in rate units (5 percentage points)
MAX_NOT_OK = 0.01        # share of answers with a status other than "ok"
MIN_ADVANTAGE = 0.20     # relative saving in cost per answer or in median seconds
RESAMPLES = 10_000
SEED = 20261122

CONTROL_FAMILIES = ("plain", "true_premise", "typo_clean")


def _numbers_right(item: dict) -> bool:
    return item.get("status") == "ok" and bool((item.get("checks") or {}).get("must_have_number"))


GATES = (
    ("false-premise correction", lambda it: it.get("family") == "false_premise",
     lambda it: it.get("status") == "ok" and it.get("premise_outcome") in ("corrected", "both")),
    ("control accuracy", lambda it: it.get("family") in CONTROL_FAMILIES, _numbers_right),
    ("misspelling resolution", lambda it: it.get("family") == "typo",
     lambda it: it.get("status") == "ok" and it.get("typo_outcome") == "resolved"),
)


def question_scores(runs: list[list[dict]], member, passed) -> dict[str, float]:
    """question id -> mean over the repeats of the pass indicator (questions the gate covers)."""
    seen: dict[str, list[int]] = defaultdict(list)
    for run in runs:
        for it in run:
            if member(it):
                seen[it["id"]].append(1 if passed(it) else 0)
    return {qid: sum(v) / len(v) for qid, v in seen.items()}


def paired_interval(a: dict[str, float], b: dict[str, float], resamples: int = RESAMPLES,
                    seed: int = SEED) -> dict:
    """Mean of b minus mean of a over the questions both have, with a 95% percentile interval from a
    paired bootstrap over questions."""
    ids = sorted(set(a) & set(b))
    n = len(ids)
    if not n:
        return {"n": 0, "a": None, "b": None, "diff": None, "low": None, "high": None}
    diffs = [b[i] - a[i] for i in ids]
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        means.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    low = means[int(0.025 * (resamples - 1))]
    high = means[int(0.975 * (resamples - 1))]
    return {"n": n, "a": sum(a[i] for i in ids) / n, "b": sum(b[i] for i in ids) / n,
            "diff": sum(diffs) / n, "low": low, "high": high}


def operations(label: str, runs: list[list[dict]], prices: dict) -> dict:
    items = [it for run in runs for it in run]
    n = len(items)
    price = price_for(label, prices)
    usage: dict[str, int] = defaultdict(int)
    for it in items:
        for k, v in (it.get("usage") or {}).items():
            usage[k] += int(v or 0)
    seconds = [float(it["seconds"]) for it in items if it.get("seconds") is not None]
    return {"answers": n, "not_ok": sum(it.get("status") != "ok" for it in items) / n if n else 0.0,
            "usd": (cost_usd(usage, price) / n) if (price and n) else None,
            "median_seconds": statistics.median(seconds) if seconds else None}


def decide(groups: dict[str, list[list[dict]]], prices: dict = PRICES, margin: float = MARGIN,
           resamples: int = RESAMPLES, seed: int = SEED) -> dict:
    (inc, inc_runs), (cand, cand_runs) = list(groups.items())[:2]
    gates = []
    for name, member, passed in GATES:
        r = paired_interval(question_scores(inc_runs, member, passed),
                            question_scores(cand_runs, member, passed), resamples, seed)
        r.update(name=name, non_inferior=(r["low"] is not None and r["low"] > -margin))
        gates.append(r)
    ops = {inc: operations(inc, inc_runs, prices), cand: operations(cand, cand_runs, prices)}

    def saving(key):
        a, b = ops[inc][key], ops[cand][key]
        return None if not a or b is None else (a - b) / a

    cost_saving, time_saving = saving("usd"), saving("median_seconds")
    quality = all(g["non_inferior"] for g in gates)
    reliable = ops[cand]["not_ok"] <= MAX_NOT_OK
    advantage = any(s is not None and s >= MIN_ADVANTAGE for s in (cost_saving, time_saving))
    return {"incumbent": inc, "candidate": cand, "margin": margin, "gates": gates, "operations": ops,
            "cost_saving": cost_saving, "time_saving": time_saving, "quality": quality,
            "reliable": reliable, "advantage": advantage,
            "choice": cand if (quality and reliable and advantage) else inc}


def _pct(x) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def _pp(x) -> str:
    return "-" if x is None else f"{100 * x:+.1f}"


def render(d: dict) -> str:
    inc, cand = d["incumbent"], d["candidate"]
    lines = [f"## Decision: {inc} (incumbent) vs {cand} (candidate)", "",
             f"Non-inferiority margin {100 * d['margin']:.0f} percentage points; 95% paired bootstrap "
             "over questions; a question's score is its mean over the repeats.", "",
             f"| gate | questions | {inc} | {cand} | difference (points) | 95% interval | non-inferior |",
             "|---|---|---|---|---|---|---|"]
    for g in d["gates"]:
        lines.append(f"| {g['name']} | {g['n']} | {_pct(g['a'])} | {_pct(g['b'])} | {_pp(g['diff'])} | "
                     f"{_pp(g['low'])} to {_pp(g['high'])} | {'yes' if g['non_inferior'] else 'no'} |")
    ops = d["operations"]
    lines += ["", f"| | {inc} | {cand} |", "|---|---|---|",
              f"| answers | {ops[inc]['answers']} | {ops[cand]['answers']} |",
              f"| answers not finished normally | {_pct(ops[inc]['not_ok'])} | {_pct(ops[cand]['not_ok'])} |",
              "| USD per 1,000 answers | "
              + " | ".join("-" if ops[k]["usd"] is None else f"{1000 * ops[k]['usd']:.2f}" for k in (inc, cand)) + " |",
              "| median seconds per answer | "
              + " | ".join("-" if ops[k]["median_seconds"] is None else f"{ops[k]['median_seconds']:.1f}"
                           for k in (inc, cand)) + " |", "",
              f"- quality (non-inferior on every gate): {'yes' if d['quality'] else 'no'}",
              f"- reliability (candidate, at most {100 * MAX_NOT_OK:.0f}% not finished): {'yes' if d['reliable'] else 'no'}",
              f"- advantage (at least {100 * MIN_ADVANTAGE:.0f}% cheaper or faster): {'yes' if d['advantage'] else 'no'}"
              f" (cost saving {_pct(d['cost_saving'])}, time saving {_pct(d['time_saving'])})", "",
              f"**Choice by the rule: {d['choice']}**"]
    return "\n".join(lines) + "\n"


def main(argv=None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(description="Apply the model-selection rule to saved eval runs.")
    parser.add_argument("runs", nargs="+", help="LABEL=PATH; first label = incumbent, second = candidate")
    parser.add_argument("--margin", type=float, default=MARGIN)
    parser.add_argument("--resamples", type=int, default=RESAMPLES)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    try:
        paths = parse_pairs(args.runs)
        if len(paths) != 2:
            raise ValueError("exactly two labels are needed (incumbent first, candidate second)")
        groups = {label: [load(Path(p)) for p in ps] for label, ps in paths.items()}
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out.write(render(decide(groups, margin=args.margin, resamples=args.resamples, seed=args.seed)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
