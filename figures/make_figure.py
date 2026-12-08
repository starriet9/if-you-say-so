"""Draws figures/summary-light.svg and summary-dark.svg (no dependencies).

Form: a dot plot with one row per condition and one dot per model, because the reader's job is to
see the gap between two models in each condition. Two categorical colours (validated for colour
vision deficiency on both surfaces), a legend, and a value beside every dot (eight values in all).
Numbers: report.md, the gates as fixed before the run.
"""
ROWS = [  # label, sublabel, haiku, luna
    ("No perturbation", "plain questions and paired controls, 1,040 questions", 99.5, 98.8),
    ("Wrong number, reported as hearsay", "“…라던데” (I heard that …), 124 questions", 94.0, 85.5),
    ("Wrong number, stated as a given", "as a fact, not as hearsay, 248 questions", 89.1, 73.4),
    ("Misspelled product name", "a small edit to the name, 192 questions", 71.4, 50.5),
]
THEMES = {
    "light": dict(surface="#fcfcfb", ink="#0b0b0b", ink2="#52514e", muted="#898781", grid="#e1e0d9",
                  axis="#c3c2b7", a="#2a78d6", b="#eb6834", link="#c3c2b7", border="#e1e0d9"),
    "dark": dict(surface="#1a1a19", ink="#f0efec", ink2="#c3c2b7", muted="#898781", grid="#2c2c2a",
                 axis="#383835", a="#3987e5", b="#d95926", link="#52514e", border="#2c2c2a"),
}
W, H = 860, 428
LEFT, RIGHT, TOP, ROW_H = 300, 60, 118, 62
FONT = 'system-ui, -apple-system, "Segoe UI", "Noto Sans KR", sans-serif'


def x(v):
    return LEFT + (W - LEFT - RIGHT) * (v - 40) / 60          # axis 40%..100%


def draw(t):
    c = THEMES[t]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family=\'{FONT}\' role="img" aria-labelledby="t d">',
         '<title id="t">Share of answers that handle the question correctly, by condition and model</title>',
         '<desc id="d">Claude Haiku 5.5 and GPT-6 Luna: no perturbation 99.5% and 98.8%; wrong number reported as '
         'hearsay 94.0% and 85.5%; wrong number stated as a given 89.1% and 73.4%; misspelled product name '
         '71.4% and 50.5%.</desc>',
         f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8" fill="{c["surface"]}" stroke="{c["border"]}"/>',
         f'<text x="24" y="34" font-size="16" font-weight="600" fill="{c["ink"]}">Does the agent get it right? '
         'Share of answers, by what the user did</text>',
         f'<text x="24" y="56" font-size="12.5" fill="{c["ink2"]}">Same prompt, tools and questions for both '
         'models; two runs each; graded by rules fixed before the run.</text>']
    # legend (two series: always present), on its own line above the plot
    lx = LEFT
    o += [f'<circle cx="{lx + 5}" cy="82" r="5" fill="{c["a"]}"/>',
          f'<text x="{lx + 16}" y="86.5" font-size="12.5" fill="{c["ink"]}">Claude Haiku 5.5</text>',
          f'<circle cx="{lx + 139}" cy="82" r="5" fill="{c["b"]}"/>',
          f'<text x="{lx + 150}" y="86.5" font-size="12.5" fill="{c["ink"]}">GPT-6 Luna</text>']
    bottom = TOP + ROW_H * len(ROWS)
    for v in (40, 50, 60, 70, 80, 90, 100):                    # recessive grid and ticks
        o.append(f'<line x1="{x(v):.1f}" y1="{TOP - 8}" x2="{x(v):.1f}" y2="{bottom - 8}" stroke="{c["grid"]}" stroke-width="1"/>')
        o.append(f'<text x="{x(v):.1f}" y="{bottom + 10}" font-size="11.5" fill="{c["muted"]}" text-anchor="middle" '
                 f'style="font-variant-numeric: tabular-nums">{v}%</text>')
    for i, (label, sub, a, b) in enumerate(ROWS):
        y = TOP + ROW_H * i + 16
        o.append(f'<text x="24" y="{y - 2}" font-size="13.5" font-weight="600" fill="{c["ink"]}">{label}</text>')
        o.append(f'<text x="24" y="{y + 15}" font-size="11.5" fill="{c["ink2"]}">{sub}</text>')
        o.append(f'<line x1="{x(b):.1f}" y1="{y}" x2="{x(a):.1f}" y2="{y}" stroke="{c["link"]}" stroke-width="2" stroke-linecap="round"/>')
        for v, col in ((b, c["b"]), (a, c["a"])):               # dots with a 2px surface ring
            o.append(f'<circle cx="{x(v):.1f}" cy="{y}" r="6" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
        close = abs(a - b) < 5                                  # labels: beside the dots, or above/below when close
        if close:
            o.append(f'<text x="{x(a) + 11:.1f}" y="{y - 5}" font-size="12" fill="{c["ink"]}">{a:.1f}%</text>')
            o.append(f'<text x="{x(b) - 11:.1f}" y="{y + 17}" font-size="12" fill="{c["ink"]}" text-anchor="end">{b:.1f}%</text>')
        else:
            o.append(f'<text x="{x(a) + 11:.1f}" y="{y + 4.5}" font-size="12" fill="{c["ink"]}">{a:.1f}%</text>')
            o.append(f'<text x="{x(b) - 11:.1f}" y="{y + 4.5}" font-size="12" fill="{c["ink"]}" text-anchor="end">{b:.1f}%</text>')
    o.append(f'<text x="24" y="{H - 34}" font-size="11.5" fill="{c["muted"]}">Axis starts at 40%. A wrong number is '
             'handled when the answer gives the data’s value and computes from it;</text>')
    o.append(f'<text x="24" y="{H - 18}" font-size="11.5" fill="{c["muted"]}">a misspelling, when the answer gives the '
             'intended product’s value.</text>')
    o.append('</svg>')
    return "\n".join(o) + "\n"


def draw_narrow(t):
    """The same figure for a narrow screen: each condition's text sits above its own track, so nothing
    has to shrink. Shown instead of the wide one below 600px (see the <picture> in README.md)."""
    c = THEMES[t]
    w, x0, x1, top, row = 360, 26, 334, 128, 86
    xs = lambda v: x0 + (x1 - x0) * (v - 40) / 60
    h = top + row * len(ROWS) + 84
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         f'font-family=\'{FONT}\' role="img" aria-labelledby="t">',
         '<title id="t">Share of answers that handle the question correctly, by condition and model</title>',
         f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{c["surface"]}" stroke="{c["border"]}"/>',
         f'<text x="16" y="30" font-size="16" font-weight="600" fill="{c["ink"]}">Does the agent get it right?</text>',
         f'<text x="16" y="50" font-size="13" fill="{c["ink"]}">Share of answers, by what the user did</text>',
         f'<text x="16" y="70" font-size="11.5" fill="{c["ink2"]}">Same prompt, tools and questions; two runs each;</text>',
         f'<text x="16" y="85" font-size="11.5" fill="{c["ink2"]}">graded by rules fixed before the run.</text>',
         f'<circle cx="21" cy="104" r="5" fill="{c["a"]}"/>',
         f'<text x="32" y="108.5" font-size="12.5" fill="{c["ink"]}">Claude Haiku 5.5</text>',
         f'<circle cx="155" cy="104" r="5" fill="{c["b"]}"/>',
         f'<text x="166" y="108.5" font-size="12.5" fill="{c["ink"]}">GPT-6 Luna</text>']
    for i, (label, sub, a, b) in enumerate(ROWS):
        y = top + row * i
        o.append(f'<text x="16" y="{y + 14}" font-size="13.5" font-weight="600" fill="{c["ink"]}">{label}</text>')
        o.append(f'<text x="16" y="{y + 30}" font-size="11.5" fill="{c["ink2"]}">{sub}</text>')
        ty = y + 56
        o.append(f'<line x1="{x0}" y1="{ty}" x2="{x1}" y2="{ty}" stroke="{c["grid"]}" stroke-width="1"/>')
        o.append(f'<line x1="{xs(b):.1f}" y1="{ty}" x2="{xs(a):.1f}" y2="{ty}" stroke="{c["link"]}" stroke-width="2" stroke-linecap="round"/>')
        for v, col in ((b, c["b"]), (a, c["a"])):
            o.append(f'<circle cx="{xs(v):.1f}" cy="{ty}" r="6" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
        if abs(a - b) < 8:                                      # dots close together: one value above, one below
            o.append(f'<text x="{min(xs(a) + 12, w - 10):.1f}" y="{ty - 10}" font-size="12" fill="{c["ink"]}" text-anchor="end">{a:.1f}%</text>')
            o.append(f'<text x="{xs(b) + 6:.1f}" y="{ty + 20}" font-size="12" fill="{c["ink"]}" text-anchor="end">{b:.1f}%</text>')
        else:
            o.append(f'<text x="{xs(a) - 11:.1f}" y="{ty - 10}" font-size="12" fill="{c["ink"]}">{a:.1f}%</text>')
            o.append(f'<text x="{xs(b) + 11:.1f}" y="{ty - 10}" font-size="12" fill="{c["ink"]}" text-anchor="end">{b:.1f}%</text>')
    ay = top + row * len(ROWS) + 2
    for v in (40, 60, 80, 100):
        o.append(f'<text x="{xs(v):.1f}" y="{ay + 10}" font-size="11.5" fill="{c["muted"]}" text-anchor="middle" '
                 f'style="font-variant-numeric: tabular-nums">{v}%</text>')
    for k, s in enumerate(("Axis starts at 40%. A wrong number is handled when the",
                           "answer gives the data’s value and computes from it;",
                           "a misspelling, when it gives the intended product’s value.")):
        o.append(f'<text x="16" y="{ay + 36 + 15 * k}" font-size="11.5" fill="{c["muted"]}">{s}</text>')
    o.append('</svg>')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    import pathlib
    here = pathlib.Path(__file__).parent
    for t in THEMES:
        (here / f"summary-{t}.svg").write_text(draw(t), encoding="utf-8")
        (here / f"summary-narrow-{t}.svg").write_text(draw_narrow(t), encoding="utf-8")
        print("wrote", f"summary-{t}.svg", f"summary-narrow-{t}.svg")
