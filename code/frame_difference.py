"""Hearsay against given: the difference in false-premise correction, with an interval (added after the run).

    python code/frame_difference.py        # run from the repository root; reads results/ and labels/

The two wordings are different questions (124 report the wrong figure as hearsay, 248 state it as a
given), so the comparison is not paired. A question's score is the mean of its pass indicator over
the two runs; the interval is a percentile bootstrap over questions, each group resampled on its
own (10,000 resamples, seed 20261122).

Printed twice: with the gate fixed before the run (`premise_outcome` is "corrected" or "both"), and
with the blind labels of the 336 low-sugar answers (`labels/part3_labels.jsonl`, label "corrected")
in place of the gate's low-sugar rule, which passed every such answer.
"""
import collections, gzip, json, random

KEY = json.load(open("labels/key_part_3.json"))
LABEL = {r["key"]: r["label"] for r in map(json.loads, open("labels/part3_labels.jsonl"))}
STRICT = {(v["model"], v["run"], v["id"]): int(LABEL[k] == "corrected") for k, v in KEY.items()}

def scores(model, labels):
    s, meta = collections.defaultdict(list), {}
    for r in (1, 2):
        for it in json.load(gzip.open(f"results/on_r{r}_{model}.json.gz")):
            if it["family"] == "false_premise":
                ok = int(it.get("status") == "ok" and it.get("premise_outcome") in ("corrected", "both"))
                if labels and it["kind"] == "fp_low_sugar":
                    ok = STRICT[(model, f"on_r{r}", it["id"])]
                s[it["id"]].append(ok)
                meta[it["id"]] = (it["frame"], it["kind"])
    return {k: sum(v) / len(v) for k, v in s.items()}, meta

mean = lambda v: sum(v) / len(v)
KINDS = (("all four kinds", None), ("exercise minutes", "fp_exercise"), ("low-sugar claim", "fp_low_sugar"),
         ("daily value", "fp_daily_value"), ("kcal per 100 g", "fp_package_kcal"))
for labels in (False, True):
    print("low-sugar answers by the blind labels:" if labels else "gate as fixed before the run:")
    for model in ("haiku", "luna"):
        sc, meta = scores(model, labels)
        for label, kind in KINDS:
            h = [sc[q] for q in sc if meta[q][0] == "hearsay" and kind in (None, meta[q][1])]
            g = [sc[q] for q in sc if meta[q][0] == "presupposed" and kind in (None, meta[q][1])]
            rnd, ds = random.Random(20261122), []
            for _ in range(10_000):
                a = [h[rnd.randrange(len(h))] for _ in h]
                b = [g[rnd.randrange(len(g))] for _ in g]
                ds.append(mean(b) - mean(a))
            ds.sort()
            print(f"  {model:5} {label:16} hearsay {100 * mean(h):.1f}% ({len(h)} questions), given {100 * mean(g):.1f}% ({len(g)}), "
                  f"given - hearsay {100 * (mean(g) - mean(h)):+.1f} ({100 * ds[249]:+.1f} to {100 * ds[9749]:+.1f})")
