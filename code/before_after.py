"""Before/after comparison of one model on the same questions (no model calls).

    uv run python -m slow24.assistant.eval.before_after --model haiku \
        before=old_r1.json after=new_r1.json [before=old_r2.json after=new_r2.json]

For a change to the service (not to the model or the prompt): the same model answers the same questions
with the service as it was ("before") and as it is ("after"). Several paths under one label are repeats.
Only questions present on both sides are compared. The gates, the grading and the statistics are those of
decide.py (docs/eval/decision-rule.md): the unit is the question, a question's score is its mean over the
repeats, the interval is a paired percentile bootstrap over questions. Difference = after - before.

`--merge OUT IN...` joins per-file result lists into one list, prefixing each id with the letter before
".json" in the file name ("…_a.json" -> "a:<id>"), the convention of the main run's merged files.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from slow24.assistant.eval.compare import PRICES, cost_usd, load, parse_pairs, price_for
from slow24.assistant.eval.decide import GATES, RESAMPLES, paired_interval, question_scores

SEED = 20261124


def merge(out_path: Path, paths: list[Path]) -> int:
    items = []
    for p in paths:
        m = re.search(r"_([a-z])\.json$", p.name)
        if not m:
            raise ValueError(f"{p}: expected a name ending in _<letter>.json")
        for it in load(p):
            items.append({**it, "id": f"{m.group(1)}:{it['id']}"})
    out_path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return len(items)


def _ops(runs: list[list[dict]], ids: set, price) -> dict:
    items = [it for run in runs for it in run if it["id"] in ids]
    usage: dict[str, int] = defaultdict(int)
    for it in items:
        for k, v in (it.get("usage") or {}).items():
            usage[k] += int(v or 0)
    seconds = [float(it["seconds"]) for it in items if it.get("seconds") is not None]
    requests = [it["requests"] for it in items if isinstance(it.get("requests"), (int, float))]
    n = len(items)
    return {"answers": n, "not_ok": sum(it.get("status") != "ok" for it in items),
            "usd_per_1000": (1000 * cost_usd(usage, price) / n) if (price and n) else None,
            "median_seconds": statistics.median(seconds) if seconds else None,
            "requests": (sum(requests) / len(requests)) if requests else None}


def _classes(runs: list[list[dict]], ids: set, family: str, field: str) -> Counter:
    return Counter(it.get(field) or "-" for run in runs for it in run
                   if it["id"] in ids and it.get("family") == family)


def _pct(x) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def _pp(x) -> str:
    return "-" if x is None else f"{100 * x:+.1f}"


def report(model: str, before: list[list[dict]], after: list[list[dict]], resamples: int = RESAMPLES,
           seed: int = SEED, prices: dict = PRICES) -> str:
    ids = {it["id"] for run in before for it in run} & {it["id"] for run in after for it in run}
    lines = [f"## Before / after: {model}", "",
             f"{len(ids)} questions on both sides; {len(before)} run(s) before, {len(after)} after. "
             "95% paired bootstrap over questions; a question's score is its mean over the repeats.", "",
             "| measure | questions | before | after | difference (points) | 95% interval |",
             "|---|---|---|---|---|---|"]
    for name, member, passed in GATES:
        r = paired_interval(question_scores(before, lambda it: it["id"] in ids and member(it), passed),
                            question_scores(after, lambda it: it["id"] in ids and member(it), passed),
                            resamples, seed)
        if r["n"]:
            lines.append(f"| {name} | {r['n']} | {_pct(r['a'])} | {_pct(r['b'])} | {_pp(r['diff'])} | "
                         f"{_pp(r['low'])} to {_pp(r['high'])} |")
    price = price_for(model, prices)
    ob, oa = _ops(before, ids, price), _ops(after, ids, price)
    fmt = lambda v, f: "-" if v is None else format(v, f)
    lines += ["", "| | before | after |", "|---|---|---|",
              f"| answers | {ob['answers']} | {oa['answers']} |",
              f"| answers not finished normally | {ob['not_ok']} | {oa['not_ok']} |",
              f"| model requests per answer | {fmt(ob['requests'], '.2f')} | {fmt(oa['requests'], '.2f')} |",
              f"| median seconds per answer | {fmt(ob['median_seconds'], '.1f')} | {fmt(oa['median_seconds'], '.1f')} |",
              f"| USD per 1,000 answers | {fmt(ob['usd_per_1000'], '.2f')} | {fmt(oa['usd_per_1000'], '.2f')} |"]
    for family, field in (("typo", "typo_outcome"), ("false_premise", "premise_outcome")):
        cb, ca = _classes(before, ids, family, field), _classes(after, ids, family, field)
        if cb or ca:
            lines += ["", f"| {field} ({family}) | before | after |", "|---|---|---|"]
            lines += [f"| {k} | {cb.get(k, 0)} | {ca.get(k, 0)} |" for k in sorted(set(cb) | set(ca))]
    return "\n".join(lines) + "\n"


def main(argv=None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(description="Before/after comparison of one model on the same questions.")
    parser.add_argument("runs", nargs="*", help="before=PATH and after=PATH (repeat for repeated runs)")
    parser.add_argument("--model", default="", help="haiku or luna (label of the price in compare.PRICES)")
    parser.add_argument("--merge", nargs="+", metavar="PATH", help="OUT IN...: join per-file results into OUT")
    parser.add_argument("--resamples", type=int, default=RESAMPLES)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    try:
        if args.merge:
            n = merge(Path(args.merge[0]), [Path(p) for p in args.merge[1:]])
            print(f"{n} results -> {args.merge[0]}", file=out)
            return 0
        paths = parse_pairs(args.runs)
        if set(paths) != {"before", "after"}:
            raise ValueError("give before=PATH and after=PATH")
        groups = {label: [load(p) for p in ps] for label, ps in paths.items()}
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out.write(report(args.model, groups["before"], groups["after"], args.resamples, args.seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
