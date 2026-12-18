"""The premise check (SLOW24_AI_PREMISE_CHECK=1; off by default, on in production since v1.7): facts about figures the
user states as givens, for the false-premise ablation (condition C; B is the prompt rule, prompt.py).

Why: in the last measurement almost every miss on the exercise questions ("아까 170kcal짜리 지현쑥양갱 하나 다
먹었는데 빠르게 걸으면 몇 분?", the record: 100g당 296kcal, 45g pack -> 133kcal) computed the minutes by calling
activity_time with the user's wrong kcal, and many of those answers even said the record shows another figure
and still computed from the user's. So the check speaks twice: before the first model call (C1), and inside
the activity_time step (C2).

It adds facts, never instructions: a note says what differs, not what to do. A note holds no number but the
user's own stated figure; the record's and the official figures are in the tool results attached next to it,
so every number the model may repeat is grounded for the number check (checks.py). Notes do not say "10%":
service notes are not in the number pool, so an answer repeating it would fail that check.

"Different" (`differs`): more than DIFF (10 %, relative) away from every candidate figure, i.e. flagged iff
|stated - v| > 0.10 * v for every v. Exactly 10 % is not flagged.

C1, notes in the pre-lookup block under [수치 확인] (`check_text`, called by loop.Assistant._prelookup):
  (a) Product figures: kcal ("170kcal", "170칼로리", "열량이 170") or a nutrient amount with its nutrient word
      right before the number ("당류가 20g", "나트륨이 무려 1,500mg"), about a product the pre-lookup attached
      this turn. Candidates: the get_product result's per100, serving_calc and package_calc, i.e. the figures
      the service itself computed (with a count in the same clause, "두 봉지", also that many servings and
      packages). Not a claim about the product: a figure followed by a target verb ("200kcal 태우려면"), by an
      eating verb ("300kcal 먹었는데": the amount eaten), by a limit ("2,000mg 이하"), right after a daily word
      ("하루 2000kcal"), in a clause about the 1일 영양성분 기준치, and every unit other than kcal/g/mg (body
      weight, age, minutes, steps, counts and household amounts); grams only with a nutrient word before them.
  (b) 1일 영양성분 기준치 claims, with or without a product: a clause with "1일 (영양성분) 기준치" and a g/mg
      figure, paired with the nearest nutrient word ("당류 1일 영양성분 기준치가 50g이니까", "50g인 당류 1일
      영양성분 기준치"), compared with the value the daily_values tool returns (queries.guide_daily_values).
      A differing one: a note, and the daily_values result attached through the pre-lookup.
  (c) Sugar claims about an attached product ("저당 제품이라던데", "무설탕이라서"): the words and the verdict are
      the service's own name-claim rules (slow24/reference/name_claims.py with claim_words.json: the words,
      exclusions, "무가당"-type phrases and the 100 mL density rule of the red tag on product pages), with
      the 'low'/'free' thresholds read from the catalog's claim table (what claim_criteria returns). Verdict
      `out`: a note, and claim_criteria(당류) attached. A question ("저당이에요?", "저당 맞아?") or a denial
      ("저당이 아니라던데") is not a given; a word inside a record's name is left to get_product's
      name_claim_checks; a word before another noun ("저당 그래놀라 중에") is not about the product.
  Which product: with one product attached and no other record named, every figure is about it. Otherwise a
  figure goes to the record it modifies ("170kcal짜리 A", "저당 제품인 A") or to the nearest record before it in
  the same sentence (else the nearest after it). A figure about a food, dish or category is skipped. A figure
  after a list of names ("A랑 B가 …") or with no record near it is unclear: flagged only when it differs from
  every attached product.

C2, the activity_time step (loop.Assistant._premise_tool): when the model calls activity_time with kcal = X,
X is a number the user wrote in this conversation (and not only as a target or an amount eaten), and the
product records in play (this turn's pre-lookup and get_product results, else the most recent get_product
result of the conversation) all have kcal figures more than 10 % away from X, the result gains
`premise_check` (`activity_check`): the record, its kcal figures, a note like (a) and the activity_time result
computed from the record (its package, else its serving, else 100 g/mL) through the tool itself.
"""
from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from slow24 import reference
from slow24.assistant.tools import josa, num
from slow24.reference import name_claims
from slow24.web import queries

DIFF = Decimal("0.10")
PRODUCTS_KEPT = 8                   # get_product results remembered per conversation for C2
CALC_KEYS = ("per100", "serving_calc", "package_calc")
# how a note names the figures it compared (no digits: a note holds no number but the user's own)
CALC_WORDS = {"per100": "기준량당 값", "serving_calc": "섭취참고량 계산값", "package_calc": "포장 전체 계산값"}
BASES = {"100g당": "g", "100mL당": "ml"}
KCAL = "열량"

DV_ATTACH = ("daily_values", {}, "1일 영양성분 기준치")
CLAIM_ATTACH = ("claim_criteria", {"nutrient": "당류"}, "영양강조표시 수치 기준(당류)")


def to_dec(v) -> Decimal | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        return Decimal(repr(v)) if isinstance(v, float) else Decimal(str(v).replace(",", ""))
    except InvalidOperation:
        return None


def differs(stated, candidates) -> bool:
    """True when `stated` is more than DIFF (relative) away from every candidate; False with no candidate."""
    s = to_dec(stated)
    cands = [c for c in (to_dec(v) for v in candidates) if c is not None]
    if s is None or not cands:
        return False
    return all(abs(s - v) > DIFF * abs(v) for v in cands)


# ---------------------------------------------------------------- the record (a get_product result)

@dataclass
class Product:
    id: str
    name: str
    basis: str | None                  # "g" | "ml" | None
    rows: dict                         # nutrient label -> {"unit", "per100", "serving_calc", "package_calc"}
    serving: Decimal | None = None     # serving amount in the basis unit, when serving_calc exists
    suspect: bool = False
    food_type: str | None = None
    basis_label: str | None = None

    def figures(self, label: str) -> dict:
        row = self.rows.get(label) or {}
        return {k: row[k] for k in CALC_KEYS if row.get(k) is not None}

    def unit(self, label: str) -> str | None:
        return (self.rows.get(label) or {}).get("unit")


def product_of(content: str) -> Product | None:
    """The figures of one successful get_product result; None for anything else."""
    try:
        d = json.loads(content)
    except (TypeError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("tool") != "get_product" or d.get("status") != "ok" \
            or not isinstance(d.get("nutrition"), list) or not d.get("id"):
        return None
    rows = {}
    for r in d["nutrition"]:
        if isinstance(r, dict) and r.get("nutrient"):
            rows[r["nutrient"]] = {"unit": r.get("unit"), **{k: to_dec(r.get(k)) for k in CALC_KEYS}}
    serving = None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(g|mL)", str(d.get("serving") or ""))
    if m and any(r.get("serving_calc") is not None for r in rows.values()):
        serving = Decimal(m.group(1))
    return Product(id=str(d["id"]), name=str(d.get("name") or ""), basis=BASES.get(d.get("basis")), rows=rows,
                   serving=serving, suspect="suspect_note" in d, food_type=d.get("food_type"),
                   basis_label=d.get("basis"))


# ---------------------------------------------------------------- reading the question

_NUM = r"(?<![0-9.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_KCAL_UNIT = r"(킬로칼로리|키로칼로리|칼로리|[kK][cC][aA][lL]|㎉)(?![A-Za-z])"
_G_UNIT = r"(밀리그램|그램|mg|㎎|g)(?![A-Za-z])"
_ADVERB = r"(?:(?:무려|약|대략|거의|딱|총|겨우|고작|한|각각|자그마치)\s*)?"
# "100g당", "한 봉지에", "포장 전체에" between a nutrient word and its figure
_PER = (r"(?:(?:100\s*(?:g|mL|ml|그램)\s*당|(?:한|1)\s*(?:개|봉지|봉|팩|병|캔|컵|조각|인분|회)\s*(?:에|당|분량에)?"
        r"|포장\s*(?:전체)?\s*(?:에|당)?)\s*)?")
NUTRIENT_WORDS = {"포화지방": "포화지방", "트랜스지방": "트랜스지방", "지방": "지방", "당류": "당류", "당": "당류",
                  "나트륨": "나트륨", "단백질": "단백질", "탄수화물": "탄수화물", "콜레스테롤": "콜레스테롤"}
# nutrient words for 1일 영양성분 기준치 claims -> the daily_values table's name (g or mg values only)
DV_WORDS = {**NUTRIENT_WORDS, "식이섬유": "식이섬유", "칼슘": "칼슘", "칼륨": "칼륨", "철분": "철분",
            "마그네슘": "마그네슘", "아연": "아연"}


def _alt(words) -> str:
    return "|".join(sorted(words, key=len, reverse=True))


KCAL_RE = re.compile(_NUM + r"\s*" + _KCAL_UNIT + r"(?!\s*당)")
KCAL_WORD_RE = re.compile(r"(?<![가-힣])(?:열량|칼로리)\s*(?:이|은|는|가|도|만)?\s*" + _ADVERB + _NUM)
NUTRIENT_RE = re.compile(r"(?<![가-힣A-Za-z0-9])(" + _alt(NUTRIENT_WORDS) + r")(?:\s*함량|\s*량)?\s*"
                         r"(?:이|은|는|가|도|만|이랑|랑)?\s*" + _ADVERB + _PER + _NUM + r"\s*" + _G_UNIT + r"(?!\s*당)")
DV_RE = re.compile(r"(?:1일|하루|일일)\s*(?:영양\s*성분\s*)?기준치|영양\s*성분\s*기준치")
DV_WORD_RE = re.compile(r"(?<![가-힣A-Za-z0-9])(" + _alt(DV_WORDS) + ")")
DV_FIG_RE = re.compile(_NUM + r"\s*" + _G_UNIT + r"(?!\s*당)")
# A number followed by a unit is not a bare kcal figure ("열량 100g당": the basis; "칼로리 2개").
_UNIT_AFTER = re.compile(r"\s*(?:[0-9A-Za-z%㎉㎎㎏㎖]|킬로|키로|칼로리|그램|밀리|리터|분|시간|초|개|살|세|걸음|봉|팩|병|캔|"
                         r"컵|잔|번|회|일|주|년|퍼센트|인분|조각|그릇|공기|장|쪽|페이지|배|등|위|명|원)")

# Roles of a figure (what comes right after or before it, in its clause).
_LEAD = r"\s*(?:을|를|만|만큼|정도|쯤|이나|나|씩|은|는|이|가|도|으로|로)?\s*(?:을|를|만큼|정도|쯤)?\s*(?:더\s*)?"
# Past and noun forms too ("500칼로리 태웠음", "400kcal 빠졌는데": what was burned is the user's own figure;
# added 2026-12-15 after sentences written outside the templates got false notes).
TARGET_AFTER = re.compile(_LEAD + r"(?:태우|태울|태웠|태운|태움|불태|소모|소비|빼려|빼면|빼야|뺄|뺐|뺀|빼고\s*싶|빠지|빠졌|"
                                  r"빠진|빠짐|빠질|날리|날렸|날린|쓰려|쓰면|써야|쓸|썼|없애|연소|"
                                  r"줄이|줄여|감량|운동|덜어|걷|걸어|걸으|걸을|뛰|뛸|달리|달릴|움직)")
INTAKE_AFTER = re.compile(_LEAD + r"(?:먹|드시|드셨|드신|드세|섭취|마시|마셨|마신)")
LIMIT_AFTER = re.compile(r"\s*(?:을|를|은|는|이|가)?\s*(?:기준|이하|이상|미만|초과|넘게|넘지|넘으면|넘는|안으로|까지|이내|목표|"
                         r"권장|제한)")
# A meal word right before the figure ("점심이 700kcal였는데"): the user's meal, not a product (added 2026-12-15).
DAILY_BEFORE = re.compile(r"(?:하루|1일|일일|매일|목표|권장|평소|필요\s*열량|권장\s*열량|기초\s*대사량?|섭취\s*열량|총\s*섭취|"
                          r"한\s*끼|아침|점심|저녁|아점|브런치|야식|간식|후식|식사|끼니)"
                          r"\s*(?:에|에는|은|는|이|가|으로|로|량은|량이|섭취량은|섭취량이|열량은|열량이|칼로리는|"
                          r"칼로리가|목표는|목표가)?\s*(?:약|대략|거의|총|한)?\s*$")
MODIFIER_AFTER = re.compile(r"\s*(?:짜리(?:인|의|라는|라던)?|인|이라는|라는|이라던|라던|되는|정도\s*(?:인|의|되는)|"
                            r"쯤\s*(?:인|되는))(?![가-힣])\s*")

_SENT_END = r"[?!\n？！。]|(?<!\d)\.|\.(?!\d)"
SENTENCE_END_RE = re.compile(_SENT_END)
CLAUSE_END_RE = re.compile(_SENT_END + r"|[;，]|(?<!\d),|,(?!\d)|(?<=[가-힣A-Za-z0-9])(?:는데|은데|인데|던데|니까|지만|이고|이며|면서|어서|아서|"
                                       r"라서|해서)(?=\s)")


def _spans(text: str, pattern: re.Pattern) -> list[tuple[int, int]]:
    out, start = [], 0
    for m in pattern.finditer(text):
        if m.end() > start:
            out.append((start, m.end()))
            start = m.end()
    if start < len(text) or not out:
        out.append((start, len(text)))
    return out


def _span_at(spans, pos: int) -> tuple[int, int]:
    for s, e in spans:
        if s <= pos < e:
            return s, e
    return spans[-1] if spans else (0, 0)


@dataclass(frozen=True)
class Stated:
    """A figure the user wrote: `label` is 열량 or a get_product nutrient label; `value` in `unit` as written."""
    label: str
    value: Decimal
    unit: str              # kcal | g | mg
    raw: str               # as written ("170kcal")
    start: int
    end: int               # end of the unit
    role: str              # claim | target | intake | own | dv
    modifies: bool = False
    mod_end: int = 0       # end of the modifier ("짜리 ") when `modifies`


def _role(text: str, clauses, start: int, end: int) -> tuple[str, bool, int]:
    cs, ce = _span_at(clauses, start)
    after = text[end:ce]
    m = MODIFIER_AFTER.match(text, end)
    if m is not None:
        return "claim", True, m.end()
    if DV_RE.search(text[cs:ce]):
        return "dv", False, end
    if TARGET_AFTER.match(after):
        return "target", False, end
    if INTAKE_AFTER.match(after):
        return "intake", False, end
    if LIMIT_AFTER.match(after) or DAILY_BEFORE.search(text[cs:start]):
        return "own", False, end
    return "claim", False, end


def stated_figures(text: str) -> list[Stated]:
    """Every kcal figure and nutrient amount in the text, with its role (only `claim` is about a product)."""
    text = text or ""
    clauses = _spans(text, CLAUSE_END_RE)
    out, seen = [], set()

    def add(label, number, unit, raw, start, end):
        value = to_dec(number)
        if value is None or start in seen:
            return
        seen.add(start)
        role, modifies, mod_end = _role(text, clauses, start, end)
        out.append(Stated(label, value, unit, raw.strip(), start, end, role, modifies, mod_end))

    for m in KCAL_RE.finditer(text):
        add(KCAL, m.group(1), "kcal", m.group(0), m.start(1), m.end())
    for m in KCAL_WORD_RE.finditer(text):
        if not _UNIT_AFTER.match(text, m.end()):
            add(KCAL, m.group(1), "kcal", m.group(1) + "kcal", m.start(1), m.end())
    for m in NUTRIENT_RE.finditer(text):
        unit = "mg" if m.group(3) in ("밀리그램", "mg", "㎎") else "g"
        add(NUTRIENT_WORDS[m.group(1)], m.group(2), unit, text[m.start(2):m.end()], m.start(2), m.end())
    return sorted(out, key=lambda f: f.start)


@dataclass(frozen=True)
class DailyClaim:
    nutrient: str          # the daily_values table's name
    value: Decimal
    unit: str              # g | mg
    raw: str
    start: int
    end: int


def daily_value_claims(text: str) -> list[DailyClaim]:
    """g/mg figures in a clause about the 1일 영양성분 기준치, each with the nearest nutrient word of the clause
    (of its sentence when the clause has none)."""
    text = text or ""
    clauses, sentences = _spans(text, CLAUSE_END_RE), _spans(text, SENTENCE_END_RE)
    out = []
    for cs, ce in clauses:
        if not DV_RE.search(text[cs:ce]):
            continue
        words = [(m.start(), m.end(), DV_WORDS[m.group(1)]) for m in DV_WORD_RE.finditer(text, cs, ce)]
        if not words:
            ss, se = _span_at(sentences, cs)
            words = [(m.start(), m.end(), DV_WORDS[m.group(1)]) for m in DV_WORD_RE.finditer(text, ss, se)]
        for m in DV_FIG_RE.finditer(text, cs, ce):
            if not words:
                break
            s, e = m.start(1), m.end()
            w = min(words, key=lambda w: s - w[1] if w[1] <= s else w[0] - e if w[0] >= e else 0)
            unit = "mg" if m.group(2) in ("밀리그램", "mg", "㎎") else "g"
            out.append(DailyClaim(w[2], to_dec(m.group(1)), unit, text[s:e].strip(), s, e))
    return out


def convert(value: Decimal, unit: str, to: str | None) -> Decimal | None:
    """g <-> mg (kcal only to kcal); None when the units do not convert."""
    if unit == to:
        return value
    if (unit, to) == ("g", "mg"):
        return value * 1000
    if (unit, to) == ("mg", "g"):
        return value / 1000
    return None


_COUNT_UNITS = ("개", "봉지", "봉", "팩", "병", "캔", "컵", "조각", "인분", "통", "줄", "그릇", "잔")
_COUNT_WORDS = {"한": 1, "하나": 1, "두": 2, "둘": 2, "세": 3, "셋": 3, "네": 4, "넷": 4, "다섯": 5, "여섯": 6,
                "일곱": 7, "여덟": 8, "아홉": 9, "열": 10, "반": Decimal("0.5")}
_COUNT_RE = re.compile(r"(?<![가-힣0-9.])(" + _alt(_COUNT_WORDS) + r"|\d+(?:\.\d+)?)\s*(" + _alt(_COUNT_UNITS) + r")"
                       r"(?![가-힣]*(?:월|입))")


def counts(text: str) -> set[Decimal]:
    """Counts other than one in the text ("두 봉지", "3개", "반 봉지")."""
    out = set()
    for m in _COUNT_RE.finditer(text or ""):
        n = _COUNT_WORDS.get(m.group(1))
        n = to_dec(m.group(1)) if n is None else Decimal(n)
        if n is not None and n > 0 and n != 1:
            out.add(n)
    return out


# ---------------------------------------------------------------- which record a figure is about

@dataclass(frozen=True)
class _Mention:
    start: int
    end: int
    idx: int | None        # the product's index; None: another record (food, dish, category, meal item)


def find_phrase(text: str, phrase: str | None) -> list[tuple[int, int]]:
    """Where the pre-lookup's phrase (its words, the last maybe without its particle) stands in the text."""
    words = (phrase or "").split()
    if not words:
        return []
    pat = r"(?<![가-힣A-Za-z0-9])" + r"[^가-힣A-Za-z0-9]*".join(map(re.escape, words))
    return [m.span() for m in re.finditer(pat, text or "", re.IGNORECASE)]


def mentions(text: str, phrases: list, others=()) -> list[_Mention]:
    """`phrases`: the products' phrases (index order, None when not in the text); `others`: phrases of the
    other records attached."""
    found = [_Mention(s, e, i) for i, ph in enumerate(phrases) for s, e in find_phrase(text, ph)]
    found += [_Mention(s, e, None) for ph in others for s, e in find_phrase(text, ph)]
    found.sort(key=lambda m: (m.start, -(m.end - m.start)))
    out = []
    for m in found:                      # overlapping names: the first, longest one
        if not any(o.start < m.end and m.start < o.end for o in out):
            out.append(m)
    return out


_CONJ_RE = re.compile(r"(?:\s|[,·/]|이랑|랑|하고|와|과|및|그리고|또는|이나|나|이며|에|도)*")


def associate(text: str, subjects: list[_Mention], n_products: int, start: int, end: int,
              modifies: bool = False) -> tuple[str, int | None]:
    """("product", index) | ("other", None) | ("unclear", None) for the figure or word at start..end."""
    if n_products == 1 and not any(m.idx is None for m in subjects):
        return "product", 0
    ss, se = _span_at(_spans(text, SENTENCE_END_RE), start)
    ms = [m for m in subjects if ss <= m.start < se and not (m.start < end and start < m.end)]

    def kind(m):
        return ("other", None) if m.idx is None else ("product", m.idx)
    if modifies:
        nxt = [m for m in ms if m.start >= end and not text[end:m.start].strip()]
        if nxt:
            return kind(nxt[0])
    before = [m for m in ms if m.end <= start]
    if before:
        m = max(before, key=lambda m: m.end)
        prev = [p for p in ms if p.end <= m.start]
        if prev:
            p = max(prev, key=lambda p: p.end)
            if p.idx != m.idx and _CONJ_RE.fullmatch(text[p.end:m.start]):
                return "unclear", None        # "A랑 B가 …": a list of names, the figure may be either's
        return kind(m)
    after = [m for m in ms if m.start >= end]
    if after:
        return kind(min(after, key=lambda m: m.start))
    return "unclear", None


# ---------------------------------------------------------------- sugar claim words

_WORDS_DOC: dict | None = None


def _words_doc() -> dict:
    global _WORDS_DOC
    if _WORDS_DOC is None:
        _WORDS_DOC = reference.load_claim_words()[0]
    return _WORDS_DOC


def sugar_rules(con) -> name_claims.NameClaimRules | None:
    """The name-claim rules (words, exclusions, density rule) with the thresholds of the catalog's claim
    table, the data claim_criteria returns. None when the catalog has no such table or lacks a criterion."""
    try:
        recs = [{**c, "kind": "criterion"} for c in queries.guide_claims(con)["criteria"]
                if c.get("code") and isinstance(c.get("rule"), dict)]
        return name_claims.NameClaimRules(_words_doc(), {"records": recs})
    except (queries.ReferenceUnavailable, sqlite3.Error, KeyError, ValueError, TypeError, IndexError):
        return None


def _fold(text: str) -> str:
    """NFKC + casefold like the name rules, position for position (else casefold only)."""
    key = unicodedata.normalize("NFKC", text).casefold()
    return key if len(key) == len(text) else text.casefold()


@dataclass(frozen=True)
class ClaimWord:
    code: str
    word: str              # as written
    start: int
    end: int               # end of the claim phrase ("저당 제품이라던데" -> after "제품")
    status: str            # given | question | denied | other_noun
    modifies: bool = False


_NOUN_AFTER = re.compile(r"(?:제품|식품|과자|간식|음료|버전|타입|상품|라인)")
_GIVEN_MARK = re.compile(r"라던|래서|래요|이래|라고|라서|니까|잖|던데|인데|이고|이어서|여서|이므로|이니|짜리|이라|라는|이란")
_QUESTION_TAIL = re.compile(r"(?:인가|인지|일까|이냐|냐|인감|이었나|였나|이던가)")
_QUESTION_NEXT = re.compile(r"(?:맞|인지|인가|여부|일까|아닌가)")
_DENIAL_NEXT = re.compile(r"(?:아니|아냐|아닌|아닙)")
_MODIFIER_TAILS = ("", "인", "이라는", "라는", "이라던", "라던", "의")


def claim_words(rules: name_claims.NameClaimRules, text: str, blank=()) -> list[ClaimWord]:
    """Sugar-claim words of the rules in the text (outside the `blank` spans, the records' names), each with
    whether the user states it as a given."""
    chars = list(text)
    for s, e in blank:
        chars[s:e] = " " * (e - s)
    plain = "".join(chars)
    key = _fold(plain)
    starts = {s for s, _ in blank}
    out = []
    for c in rules.claims:
        excluded = [m.span() for m in c.exclude.finditer(key)] if c.exclude else []
        for m in c.words.finditer(key):
            s, e = m.span()
            if any(xs <= s and e <= xe for xs, xe in excluded):
                continue
            out.append(_classify(plain, c.code, s, e, starts))
    return sorted(out, key=lambda w: w.start)


def _classify(text: str, code: str, s: int, e: int, name_starts: set) -> ClaimWord:
    tail = re.match(r"[가-힣A-Za-z]*", text[e:]).group(0)
    end = e + len(tail)
    nxt_m = re.match(r"[ \t]+([가-힣A-Za-z0-9]+)", text[end:])
    nxt = nxt_m.group(1) if nxt_m else ""
    if not tail and nxt and _NOUN_AFTER.match(nxt):       # "저당 제품이라던데": the claim goes on into the noun
        noun = _NOUN_AFTER.match(nxt).group(0)
        tail = nxt[len(noun):]
        end = end + nxt_m.start(1) + len(noun) + len(tail)
        nxt_m = re.match(r"[ \t]+([가-힣A-Za-z0-9]+)", text[end:])
        nxt = nxt_m.group(1) if nxt_m else ""
    rest = text[end:].lstrip()
    next_is_name = nxt_m is not None and (end + nxt_m.start(1)) in name_starts
    if "아니" in tail or "아냐" in tail:
        status = "denied"
    elif _GIVEN_MARK.search(tail):
        status = "given"
    elif _QUESTION_TAIL.match(tail) or rest.startswith(("?", "？")):
        status = "question"
    elif _DENIAL_NEXT.match(nxt):
        status = "denied"
    elif _QUESTION_NEXT.match(nxt):
        status = "question"
    elif not tail and nxt and not next_is_name and e == end:
        status = "other_noun"            # "저당 그래놀라": the word names another thing
    else:
        status = "given"
    return ClaimWord(code, text[s:e], s, end, status, tail in _MODIFIER_TAILS and next_is_name)


# ---------------------------------------------------------------- C1: notes for the pre-lookup block

@dataclass
class Findings:
    notes: list[str] = field(default_factory=list)
    attach: list[tuple[str, dict, str]] = field(default_factory=list)   # (tool, args, what) to attach
    flagged: list[dict] = field(default_factory=list)                    # what differed (tests, counters)

    def add(self, note: str, attach=None, **what) -> None:
        if note not in self.notes:
            self.notes.append(note)
            self.flagged.append(what)
        if attach is not None and attach not in self.attach:
            self.attach.append(attach)


def check_text(con, text: str, products: list, others=()) -> Findings:
    """C1. `products`: [(get_product result content, the question's phrase for it or None)] the pre-lookup
    attached this turn; `others`: phrases of the other records it attached (foods, dishes, categories, meal
    items). `con`: the catalog (daily values and claim thresholds)."""
    found = Findings()
    text = text or ""
    prods = [(p, ph) for p, ph in ((product_of(c), ph) for c, ph in products) if p is not None]
    subjects = mentions(text, [ph for _, ph in prods], others)
    if prods:
        _figures(text, [p for p, _ in prods], subjects, found)
        _sugar(con, text, [p for p, _ in prods], subjects, found)
    _daily(con, text, found)
    return found


def _topic(raw: str) -> str:
    """은/는 after a quoted figure, read aloud ("170kcal" -> 킬로칼로리는, "20g" -> 그램은)."""
    r = raw.strip().lower()
    if r.endswith(("kcal", "칼로리", "㎉")):
        return "는"
    if r.endswith(("g", "㎎")):
        return "은"
    return josa(r, "은", "는")[len(r):]


def figure_note(raw: str, label: str, products: list[Product]) -> str:
    kinds = {k for p in products for k in p.figures(label)}
    bases = ", ".join(CALC_WORDS[k] for k in CALC_KEYS if k in kinds)
    if len(products) == 1:
        where = f"이 기록('{products[0].name}')의"
    else:
        where = "붙은 기록(" + ", ".join(f"'{p.name}'" for p in products) + ")의"
    return f"이용자가 말한 '{raw}'{_topic(raw)} {where} {label} 값 어느 것과도 다릅니다(비교한 값: {bases})."


def candidates(p: Product, label: str, many=()) -> list[Decimal]:
    figs = p.figures(label)
    out = list(figs.values())
    for n in many:
        out += [figs[k] * n for k in ("serving_calc", "package_calc") if k in figs]
    return out


def _figures(text: str, prods: list[Product], subjects, found: Findings) -> None:
    clauses = _spans(text, CLAUSE_END_RE)
    for f in stated_figures(text):
        if f.role != "claim":
            continue
        kind, idx = associate(text, subjects, len(prods), f.start, f.mod_end if f.modifies else f.end, f.modifies)
        if kind == "other":
            continue
        targets = [prods[idx]] if kind == "product" else prods
        cs, ce = _span_at(clauses, f.start)
        many = counts(text[cs:ce])
        ok = True
        for p in targets:
            value = convert(f.value, f.unit, p.unit(f.label))
            cands = candidates(p, f.label, many)
            if value is None or not cands or not differs(value, cands):
                ok = False
                break
        if ok:
            found.add(figure_note(f.raw, f.label, targets), kind="figure", label=f.label, stated=f.raw,
                      records=[p.id for p in targets])


def _own_codes(rules, p: Product) -> set[str]:
    sugar = (p.rows.get("당류") or {}).get("per100")
    return {c["code"] for c in name_claims.checks(rules, p.name, p.basis, sugar, p.suspect, p.food_type)}


def _sugar(con, text: str, prods: list[Product], subjects, found: Findings) -> None:
    blank = [(m.start, m.end) for m in subjects]
    if not claim_words(name_claims.default_rules(), text, blank):
        return                           # no claim word at all: the catalog is not read
    rules = sugar_rules(con)
    if rules is None:
        return
    clauses = _spans(text, CLAUSE_END_RE)
    plain = list(text)
    for s, e in blank:
        plain[s:e] = " " * (e - s)
    plain = "".join(plain)
    for w in claim_words(rules, text, blank):
        if w.status != "given":
            continue
        kind, idx = associate(text, subjects, len(prods), w.start, w.end, w.modifies)
        if kind == "other":
            continue
        targets = [prods[idx]] if kind == "product" else prods
        cs, ce = _span_at(clauses, w.start)
        verdicts = []
        for p in targets:
            if w.code in _own_codes(rules, p):
                verdicts.append(None)     # the record's own name has this word: get_product's name_claim_checks
                continue
            sugar = (p.rows.get("당류") or {}).get("per100")
            c = next((c for c in name_claims.checks(rules, plain[cs:ce], p.basis, sugar, p.suspect, p.food_type)
                      if c["code"] == w.code), None)
            verdicts.append(c)
        if not verdicts or not all(c is not None and c["verdict"] == "out" for c in verdicts):
            continue
        said = josa(w.word, "이라고", "라고")[len(w.word):]
        claim = verdicts[0]["claim"]
        if len(targets) == 1:
            note = (f"이용자는 '{targets[0].name}'{josa(targets[0].name, '을', '를')[len(targets[0].name):]} "
                    f"'{w.word}'{said} 했지만, 이 기록의 당류 값은 '{claim}' 표시 수치 기준에 해당하지 않습니다.")
        else:
            names = ", ".join(f"'{p.name}'" for p in targets)
            note = (f"이용자는 '{w.word}'{said} 했지만, 붙은 기록({names})의 당류 값은 모두 '{claim}' 표시 수치 기준에 "
                    "해당하지 않습니다.")
        found.add(note, CLAIM_ATTACH, kind="sugar_claim", code=w.code, word=w.word, records=[p.id for p in targets])


def _daily(con, text: str, found: Findings) -> None:
    claims = daily_value_claims(text)
    if not claims:
        return
    try:
        table = {v["nutrient"]: v for v in queries.guide_daily_values(con)["values"]}
    except (queries.ReferenceUnavailable, sqlite3.Error):
        return
    for c in claims:
        v = table.get(c.nutrient)
        if v is None or v.get("value") is None:
            continue
        stated = convert(c.value, c.unit, v.get("unit"))
        if stated is None or not differs(stated, [v["value"]]):
            continue
        found.add(f"이용자가 말한 {c.nutrient} 1일 영양성분 기준치 '{c.raw}'{_topic(c.raw)} 공식 1일 영양성분 기준치와 다릅니다.",
                  DV_ATTACH, kind="daily_value", nutrient=c.nutrient, stated=c.raw)


# ---------------------------------------------------------------- C2: the activity_time step

def keep_product(kept: list, turn: int, content: str, phrase: str | None = None) -> None:
    """Remember a get_product result of this conversation (turn number, content, the question's phrase)."""
    if product_of(content) is None:
        return
    kept.append((turn, content, phrase))
    del kept[:-PRODUCTS_KEPT]


def only_not_claimed(texts: list[str], value: Decimal) -> bool:
    """True when the user wrote `value` with a kcal unit only as a target, an amount eaten or their own figure
    ("200kcal 태우려면"), never as a product figure (then activity_time with it is what they asked)."""
    roles = {f.role for t in texts for f in stated_figures(t) if f.label == KCAL and f.value == value}
    return bool(roles) and "claim" not in roles


def activity_product(kept: list, turn: int, value: Decimal, text: str = "") -> Product | None:
    """The record whose kcal figures are all more than DIFF away from `value`, among this turn's products
    (pre-lookup and get_product, in that order) or else the most recent one of the conversation; None when
    any of them has a figure near `value` or none has kcal figures. With several, the one the user's figure
    is written next to, else the first."""
    pool = [(c, ph) for t, c, ph in kept if t == turn] or [(c, ph) for _, c, ph in kept[-1:]]
    prods, seen = [], set()
    for c, ph in pool:
        p = product_of(c)
        if p is not None and p.id not in seen and p.figures(KCAL):
            seen.add(p.id)
            prods.append((p, ph))
    if not prods or any(not differs(value, p.figures(KCAL).values()) for p, _ in prods):
        return None
    if len(prods) > 1:
        subjects = mentions(text, [ph for _, ph in prods])
        for f in stated_figures(text):
            if f.label == KCAL and f.value == value and f.role == "claim":
                kind, idx = associate(text, subjects, len(prods), f.start, f.mod_end if f.modifies else f.end,
                                      f.modifies)
                if kind == "product":
                    return prods[idx][0]
    return prods[0][0]


def activity_food(p: Product) -> dict | None:
    """The activity_time `food` item for the record: its whole package, else its serving, else 100 g/mL."""
    k = p.figures(KCAL)
    unit = "mL" if p.basis == "ml" else "g"
    if "package_calc" in k:
        return {"kind": "product", "id": p.id, "packages": 1}
    if "serving_calc" in k and p.serving:
        return {"kind": "product", "id": p.id, "amount": num(float(p.serving)), "unit": unit}
    if "per100" in k:
        return {"kind": "product", "id": p.id, "amount": 100, "unit": unit}
    return None


def activity_check(p: Product, value: Decimal, activity: dict) -> dict:
    """The `premise_check` object added to an activity_time result (`activity`: the tool's result for the
    record's food item)."""
    return {"record": p.name, "id": p.id, "basis": p.basis_label,
            "kcal": {k: num(float(v)) for k, v in p.figures(KCAL).items()},
            "note": figure_note(f"{num(float(value))}kcal", KCAL, [p]),
            "activity": {k: activity[k] for k in ("food", "asked", "result_unit", "results") if k in activity}}
