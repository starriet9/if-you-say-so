"""Print saved eval results for reading answers against the grader's verdicts (no model calls).

    uv run python -m slow24.assistant.eval.show RESULTS.json [--only-failed] [--kind K] [--ids a,b]
    uv run python -m slow24.assistant.eval.show RESULTS.json --questions Q.jsonl   # older files: truth from Q

Per item: id, kind/family (and its pair), PASS/FAIL, the premise outcome and its four facts
(false-premise items), the pre-lookup tag (generated questions), the
question, the truth dict, every number target (found or not, the matched text in [brackets] with its
context, and how its unit was found; note targets as [note: found] / [note: absent]), the other
failed checks, the tools called (pre-lookup marked) and the full answer. RESULTS.json is a file
written by `eval.run --json`, with or without --replay. Items without a number report (files from
before numbers.py) are graded again from --questions when it is given.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from slow24.assistant.eval import numbers
from slow24.assistant.eval.run import (ANALYSIS_FIELDS, TAG_FIELD, TAG_RESULT_FIELD, load_questions, premise_facts,
                                      premise_outcome, typo_outcome)

NUMBER_CHECKS = ("must_have_number", "must_not_have_number")


def _fmt(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v)


def truth_line(truth: dict) -> str:
    parts = []
    for k, v in (truth or {}).items():
        if isinstance(v, dict):
            v = "{" + ", ".join(f"{a}={_fmt(b)}" for a, b in v.items()) + "}"
        parts.append(f"{k}={_fmt(v)}")
    return "; ".join(parts)


def number_lines(rep: list[dict]) -> list[str]:
    out = []
    for x in rep:
        value = f"{_fmt(x['value'])}{(' ' + x['unit']) if x.get('unit') else ''}"
        if x["check"] == "note_number":
            role = f" ({x['role']})" if x.get("role") else ""
            head = f"  [note: {'found' if x['found'] else 'absent'}] {value}{role} — {x.get('what') or ''}"
        else:
            must = x["check"] == "must_have_number"
            good = x["found"] if must else not x["found"]
            mark = "ok " if good else ("MISSING" if must else "FORBIDDEN FOUND")
            head = f"  [{mark}] {'must' if must else 'must-not'} {value} — {x.get('what') or ''}"
        if x["found"]:
            head += f"\n           matched {x['match']!r} ({x.get('how') or 'no unit'}): {x['context']}"
        out.append(head)
    return out


def render_item(it: dict) -> str:
    checks = it.get("checks") or {}
    failed = [k for k, ok in checks.items() if not ok]
    status = it.get("status")
    verdict = "PASS" if not failed and status in ("ok", None) else "FAIL"
    kind = it.get("kind") or it.get("topic") or "-"
    fam = it.get("family")
    head = f"== {it['id']}  [{kind}{(' / ' + fam) if fam else ''}]"
    if it.get("pair"):
        head += f"  pair {it['pair']}"
    head += f"  {verdict}" + (f" ({', '.join(failed)})" if failed else "")
    if status not in ("ok", None):
        head += f"  status={status}"
    if it.get("premise_outcome"):
        head += f"  premise={it['premise_outcome']}"
        facts = it.get("premise_facts") or {}
        if facts:
            head += " (" + " ".join(f"{k}={'-' if v is None else ('yes' if v else 'no')}" for k, v in facts.items()) + ")"
    if it.get(TAG_RESULT_FIELD):
        head += f"  pre-lookup={it[TAG_RESULT_FIELD]}"
    if it.get("typo_outcome"):
        head += f"  typo={it['typo_outcome']}"
    style = [f"{k}={it[k]}" for k in ("frame", "frame_variant", "magnitude") if it.get(k)]
    if style:
        head += "  " + " ".join(style)
    lines = [head, f"Q: {it.get('question') or ''}"]
    typo = it.get("typo") or (it.get("truth") or {}).get("typo")
    if typo:
        lines.append(f"typo: {typo.get('type')} '{typo.get('original')}' -> '{typo.get('written')}' "
                     f"(position {typo.get('position')}, search_direct {typo.get('search_direct')})")
    if it.get("truth"):
        lines.append(f"truth: {truth_line({k: v for k, v in it['truth'].items() if k != 'typo'})}")
    rep = it.get("number_report") or []
    if rep:
        lines.append("numbers:")
        lines += number_lines(rep)
    other = [k for k in failed if k not in NUMBER_CHECKS]
    if other:
        lines.append(f"other failed checks: {', '.join(other)}")
    tools = it.get("tools") or []
    pre = it.get("prelookup") or []
    lines.append("tools: " + (", ".join(tools) or "(none)") + (f"; pre-lookup: {', '.join(pre)}" if pre else ""))
    answer = it.get("answer")
    lines.append("answer:")
    lines += ["  | " + ln for ln in (answer or "(no answer saved)").split("\n")]
    return "\n".join(lines)


def enrich(items: list[dict], questions: list[dict]) -> None:
    """Fill truth/kind/family/pair and the number report from the questions for items that lack them."""
    by_id = {q["id"]: q for q in questions}
    for it in items:
        q = by_id.get(it["id"])
        if q is None:
            continue
        for k in ANALYSIS_FIELDS:
            if k in q and k not in it:
                it[k] = q[k]
        if isinstance(q.get(TAG_FIELD), str) and TAG_RESULT_FIELD not in it:
            it[TAG_RESULT_FIELD] = q[TAG_FIELD]
        if not it.get("question"):
            it["question"] = (q.get("turns") or [q.get("question")])[-1]
        if "number_report" not in it:
            rep = numbers.report(q, it.get("answer") or "")
            it["number_report"] = rep
            it.setdefault("checks", {}).update(numbers.verdicts(rep))
            if q.get("family") == "false_premise":
                it["premise_facts"] = premise_facts(q, rep, it.get("answer") or "")
                it["premise_outcome"] = premise_outcome(q, rep, it.get("answer") or "")
            if q.get("family") == "typo":
                it["typo_outcome"] = typo_outcome(q, rep, it.get("answer") or "")


def select(items: list[dict], only_failed: bool = False, kind: str | None = None, ids: set | None = None) -> list[dict]:
    out = []
    for it in items:
        if ids and it["id"] not in ids:
            continue
        if kind and kind not in (it.get("kind"), it.get("topic"), it.get("family")):
            continue
        if only_failed and all((it.get("checks") or {}).values()) and it.get("status") in ("ok", None):
            continue
        out.append(it)
    return out


def main(argv=None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(description="Print saved eval results for reading (no model calls).")
    parser.add_argument("results", help="results JSON written by eval.run --json")
    parser.add_argument("--only-failed", action="store_true", help="only items with a failed check")
    parser.add_argument("--kind", help="only this kind (or topic, or family: plain/false_premise/true_premise)")
    parser.add_argument("--ids", default="", help="comma-separated item ids")
    parser.add_argument("--questions", help="questions file to take truth and number targets from (older results)")
    args = parser.parse_args(argv)
    try:
        items = json.loads(Path(args.results).read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("expected a list of results")
        if args.questions:
            enrich(items, load_questions(Path(args.questions)))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=out)
        return 2
    ids = {s.strip() for s in args.ids.split(",") if s.strip()}
    chosen = select(items, args.only_failed, args.kind, ids)
    for it in chosen:
        print(render_item(it) + "\n", file=out)
    n_fail = sum(1 for it in chosen if not all((it.get("checks") or {}).values()) or it.get("status") not in ("ok", None))
    print(f"{len(chosen)} items shown ({n_fail} with a failed check) of {len(items)} in {args.results}", file=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
