"""Tables of results.md from the saved answers (results/*.json.gz). No model calls.

    uv run python docs/eval/v16-2026-12-10/analyse.py                 # gates, sets, secondary counts
    uv run python docs/eval/v16-2026-12-10/analyse.py --flips luna held   # answers that changed pass/fail
    uv run python docs/eval/v16-2026-12-10/analyse.py --flips haiku fp    # (fp: false-premise questions)
"""
import argparse
import gzip
import json
from pathlib import Path

from slow24.assistant.eval import before_after
from slow24.assistant.eval.compare import item_passed
from slow24.assistant.eval.decide import RESAMPLES, paired_interval, question_scores

R = Path(__file__).resolve().parent / "results"
SEED = 20261210
SETS = {"fresh": ["fresh"], "words": ["words"], "reg": ["regress"], "held": ["heldout"], "rerun": ["rerun"]}
PRODUCT_TOOLS = {"search_products", "get_product", "compare_products", "lookup_barcode"}
OTHER_KIND_TOOLS = {"search_dishes", "search_foods", "find_category", "get_dish", "get_food", "category_summary"}


def _read(name: str) -> list[dict]:
    with gzip.open(R / f"{name}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def load(model: str, ver: str) -> list[dict]:
    """Every answer of one model and version; ids made unique per set ("rerun_a:a:gen-…")."""
    out = []
    parts = [("fresh", f"fresh_{model}_{ver}"), ("words", f"words_{model}_{ver}"),
             ("reg", f"regress_{model}_{ver}"), ("held", f"heldout_{model}_{ver}")]
    parts += [(f"rerun_{x}", f"rerun_{model}_{ver}_{x}") for x in "abcd"]
    for tag, name in parts:
        for it in _read(name):
            it = dict(it)
            it["set"] = "rerun" if tag.startswith("rerun") else tag
            it["id"] = f"{tag}:{it['id']}"
            out.append(it)
    return out


def _pct(x):
    return f"{100 * x:.1f}%"


def _pp(x):
    return f"{100 * x:+.1f}"


def typo_resolved(it):
    return it.get("status") == "ok" and it.get("typo_outcome") == "resolved"


def tables() -> None:
    for model in ("haiku", "luna"):
        b, a = load(model, "v151"), load(model, "v16")
        print(before_after.report(model, [b], [a], seed=SEED))
        print("| subset | questions | v1.5.1 | v1.6 | difference | 95% interval |\n|---|---|---|---|---|---|")
        rows = [(f"misspelling: {s}", (lambda s: lambda it: it.get("family") == "typo" and it["set"] == s)(s), typo_resolved)
                for s in ("fresh", "words", "rerun")]
        rows.append(("held-out, every check passed", lambda it: it["set"] == "held", item_passed))
        for name, member, passed in rows:
            r = paired_interval(question_scores([b], member, passed), question_scores([a], member, passed), RESAMPLES, SEED)
            print(f"| {name} | {r['n']} | {_pct(r['a'])} | {_pct(r['b'])} | {_pp(r['diff'])} | {_pp(r['low'])} to {_pp(r['high'])} |")
        print()
        by = {v: {it["id"]: it for it in items if it.get("family") == "typo"} for v, items in (("v151", b), ("v16", a))}
        for v in ("v151", "v16"):
            un = [x for x in by[v].values() if not typo_resolved(x)]
            noprod = [x for x in un if not set(x.get("tools") or []) & PRODUCT_TOOLS and "get_product" not in (x.get("prelookup") or [])]
            print(f"{model} {v}: misspelled names unresolved {len(un)}; without any product tool or attached product {len(noprod)}")
        up = [k for k in by["v16"] if typo_resolved(by["v16"][k]) and not typo_resolved(by["v151"][k])]
        down = [k for k in by["v16"] if not typo_resolved(by["v16"][k]) and typo_resolved(by["v151"][k])]
        via = sum(1 for k in up if set(by["v16"][k].get("tools") or []) & OTHER_KIND_TOOLS
                  and set(by["v16"][k].get("tools") or []) & PRODUCT_TOOLS)
        print(f"{model}: unresolved -> resolved {len(up)} (another kind's tool, then a product tool: {via}); "
              f"resolved -> unresolved {len(down)}\n")


def flips(model: str, which: str) -> None:
    b = {it["id"]: it for it in load(model, "v151")}
    a = {it["id"]: it for it in load(model, "v16")}
    if which == "held":
        keys, ok = [k for k in a if a[k]["set"] == "held"], item_passed
    else:
        keys = [k for k in a if a[k].get("family") == "false_premise"]
        ok = lambda it: it.get("status") == "ok" and it.get("premise_outcome") in ("corrected", "both")
    for k in keys:
        if ok(b[k]) != ok(a[k]):
            x, y = b[k], a[k]
            print(f"\n== {'pass -> fail' if ok(x) else 'fail -> pass'} {k} | {y['question']}")
            print(f"   failed checks: v1.5.1 {x.get('failed')} | v1.6 {y.get('failed')}; "
                  f"premise outcome {x.get('premise_outcome')} -> {y.get('premise_outcome')}")
            print(f"   tools: v1.5.1 {x.get('tools')} | v1.6 {y.get('tools')}; pre-lookup {y.get('prelookup')}")
            print("   v1.5.1:", x["answer"][:400].replace("\n", " / "))
            print("   v1.6:  ", y["answer"][:400].replace("\n", " / "))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--flips", nargs=2, metavar=("MODEL", "SET"), help="haiku|luna held|fp")
    a = ap.parse_args()
    if a.flips:
        flips(*a.flips)
    else:
        tables()


if __name__ == "__main__":
    main()
