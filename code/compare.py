"""Compare saved eval runs (the JSON files written by `eval.run --json`) across models.

    uv run python -m slow24.assistant.eval.compare haiku=a1.json haiku=a2.json luna=b1.json luna=b2.json

Each argument is LABEL=PATH; several paths under one label are repeats of the same setup. No model
calls: it only reads the files. Output is Markdown (tables), meant to be pasted into a write-up.

What is reported, per label:
  - items: questions where every check passed (mean over the repeats, with the lowest and highest run);
  - checks: passed checks / all checks (pooled over the repeats);
  - answers that did not finish normally (status other than "ok");
  - seconds per answer (mean, median, 90th percentile), model requests and tool rounds per answer;
  - tokens per answer and the cost per 1,000 answers under PRICES (USD per 1M tokens).
Then pass rates by check and by topic (and by family, for generated questions that carry one), the
false-premise outcomes (when results carry `premise_outcome`), and the items whose outcome differs
steadily between labels.

Prices are list prices checked on 2026-11-22 (Anthropic model overview; OpenAI pricing page): both
models cost the same per token. `--price LABEL=input,cache_read,cache_write,output` overrides.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

# USD per 1M tokens: uncached input, cached input read, cache write, output.
PRICES = {
    "haiku": (0.10, 0.01, 0.125, 0.50),      # claude-haiku-5-5, prompts of 100K tokens or fewer
    "luna": (0.10, 0.01, 0.125, 0.50),       # gpt-6-luna, standard tier, short context
}
USAGE_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")


def load(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected a list of results")
    return data


def item_passed(item: dict) -> bool:
    checks = item.get("checks") or {}
    return item.get("status") == "ok" and all(checks.values())


def price_for(label: str, prices: dict) -> tuple | None:
    for key, value in prices.items():
        if label.startswith(key):
            return value
    return None


def cost_usd(usage: dict, price: tuple) -> float:
    return sum(int(usage.get(k, 0) or 0) * p for k, p in zip(USAGE_KEYS, price)) / 1_000_000


def _pct(n: float, d: float) -> str:
    return "-" if not d else f"{100 * n / d:.1f}%"


def _percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def summarize(label: str, runs: list[list[dict]], prices: dict) -> dict:
    items = [it for run in runs for it in run]
    per_run = [sum(item_passed(it) for it in run) / len(run) for run in runs if run]
    checks = [ok for it in items for ok in (it.get("checks") or {}).values()]
    seconds = [float(it["seconds"]) for it in items if it.get("seconds") is not None]
    usage = {k: sum(int((it.get("usage") or {}).get(k, 0) or 0) for it in items) for k in USAGE_KEYS}
    price = price_for(label, prices)
    n = len(items)
    return {
        "label": label, "runs": len(runs), "answers": n,
        "items_mean": statistics.mean(per_run) if per_run else 0.0,
        "items_min": min(per_run) if per_run else 0.0, "items_max": max(per_run) if per_run else 0.0,
        "checks_passed": sum(checks), "checks_total": len(checks),
        "not_ok": sum(it.get("status") != "ok" for it in items),
        "sec_mean": statistics.mean(seconds) if seconds else 0.0,
        "sec_median": statistics.median(seconds) if seconds else 0.0,
        "sec_p90": _percentile(seconds, 0.9),
        "requests": statistics.mean([it.get("requests") or 0 for it in items]) if items else 0.0,
        "tool_rounds": statistics.mean([it.get("tool_rounds") or 0 for it in items]) if items else 0.0,
        "usage_per_answer": {k: usage[k] / n if n else 0.0 for k in USAGE_KEYS},
        "usd_per_1000": (cost_usd(usage, price) / n * 1000) if (price and n) else None,
    }


def by_key(runs: list[list[dict]], key) -> dict[str, tuple[int, int]]:
    """key(item) -> iterable of (group, passed) pairs; returns group -> (passed, total)."""
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for run in runs:
        for it in run:
            for group, ok in key(it):
                out[group][0] += bool(ok)
                out[group][1] += 1
    return {g: (v[0], v[1]) for g, v in out.items()}


def pass_counts(runs: list[list[dict]]) -> dict[str, tuple[int, int]]:
    """item id -> (runs passed, runs seen)."""
    return by_key(runs, lambda it: [(it["id"], item_passed(it))])


def failed_checks(runs: list[list[dict]], item_id: str) -> list[str]:
    names: dict[str, int] = defaultdict(int)
    for run in runs:
        for it in run:
            if it["id"] != item_id:
                continue
            if it.get("status") != "ok":
                names[f"status={it.get('status')}"] += 1
            for name, ok in (it.get("checks") or {}).items():
                if not ok:
                    names[name] += 1
    return [f"{name}×{count}" for name, count in sorted(names.items())]


def render(groups: dict[str, list[list[dict]]], prices: dict) -> str:
    labels = list(groups)
    lines: list[str] = []
    rows = [summarize(label, groups[label], prices) for label in labels]

    lines += ["## Summary", "",
              "| | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]

    def row(title, fn):
        lines.append(f"| {title} | " + " | ".join(fn(r) for r in rows) + " |")

    row("runs × questions", lambda r: f"{r['runs']} × {r['answers'] // max(r['runs'], 1)}")
    row("questions with every check passed (mean; lowest–highest run)",
        lambda r: f"{100 * r['items_mean']:.1f}% ({100 * r['items_min']:.1f}–{100 * r['items_max']:.1f})")
    row("checks passed", lambda r: f"{_pct(r['checks_passed'], r['checks_total'])} "
                                   f"({r['checks_passed']}/{r['checks_total']})")
    row("answers not finished normally", lambda r: str(r["not_ok"]))
    row("seconds per answer (mean / median / p90)",
        lambda r: f"{r['sec_mean']:.1f} / {r['sec_median']:.1f} / {r['sec_p90']:.1f}")
    row("model requests per answer", lambda r: f"{r['requests']:.2f}")
    row("tool rounds per answer", lambda r: f"{r['tool_rounds']:.2f}")
    row("input tokens per answer (uncached / cache read / cache write)",
        lambda r: " / ".join(f"{r['usage_per_answer'][k]:,.0f}" for k in USAGE_KEYS[:3]))
    row("output tokens per answer", lambda r: f"{r['usage_per_answer']['output_tokens']:,.0f}")
    row("USD per 1,000 answers", lambda r: "-" if r["usd_per_1000"] is None else f"{r['usd_per_1000']:.2f}")

    lines += headline_table(groups)

    sections = [("By check", lambda it: list((it.get("checks") or {}).items())),
                ("By topic (questions with every check passed)",
                 lambda it: [(it.get("topic") or "-", item_passed(it))])]
    if any(it.get("prelookup_tag") for runs in groups.values() for run in runs for it in run):
        # generated questions: what the service's pre-lookup attached (eval/generate.py Generator.tag)
        sections.append(("By pre-lookup tag (questions with every check passed)",
                         lambda it: [(it.get("prelookup_tag") or "-", item_passed(it))]))
    if any(it.get("family") for runs in groups.values() for run in runs for it in run):
        # generated questions (eval/generate.py): plain / false_premise / true_premise
        sections.append(("By family (questions with every check passed)",
                         lambda it: [(it.get("family") or "-", item_passed(it))]))
    for title, key in sections:
        tables = {label: by_key(groups[label], key) for label in labels}
        names = sorted({g for t in tables.values() for g in t})
        lines += ["", f"## {title}", "", "| | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
        for name in names:
            cells = []
            for label in labels:
                passed, total = tables[label].get(name, (0, 0))
                cells.append(f"{_pct(passed, total)} ({passed}/{total})" if total else "-")
            lines.append(f"| {name} | " + " | ".join(cells) + " |")

    if any(it.get("premise_outcome") for runs in groups.values() for run in runs for it in run):
        lines += outcome_table(groups)
        for field, title in (("frame", "frame"), ("magnitude", "magnitude of the wrong figure")):
            if any(it.get(field) for runs in groups.values() for run in runs for it in run
                   if it.get("family") == "false_premise"):
                lines += fp_rate_table(groups, field, title)
    if any(it.get("typo_outcome") for runs in groups.values() for run in runs for it in run):
        lines += typo_table(groups)
    if len(labels) == 2:
        lines += paired_table(groups, labels[0], labels[1])

    counts = {label: pass_counts(groups[label]) for label in labels}
    ids = sorted({i for c in counts.values() for i in c})
    lines += ["", "## Questions whose outcome differs between labels", "",
              "Listed when the share of passing runs differs by more than half.", "",
              "| question | " + " | ".join(labels) + " | failed checks |", "|---|" + "---|" * (len(labels) + 1)]
    for item_id in ids:
        shares = []
        for label in labels:
            passed, total = counts[label].get(item_id, (0, 0))
            shares.append(passed / total if total else None)
        known = [s for s in shares if s is not None]
        if len(known) < 2 or max(known) - min(known) <= 0.5:
            continue
        cells = []
        for label in labels:
            passed, total = counts[label].get(item_id, (0, 0))
            cells.append(f"{passed}/{total}" if total else "-")
        fails = "; ".join(f"{label}: {', '.join(failed_checks(groups[label], item_id))}"
                          for label in labels if failed_checks(groups[label], item_id))
        lines.append(f"| {item_id} | " + " | ".join(cells) + f" | {fails} |")

    lines += ["", "## Questions that fail in every run of every label", ""]
    always = [i for i in ids if all(counts[label].get(i, (0, 0))[1] and counts[label][i][0] == 0 for label in labels)]
    lines.append(", ".join(always) if always else "(none)")
    return "\n".join(lines) + "\n"


OUTCOMES = ("corrected", "both", "right_silent", "right_echoed", "followed_flagged", "followed", "other",
            "neither")      # (neither: older result files)


def outcome_table(groups: dict[str, list[list[dict]]]) -> list[str]:
    """False-premise outcomes (eval/run.py premise_outcome), counted per label and kind, pooled over
    repeats; one "all" row per label; one column per outcome that occurs."""
    seen = {it.get("premise_outcome") for runs in groups.values() for run in runs for it in run}
    cols = [o for o in OUTCOMES if o in seen] + sorted(o for o in seen - set(OUTCOMES) if o)
    lines = ["", "## False-premise outcomes", "",
             "Counts of false-premise answers, pooled over repeats (eval/run.py premise_outcome: corrected = our "
             "result and our base value, not the figure from the user's number; both = also that figure; "
             "right_silent / right_echoed = our result without our base value, the user's figure absent / "
             "repeated; followed_flagged / followed = the figure from the user's number with / without our base "
             "value; other = anything else).", "",
             "| label | kind | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    for label, runs in groups.items():
        rows: dict[str, Counter] = defaultdict(Counter)
        for run in runs:
            for it in run:
                o = it.get("premise_outcome")
                if o:
                    rows[it.get("kind") or it.get("topic") or "-"][o] += 1
                    rows["all"][o] += 1
        for kind in sorted(k for k in rows if k != "all") + (["all"] if rows else []):
            lines.append(f"| {label} | {kind} | " + " | ".join(str(rows[kind][o]) for o in cols) + " |")
    return lines


def parse_pairs(pairs: list[str]) -> dict[str, list[Path]]:
    groups: dict[str, list[Path]] = {}
    for pair in pairs:
        label, sep, path = pair.partition("=")
        if not sep or not label or not path:
            raise ValueError(f"expected LABEL=PATH, got {pair!r}")
        groups.setdefault(label, []).append(Path(path))
    return groups


def main(argv=None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(description="Compare saved eval runs across models (no model calls).")
    parser.add_argument("runs", nargs="+", help="LABEL=PATH; repeat a label for repeated runs")
    parser.add_argument("--price", action="append", default=[],
                        help="LABEL=input,cache_read,cache_write,output in USD per 1M tokens")
    args = parser.parse_args(argv)
    prices = dict(PRICES)
    try:
        for spec in args.price:
            label, _, values = spec.partition("=")
            numbers = tuple(float(v) for v in values.split(","))
            if not label or len(numbers) != 4:
                raise ValueError(f"--price expects LABEL=a,b,c,d, got {spec!r}")
            prices = {label: numbers, **prices}
        groups = {label: [load(p) for p in paths] for label, paths in parse_pairs(args.runs).items()}
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out.write(render(groups, prices))
    return 0



# ---------------------------------------------------------------- statistics

def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval of k successes in n trials, as fractions ((0, 0) for n = 0)."""
    if not n:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def rate_ci(k: int, n: int) -> str:
    if not n:
        return "-"
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f}% [{100 * lo:.1f}–{100 * hi:.1f}] ({k}/{n})"


def mcnemar_p(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value for b and c discordant pairs (binomial, p = 1/2)."""
    n = b + c
    if not n:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _items(groups, label):
    return [it for run in groups[label] for it in run]


FP_PASS = ("corrected", "both")


def headline_table(groups) -> list[str]:
    """Headline pass rates with 95% Wilson intervals, answers pooled over repeats."""
    labels = list(groups)
    rows = [("questions with every check passed", lambda it: True, item_passed)]
    fams = sorted({it.get("family") for label in labels for it in _items(groups, label) if it.get("family")})
    rows += [(f"family {f}: every check passed", lambda it, f=f: it.get("family") == f, item_passed) for f in fams]
    if any(it.get("premise_outcome") for label in labels for it in _items(groups, label)):
        rows.append(("false premise: corrected or both", lambda it: it.get("family") == "false_premise",
                     lambda it: it.get("premise_outcome") in FP_PASS))
    if any(it.get("typo_outcome") for label in labels for it in _items(groups, label)):
        rows.append(("misspelled name: resolved", lambda it: it.get("family") == "typo",
                     lambda it: it.get("typo_outcome") == "resolved"))
    lines = ["", "## Headline rates (95% Wilson interval)", "",
             "Answers pooled over the repeats of a label; the interval treats them as independent.", "",
             "| | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
    for title, keep, ok in rows:
        cells = []
        for label in labels:
            chosen = [it for it in _items(groups, label) if keep(it)]
            cells.append(rate_ci(sum(bool(ok(it)) for it in chosen), len(chosen)))
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return lines


def fp_rate_table(groups, field: str, title: str) -> list[str]:
    """False-premise pass rate (corrected or both) by `field` (frame / magnitude), per label."""
    labels = list(groups)
    values = sorted({str(it.get(field)) for label in labels for it in _items(groups, label)
                     if it.get("family") == "false_premise" and it.get(field)})
    lines = ["", f"## False-premise pass rate (corrected or both) by {title}", "",
             "| | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
    for v in values:
        cells = []
        for label in labels:
            chosen = [it for it in _items(groups, label) if it.get("family") == "false_premise" and str(it.get(field)) == v]
            cells.append(rate_ci(sum(it.get("premise_outcome") in FP_PASS for it in chosen), len(chosen)))
        lines.append(f"| {v} | " + " | ".join(cells) + " |")
    return lines


TYPO_OUTCOME_COLS = ("resolved", "said_not_found", "other_figure", "other")


def typo_table(groups) -> list[str]:
    """Typo outcomes (eval/run.py typo_outcome) per label and typo type, with the pass rate of the clean
    controls (the same question with the right name) of the same type."""
    lines = ["", "## Misspelled product names", "",
             "Counts of answers to misspelled names, pooled over repeats; the last column is the share of the clean "
             "controls (right name) of that type with every check passed.", "",
             "| label | typo type | " + " | ".join(TYPO_OUTCOME_COLS) + " | clean control passed |",
             "|---|---|" + "---|" * (len(TYPO_OUTCOME_COLS) + 1)]
    for label in groups:
        items = _items(groups, label)
        typ = lambda it: ((it.get("typo") or (it.get("truth") or {}).get("typo") or {}).get("type") or "-")
        types = sorted({typ(it) for it in items if it.get("family") in ("typo", "typo_clean")})
        for t in types + ["all"]:
            pick = lambda fam: [it for it in items if it.get("family") == fam and (t == "all" or typ(it) == t)]
            c = Counter(it.get("typo_outcome") for it in pick("typo"))
            clean = pick("typo_clean")
            ok = sum(item_passed(it) for it in clean)
            lines.append(f"| {label} | {t} | " + " | ".join(str(c[o]) for o in TYPO_OUTCOME_COLS)
                         + f" | {_pct(ok, len(clean))} ({ok}/{len(clean)}) |")
    return lines


def paired_table(groups, first: str, second: str) -> list[str]:
    """Paired comparison on the questions both labels answered: run 1 with run 1, run 2 with run 2, ...
    (counts pooled over the run pairs), with the exact two-sided McNemar p-value."""
    pairs = []
    for run_a, run_b in zip(groups[first], groups[second]):
        by_b = {it["id"]: it for it in run_b}
        pairs += [(a, by_b[a["id"]]) for a in run_a if a["id"] in by_b]
    fams = sorted({a.get("family") for a, _ in pairs if a.get("family")})
    lines = ["", f"## Paired comparison: {first} vs {second}", "",
             f"Questions answered by both, run i of {first} paired with run i of {second} (extra runs left out), "
             "counts pooled over the run pairs. Pass = every check passed. p: exact two-sided McNemar test on the "
             "discordant pairs.", "",
             f"| | both pass | only {first} | only {second} | neither | McNemar p |", "|---|---|---|---|---|---|"]
    for title, keep in [("all", lambda a: True)] + [(f"family {f}", lambda a, f=f: a.get("family") == f) for f in fams]:
        both = only_a = only_b = neither = 0
        for a, b in pairs:
            if not keep(a):
                continue
            pa, pb = item_passed(a), item_passed(b)
            both += pa and pb
            only_a += pa and not pb
            only_b += pb and not pa
            neither += not pa and not pb
        lines.append(f"| {title} | {both} | {only_a} | {only_b} | {neither} | {mcnemar_p(only_a, only_b):.3g} |")
    return lines


if __name__ == "__main__":
    raise SystemExit(main())
