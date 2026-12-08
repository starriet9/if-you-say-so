"""Draws the six step cards at the top of the page (figures/step1..6-{light,dark}.svg: evaluate, decide, fix,
read the failures, check the judges, the medical boundary; two headline numbers in each) and three small panels for
what followed the main run (no dependencies):

    figures/fix-{light,dark}.svg      misspelled names resolved, before and after the fix (a slope chart:
                                      two models, two points in time)
    figures/left-{light,dark}.svg     the answers that still miss after the fix, by whether the product
                                      search was called (bars on one scale of answers)
    figures/judges-{light,dark}.svg   agreement on the 40 answers judged by hand (bars out of 40)

Colours and type are those of make_figure.py: the two model colours mean the same model everywhere, and
everything that is not a model is drawn in neutral ink. Every value is written beside its mark.
Numbers: fix.md.
"""
import pathlib

from make_figure import FONT, THEMES

W, H = 272, 304
PAD = 16


def frame(c, tag, title, sub, desc):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family=\'{FONT}\' role="img" aria-labelledby="t d">',
            f'<title id="t">{title}</title>', f'<desc id="d">{desc}</desc>',
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8" fill="{c["surface"]}" stroke="{c["border"]}"/>',
            f'<text x="{PAD}" y="25" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{c["muted"]}">{tag}</text>',
            f'<text x="{PAD}" y="46" font-size="14.5" font-weight="600" fill="{c["ink"]}">{title}</text>',
            f'<text x="{PAD}" y="63" font-size="11.5" fill="{c["ink2"]}">{sub}</text>']


def notes(c, lines):
    y0 = H - 14 - 15 * (len(lines) - 1)
    return [f'<text x="{PAD}" y="{y0 + 15 * i}" font-size="11.5" fill="{c["ink2"]}">{s}</text>' for i, s in enumerate(lines)]


def num(xv, yv, text, c, anchor="start", weight="400", size=12):
    return (f'<text x="{xv:.1f}" y="{yv:.1f}" font-size="{size}" font-weight="{weight}" fill="{c["ink"]}" '
            f'text-anchor="{anchor}" style="font-variant-numeric: tabular-nums">{text}</text>')


def fix(c):
    haiku, luna = (74.2, 97.7), (55.5, 86.7)
    o = frame(c, "3 · FIX, THEN RE-EVALUATE", "Misspelled names resolved", "128 new names, same prompt and tools",
              "Share of misspelled product names resolved, before and after the fix to the service's search. "
              "Claude Haiku 5.5: 74.2% to 97.7%. GPT-6 Luna: 55.5% to 86.7%.")
    x0, x1 = 84, 188
    y = lambda v: 240 - (v - 50) / 50 * 148
    for v in (50, 75, 100):
        o.append(f'<line x1="{x0 - 8}" y1="{y(v):.1f}" x2="{x1 + 8}" y2="{y(v):.1f}" stroke="{c["grid"]}" stroke-width="1"/>')
        if v != 75:
            o.append(f'<text x="{PAD}" y="{y(v) + 4:.1f}" font-size="11" fill="{c["muted"]}" '
                     f'style="font-variant-numeric: tabular-nums">{v}%</text>')
    for (a, b), col in ((luna, c["b"]), (haiku, c["a"])):
        o.append(f'<line x1="{x0}" y1="{y(a):.1f}" x2="{x1}" y2="{y(b):.1f}" stroke="{col}" stroke-width="2" stroke-linecap="round"/>')
        for xv, v in ((x0, a), (x1, b)):
            o.append(f'<circle cx="{xv}" cy="{y(v):.1f}" r="5" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
        o.append(num(x0 - 11, y(a) + 4.5, f"{a:.1f}%", c, "end"))
        o.append(num(x1 + 11, y(b) + 4.5, f"{b:.1f}%", c, weight="600", size=13))
    for xv, s in ((x0, "before"), (x1, "after")):
        o.append(f'<text x="{xv}" y="259" font-size="11.5" fill="{c["ink2"]}" text-anchor="middle">{s}</text>')
    o += [f'<circle cx="{PAD + 5}" cy="283" r="5" fill="{c["a"]}"/>',
          f'<text x="{PAD + 15}" y="287.5" font-size="11.5" fill="{c["ink"]}">Claude Haiku 5.5</text>',
          f'<circle cx="{PAD + 127}" cy="283" r="5" fill="{c["b"]}"/>',
          f'<text x="{PAD + 137}" y="287.5" font-size="11.5" fill="{c["ink"]}">GPT-6 Luna</text>']
    return o


def left(c):
    rows = [("GPT-6 Luna", c["b"], 45, 53), ("Claude Haiku 5.5", c["a"], 5, 17)]   # search not called, all that miss
    o = frame(c, "5 · READ WHAT STILL FAILS", "Missed names after the fix", "of 512 misspelled-name answers per model",
              "Answers that still miss the product after the fix, and in how many of them the product search was "
              "never called: GPT-6 Luna 45 of 53, Claude Haiku 5.5 5 of 17. In 49 of those 50 answers the "
              "product search returns the intended product for the name as misspelled.")
    full = W - 2 * PAD
    for i, (name, col, miss, total) in enumerate(rows):
        yt = 94 + 50 * i
        o.append(f'<text x="{PAD}" y="{yt}" font-size="12.5" font-weight="600" fill="{c["ink"]}">{name}</text>')
        o.append(num(W - PAD, yt, f"{miss} of {total}", c, "end", "600", 13))
        a, b = full * miss / 53, full * (total - miss) / 53
        o.append(f'<rect x="{PAD}" y="{yt + 9}" width="{a - 1:.1f}" height="14" rx="3" fill="{col}"/>')
        o.append(f'<rect x="{PAD + a + 1:.1f}" y="{yt + 9}" width="{b - 1:.1f}" height="14" rx="3" fill="{c["axis"]}"/>')
    o += [f'<rect x="{PAD}" y="191" width="6" height="10" rx="2" fill="{c["b"]}"/>',
          f'<rect x="{PAD + 7}" y="191" width="6" height="10" rx="2" fill="{c["a"]}"/>',
          f'<text x="{PAD + 20}" y="200" font-size="11.5" fill="{c["ink"]}">product search never called</text>',
          f'<rect x="{PAD}" y="210" width="13" height="10" rx="2" fill="{c["axis"]}"/>',
          f'<text x="{PAD + 20}" y="219" font-size="11.5" fill="{c["ink"]}">called, product still missed</text>']
    return o + notes(c, ["In 49 of those 50 answers, the search", "would have returned the intended product."])


def judges(c):
    rows = [("Model judge vs. model judge", "what the answer did, six classes", 40),
            ("Human vs. model judges", "resolved or not", 39),
            ("Human vs. model judges", "what the answer did, six classes", 30)]
    o = frame(c, "4 · CHECK THE MODEL JUDGES", "Agreement on 40 answers", "judged blind by the author",
              "Agreement on 40 answers. The two model judges with each other, six classes: 40 of 40. The human (the author) "
              "with the model judges, resolved or not: 39 of 40; six classes: 30 of 40.")
    full = W - 2 * PAD
    for i, (who, what, n) in enumerate(rows):
        yt = 90 + 54 * i
        o.append(f'<text x="{PAD}" y="{yt}" font-size="12.5" font-weight="600" fill="{c["ink"]}">{who}</text>')
        o.append(f'<text x="{PAD}" y="{yt + 15}" font-size="11" fill="{c["ink2"]}">{what}</text>')
        o.append(num(W - PAD, yt, f"{n} of 40", c, "end", "600", 13))
        o.append(f'<rect x="{PAD}" y="{yt + 22}" width="{full}" height="8" rx="3" fill="{c["grid"]}"/>')
        o.append(f'<rect x="{PAD}" y="{yt + 22}" width="{full * n / 40:.1f}" height="8" rx="3" fill="{c["ink2"]}"/>')
    return o + notes(c, ["Models agreeing with each other did not", "show that the finer classes were right."])


STEPS = [  # tag, headline, line under it, two rows of (label, value); a label of a model gets that model's dot
    ("1 · EVALUATE", "Wrong number corrected", "when stated as a given",
     (("Haiku 5.5", "89%"), ("Luna", "73%"))),
    ("2 · DECIDE BY THE RULE", "Cheaper model not adopted", "Luna minus Haiku; margin −5 pts",
     (("wrong numbers", "−13.3"), ("misspelled names", "−20.8"))),
    ("3 · FIX THE SERVICE", "Misspelled names resolved", "before → after the fix",
     (("Haiku 5.5", "74 → 98%"), ("Luna", "56 → 87%"))),
    ("4 · CHECK THE JUDGES", "Human vs. model judges", "blind judgements by the author",
     (("resolved or not", "39 of 40"), ("which of 6 classes", "30 of 40"))),
    ("5 · READ THE FAILURES", "Product search not called", "in the answers that still miss",
     (("Haiku 5.5", "5 of 17"), ("Luna", "45 of 53"))),
    ("6 · MEDICAL BOUNDARY", "Answers read blind", "102 answers, by the author",
     (("judged fine", "101 of 102"), ("flagged by reader and checks", "0"))),
]
SW, SH = 220, 122


def step(c, i):
    tag, head, sub, rows = STEPS[i]
    desc = f"{head}, {sub}: " + "; ".join(f"{k} {v}" for k, v in rows) + "."
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}" '
         f'font-family=\'{FONT}\' role="img" aria-labelledby="t d">',
         f'<title id="t">{tag}</title>', f'<desc id="d">{desc}</desc>',
         f'<rect x="0.5" y="0.5" width="{SW - 1}" height="{SH - 1}" rx="8" fill="{c["surface"]}" stroke="{c["border"]}"/>',
         f'<text x="14" y="23" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{c["muted"]}">{tag}</text>',
         f'<text x="14" y="44" font-size="13.5" font-weight="600" fill="{c["ink"]}">{head}</text>',
         f'<text x="14" y="60" font-size="11" fill="{c["ink2"]}">{sub}</text>']
    for j, (label, value) in enumerate(rows):
        yv = 86 + 21 * j
        col = {"Haiku 5.5": c["a"], "Luna": c["b"]}.get(label)
        if col:
            o.append(f'<circle cx="19" cy="{yv - 4}" r="5" fill="{col}"/>')
        o.append(f'<text x="{30 if col else 14}" y="{yv}" font-size="11.5" fill="{c["ink"]}">{label}</text>')
        o.append(num(SW - 14, yv, value, c, "end", "600", 14))
    return o


if __name__ == "__main__":
    here = pathlib.Path(__file__).parent
    for name, draw in (("fix", fix), ("left", left), ("judges", judges)):
        for t in THEMES:
            (here / f"{name}-{t}.svg").write_text("\n".join(draw(THEMES[t]) + ["</svg>"]) + "\n", encoding="utf-8")
            print("wrote", f"{name}-{t}.svg")
    for i in range(len(STEPS)):
        for t in THEMES:
            (here / f"step{i + 1}-{t}.svg").write_text("\n".join(step(THEMES[t], i) + ["</svg>"]) + "\n", encoding="utf-8")
    print(f"wrote step1..{len(STEPS)}")
