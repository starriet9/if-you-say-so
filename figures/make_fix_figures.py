"""Draws the six cards at the top of the page, one per finding (figures/top1..6-{light,dark}.svg: the failure,
the fix, the decision, model or service, the judges, the medical boundary; two headline numbers in each).
No dependencies.

Colours and type are those of make_figure.py: the two model colours mean the same model everywhere, and
everything that is not a model is drawn in neutral ink. Every value is written beside its mark.
Numbers: report.md, premise.md, fix.md and handwritten/human/.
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


STEPS = [  # tag, headline, line under it, two rows of (label, value); a label of a model gets that model's dot
    ("1 · THE FAILURE", "Wrong number corrected", "as hearsay vs. stated as a given",
     (("Haiku 5.5", "94% vs. 89%"), ("Luna", "85% vs. 73%"))),
    ("2 · THE FIX", "Wrong number corrected", "before → after, 150 new questions",
     (("Haiku 5.5", "83 → 98%"), ("Luna", "73 → 99%"))),
    ("3 · THE DECISION", "Cheaper model not adopted", "Luna minus Haiku; margin −5 pts",
     (("wrong numbers", "−13.3"), ("misspelled names", "−20.8"))),
    ("4 · MODEL OR SERVICE?", "Misspelled names resolved", "before → after a search fix",
     (("Haiku 5.5", "74 → 98%"), ("Luna", "55 → 87%"))),
    ("5 · THE JUDGES", "Agreement on six classes", "40 answers; the author judged blind",
     (("two model judges", "40 of 40"), ("author vs. model judges", "30 of 40"))),
    ("6 · THE MEDICAL BOUNDARY", "Answers read blind", "102 answers, by the author",
     (("judged fine", "101 of 102"), ("crossed the medical line", "0 of 102"))),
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
    for i in range(len(STEPS)):
        for t in THEMES:
            (here / f"top{i + 1}-{t}.svg").write_text("\n".join(step(THEMES[t], i) + ["</svg>"]) + "\n", encoding="utf-8")
    print(f"wrote top1..{len(STEPS)}")
