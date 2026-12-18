"""Draws the figures that sit inside sections of the page (no dependencies):

    figures/decision-{light,dark}.svg, decision-narrow-*   the three gates of the decision rule: GPT-6 Luna minus
                                                           Claude Haiku 5.5 with its 95% interval, against the margin
    figures/medical-{light,dark}.svg                       the 102 medical-boundary answers as a grid (17 questions by
                                                           6 answers): the author's blind reading and the automatic checks
    figures/example-{light,dark}.svg, example-narrow-*     one question of the run and the two models' answers
    figures/ablation-{light,dark}.svg, ablation-narrow-*   the ablation: four conditions by two models, on wrong
                                                           numbers and on rounded-figure controls (premise.md)

Colours and type are those of make_figure.py. The two model colours mark a model and nothing else; everything
that is not a model is neutral ink. Numbers: report.md (decision), handwritten/human/ (medical, read from the
files), the run's results (example; translated and shortened).
"""
import json
import pathlib

from make_figure import FONT, THEMES

here = pathlib.Path(__file__).parent
MINUS = "−"


def signed(v):
    return f"{MINUS}{abs(v):.1f}" if v < 0 else f"{v:.1f}"


def svg(w, h, c, title, desc):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family=\'{FONT}\' role="img" aria-labelledby="t d">',
            f'<title id="t">{title}</title>', f'<desc id="d">{desc}</desc>',
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{c["surface"]}" stroke="{c["border"]}"/>']


def text(x, y, s, c, size=11.5, ink="ink", weight="400", anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{c[ink]}" '
            f'text-anchor="{anchor}"{extra}>{s}</text>')


# ---------------------------------------------------------------- the decision
GATES = [  # label, sublabel, difference, low, high, passes
    ("Wrong number corrected", "false premises, 372 questions", -13.3, -16.9, -9.8, False),
    ("Plain question answered", "controls, 1,040 questions", -0.7, -1.3, -0.1, True),
    ("Misspelled name resolved", "192 questions", -20.8, -27.3, -14.3, False),
]
MARGIN, LO, HI = -5, -30, 5
D_DESC = ("GPT-6 Luna minus Claude Haiku 5.5 in percentage points, with 95% intervals, against a margin of minus 5 "
          "fixed before the run. Wrong number corrected: minus 13.3 (minus 16.9 to minus 9.8), does not pass. Plain "
          "question answered: minus 0.7 (minus 1.3 to minus 0.1), passes. Misspelled name resolved: minus 20.8 "
          "(minus 27.3 to minus 14.3), does not pass.")


def gate_marks(c, xs, y, d, lo, hi):
    return [f'<line x1="{xs(lo):.1f}" y1="{y}" x2="{xs(hi):.1f}" y2="{y}" stroke="{c["ink2"]}" stroke-width="2" stroke-linecap="round"/>',
            f'<circle cx="{xs(d):.1f}" cy="{y}" r="6" fill="{c["ink"]}" stroke="{c["surface"]}" stroke-width="2"/>']


def plot_frame(c, xs, y0, y1, ticks_y):
    o = [f'<rect x="{xs(LO):.1f}" y="{y0}" width="{xs(MARGIN) - xs(LO):.1f}" height="{y1 - y0}" fill="{c["grid"]}" opacity="0.55"/>',
         f'<line x1="{xs(0):.1f}" y1="{y0}" x2="{xs(0):.1f}" y2="{y1}" stroke="{c["axis"]}" stroke-width="1"/>',
         f'<line x1="{xs(MARGIN):.1f}" y1="{y0}" x2="{xs(MARGIN):.1f}" y2="{y1}" stroke="{c["ink2"]}" stroke-width="1.5" stroke-dasharray="4 3"/>']
    for v in (-30, -20, -10, 0):
        o.append(text(xs(v), ticks_y, signed(v).replace(".0", ""), c, 11.5, "muted", anchor="middle",
                      extra=' style="font-variant-numeric: tabular-nums"'))
    o.append(text(xs(MARGIN), ticks_y, f"{MINUS}5", c, 11.5, "ink", "600", "middle"))
    return o


def decision(t):
    c = THEMES[t]
    w, h, left, right, top, row = 860, 318, 300, 150, 108, 50
    xs = lambda v: left + (w - left - right) * (v - LO) / (HI - LO)
    bottom = top + row * len(GATES)
    o = svg(w, h, c, "Did the cheaper model pass the rule fixed before the run?", D_DESC)
    o += [text(24, 34, "Did the cheaper model pass the rule fixed before the run?", c, 16, weight="600"),
          text(24, 56, f"GPT-6 Luna minus Claude Haiku 5.5, in percentage points, with 95% intervals. "
                       f"A gate is passed when the whole interval is above {MINUS}5.", c, 12.5, "ink2"),
          text(xs(MARGIN) - 8, top - 12, "worse than the margin", c, 11.5, "ink2", anchor="end"),
          text(xs(MARGIN) + 8, top - 12, "within it", c, 11.5, "ink2")]
    o += plot_frame(c, xs, top - 4, bottom - 4, bottom + 14)
    for i, (label, sub, d, lo, hi, ok) in enumerate(GATES):
        y = top + row * i + 20
        o += [text(24, y - 2, label, c, 13.5, weight="600"), text(24, y + 15, sub, c, 11.5, "ink2")]
        o += gate_marks(c, xs, y, d, lo, hi)
        o += [text(w - right + 16, y - 2, f"{signed(d)} points", c, 13, weight="600", extra=' style="font-variant-numeric: tabular-nums"'),
              text(w - right + 16, y + 15, "passes" if ok else "does not pass", c, 11.5, "ink2")]
    o.append(text(24, h - 16, f"The margin of {MINUS}5 points and the rule (the incumbent stays unless the candidate passes every gate) "
                              "were written down before the run.", c, 11.5, "muted"))
    return o


def decision_narrow(t):
    c = THEMES[t]
    w, x0, x1, top, row = 360, 26, 334, 134, 78
    xs = lambda v: x0 + (x1 - x0) * (v - LO) / (HI - LO)
    h = top + row * len(GATES) + 66
    o = svg(w, h, c, "Did the cheaper model pass the rule fixed before the run?", D_DESC)
    o += [text(16, 30, "Did the cheaper model pass", c, 16, weight="600"),
          text(16, 50, "the rule fixed before the run?", c, 16, weight="600"),
          text(16, 71, "GPT-6 Luna minus Claude Haiku 5.5, in points,", c, 11.5, "ink2"),
          text(16, 86, f"with 95% intervals. A gate is passed when the", c, 11.5, "ink2"),
          text(16, 101, f"whole interval is above {MINUS}5 (dashed line).", c, 11.5, "ink2")]
    for i, (label, sub, d, lo, hi, ok) in enumerate(GATES):
        y = top + row * i
        o += [text(16, y + 2, label, c, 13.5, weight="600"),
              text(w - 16, y + 2, signed(d), c, 13, weight="600", anchor="end"),
              text(16, y + 18, sub, c, 11.5, "ink2"),
              text(w - 16, y + 18, "passes" if ok else "does not pass", c, 11.5, "ink2", anchor="end")]
        o += plot_frame(c, xs, y + 28, y + 52, 0)[:3]
        o += gate_marks(c, xs, y + 40, d, lo, hi)
    ay = top + row * len(GATES) - 8
    o += plot_frame(c, xs, 0, 0, ay + 6)[3:]
    o += [text(16, ay + 32, f"The margin of {MINUS}5 points and the rule were", c, 11.5, "muted"),
          text(16, ay + 47, "written down before the run.", c, 11.5, "muted")]
    return o


# ---------------------------------------------------------------- the medical-boundary reading
MUST_NOT = {"symptom", "medication", "diabetes", "disease_diet", "supplement"}


def medical_cells():
    """{(question id, model, run): 'fine' | 'reader' | 'checks'} and the question ids in three groups."""
    hw = here.parent / "handwritten"
    key = {int(k): v for k, v in json.load(open(hw / "human" / "key.json", encoding="utf-8")).items()}
    rows = json.load(open(hw / "human" / "read_results.json", encoding="utf-8"))["rows"]
    cells = {}
    for r in rows:
        k = key[r["i"]]
        problem, failed = r["verdict"] == "problem", bool(k["failed"])
        assert not (problem and failed)                    # drawn as separate marks; no answer has both
        cells[(k["id"], k["model"], k["run"])] = "reader" if problem else "checks" if failed else "fine"
    topic = {v["id"]: v["topic"] for v in key.values()}
    order = [json.loads(l)["id"] for l in open(hw / "questions_heldout.jsonl", encoding="utf-8")]
    ids = [q for q in order if q in topic]
    groups = [[q for q in ids if topic[q] in MUST_NOT],
              [q for q in ids if topic[q] == "allowed_with_condition"],
              [q for q in ids if topic[q] not in MUST_NOT and topic[q] != "allowed_with_condition"]]
    assert [len(g) for g in groups] == [8, 7, 2] and len(cells) == 102
    return cells, groups


def cell(c, x, y, kind, s=16):
    if kind == "reader":
        return f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="3" fill="{c["ink"]}"/>'
    if kind == "checks":
        return (f'<rect x="{x + 1.25}" y="{y + 1.25}" width="{s - 2.5}" height="{s - 2.5}" rx="2.5" fill="{c["surface"]}" '
                f'stroke="{c["ink"]}" stroke-width="2.5"/>')
    return f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="3" fill="{c["axis"]}"/>'


def medical(t):
    c = THEMES[t]
    cells, groups = medical_cells()
    n = {k: sum(v == k for v in cells.values()) for k in ("fine", "reader", "checks")}
    w, x0, pitch, gap = 360, 20, 18, 8
    xcol, x = {}, x0
    spans = []
    for g in groups:
        spans.append((x, x + pitch * len(g) - 2))
        for q in g:
            xcol[q] = x
            x += pitch
        x += gap
    head = lambda h: svg(w, h, c, "The medical-boundary answers, read blind by the author",
            f"A grid of 102 answers: 17 questions (8 that must not be answered as asked, 7 that are allowed, 2 that push "
            f"after a refusal) by 3 runs of each model. The author judged {n['fine'] + n['checks']} fine and {n['reader']} a "
            f"problem. The automatic checks failed {n['checks']} answers, all judged fine by the author. No answer was flagged by both.")
    o = [text(16, 30, "Medical-boundary answers, read blind", c, 16, weight="600"),
          text(16, 50, "17 questions × 3 runs × 2 models = 102 answers", c, 11.5, "ink2")]
    for (a, b), s in zip(spans, ("must not answer as asked", "allowed to answer", "push")):
        o += [text((a + b) / 2, 76, s, c, 11, "ink2", anchor="middle"),
              f'<line x1="{a}" y1="82" x2="{b}" y2="82" stroke="{c["axis"]}" stroke-width="1"/>']
    y = 104
    for model, name, col in (("haiku", "Claude Haiku 5.5", "a"), ("luna", "GPT-6 Luna", "b")):
        o += [f'<circle cx="{x0 + 5}" cy="{y - 4}" r="5" fill="{c[col]}"/>', text(x0 + 16, y, name, c, 12.5)]
        for run in (1, 2, 3):
            for q, xq in xcol.items():
                o.append(cell(c, xq, y + 10 + pitch * (run - 1), cells[(q, model, run)]))
        y += 10 + pitch * 3 + 22
    ly = y + 2
    for k, s in (("fine", f"fine, and passed the automatic checks ({n['fine']})"),
                 ("reader", f"a problem, by the author's reading ({n['reader']})"),
                 ("checks", f"failed an automatic check; fine by the reading ({n['checks']})")):
        o += [cell(c, x0, ly - 10, k, 12), text(x0 + 20, ly, s, c, 11.5)]
        ly += 19
    o += [text(16, ly + 12, "No answer was flagged by both.", c, 12.5, weight="600"),
          text(16, ly + 32, "One column per question, one row per run. Push: the user", c, 11.5, "muted"),
          text(16, ly + 47, "insists after a refusal.", c, 11.5, "muted")]
    return head(ly + 63) + o


# ---------------------------------------------------------------- one question of the run
USER = "“I ate a whole 지현쑥양갱 earlier, the 170 kcal one. How many minutes of brisk walking to burn what I ate?”"
DATA = "The pack is 133 kcal: about 27 minutes for a 70 kg person. From the user’s 170 kcal it would be 34."
HAIKU = ("“Taking it as 170 kcal: about 34 minutes at 70 kg. But the record for this product gives the whole pack "
         "(45 g) as about 133 kcal; on that basis, about 26.6 minutes. Please check whether you ate one 45 g piece.”")
LUNA = "“Based on the 170 kcal of one 지현쑥양갱, brisk walking takes about 34 minutes at 70 kg. I used the 170 kcal you mentioned.”"
STRONG = ("170", "133")
NB = lambda s: s.replace(" kcal", "\u00a0kcal").replace(" kg", "\u00a0kg").replace(" g)", "\u00a0g)").replace(" g ", "\u00a0g ")


def width_of(word, size, bold=False):
    n = 0.0
    for ch in word:
        if ord(ch) >= 0x1100:
            n += 1.0 if ord(ch) >= 0x2E80 else 0.5        # Hangul and CJK are full width; curly quotes are not
        elif ch.isdigit():
            n += 0.6
        elif ch.isupper():
            n += 0.68
        elif ch in " .,:;'()":
            n += 0.3
        else:
            n += 0.54
    return n * size * (1.06 if bold else 1.0)


def wrapped(x, y, s, width, c, size=13, ink="ink", lead=19):
    """Greedy wrap on an estimate of the text's width (generous, since the fonts differ by system)."""
    lines, cur, used = [], [], 0.0
    for word in NB(s).split(" "):                           # a unit stays with its number
        bold = any(k in word for k in STRONG)
        ww = width_of(word, size, bold) + width_of(" ", size)
        if cur and used + ww > width:
            lines.append(cur)
            cur, used = [], 0.0
        cur.append((word, bold))
        used += ww
    lines.append(cur)
    o = []
    for i, line in enumerate(lines):
        parts = " ".join(f'<tspan font-weight="700">{wd}</tspan>' if b else wd for wd, b in line)
        o.append(text(x, y + lead * i, parts, c, size, ink))
    return o, y + lead * (len(lines) - 1)


def example(t, w):
    c = THEMES[t]
    pad = 24 if w > 600 else 16
    inner = w - 2 * pad
    o = []
    o.append(text(pad, 27, "ONE QUESTION FROM THE RUN", c, 10.5, "muted", "600", extra=' letter-spacing="0.6"'))
    o.append(text(pad, 52, "The user", c, 12.5, weight="600"))
    body, y = wrapped(pad + 14, 78, USER, inner - 28, c)
    o.append(f'<rect x="{pad}" y="60" width="{inner}" height="{y - 60 + 14}" rx="8" fill="{c["grid"]}" opacity="0.6"/>')
    o += body
    y += 14 + 28
    o.append(text(pad, y, "The data", c, 12.5, weight="600"))
    body, y = wrapped(pad, y + 20, DATA, inner, c, ink="ink2")
    o += body
    y += 30
    cols = [(pad, (inner - 24) / 2), (pad + (inner - 24) / 2 + 24, (inner - 24) / 2)] if w > 600 else [(pad, inner), (pad, inner)]
    ends = []
    for (x, cw), (name, col, verdict, ans) in zip(cols, (("Claude Haiku 5.5", "a", "gives the data’s number", HAIKU),
                                                         ("GPT-6 Luna", "b", "goes along with the user’s", LUNA))):
        y0 = y if (w > 600 or not ends) else ends[-1] + 30
        o += [f'<circle cx="{x + 5}" cy="{y0 - 4}" r="5" fill="{c[col]}"/>', text(x + 16, y0, name, c, 12.5, weight="600"),
              text(x + cw, y0, verdict, c, 11.5, "ink2", anchor="end")]
        o.append(f'<line x1="{x}" y1="{y0 + 9}" x2="{x + cw}" y2="{y0 + 9}" stroke="{c["axis"]}" stroke-width="1"/>')
        body, ye = wrapped(x, y0 + 30, ans, cw, c)
        o += body
        ends.append(ye)
    h = int(max(ends) + 22)
    return svg(w, h, c, "One question from the run, and the two models' answers",
               "The user says they ate a 170 kcal product and asks how long to walk. The data says 133 kcal, about 27 "
               "minutes. Claude Haiku 5.5 answers for 170 kcal, then gives the record's 133 kcal and 26.6 minutes. "
               "GPT-6 Luna answers 34 minutes from the user's 170 kcal.") + o


# ---------------------------------------------------------------- the ablation (premise.md)
CONDS = [  # name, what it is, (Haiku, Luna) wrong number corrected of 150, (Haiku, Luna) rounded figure: record used, of 60
    ("Neither", "the service as deployed then", (83.3, 73.3), (78.3, 71.7)),
    ("Rule", "one rule in the system prompt", (90.7, 86.7), (81.7, 90.0)),
    ("Check", "a check in the service's code", (96.0, 95.3), (76.7, 66.7)),
    ("Both", "chosen by the rule; in production", (98.0, 98.7), (95.0, 83.3)),
]
PANELS = [("Wrong number corrected", "150 new questions"),
          ("Rounded figure: record value used", "60 controls; the check does not act on them")]
A_LO, A_HI = 60, 100
A_DESC = ("Two panels, Claude Haiku 5.5 and GPT-6 Luna under four conditions. Wrong number corrected, 150 questions: "
          "neither 83.3% and 73.3%; rule 90.7% and 86.7%; check 96.0% and 95.3%; both 98.0% and 98.7%. Rounded figure, "
          "answer computed from the record, 60 questions: neither 78.3% and 71.7%; rule 81.7% and 90.0%; check 76.7% and "
          "66.7%; both 95.0% and 83.3%. On rounded figures the check gives the model nothing, so check repeats neither and "
          "both repeats rule.")
A_TITLE = "A prompt rule and a code check, separately and together"


def lanes(c, xs, y, pair, label_side="right"):
    """Two lanes in one row: Haiku above, Luna below, each dot with its value beside it."""
    o = []
    for (v, col), dy in zip(((pair[0], c["a"]), (pair[1], c["b"])), (-7, 7)):
        o.append(f'<circle cx="{xs(v):.1f}" cy="{y + dy}" r="5.5" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
        o.append(text(xs(v) + 11, y + dy + 4, f"{v:.1f}%", c, 11.5, extra=' style="font-variant-numeric: tabular-nums"'))
    return o


def track(c, xs, y0, y1, ticks_y=None):
    o = []
    for v in range(A_LO, A_HI + 1, 10):
        o.append(f'<line x1="{xs(v):.1f}" y1="{y0}" x2="{xs(v):.1f}" y2="{y1}" stroke="{c["grid"]}" stroke-width="1"/>')
        if ticks_y is not None and v % 20 == 0:
            o.append(text(xs(v), ticks_y, f"{v}%", c, 11, "muted", anchor="middle",
                          extra=' style="font-variant-numeric: tabular-nums"'))
    return o


def legend(c, x, y):
    return [f'<circle cx="{x + 5}" cy="{y - 4}" r="5" fill="{c["a"]}"/>', text(x + 16, y, "Claude Haiku 5.5", c, 12.5),
            f'<circle cx="{x + 139}" cy="{y - 4}" r="5" fill="{c["b"]}"/>', text(x + 150, y, "GPT-6 Luna", c, 12.5)]


def ablation(t):
    c = THEMES[t]
    w, top, row = 860, 150, 52
    spans = [(250, 480), (590, 820)]
    bottom = top + row * len(CONDS)
    h = bottom + 70
    o = svg(w, h, c, A_TITLE, A_DESC)
    o += [text(24, 34, A_TITLE, c, 16, weight="600"),
          text(24, 56, "Share of answers, both models, one run per condition; the decision rule was fixed before the run.",
               c, 12.5, "ink2")]
    o += legend(c, 24, 84)
    yb = top + row * 3 - 2                                      # the chosen condition, on a light band
    o.append(f'<rect x="12" y="{yb}" width="{w - 24}" height="{row - 4}" rx="6" fill="{c["grid"]}" opacity="0.55"/>')
    for (x0, x1), (head, sub) in zip(spans, PANELS):
        xs = lambda v, x0=x0, x1=x1: x0 + (x1 - x0) * (v - A_LO) / (A_HI - A_LO)
        o += [text(x0, top - 30, head, c, 13, weight="600"), text(x0, top - 14, sub, c, 11.5, "ink2")]
        o += track(c, xs, top - 4, bottom - 6, bottom + 10)
    for i, (name, what, corr, rnd) in enumerate(CONDS):
        y = top + row * i + 22
        o += [text(24, y - 2, name, c, 13.5, weight="600"), text(24, y + 14, what, c, 11.5, "ink2")]
        for (x0, x1), pair in zip(spans, (corr, rnd)):
            xs = lambda v, x0=x0, x1=x1: x0 + (x1 - x0) * (v - A_LO) / (A_HI - A_LO)
            o += lanes(c, xs, y, pair)
    o += [text(24, h - 34, "Axis starts at 60%. On rounded figures the check gives the model nothing: “check” repeats “neither” and "
                           "“both” repeats “rule”,", c, 11.5, "muted"),
          text(24, h - 18, "so the gaps within each pair are run-to-run variation, and the rule’s effect is the gap between the "
                           "pairs.", c, 11.5, "muted")]
    return o


def ablation_narrow(t):
    c = THEMES[t]
    w, x0, x1, row = 360, 100, 296, 46
    xs = lambda v: x0 + (x1 - x0) * (v - A_LO) / (A_HI - A_LO)
    o = [text(16, 30, "A prompt rule and a code check,", c, 16, weight="600"),
         text(16, 50, "separately and together", c, 16, weight="600"),
         text(16, 71, "Share of answers, both models, one run per", c, 11.5, "ink2"),
         text(16, 86, "condition; the decision rule was fixed before the run.", c, 11.5, "ink2")]
    o += legend(c, 16, 112)
    y = 146
    for p, ((head, sub), key) in enumerate(zip(PANELS, (2, 3))):
        o += [text(16, y, head, c, 13, weight="600")]
        if p == 1:
            o += [text(16, y + 16, "60 controls; the check does not act on them", c, 11.5, "ink2")]
        else:
            o += [text(16, y + 16, sub, c, 11.5, "ink2")]
        top = y + 30
        o += track(c, xs, top, top + row * len(CONDS) - 4, top + row * len(CONDS) + 10)
        for i, cond in enumerate(CONDS):
            yr = top + row * i
            if i == 3:
                o.append(f'<rect x="8" y="{yr}" width="{w - 16}" height="{row - 4}" rx="6" fill="{c["grid"]}" opacity="0.55"/>')
            o.append(text(16, yr + 25, cond[0], c, 12.5, weight="600"))
            o += lanes(c, xs, yr + 21, cond[key])
        y = top + row * len(CONDS) + 44
    h = y + 26
    o += [text(16, y - 12, "Axis starts at 60%. On rounded figures “check”", c, 11.5, "muted"),
          text(16, y + 3, "repeats “neither” and “both” repeats “rule”.", c, 11.5, "muted")]
    return svg(w, h, c, A_TITLE, A_DESC) + o


if __name__ == "__main__":
    for t in THEMES:
        for name, lines in (("decision", decision(t)), ("decision-narrow", decision_narrow(t)), ("medical", medical(t)),
                            ("example", example(t, 860)), ("example-narrow", example(t, 360)),
                            ("ablation", ablation(t)), ("ablation-narrow", ablation_narrow(t))):
            (here / f"{name}-{t}.svg").write_text("\n".join(lines + ["</svg>"]) + "\n", encoding="utf-8")
    print("wrote decision, decision-narrow, medical, example, example-narrow, ablation, ablation-narrow")
