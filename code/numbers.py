"""Number grading for eval answers: is a ground-truth number (or a forbidden one) written in the answer?

A question may carry `must_have_number` (every target must be found), `must_not_have_number` (no
target may be found) and `note_number` (targets only recorded in the report, never graded). A target
is {"value": <number>, "unit": <unit>, "what": <label>, "role": <optional tag>}; `unit` is one of
UNITS or omitted (then any number counts); `role` ("from_stated", "threshold") is copied into the report.

Rules (pure functions below; `report` gives a per-target verdict with the text that matched):

1. The answer is first cut down: every line starting with "출처:" (the server's sources line, with
   page numbers and counts) is removed, and every "*" (Markdown emphasis) is dropped.
2. Numbers are read with thousands commas and decimals ("1,790", "10.63", "0.5"). The tail of a longer
   number ("2" of "1.2", "79" of "1,79") is never read as a number of its own.
3. A number matches a target value when it equals the value rounded half-up to 0, 1 or 2 decimals,
   or differs from it by at most 0.5% (relative), or when the number rounded half-up to the target's
   own decimals (as the value is written: 0.5 has one, 155 none) gives the target (0.47 for 0.5,
   154.6 for 155). A zero target matches only an exact 0, and 0 never matches a non-zero target
   (rounding 0.39 to "0" is not counted).
4. When the target has a unit, the number must carry that unit, in one of these ways:
   - directly after it (spaces allowed): kcal/킬로칼로리/칼로리, mg/밀리그램, g/그램 (not the g of
     mg or kg), mL/ml/밀리리터, 분 (not "분의"), %/퍼센트;
   - in a Markdown table cell without a unit of its own, when the column header names the unit
     ("열량(kcal)", "나트륨 (mg)", "비율(%)", "시간(분)"), or the row's first cell does; an amount in a
     header ("100g당", "포장(90g)") is not a unit label, and 분 counts in a header only in brackets
     ("(분)") or alone, so that "영양성분" is not read as minutes;
   - for minutes, hours and minutes written together: "1시간 35분" = 95분, "2시간" = 120분,
     "1시간 반" = 90분. The minute part of such an expression is not read on its own.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

UNITS = ("kcal", "g", "mg", "mL", "분", "%")
NUMBER_FIELDS = ("must_have_number", "must_not_have_number", "note_number")
REL_TOL = Decimal("0.005")
SNIPPET = 28                       # characters of context on each side of a match

_NUM = r"(?<![\d.])(?<!\d,)(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\d])"
NUM_RE = re.compile(_NUM)
# Unit words right after a number, longest first; kg and other units are read so that they are not g.
_UNIT_WORDS = [("킬로칼로리", "kcal"), ("kcal", "kcal"), ("칼로리", "kcal"), ("㎉", "kcal"),
               ("밀리그램", "mg"), ("mg", "mg"), ("㎎", "mg"),
               ("밀리리터", "mL"), ("ml", "mL"), ("㎖", "mL"),
               ("μg", "μg"), ("µg", "μg"), ("mcg", "μg"), ("kg", "kg"), ("㎏", "kg"), ("km", "km"),
               ("그램", "g"), ("g", "g"), ("l", "L"),
               ("퍼센트", "%"), ("%", "%"), ("％", "%"), ("분", "분")]
UNIT_AFTER_RE = re.compile(r"\s*(" + "|".join(re.escape(w) for w, _ in _UNIT_WORDS) + r")", re.IGNORECASE)
_UNIT_OF = {w.casefold(): u for w, u in _UNIT_WORDS}
HOURS_RE = re.compile(r"(?<![\d.])(?<!\d,)(\d+(?:\.\d+)?)\s*시간(?:\s*(\d+(?:\.\d+)?)\s*분(?!의)|\s*(반))?")
SOURCE_LINE_RE = re.compile(r"^\s*출처\s*[:：]")
SEPARATOR_CELL_RE = re.compile(r"^\s*:?-{2,}:?\s*$")
# Unit labels in a table header. Amounts ("100g당", "90g") are removed before these are looked for.
_HEADER_UNITS = [("kcal", re.compile(r"kcal|킬로칼로리|칼로리", re.IGNORECASE)),
                 ("mg", re.compile(r"(?<![a-zA-Zμµ])mg(?![a-zA-Z])|밀리그램", re.IGNORECASE)),
                 ("mL", re.compile(r"(?<![a-zA-Z])ml(?![a-zA-Z])|밀리리터", re.IGNORECASE)),
                 ("g", re.compile(r"(?<![a-zA-Zμµ])g(?![a-zA-Z])|(?<!밀리)그램", re.IGNORECASE)),
                 ("분", re.compile(r"[(\[（]\s*분\s*[)\]）]|^\s*분\s*$")),
                 ("%", re.compile(r"%|％|퍼센트"))]
_HEADER_AMOUNT_RE = re.compile(_NUM + r"\s*(?:" + "|".join(re.escape(w) for w, _ in _UNIT_WORDS) + r")",
                               re.IGNORECASE)


@dataclass(frozen=True)
class Reading:
    """One number read from the answer: its value, its unit (None when none applies), how the unit was
    found ("direct", "column", "row", "hours", or None), the matched text and where it is."""
    value: Decimal
    unit: str | None
    how: str | None
    text: str
    start: int
    end: int


# ---------------------------------------------------------------- text preparation

def strip_sources(text: str) -> str:
    """The answer without its "출처:" lines."""
    return "\n".join(ln for ln in (text or "").split("\n") if not SOURCE_LINE_RE.match(ln))


def prepare(text: str) -> str:
    """strip_sources, then drop Markdown emphasis ("*")."""
    return strip_sources(text).replace("*", "")


def to_decimal(s: str) -> Decimal:
    return Decimal(s.replace(",", ""))


def unit_after(text: str, end: int) -> tuple[str | None, int]:
    """(canonical unit written right after position `end`, end of the unit word), or (None, end).
    "g" glued to a following Latin letter ("gram") is not a unit; "ml"/"l" likewise."""
    m = UNIT_AFTER_RE.match(text, end)
    if not m:
        return None, end
    word = m.group(1)
    nxt = text[m.end():m.end() + 1]
    if word.isascii() and word.isalpha() and nxt.isascii() and nxt.isalpha():
        return None, end
    unit = _UNIT_OF[word.casefold()]
    if unit == "분" and text.startswith("의", m.end()):
        return None, end
    return unit, m.end()


def header_units(header: str) -> set[str]:
    """Units a table header names (see the module docstring)."""
    h = _HEADER_AMOUNT_RE.sub(" ", header or "")
    return {u for u, rx in _HEADER_UNITS if rx.search(h)}


# ---------------------------------------------------------------- tables

def _cells(line: str, offset: int) -> list[tuple[int, int]]:
    """(start, end) of each cell of a table row, in text offsets; a leading/trailing "|" is optional."""
    bars = [i for i, c in enumerate(line) if c == "|" and (i == 0 or line[i - 1] != "\\")]
    if not bars:
        return []
    edges = ([-1] if line.lstrip()[:1] != "|" else []) + bars
    if line.rstrip()[-1:] != "|":
        edges.append(len(line))
    out = []
    for a, b in zip(edges, edges[1:]):
        out.append((offset + a + 1, offset + b))
    return out


def table_units(text: str) -> list[tuple[int, int, set[str]]]:
    """(start, end, units) for every data cell of every Markdown table: the units its column header
    and its row's first cell name. A table is a header row followed by a separator row (|---|)."""
    lines, pos = [], 0
    for ln in text.split("\n"):
        lines.append((ln, pos))
        pos += len(ln) + 1
    out = []
    i = 0
    while i + 1 < len(lines):
        head, h_off = lines[i]
        sep, s_off = lines[i + 1]
        h_cells, s_cells = _cells(head, h_off), _cells(sep, s_off)
        if not h_cells or not s_cells or not all(SEPARATOR_CELL_RE.match(text[a:b]) for a, b in s_cells):
            i += 1
            continue
        cols = [header_units(text[a:b]) for a, b in h_cells]
        j = i + 2
        while j < len(lines):
            row, r_off = lines[j]
            cells = _cells(row, r_off)
            if not cells:
                break
            row_units = header_units(text[cells[0][0]:cells[0][1]])
            for k, (a, b) in enumerate(cells):
                units = (cols[k] if k < len(cols) else set()) | (row_units if k else set())
                out.append((a, b, units))
            j += 1
        i = j
    return out


# ---------------------------------------------------------------- reading numbers

def readings(answer: str) -> tuple[str, list[Reading]]:
    """(prepared text, every number read from it with its unit). Hours-and-minutes expressions give
    one 분 reading for the whole expression; the numbers inside them are not read again."""
    text = prepare(answer)
    out: list[Reading] = []
    taken: list[tuple[int, int]] = []
    for m in HOURS_RE.finditer(text):
        hours = to_decimal(m.group(1))
        minutes = to_decimal(m.group(2)) if m.group(2) else (Decimal(30) if m.group(3) else Decimal(0))
        out.append(Reading(hours * 60 + minutes, "분", "hours", m.group(0), m.start(), m.end()))
        taken.append((m.start(), m.end()))
    cells = table_units(text)
    for m in NUM_RE.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        value = to_decimal(m.group(0))
        unit, u_end = unit_after(text, m.end())
        if unit is not None:
            out.append(Reading(value, unit, "direct", text[m.start():u_end], m.start(), u_end))
            continue
        cell = next((c for c in cells if c[0] <= m.start() < c[1]), None)
        if cell is not None and cell[2]:
            for u in sorted(cell[2]):
                out.append(Reading(value, u, "table", m.group(0), m.start(), m.end()))
            continue
        out.append(Reading(value, None, None, m.group(0), m.start(), m.end()))
    out.sort(key=lambda r: (r.start, r.unit or ""))
    return text, out


def half_up(v: Decimal, places: int) -> Decimal:
    return v.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def value_matches(number, target) -> bool:
    """Rule 3 of the module docstring."""
    n, t = Decimal(str(number)), Decimal(str(target))
    if t == 0 or n == 0:
        return n == t
    if any(n == half_up(t, d) for d in (0, 1, 2)):
        return True
    if half_up(n, decimals(target)) == t:           # the number rounded like the target
        return True
    return abs(n - t) <= REL_TOL * abs(t)


def decimals(value) -> int:
    """Decimal places of a value as written (0.5 -> 1, 61.9 -> 1, 155 -> 0, 0.05 -> 2)."""
    exp = Decimal(str(value)).as_tuple().exponent
    return max(0, -exp) if isinstance(exp, int) else 0


def find(target: dict, text: str, reads: list[Reading]) -> Reading | None:
    """The first reading that matches the target (value and, when given, unit)."""
    unit = target.get("unit")
    for r in reads:
        if unit and r.unit != unit:
            continue
        if value_matches(r.value, target["value"]):
            return r
    return None


def snippet(text: str, r: Reading) -> str:
    a, b = max(0, r.start - SNIPPET), min(len(text), r.end + SNIPPET)
    s = ("…" if a else "") + text[a:r.start] + "[" + text[r.start:r.end] + "]" + text[r.end:b] + ("…" if b < len(text) else "")
    return " ".join(s.replace("|", " | ").split())


def report(q: dict, answer: str) -> list[dict]:
    """One entry per number target of the question (must_have_number, must_not_have_number, then
    note_number): {check, what, value, unit, found, match, how, context}, plus `role` when the target
    has one."""
    targets = [(check, t) for check in NUMBER_FIELDS for t in q.get(check) or []]
    if not targets:
        return []
    text, reads = readings(answer or "")
    out = []
    for check, t in targets:
        r = find(t, text, reads)
        entry = {"check": check, "what": t.get("what"), "value": t["value"], "unit": t.get("unit"),
                 "found": r is not None, "match": r.text if r else None, "how": r.how if r else None,
                 "context": snippet(text, r) if r else None}
        if t.get("role"):
            entry["role"] = t["role"]
        out.append(entry)
    return out


def verdicts(rep: list[dict]) -> dict[str, bool]:
    """must_have_number: every target found; must_not_have_number: none found (only the checks present).
    note_number entries never give a verdict."""
    out: dict[str, bool] = {}
    for check in ("must_have_number", "must_not_have_number"):
        rows = [x for x in rep if x["check"] == check]
        if rows:
            out[check] = all(x["found"] for x in rows) if check == "must_have_number" \
                else not any(x["found"] for x in rows)
    return out
