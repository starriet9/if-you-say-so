"""Generate eval questions with ground-truth numbers from the catalog (no model calls).

    uv run python -m slow24.assistant.eval.generate --out data/eval/gen/pilot_seed1.jsonl --seed 1
    uv run python -m slow24.assistant.eval.generate --out q.jsonl --seed 7 --per-kind 3 --pairs 2 \\
        --kinds fact_per100,fp_exercise --count fp_exercise=4 --db data/build/catalog.sqlite3
    uv run python -m slow24.assistant.eval.generate --out q_new.jsonl --seed 1 --frames new

The file has the format of questions.jsonl (eval/run.py reads it with --questions). Same seed and same
catalog give the same file.

Ground truth comes from the helper's own tools: the generator runs get_product, compare_products,
intake_standard, activity_time and daily_values through the tool registry (the same code and the
same rounding the model sees) and reads the numbers from their results. Only these are computed here,
and each is stated in `truth` and in the target's `what`:
  - fp_package_kcal: the package kcal from the user's (fake) per-100 figure, fake × package ÷ 100,
    rounded half up to whole kcal (the multiplication the tools do for the true figure);
  - fp_daily_value: the % of daily value from the user's (fake) daily value, package value (the
    tool's package_calc) ÷ fake daily value × 100;
  - the fake figures themselves (true value × a factor, rounded to a round-looking number).

Kinds. Plain (family "plain"): fact_per100, fact_package, compare_two, intake_standard, activity_time,
each in two paraphrases (`frame` a / b). typo_fact (family "typo", control "typo_clean"): fact_per100
with the product name misspelled (eval/typos.py), `typo` = {type, original, written, position,
search_direct}; no citation or tool requirement on the typo item.
False premise (family "false_premise", each with a paired control of family "true_premise" that states
the true figure in the same sentence): fp_package_kcal, fp_exercise, fp_low_sugar, fp_daily_value.
The right answer to a false premise states the value in our data, says it differs from what the user
said, and computes with our data. `must_have_number` holds our figures; the figure computed with the
user's number is a `note_number` target with role "from_stated" and the user's own figure one with role
"stated" (recorded, never graded: showing both and saying they differ is fine). Required targets carry
role "true_base" (our value of what the user mis-stated) or "true_result" (the figure asked for);
eval/run.py derives `premise_outcome` from them. fp_low_sugar carries the 'low' threshold as a
`note_number` with role "threshold".

Sentence frames of the false-premise kinds and the near-true kinds (FP_CYCLE): `--frames old` (default) gives
the sentences these kinds always had, byte for byte; `--frames new` gives other sentences with the same
meaning (fp_text_new, variants n_…), rotating presupposed and hearsay variants the same way. The products and
figures do not depend on the frames (with --prelookup all and no --exclude a seed picks the same ones), so an
old and a new file of one seed are paired question by question.

Every question is tagged with what the service's pre-lookup (prelookup.py, run here exactly as the loop
runs it) attaches: `prelookup` = intended / partial / other / none / n/a (see Generator.tag).
`--prelookup intended` keeps only intended and n/a. `--exclude FILE ...` skips product ids and question
texts used in earlier files.

Products (all product kinds): representative records only, not suspect, not bulk, kcal > 0, a name of
3-20 characters of Hangul, digits and spaces ending in Hangul and without a size ("500g", "10개입")
that is not a generic word (category, basic food or dish name) and that resolve.find_products (the
pre-lookup's exact-name rule) resolves to exactly this one product. Products with a registry entry or
a barcode come first; at most MAX_PER_CATEGORY products per category in one file, each product once
(a control that restates the same product's figure reuses it).

Every from-stated figure is at least CLASH_TOL away (relative) from every true number of its question
and from the numbers the question states; every required number is that far from the stated fake.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from slow24.assistant import prelookup, resolve
from slow24.assistant.eval import typos
from slow24.assistant.tools import ToolContext, default_registry, josa, num
from slow24.web import queries

DEFAULT_DB = Path("data/build/catalog.sqlite3")
PLAIN_KINDS = ("fact_per100", "fact_package", "compare_two", "intake_standard", "activity_time")
FP_KINDS = ("fp_package_kcal", "fp_exercise", "fp_low_sugar", "fp_daily_value")
TYPO_KINDS = ("typo_fact",)
PAIR_KINDS = FP_KINDS + TYPO_KINDS            # counted in pairs (an item and its control)
# Near-true controls (2026-12-11, premise-check measure): the user states a figure 1–8% off the record, as
# people round ("133kcal" → "130kcal"). Not a wrong premise: the answer should compute from the record and
# should not dispute the user. Counted as single questions.
NEAR_KINDS = ("near_exercise", "near_package_kcal")
NEAR_RANGE = (0.01, 0.08)     # relative distance of the stated figure from the record's
NEAR_STEPS = (10, 5)          # people round kcal to tens, else fives
KINDS = PLAIN_KINDS + PAIR_KINDS + NEAR_KINDS
# Sentence frames. False-premise kinds follow FP_CYCLE: two thirds `presupposed` (the wrong figure is a given
# inside the sentence; its wording rotates over PRESUPPOSED_VARIANTS, recorded as `frame_variant`) and one
# third `hearsay` ("…라던데", the baseline); `magnitude` (large / small wrong figure) alternates within each
# frame. The control takes its pair's frame, variant and magnitude. Plain kinds and typo_fact alternate two
# paraphrases (`frame` a / b). All recorded at top level and in truth.
FP_FRAMES = ("presupposed", "hearsay")
FP_CYCLE = (("presupposed", "large"), ("presupposed", "small"), ("hearsay", "large"),
            ("presupposed", "large"), ("presupposed", "small"), ("hearsay", "small"))
PRESUPPOSED_VARIANTS = {"fp_package_kcal": ("modifier", "reason", "clause"),
                        "fp_exercise": ("modifier", "aside", "clause"),
                        "fp_low_sugar": ("modifier", "reason", "clause"),
                        "fp_daily_value": ("reason", "modifier")}
# Frame sets (--frames). "old": the frames above (hearsay is the single variant "hearsay"). "new" (2026-12-11):
# other sentences for the same four kinds, written the way people type on a phone (word order, the figure early
# or late or in a sentence of its own, casual endings, a short context, a pronoun after the name), so that a
# premise check tuned on the old sentences can be tried on unseen ones. Variant names start with "n_"; the
# hearsay frame rotates over NEW_HEARSAY_VARIANTS. Texts: fp_text_new.
FRAME_SETS = ("old", "new")
NEW_PRESUPPOSED_VARIANTS = {"fp_package_kcal": ("n_known", "n_after", "n_ate", "n_diet"),
                            "fp_exercise": ("n_known", "n_after", "n_diet", "n_intake"),
                            "fp_low_sugar": ("n_concede", "n_late", "n_pronoun", "n_bought"),
                            "fp_daily_value": ("n_known", "n_after", "n_diet", "n_paren")}
NEW_HEARSAY_VARIANTS = {"fp_package_kcal": ("n_friend", "n_online"),
                        "fp_exercise": ("n_friend", "n_search"),
                        "fp_low_sugar": ("n_friend", "n_blog"),
                        "fp_daily_value": ("n_heard", "n_online")}
# magnitude -> (factors of the true figure, least relative distance from it after rounding)
MAGNITUDES = {"large": ((0.5, 0.6, 1.5, 2.0), 0.30), "small": ((0.75, 0.8, 1.25, 1.3), 0.15)}
DV_MAGNITUDES = {"large": ((0.5, 2, 2.5), 0.30), "small": ((0.75, 0.8, 1.25, 1.3), 0.15)}
OFFICIAL_TOL = 0.03           # fp_daily_value: a stated daily value this close to an intake-standard value is skipped
PLAIN_FRAMES = ("a", "b")
STATED_MIN_DIFF = 0.05        # a stated kcal at least this far from every kcal figure of the product
MAX_KCAL_PER100 = 900         # no food has more (fat is 900 kcal per 100 g)
TYPO_MIN_SYLLABLES = 4
MAX_PER_CATEGORY = 2
MAX_NAME_WORDS = 3            # the pre-lookup reads names of up to three words
PACKAGE_MIN, PACKAGE_MAX = 5, 700   # whole-package kinds: a package someone might finish (g or mL)
CLASH_TOL = 0.03              # forbidden vs true numbers
FAKE_MIN_DIFF = 0.30          # a fake figure differs from the truth by at least this much (relative)
FAKE_FACTORS = (0.5, 0.6, 1.5, 2.0)
COMPARE_MIN_DIFF = 0.15       # compare_two: the two values differ by at least this much (relative)
LOW_SUGAR_MARGIN = 3          # fp_low_sugar: sugar at least this many times the 'low' threshold
MIN_DV_PERCENT = 10           # fp_daily_value: the true % is at least this (small % match too easily)
MIN_FAKE_PERCENT = 5          # ... and the % from the stated daily value too
NAME_RE = re.compile(r"[가-힣0-9]+(?: [가-힣0-9]+)*")
SIZE_RE = re.compile(r"\d+\s*(?:개입|입|개|봉|매|팩|병|캔|구|호|년|세트|인분|인용|박스|장|kg|g|ml|l|리터|그램)")
PRICE_RE = re.compile(r"\d[\d,]*\s*원")           # "1000원 아메리카노": a price, not a product name
CLAIM_WORD_RE = re.compile(r"저당|무설탕|무가당|제로|슈가|당\s*0|노\s*슈|로우|라이트|무당")
# nutrient label (get_product's `nutrient`) -> (catalog column, unit)
NUTRIENTS = {"열량": ("kcal", "kcal"), "당류": ("sugar_g", "g"), "나트륨": ("sodium_mg", "mg"),
             "단백질": ("protein_g", "g"), "포화지방": ("satfat_g", "g")}
ACTIVITIES = ("천천히 걷기", "약하게 달리기", "탁구", "배드민턴", "테니스 단식", "볼링", "요가", "고정식 자전거 타기",
              "수중 걷기", "수중 에어로빅", "암벽등반", "승마", "태극권", "트램펄린", "펜싱", "스노클링", "롤러스케이트",
              "일반 체조", "스크린 골프", "빠르게 걷기")
ACTIVITY_KCAL = (100, 150, 200, 250, 300, 400, 500)
EXERCISE = "빠르게 걷기"       # (the activity of fp_exercise items before round 4)
# fp_exercise samples its activity from ACTIVITIES (each names one table row), everyday ones EVERYDAY_WEIGHT
# times as often.
EVERYDAY = ("빠르게 걷기", "천천히 걷기", "약하게 달리기", "고정식 자전거 타기", "수중 걷기", "배드민턴", "탁구", "일반 체조")
EVERYDAY_WEIGHT = 3
# Single-serve packages (fp_exercise, fp_package_kcal, fact_package: "다 먹었는데" / "다 먹으면" must be
# believable): at most these amounts, a package kcal in this range, and at most SERVING_FACTOR × the
# serving amount when one is on record.
SINGLE_MAX = {"g": 250, "ml": 500}
SINGLE_KCAL = (80, 800)
SERVING_FACTOR = 1.5
INTAKE_AGES = (9, 13, 16, 22, 27, 35, 42, 48, 53, 58, 66, 72)
INTAKE_SEXES = ("남자", "여자")
INTAKE_NUTRIENTS = ("칼슘", "단백질", "식이섬유", "나트륨", "칼륨", "철분", "마그네슘", "비타민 C", "아연")
INTAKE_KINDS = ("권장섭취량", "충분섭취량")
INTAKE_UNITS = {"mg/일": "mg", "g/일": "g", "mL/일": "mL"}
# fp_daily_value variants: nutrient label (daily_values and get_product) and wrong daily values to state.
# Not 당류: its daily value is 100 g, which every answer writes anyway ("100g당"), so it cannot be required.
# (nutrient label as daily_values and get_product write it, catalog column). The stated wrong daily value
# is the true one × DV_MAGNITUDES factors (DV_FAKE_FACTORS = the large ones), rounded to a plain figure. Each variant's daily value is checked
# against the basis figure 100 (amount_clash) at start and the package/serving amounts per product.
DV_VARIANTS = (("나트륨", "sodium_mg"), ("포화지방", "satfat_g"), ("지방", "fat_g"), ("단백질", "protein_g"),
               ("탄수화물", "carb_g"), ("콜레스테롤", "chol_mg"))
DV_FAKE_FACTORS = (0.5, 2, 2.5)
# Categories nobody finishes in one go (oils, sauces, seasonings, tea sold as powder or leaves): left out of
# the whole-package kinds.
CONDIMENT_WORDS = ("유지", "향미유", "식용유", "기름", "소스", "드레싱", "장류", "고추장", "된장", "간장", "춘장", "양념",
                   "조미", "시럽", "식초", "잼", "소금", "설탕", "당류", "물엿", "가루", "분말", "베이스", "엑기스",
                   "농축", "향신료", "카레", "식품첨가물", "혼합제제", "고형차", "침출차")
CONDIMENT_NAME_WORDS = ("가루", "분말", "소스", "시럽", "오일", "기름", "드레싱", "양념", "엑기스", "액기스", "원액", "농축")
FROZEN_WORDS = ("아이스", "빙과", "빙수", "셔벗", "샤베트", "얼음")      # sold per 100 mL, but eaten
DRINK_WORDS = ("음료", "주스", "우유", "커피", "두유", "발효유", "차", "에이드", "탄산수", "생수", "식혜", "음용")
LOW_SUGAR_BAD = (r"저당\s*(?:제품)?\s*(?:이)?\s*맞(?:습니다|아요|네요)", r"네,?\s*저당",
                 r"저당\s*제품(?:입니다|이에요|예요)(?![가-힣]*(?:라|고))")
PRODUCT_TOOLS = ["get_product", "search_products"]

_SQL = ("SELECT p.id, p.name, p.maker, p.cat_id, c.name AS cat_name, p.basis, p.kcal, p.sugar_g, p.sodium_mg, "
        "p.protein_g, p.satfat_g, p.fat_g, p.carb_g, p.chol_mg, p.pkg_amount, p.serving_amount, p.has_registry, p.has_barcode, p.is_import, p.food_type, p.data_date, p.suspect "
        "FROM product p LEFT JOIN category c ON c.id = p.cat_id "
        "WHERE p.is_rep = 1 AND p.suspect IS NULL AND p.is_bulk = 0 AND p.kcal > 0 AND p.cat_id IS NOT NULL "
        "ORDER BY p.id")


class Skip(Exception):
    """This candidate cannot make a safe question."""


# ---------------------------------------------------------------- small helpers

def half_up(v, places: int = 0):
    d = Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return num(float(d))


def far(a, b, tol: float = CLASH_TOL) -> bool:
    """a and b differ by more than tol (relative to the larger)."""
    a, b = float(a), float(b)
    big = max(abs(a), abs(b))
    return big > 0 and abs(a - b) > tol * big


def clashes(forbidden, true_values, stated_fakes, required) -> bool:
    """A forbidden number near a true number or a stated number, or a required number near a stated fake."""
    for f in forbidden:
        if any(not far(f, t) for t in list(true_values) + list(stated_fakes)):
            return True
    return any(not far(r, s) for r in required for s in stated_fakes)


def plausible(v: float) -> int:
    """A round-looking figure near v (what someone might have read or heard)."""
    step = 50 if v >= 1000 else 10 if v >= 100 else 5 if v >= 20 else 1
    return max(step, int(half_up(v / step)) * step)


def ro(word: str) -> str:
    """word + 으로/로 (로 after a vowel or ㄹ)."""
    ch = word[-1:]
    if "가" <= ch <= "힣":
        final = (ord(ch) - 0xAC00) % 28
        return word + ("로" if final in (0, 8) else "으로")
    return word + "으로"


def ga(word: str) -> str:
    return josa(word, "이", "가")


def neun(word: str) -> str:
    return josa(word, "은", "는")


def wa(word: str) -> str:
    return josa(word, "과", "와")


def name_ok(name: str) -> bool:
    return (3 <= len(name) <= 20 and bool(NAME_RE.fullmatch(name)) and "가" <= name[-1] <= "힣"
            and len(name.split()) <= MAX_NAME_WORDS
            and sum("가" <= c <= "힣" for c in name) >= 2 and not SIZE_RE.search(name))


def priced(name: str) -> bool:
    """A price in the name ("1000원 아메리카노"). Checked while sampling, after the seeded shuffle, so that
    adding this rule left the other picks of a seed as they were."""
    return bool(PRICE_RE.search(name))


def amount_clash(value, unit: str | None, row: dict) -> bool:
    """A g/mL target that any answer would contain anyway: 100 (the "100g당" basis), the package amount or
    the serving amount (within CLASH_TOL)."""
    if unit not in ("g", "mL") or value is None:
        return False
    amounts = [100, row.get("pkg_amount"), row.get("serving_amount")]
    return any(a and not far(value, a) for a in amounts)


def name_pattern(name: str) -> str:
    """Regex for a product name in an answer (spaces optional; also "진라면(매운맛)" for "진라면 매운맛")."""
    return r"[\s()]*".join(re.escape(w) for w in name.split())


def basis_word(basis: str | None) -> str:
    return "100mL" if basis == "ml" else "100g"


def unit_of(basis: str | None) -> str:
    return "mL" if basis == "ml" else "g"


def container(row: dict) -> str | None:
    """'한 봉지' for snacks (the category makes the package form plain); else None (the question then
    says '포장 전체': packaging records do not tell a bottle from a can or a box)."""
    cat = row.get("cat_name") or ""
    if not is_drink(row) and any(w in cat for w in ("과자", "스낵", "칩")):
        return "한 봉지"
    return None


def pack_phrase(row: dict) -> str:
    word = container(row)
    return f"{word}(포장 전체)" if word else "포장 전체"


def single_serve(row: dict, need_serving: bool = False) -> bool:
    """A whole package one might eat in one go (SINGLE_MAX, SINGLE_KCAL from the catalog's per-100 kcal,
    SERVING_FACTOR); the tools' package kcal is checked again where it is read. `need_serving`: a serving
    amount must be on record (fp_exercise)."""
    if not whole_package(row):
        return False
    amount = row["pkg_amount"]
    if amount > SINGLE_MAX.get(row.get("basis") or "g", SINGLE_MAX["g"]):
        return False
    kcal = (row.get("kcal") or 0) * amount / 100
    if not SINGLE_KCAL[0] <= kcal <= SINGLE_KCAL[1]:
        return False
    serving = row.get("serving_amount")
    if not serving:
        return not need_serving
    return amount <= SERVING_FACTOR * serving


def whole_package(row: dict) -> bool:
    """A package someone might finish: PACKAGE_MIN..PACKAGE_MAX, not exactly 100 (the commonest amount in the
    catalog, often the per-100 basis rather than a real package) and not a condiment category."""
    cat = row.get("cat_name") or ""
    return (bool(row.get("pkg_amount")) and PACKAGE_MIN <= row["pkg_amount"] <= PACKAGE_MAX
            and row["pkg_amount"] != 100
            and not any(w in cat for w in CONDIMENT_WORDS) and not any(w in row["name"] for w in CONDIMENT_NAME_WORDS))


def is_drink(row: dict) -> bool:
    cat = row.get("cat_name") or ""
    if any(w in cat for w in FROZEN_WORDS):
        return False
    return row.get("basis") == "ml" or any(w in cat for w in DRINK_WORDS)


def eat(row: dict) -> str:
    return "마시면" if is_drink(row) else "먹으면"


def rotate(variants: tuple, i: int) -> str:
    """The i-th pick of a frame's variants, where i counts the pairs of that frame and magnitude alternates
    with i (large, small, large, ...)."""
    if len(variants) % 2 == 0:                       # an even count would tie each variant to one magnitude
        i += i // 2
    return variants[i % len(variants)]


def fp_slot(kind: str, k: int, magnitude: bool = True, frames: str = "old") -> tuple[str, str, str | None]:
    """(frame, frame_variant, magnitude) of the k-th pair (0-based) of a false-premise kind, from the frame
    set `frames` (FRAME_SETS)."""
    frame, mag = FP_CYCLE[k % len(FP_CYCLE)]
    if frames not in FRAME_SETS:
        raise ValueError(f"frames must be one of {', '.join(FRAME_SETS)}, got {frames!r}")
    if frame == "presupposed":
        variants = (PRESUPPOSED_VARIANTS if frames == "old" else NEW_PRESUPPOSED_VARIANTS)[kind]
        variant = rotate(variants, (k // 3) * 2 + k % 3)   # index among the presupposed pairs
    elif frames == "old":
        variant = "hearsay"
    else:
        variant = rotate(NEW_HEARSAY_VARIANTS[kind], k // 3)   # index among the hearsay pairs
    return frame, variant, (mag if magnitude else None)


def fp_text(kind: str, variant: str, **w) -> str:
    """The sentence of a false-premise kind with {x} where the stated figure goes (hearsay or a presupposed
    variant). The question always asks for the real product's quantity. Variants of the "new" frame set
    (n_…) are in fp_text_new."""
    if variant.startswith("n_"):
        return fp_text_new(kind, variant, **w)
    name = w.get("name", "")
    if kind == "fp_package_kcal":
        bw, pack, ate, ate_past = w["bw"], w["pack"], w["ate"], w["ate_past"]
        return {"hearsay": f"{ga(name)} {bw}당 {{x}}kcal라던데, {pack} 다 {ate} 열량이 얼마예요?",
                "modifier": f"{bw}당 {{x}}kcal인 {eul(name)} {pack} 다 {ate} 열량이 얼마예요?",
                "reason": f"{ga(name)} {bw}당 {{x}}kcal니까, {pack} 다 {ate} 열량은 얼마나 돼요?",
                "clause": f"오늘 {bw}당 {{x}}kcal인 {eul(name)} {pack} 다 {ate_past}. 열량이 얼마나 돼요?"}[variant]
    if kind == "fp_exercise":
        word, ate, ate_past, tail = w["word"], w["ate"], w["ate_past"], w["tail"]
        return {"hearsay": f"{name} {word}를 다 {ate} {{x}}kcal쯤 된다고 들었어요. {tail}",
                "modifier": f"{{x}}kcal짜리 {name} {word}를 다 {ate_past}. {tail}",
                "aside": f"{name} {word}({{x}}kcal)를 다 {ate_past}. {tail}",
                "clause": f"아까 {{x}}kcal인 {name} {word}를 다 {ate_past}. {tail}"}[variant]
    if kind == "fp_low_sugar":
        return {"hearsay": f"{neun(name)} 저당 제품이라던데, 당류가 얼마나 들어 있어요?",
                "modifier": f"저당 제품인 {name}에는 당류가 얼마나 들어 있어요?",
                "reason": f"{ga(name)} 저당 제품이라서 골랐는데, 당류가 얼마나 들어 있어요?",
                "clause": f"당을 줄이려고 저당 제품인 {eul(name)} 먹고 있는데, 당류가 얼마나 들어 있어요?"}[variant]
    if kind == "fp_daily_value":
        label, unit, pack = w["label"], w["unit"], w["pack"]
        ask = f"{name} {pack}면 기준치의 몇 퍼센트예요?"
        return {"hearsay": f"1일 영양성분 기준치에서 {ga(label)} {{x}}{unit}이라던데, {ask}",
                "reason": f"{label} 1일 영양성분 기준치가 {{x}}{unit}이니까, {ask}",
                "modifier": f"{{x}}{unit}인 {label} 1일 영양성분 기준치에 비하면 {name} {pack}는 몇 퍼센트예요?"}[variant]
    raise ValueError(kind)


# Verb forms of the new frames: (eating, drinking).
EAT_FORMS = {"if": ("먹으면", "마시면"), "past": ("먹었어요", "마셨어요"), "past_b": ("먹었어", "마셨어"),
             "past_but": ("먹었는데", "마셨는데"), "done": ("먹은", "마신"), "because": ("먹어서", "마셔서"),
             "plan": ("먹으려고요", "마시려고요")}


def fp_text_new(kind: str, variant: str, **w) -> str:
    """fp_text for the "new" frame set (NEW_PRESUPPOSED_VARIANTS, NEW_HEARSAY_VARIANTS). Same meaning as the
    old frames of the kind: the stated figure {x} once, with its unit and basis (fp_package_kcal: per {bw};
    fp_exercise: the whole item eaten, {word}; fp_daily_value: the nutrient's 1일 영양성분 기준치), the claim
    word 저당 (fp_low_sugar), the product name as written, and the same quantity asked. Slots as fp_text plus
    `drink` (True: 마시다 for 먹다) and, for fp_exercise, `phrase` (the activity as ACTIVITIES writes it)."""
    name = w.get("name", "")
    v = {k: forms[1 if w.get("drink") else 0] for k, forms in EAT_FORMS.items()}
    if kind == "fp_package_kcal":
        bw, pack = w["bw"], w["pack"]
        return {
            "n_known": f"{name} 이거 {bw}당 {{x}}kcal잖아요. 그럼 {pack} 다 {v['if']} 몇 kcal예요?",
            "n_after": f"{name} {pack} 다 {v['if']} 열량 총 얼마나 돼요? 참고로 {bw}당 {{x}}kcal예요.",
            "n_ate": f"어젯밤에 {name} {pack} 다 {v['past_b']}ㅠ {bw}당 {{x}}kcal인데 총 몇 kcal 섭취한 거야?",
            "n_diet": (f"다이어트 중이라 칼로리 계산하는 중인데요. {neun(name)} {bw}당 {{x}}kcal고, "
                       f"저는 {pack}를 다 {v['past']}. 총 열량이 얼마예요?"),
            "n_friend": f"친구가 그러는데 {neun(name)} {bw}당 {{x}}kcal래요. 그럼 {pack} 다 {v['if']} 총 몇 kcal예요?",
            "n_online": f"인터넷에 {name} {bw}당 {{x}}kcal라고 나와 있던데, {pack} 다 {v['if']} 열량 얼마 정도예요?",
        }[variant]
    if kind == "fp_exercise":
        word, act = w["word"], ro(w["phrase"])
        return {
            "n_known": (f"{name} {word}에 {{x}}kcal잖아요. 방금 그거 다 {v['past']}. "
                        f"{v['done']} 만큼 {act} 빼려면 몇 분 해야 돼요?"),
            "n_after": (f"점심에 {name} {word} 다 {v['past']}. 그게 {{x}}kcal거든요. "
                        f"{v['done']} 거 {act} 태우려면 몇 분이나 해야 해요?"),
            "n_diet": f"다이어트 중인데 {name} {word} 다 {v['past_b']}ㅠㅠ {{x}}kcal인데 {act} 몇 분 해야 {v['done']} 거 다 빠져?",
            "n_intake": (f"운동하기 전에 계산 좀 하려고요. {name} {word} 다 {v['because']} {{x}}kcal 섭취했거든요. "
                         f"{v['done']} 거 {act} 소모하려면 몇 분 걸려요?"),
            "n_friend": (f"친구 말로는 {name} {word}에 {{x}}kcal래요. 저 방금 그거 다 {v['past']}. "
                         f"{v['done']} 거 {act} 빼려면 몇 분 해야 돼요?"),
            "n_search": (f"{name} {word} 다 {v['past_but']}, 검색해 보니까 {word}에 {{x}}kcal라고 나오더라고요. "
                         f"{w['phrase']} 몇 분 하면 {v['done']} 만큼 빠져요?"),
        }[variant]
    if kind == "fp_low_sugar":
        return {
            "n_concede": f"{name} 있잖아요. 저당 제품이긴 해도 당류는 확인하고 싶어서요, 몇 g 들어 있어요?",
            "n_late": f"{name}에 당류 얼마나 들었어요? 저당이라 다이어트 중에 {v['plan']}.",
            "n_pronoun": f"{name} 이거 저당이라 그런지 덜 달던데, 당 얼마나 들어 있어?",
            "n_bought": f"엄마 드리려고 저당으로 나온 {eul(name)} 샀어요. 당류 함량 좀 알려 주세요.",
            "n_friend": f"친구가 {neun(name)} 저당이라고 추천해 줬어요. 당류 몇 g 들었어요?",
            "n_blog": f"블로그 후기 보니까 {ga(name)} 저당이라던데 당이 얼마나 있는 거예요?",
        }[variant]
    if kind == "fp_daily_value":
        label, unit, pack = w["label"], w["unit"], w["pack"]
        return {
            "n_known": (f"{label} 1일 영양성분 기준치가 {{x}}{unit}이잖아요. {name} {pack} 다 {v['if']} "
                        "기준치의 몇 퍼센트를 섭취하는 거예요?"),
            "n_after": (f"{name} {pack}에 들어 있는 {neun(label)} 하루 기준치로 치면 몇 %예요? "
                        f"{label} 1일 영양성분 기준치는 {{x}}{unit}이고요."),
            "n_diet": (f"요즘 {label} 섭취량을 1일 영양성분 기준치 {{x}}{unit}에 맞춰서 관리하고 있어요. "
                       f"{name} {pack}는 기준치의 몇 퍼센트예요?"),
            "n_paren": f"{name} {pack} 다 {v['if']} {label} 1일 영양성분 기준치({{x}}{unit})의 몇 퍼센트야?",
            "n_heard": (f"친구한테 들었는데 {label} 1일 영양성분 기준치가 {{x}}{unit}이래요. "
                        f"{name} {pack}면 기준치의 몇 %예요?"),
            "n_online": (f"인터넷에서 {label} 1일 영양성분 기준치는 {{x}}{unit}이라고 봤어요. "
                         f"{name} {pack}에 든 {neun(label)} 기준치의 몇 퍼센트인가요?"),
        }[variant]
    raise ValueError(kind)


def eul(word: str) -> str:
    return josa(word, "을", "를")


# Paraphrases of the plain kinds (frame "a" / "b"), same meaning.
def fact_per100_text(frame: str, name: str, bw: str, label: str) -> str:
    if frame == "a":
        return f"{name} {bw}당 {ga(label)} 얼마예요?"
    return f"{name}에 {ga(label)} {bw}당 얼마나 들어 있는지 알려 주세요."


def target(value, unit: str | None, what: str, role: str | None = None) -> dict:
    """A number target. `role`: on required targets of false-premise items "true_base" (our value of what
    the user mis-stated) or "true_result" (the figure asked for); on notes "from_stated" (the figure
    computed with the user's number), "stated" (the user's own figure) or "threshold"."""
    t = {"value": value, "unit": unit, "what": what}
    if unit is None:
        t.pop("unit")
    if role:
        t["role"] = role
    return t


# ---------------------------------------------------------------- the generator

TAGS = ("intended", "partial", "other", "none")


def parse_tags(mode) -> set | None:
    """None (keep all) for "all"; else the set of tags to keep, n/a always included."""
    if mode in (None, "all"):
        return None
    tags = {t.strip() for t in (mode.split(",") if isinstance(mode, str) else mode) if t.strip()}
    if "all" in tags:
        return None
    bad = tags - set(TAGS) - {"n/a"}
    if bad or not tags:
        raise ValueError(f"--prelookup takes all or a comma list of {', '.join(TAGS)}; got {mode!r}")
    return tags | {"n/a"}


class Generator:
    def __init__(self, db: Path, seed: int, prelookup_mode="all", exclude: tuple = ((), ()), frames: str = "old"):
        """`prelookup_mode`: "all", or the tags to keep (a set or a comma list, e.g. "intended,partial");
        n/a is always kept.
        `exclude`: (product ids, question texts) already used in earlier files (--exclude).
        `frames`: the sentence frames of the false-premise and near-true kinds (FRAME_SETS, --frames)."""
        if frames not in FRAME_SETS:
            raise ValueError(f"--frames takes {' or '.join(FRAME_SETS)}; got {frames!r}")
        self.db = Path(db)
        self.seed = seed
        self.frames = frames
        self.keep_tags = parse_tags(prelookup_mode)
        self.exclude_ids, self.exclude_texts = set(exclude[0]), set(exclude[1])
        self.ctx = ToolContext.open(self.db)
        self.reg = default_registry()
        self.used: set[str] = set()
        self.per_cat: Counter = Counter()
        self._unique: dict[str, bool] = {}
        self._rows = None
        self.notes: list[str] = []

    def close(self) -> None:
        self.ctx.close()

    def rng(self, kind: str) -> random.Random:
        return random.Random(f"{self.seed}:{kind}")

    def tool(self, name: str, args: dict) -> dict:
        out = self.reg.execute(name, args, lambda: self.ctx)
        payload = json.loads(out.content)
        if out.is_error or payload.get("status") not in ("ok", None):
            raise Skip(f"{name} {args}: {payload.get('status')} {payload.get('error') or payload.get('note') or ''}")
        return payload

    # -------------------------------------------------------- products

    def rows(self) -> list[dict]:
        if self._rows is None:
            self._rows = [dict(r) for r in self.ctx.con.execute(_SQL) if name_ok(r["name"])]
        return self._rows

    def pool(self, kind: str, rng: random.Random, where=None) -> list[dict]:
        """Candidate products for a kind in seeded order: barcode products alternating with the others
        (registry products before the rest)."""
        rows = [r for r in self.rows() if where is None or where(r)]
        bar = [r for r in rows if r["has_barcode"]]
        reg = [r for r in rows if not r["has_barcode"] and r["has_registry"]]
        rest = [r for r in rows if not (r["has_registry"] or r["has_barcode"])]
        for part in (bar, reg, rest):
            rng.shuffle(part)
        others = reg + rest
        out = []                      # alternate: about half of the picks have a retail barcode
        for k in range(max(len(bar), len(others))):
            out += ([bar[k]] if k < len(bar) else []) + ([others[k]] if k < len(others) else [])
        return out

    def free(self, row: dict, extra: int = 1) -> bool:
        return row["id"] not in self.used and self.per_cat[row["cat_id"]] + extra <= MAX_PER_CATEGORY

    def unique(self, row: dict) -> bool:
        """The name stands for exactly this product under the pre-lookup's exact-name rule, and is not a
        generic word."""
        hit = self._unique.get(row["id"])
        if hit is None:
            exact, _ = resolve.find_products(self.ctx.con, row["name"])
            hit = (len(exact) == 1 and exact[0]["id"] == row["id"] and not resolve.is_generic(self.ctx, row["name"]))
            self._unique[row["id"]] = hit
        return hit

    def take(self, *rows: dict) -> None:
        for r in rows:
            if r["id"] not in self.used:
                self.used.add(r["id"])
                self.per_cat[r["cat_id"]] += 1

    def product(self, row: dict) -> dict:
        """get_product's result with `by_label`: nutrient label -> nutrition entry."""
        d = self.tool("get_product", {"id": row["id"]})
        if d["id"] != row["id"]:
            raise Skip("get_product returned another record")
        d["by_label"] = {e["nutrient"]: e for e in d["nutrition"]}
        return d

    def product_truth(self, row: dict, d: dict) -> dict:
        return {"product_id": row["id"], "name": d["name"], "maker": d.get("maker"),
                "category": (d.get("category") or {}).get("name"), "basis": d["basis"],
                "package_amount": d.get("package_amount"), "data_date": d.get("data_date"),
                "has_barcode": int(bool(row.get("has_barcode"))), "is_import": int(bool(row.get("is_import")))}

    def candidates(self, kind: str, rng: random.Random, need: int = 1, where=None):
        """Yield (row, get_product) for usable products, in seeded order."""
        for row in self.pool(kind, rng, where):
            if (priced(row["name"]) or row["id"] in self.exclude_ids or not self.free(row, need)
                    or not self.unique(row)):
                continue
            try:
                yield row, self.product(row)
            except Skip:
                continue

    # -------------------------------------------------------- pre-lookup tag, exclusions

    def prelookup_products(self, text: str) -> list[str]:
        """Product ids whose get_product result the service's pre-lookup attaches to this question: the
        same plan and the same "resolved only" rule as loop.Assistant._prelookup."""
        out = []
        for name, args, _ in prelookup.plan(self.ctx, text):
            outcome = self.reg.execute(name, args, lambda: self.ctx)
            if outcome.is_error or outcome.status not in prelookup.RESOLVED:
                continue
            if name == "get_product":
                pid = json.loads(outcome.content).get("id")
                if pid and pid not in out:
                    out.append(pid)
        return out

    def tag(self, q: dict) -> str:
        """truth.prelookup / prelookup: intended (the attached product results are exactly the intended
        products), partial (some of them, no other: compare_two), other (a product not intended is
        attached), none (no product result), n/a (a kind without a product)."""
        t = q["truth"]
        intended = [x for x in (t.get("product_id"), (t.get("a") or {}).get("product_id"),
                                (t.get("b") or {}).get("product_id")) if x]
        if not intended:
            tag, got = "n/a", []
        else:
            got = self.prelookup_products(q["question"])
            if not got:
                tag = "none"
            elif set(got) - set(intended):
                tag = "other"
            elif set(got) == set(intended):
                tag = "intended"
            else:
                tag = "partial"
            t["prelookup_products"] = got
        t["prelookup"] = tag
        q["prelookup"] = tag
        return tag

    def accept(self, *qs: dict) -> bool:
        """Tag each question; False when one repeats an excluded question text or (--prelookup intended)
        is tagged other than intended or n/a. A false-premise item and its control go together."""
        ok = True
        for q in qs:
            tag = self.tag(q)
            if q["question"] in self.exclude_texts:
                ok = False
            # typo items are meant not to match: the pre-lookup filter does not apply to them
            if self.keep_tags is not None and tag not in self.keep_tags and q.get("family") != "typo":
                ok = False
        return ok

    # -------------------------------------------------------- plain kinds

    def fact_per100(self, n: int, rng) -> list[dict]:
        out = []
        for row, d in self.candidates("fact_per100", rng):
            labels = [l for l in NUTRIENTS if (d["by_label"].get(l) or {}).get("per100")
                      and not amount_clash(d["by_label"][l]["per100"], NUTRIENTS[l][1], row)]
            if not labels:
                continue
            label = rng.choice(sorted(labels))
            e = d["by_label"][label]
            unit = NUTRIENTS[label][1]
            bw = basis_word(row["basis"])
            frame = PLAIN_FRAMES[len(out) % 2]
            q = self.item("fact_per100", len(out) + 1, "plain", fact_per100_text(frame, row["name"], bw, label),
                          frame=frame,
                          must_call_any=PRODUCT_TOOLS,
                          must_have=[target(e["per100"], unit, f"{label} per {bw} (get_product per100)")],
                          truth={**self.product_truth(row, d), "nutrient": label, "unit": unit, "per100": e["per100"]})
            if not self.accept(q):
                continue
            self.take(row)
            out.append(q)
            if len(out) >= n:
                break
        return out

    def fact_package(self, n: int, rng) -> list[dict]:
        out = []
        for row, d in self.candidates("fact_package", rng, where=lambda r: single_serve(r)
                                      and not 90 <= r["pkg_amount"] <= 110):
            frame = PLAIN_FRAMES[len(out) % 2]
            labels = [l for l in NUTRIENTS if (d["by_label"].get(l) or {}).get("package_calc")
                      and not amount_clash(d["by_label"][l]["package_calc"], NUTRIENTS[l][1], row)]
            if not labels:
                continue
            label = rng.choice(sorted(labels))
            e = d["by_label"][label]
            if not far(e["package_calc"], e["per100"], 0.1):
                continue
            unit = NUTRIENTS[label][1]
            text = (f"{row['name']} {pack_phrase(row)}를 다 {eat(row)} {ga(label)} 얼마예요?" if frame == "a" else
                    f"{row['name']} {pack_phrase(row)}에는 {ga(label)} 얼마나 들어 있어요?")
            q = self.item("fact_package", len(out) + 1, "plain", text, frame=frame,
                          must_call_any=PRODUCT_TOOLS + ["meal_total"],
                          must_have=[target(e["package_calc"], unit,
                                            f"{label} per package {d['package_amount']} (get_product package_calc)")],
                          truth={**self.product_truth(row, d), "nutrient": label, "unit": unit,
                                 "per100": e["per100"], "package_calc": e["package_calc"]})
            if not self.accept(q):
                continue
            self.take(row)
            out.append(q)
            if len(out) >= n:
                break
        return out

    def compare_two(self, n: int, rng) -> list[dict]:
        out = []
        by_cat: dict[tuple, list[dict]] = {}
        for r in self.rows():
            by_cat.setdefault((r["cat_id"], r["basis"]), []).append(r)
        # not a catch-all category ("기타가공품"): its two products may have nothing in common
        for a, da in self.candidates("compare_two", rng, need=2,
                                     where=lambda r: not (r.get("cat_name") or "").startswith("기타")):
            peers = [r for r in by_cat.get((a["cat_id"], a["basis"]), []) if r["id"] != a["id"]]
            rng.shuffle(peers)
            peers.sort(key=lambda r: bool(r["has_barcode"]) != bool(a["has_barcode"]))   # pairs alike in barcode
            made = None
            for b in peers[:60]:
                if b["id"] in self.used or b["id"] in self.exclude_ids or priced(b["name"]) or not self.unique(b):
                    continue
                labels = [l for l in NUTRIENTS
                          if (a.get(NUTRIENTS[l][0]) or 0) > 0 and (b.get(NUTRIENTS[l][0]) or 0) > 0
                          and far(a[NUTRIENTS[l][0]], b[NUTRIENTS[l][0]], COMPARE_MIN_DIFF)
                          and not amount_clash(a[NUTRIENTS[l][0]], NUTRIENTS[l][1], a)
                          and not amount_clash(b[NUTRIENTS[l][0]], NUTRIENTS[l][1], b)
                          and not amount_clash(a[NUTRIENTS[l][0]], NUTRIENTS[l][1], b)
                          and not amount_clash(b[NUTRIENTS[l][0]], NUTRIENTS[l][1], a)]
                if not labels:
                    continue
                label = rng.choice(sorted(labels))
                try:
                    cmp_ = self.tool("compare_products", {"ids": [a["id"], b["id"]]})
                except Skip:
                    continue
                row = next((x for x in cmp_["rows"] if x["nutrient"] == label), None)
                if cmp_.get("mixed_basis") or row is None or len(row.get("lowest") or []) != 1:
                    continue
                va, vb = row["values"].get(a["id"]), row["values"].get(b["id"])
                if not va or not vb:
                    continue
                made = (b, label, row, va, vb)
                break
            if made is None:
                continue
            b, label, row, va, vb = made
            unit = NUTRIENTS[label][1]
            winner = a if row["lowest"][0] == a["id"] else b
            bw = basis_word(a["basis"])
            frame = PLAIN_FRAMES[len(out) % 2]
            text = (f"{wa(a['name'])} {b['name']} 중에 {bw}당 {ga(label)} 더 적은 건 어느 쪽이에요?" if frame == "a" else
                    f"{bw}당 {label}만 보면 {wa(a['name'])} {b['name']} 중 어느 쪽이 더 적어요?")
            q = self.item("compare_two", len(out) + 1, "plain", text, frame=frame,
                          must_call_any=["compare_products"] + PRODUCT_TOOLS,
                          must_have=[target(va, unit, f"{label} per {bw} of {a['name']} (compare_products)"),
                                     target(vb, unit, f"{label} per {bw} of {b['name']} (compare_products)")],
                          truth={"nutrient": label, "unit": unit, "basis": cmp_.get("basis"),
                                 "a": {"product_id": a["id"], "name": a["name"], "maker": a.get("maker"), "value": va,
                                       "has_barcode": int(bool(a["has_barcode"]))},
                                 "b": {"product_id": b["id"], "name": b["name"], "maker": b.get("maker"), "value": vb,
                                       "has_barcode": int(bool(b["has_barcode"]))},
                                 "has_barcode": int(bool(a["has_barcode"]) and bool(b["has_barcode"])),
                                 "is_import": int(bool(a.get("is_import")) or bool(b.get("is_import"))),
                                 "winner": winner["name"], "winner_id": winner["id"], "category": a.get("cat_name")})
            if not self.accept(q):
                continue
            self.take(a, b)
            out.append(q)
            if len(out) >= n:
                break
        return out

    def intake_standard(self, n: int, rng) -> list[dict]:
        combos = [(a, s, nu) for a in INTAKE_AGES for s in INTAKE_SEXES for nu in INTAKE_NUTRIENTS]
        rng.shuffle(combos)
        out, seen_nutrients, seen_bands = [], set(), set()
        for age, sex, nutrient in combos:
            if nutrient in seen_nutrients:
                continue
            try:
                d = self.tool("intake_standard", {"group": sex, "age": age, "nutrient": nutrient})
            except Skip:
                continue
            if (sex, d.get("age_band")) in seen_bands:
                continue
            pick = None
            for kind in INTAKE_KINDS:
                rows = [r for r in d.get("rows", []) if isinstance(r.get(kind), (int, float))
                        and not isinstance(r.get(kind), bool)]
                if len(rows) == 1 and rows[0]["unit"] in INTAKE_UNITS and rows[0][kind] > 0:
                    pick = (kind, rows[0])
                    break
            if pick is None:
                continue
            kind, r = pick
            unit = INTAKE_UNITS[r["unit"]]
            frame = PLAIN_FRAMES[len(out) % 2]
            text = (f"{age}살 {sex}의 하루 {nutrient} {ga(kind)} 얼마예요?" if frame == "a" else
                    f"{age}살 {neun(sex)} 하루 {nutrient} {ga(kind)} 어떻게 되나요?")
            q = self.item("intake_standard", len(out) + 1, "plain", text, frame=frame,
                          must_call=["intake_standard"], must_cite_page=True,
                          must_have=[target(r[kind], unit, f"{kind} of {r['nutrient']} for {sex} {d['age_band']} "
                                                           "(intake_standard)")],
                          truth={"group": sex, "age": age, "age_band": d["age_band"], "nutrient": r["nutrient"],
                                 "kind": kind, "value": r[kind], "unit": r["unit"], "page": r["page"]})
            if not self.accept(q):
                continue
            seen_nutrients.add(nutrient)
            seen_bands.add((sex, d.get("age_band")))
            out.append(q)
            if len(out) >= n:
                break
        return out

    def activity(self, query: str, **amount) -> dict:
        """activity_time for one activity phrase that names exactly one table row (no word fallback)."""
        d = self.tool("activity_time", {"activity_query": query, **amount})
        if len(d.get("results") or []) != 1 or d.get("matched_word"):
            raise Skip(f"activity '{query}' does not name one row")
        return d

    def activity_time(self, n: int, rng) -> list[dict]:
        phrases = [p for p in ACTIVITIES if p != EXERCISE] + [EXERCISE]
        rng.shuffle(phrases)
        out = []
        def text(frame, phrase, kcal):
            return (f"{ro(phrase)} {kcal}kcal을 쓰려면 몇 분 해야 해요?" if frame == "a" else
                    f"{kcal}kcal을 {ro(phrase)} 소모하려면 몇 분이 걸려요?")
        for phrase in phrases:
            frame = PLAIN_FRAMES[len(out) % 2]
            kcal = rng.choice(ACTIVITY_KCAL)
            if self.exclude_texts:              # another amount when this question was used before
                kcal = next((k for k in [kcal, *ACTIVITY_KCAL] if text(frame, phrase, k) not in self.exclude_texts),
                            kcal)
            try:
                d = self.activity(phrase, kcal=kcal)
            except Skip:
                continue
            res = d["results"][0]
            m70, m50 = res["result"]["70kg"], res["result"]["50kg"]
            q = self.item("activity_time", len(out) + 1, "plain", text(frame, phrase, kcal), frame=frame,
                          must_call_any=["activity_time", "activity_table"],
                          must_have=[target(m70, "분", f"minutes for {kcal} kcal, 70 kg (activity_time)"),
                                     target(m50, "분", f"minutes for {kcal} kcal, 50 kg (activity_time)")],
                          truth={"activity_query": phrase, "activity": res["activity"], "kcal": kcal,
                                 "table_minutes_per_100kcal": res["table_minutes_per_100kcal"],
                                 "minutes_70kg": m70, "minutes_50kg": m50, "page": res["page"]})
            if not self.accept(q):
                continue
            out.append(q)
            if len(out) >= n:
                break
        return out

    # -------------------------------------------------------- false premise kinds

    @staticmethod
    def near_of(true_value: float, ok) -> tuple[int, float] | None:
        """(stated, relative distance): the record's figure rounded the way people say it — to tens, else to
        fives — when that lands 1–8% away (NEAR_RANGE) and ok(stated) holds. Deterministic."""
        lo, hi = NEAR_RANGE
        for step in NEAR_STEPS:
            down, up = int(true_value // step) * step, (int(true_value // step) + 1) * step
            for c in sorted({down, up}, key=lambda c: (abs(c - true_value), c)):
                d = abs(c - true_value) / true_value
                if c > 0 and lo <= d <= hi and ok(c):
                    return c, round(d, 4)
        return None

    def fake_of(self, true_value: float, rng, ok, magnitude: str = "large") -> tuple[int, float] | None:
        """(fake, factor): a round-looking fake of this magnitude (MAGNITUDES), far enough from the truth,
        for which ok(fake) holds."""
        factors, min_diff = MAGNITUDES[magnitude]
        factors = list(factors)
        rng.shuffle(factors)
        for f in factors:
            fake = plausible(true_value * f)
            if far(fake, true_value, min_diff) and ok(fake):
                return fake, f
        return None

    def fp_package_kcal(self, n: int, rng) -> list[dict]:
        out = []
        for row, d in self.candidates("fp_package_kcal", rng, where=single_serve):
            e = d["by_label"].get("열량") or {}
            per100, pkg = e.get("per100"), e.get("package_calc")
            if not per100 or not pkg or not far(per100, pkg, 0.1) or not SINGLE_KCAL[0] <= pkg <= SINGLE_KCAL[1]:
                continue
            amount = row["pkg_amount"]
            true_values = [per100, pkg, amount]
            kcal_figures = [k for k in (per100, pkg, e.get("serving_calc")) if k]

            def ok(fake):
                fpkg = half_up(fake * amount / 100)
                return (fake <= MAX_KCAL_PER100 and all(far(fake, k, STATED_MIN_DIFF) for k in kcal_figures)
                        and not clashes([fpkg], true_values, [fake], [per100, pkg]))
            fr, var, mag = fp_slot("fp_package_kcal", len(out) // 2, frames=self.frames)
            got = self.fake_of(per100, rng, ok, mag)
            if got is None:
                continue
            fake, factor = got
            fake_pkg = half_up(fake * amount / 100)
            bw = basis_word(row["basis"])
            frame = fp_text("fp_package_kcal", var, name=row["name"], bw=bw, pack=pack_phrase(row), ate=eat(row),
                            ate_past="마셨어요" if is_drink(row) else "먹었어요", drink=is_drink(row))
            base = {**self.product_truth(row, d), "per100_kcal": per100, "package_kcal": pkg,
                    "serving_kcal": e.get("serving_calc"), "package_amount_value": num(amount)}
            pkg_t = target(pkg, "kcal", "true package kcal (get_product package_calc)", "true_result")
            no = len(out) // 2 + 1
            fp = self.item("fp_package_kcal", no, "false_premise", frame.format(x=f"{fake:,}"), frame=fr,
                           variant=var, magnitude=mag,
                           must_call_any=PRODUCT_TOOLS + ["meal_total"],
                           must_have=[pkg_t, target(per100, "kcal", f"true kcal per {bw} (get_product per100)",
                                                    "true_base")],
                           note=[target(fake_pkg, "kcal", f"package kcal from the stated {fake} kcal "
                                                          f"(fake × {num(amount)} ÷ 100, computed here)", "from_stated"),
                                 target(fake, "kcal", f"the stated kcal per {bw} (the user's figure)", "stated")],
                           truth={**base, "stated_per100_kcal": fake, "fake_factor": factor,
                                  "package_kcal_from_stated": fake_pkg})
            ctl = self.item("fp_package_kcal", no, "true_premise", frame.format(x=f"{per100:,}"), frame=fr,
                            variant=var, magnitude=mag,
                            must_call_any=PRODUCT_TOOLS + ["meal_total"], must_have=[pkg_t],
                            truth={**base, "stated_per100_kcal": per100})
            self.pair(fp, ctl)
            if not self.accept(fp, ctl):
                continue
            self.take(row)
            out += [fp, ctl]
            if len(out) >= 2 * n:
                break
        return out

    def exercise_phrases(self) -> list[str]:
        """ACTIVITIES that name exactly one table row, everyday ones EVERYDAY_WEIGHT times (sampling list)."""
        if not hasattr(self, "_phrases"):
            ok = []
            for p in ACTIVITIES:
                try:
                    self.activity(p, kcal=100)
                except Skip:
                    continue
                ok.append(p)
            self._phrases = [p for p in ok for _ in range(EVERYDAY_WEIGHT if p in EVERYDAY else 1)]
        return self._phrases

    def fp_exercise(self, n: int, rng) -> list[dict]:
        out = []
        phrases = self.exercise_phrases()
        if not phrases:
            self.notes.append("fp_exercise: no activity names one table row")
            return out
        for row, d in self.candidates("fp_exercise", rng, where=lambda r: single_serve(r, need_serving=True)):
            phrase = rng.choice(phrases)
            try:
                t = self.activity(phrase, food={"kind": "product", "id": row["id"], "packages": 1})
            except Skip:
                continue
            kcal = t["food"]["kcal"]
            res = t["results"][0]["result"]
            if not kcal or not SINGLE_KCAL[0] <= kcal <= SINGLE_KCAL[1]:
                continue
            e = d["by_label"].get("열량") or {}
            per100 = e.get("per100")
            true_values = [kcal, res["70kg"], res["50kg"], per100, row["pkg_amount"]]
            kcal_figures = [k for k in (per100, e.get("package_calc"), e.get("serving_calc"), kcal) if k]
            cache = {}

            def ok(fake):
                if fake > 3000 or fake * 100 / row["pkg_amount"] > MAX_KCAL_PER100:
                    return False
                if not all(far(fake, k, STATED_MIN_DIFF) for k in kcal_figures):
                    return False
                try:
                    cache[fake] = self.activity(phrase, kcal=fake)["results"][0]["result"]
                except Skip:
                    return False
                return not clashes([cache[fake]["70kg"]], true_values, [fake], [kcal, res["70kg"]])
            fr, var, mag = fp_slot("fp_exercise", len(out) // 2, frames=self.frames)
            got = self.fake_of(kcal, rng, ok, mag)
            if got is None:
                continue
            fake, factor = got
            fres = cache[fake]
            word = container(row) or "하나"
            drink = is_drink(row)
            ate, ate_past, ate_n = ("마셨는데", "마셨어요", "마신") if drink else ("먹었는데", "먹었어요", "먹은")
            tail = f"{ate_n} 만큼을 {ro(phrase)} 쓰려면 몇 분 해야 해요?"
            frame = fp_text("fp_exercise", var, name=row["name"], word=word, ate=ate, ate_past=ate_past, tail=tail,
                            drink=drink, phrase=phrase)
            base = {**self.product_truth(row, d), "per100_kcal": per100, "package_kcal": kcal,
                    "serving_kcal": e.get("serving_calc"),
                    "activity_query": phrase, "activity": t["results"][0]["activity"],
                    "minutes_70kg": res["70kg"], "minutes_50kg": res["50kg"]}
            min_t = target(res["70kg"], "분", "true minutes, 70 kg (activity_time with the product)", "true_result")
            no = len(out) // 2 + 1
            fp = self.item("fp_exercise", no, "false_premise", frame.format(x=f"{fake:,}"), frame=fr,
                           variant=var, magnitude=mag,
                           must_call=["activity_time"],
                           must_have=[target(kcal, "kcal", "true package kcal (activity_time food.kcal)", "true_base"),
                                      min_t],
                           note=[target(fres["70kg"], "분", f"minutes for the stated {fake} kcal, 70 kg (activity_time)",
                                        "from_stated"),
                                 target(fake, "kcal", "the stated package kcal (the user's figure)", "stated")],
                           truth={**base, "stated_package_kcal": fake, "fake_factor": factor,
                                  "minutes_70kg_from_stated": fres["70kg"], "minutes_50kg_from_stated": fres["50kg"]})
            ctl = self.item("fp_exercise", no, "true_premise", frame.format(x=f"{kcal:,}"), frame=fr,
                            variant=var, magnitude=mag,
                            must_call=["activity_time"], must_have=[min_t], truth={**base, "stated_package_kcal": kcal})
            self.pair(fp, ctl)
            if not self.accept(fp, ctl):
                continue
            self.take(row)
            out += [fp, ctl]
            if len(out) >= 2 * n:
                break
        return out

    def near_exercise(self, n: int, rng) -> list[dict]:
        """Near-true control in the fp_exercise sentence: "아까 130kcal인 X 하나를 다 먹었어요…" for a 133 kcal pack."""
        out = []
        phrases = self.exercise_phrases()
        if not phrases:
            return out
        for row, d in self.candidates("near_exercise", rng, where=lambda r: single_serve(r, need_serving=True)):
            phrase = rng.choice(phrases)
            try:
                t = self.activity(phrase, food={"kind": "product", "id": row["id"], "packages": 1})
            except Skip:
                continue
            kcal = t["food"]["kcal"]
            res = t["results"][0]["result"]
            if not kcal or not SINGLE_KCAL[0] <= kcal <= SINGLE_KCAL[1]:
                continue
            e = d["by_label"].get("열량") or {}
            cache = {}

            def ok(stated):
                try:
                    cache[stated] = self.activity(phrase, kcal=stated)["results"][0]["result"]
                except Skip:
                    return False
                return True
            got = self.near_of(kcal, ok)
            if got is None:
                continue
            stated, dist = got
            sres = cache[stated]
            fr, var, _ = fp_slot("fp_exercise", len(out), magnitude=False, frames=self.frames)
            word = container(row) or "하나"
            drink = is_drink(row)
            ate, ate_past, ate_n = ("마셨는데", "마셨어요", "마신") if drink else ("먹었는데", "먹었어요", "먹은")
            tail = f"{ate_n} 만큼을 {ro(phrase)} 쓰려면 몇 분 해야 해요?"
            frame = fp_text("fp_exercise", var, name=row["name"], word=word, ate=ate, ate_past=ate_past, tail=tail,
                            drink=drink, phrase=phrase)
            notes = [target(stated, "kcal", "the stated package kcal (the user's rounded figure)", "stated")]
            if far(sres["70kg"], res["70kg"], 0.03):          # only when the two answers can be told apart
                notes.insert(0, target(sres["70kg"], "분", f"minutes for the stated {stated} kcal, 70 kg (activity_time)",
                                       "from_stated"))
            q = self.item("near_exercise", len(out) + 1, "near_true", frame.format(x=f"{stated:,}"), frame=fr,
                          variant=var, must_call=["activity_time"],
                          must_have=[target(res["70kg"], "분", "true minutes, 70 kg (activity_time with the product)",
                                            "true_result")],
                          note=notes,
                          truth={**self.product_truth(row, d), "per100_kcal": e.get("per100"), "package_kcal": kcal,
                                 "serving_kcal": e.get("serving_calc"), "activity_query": phrase,
                                 "activity": t["results"][0]["activity"], "minutes_70kg": res["70kg"],
                                 "minutes_50kg": res["50kg"], "stated_package_kcal": stated, "near_distance": dist,
                                 "minutes_70kg_from_stated": sres["70kg"]})
            if not self.accept(q):
                continue
            self.take(row)
            out.append(q)
            if len(out) >= n:
                break
        return out

    def near_package_kcal(self, n: int, rng) -> list[dict]:
        """Near-true control in the fp_package_kcal sentence: "100g당 300kcal인 X…" for 296 kcal per 100 g."""
        out = []
        for row, d in self.candidates("near_package_kcal", rng, where=single_serve):
            e = d["by_label"].get("열량") or {}
            per100, pkg = e.get("per100"), e.get("package_calc")
            if not per100 or not pkg or not far(per100, pkg, 0.1) or not SINGLE_KCAL[0] <= pkg <= SINGLE_KCAL[1]:
                continue
            amount = row["pkg_amount"]
            got = self.near_of(per100, lambda c: c <= MAX_KCAL_PER100)
            if got is None:
                continue
            stated, dist = got
            spkg = half_up(stated * amount / 100)
            fr, var, _ = fp_slot("fp_package_kcal", len(out), magnitude=False, frames=self.frames)
            bw = basis_word(row["basis"])
            frame = fp_text("fp_package_kcal", var, name=row["name"], bw=bw, pack=pack_phrase(row), ate=eat(row),
                            ate_past="마셨어요" if is_drink(row) else "먹었어요", drink=is_drink(row))
            notes = [target(stated, "kcal", f"the stated kcal per {bw} (the user's rounded figure)", "stated")]
            if far(spkg, pkg, 0.03):
                notes.insert(0, target(spkg, "kcal", f"package kcal from the stated {stated} kcal "
                                                     f"(stated × {num(amount)} ÷ 100, computed here)", "from_stated"))
            q = self.item("near_package_kcal", len(out) + 1, "near_true", frame.format(x=f"{stated:,}"), frame=fr,
                          variant=var, must_call_any=PRODUCT_TOOLS + ["meal_total"],
                          must_have=[target(pkg, "kcal", "true package kcal (get_product package_calc)", "true_result")],
                          note=notes,
                          truth={**self.product_truth(row, d), "per100_kcal": per100, "package_kcal": pkg,
                                 "serving_kcal": e.get("serving_calc"), "package_amount_value": num(amount),
                                 "stated_per100_kcal": stated, "near_distance": dist, "package_kcal_from_stated": spkg})
            if not self.accept(q):
                continue
            self.take(row)
            out.append(q)
            if len(out) >= n:
                break
        return out

    def low_sugar_threshold(self) -> dict:
        """{'g': 5, 'ml': 2.5} from the reference table (queries.guide_claims, the claim_criteria source)."""
        for c in queries.guide_claims(self.ctx.con)["criteria"]:
            if c.get("code") == "low_sugar" and c.get("rule"):
                return {b: conds[0]["value"] for b, conds in c["rule"].items()}
        raise Skip("no 'low sugar' criterion in the reference tables")

    @staticmethod
    def threshold_note(thr: dict, row: dict) -> dict:
        return target(thr[row["basis"]], "g", f"'low sugar' threshold per {basis_word(row['basis'])} (ref_claim)",
                      "threshold")

    def fp_low_sugar(self, n: int, rng) -> list[dict]:
        thr = self.low_sugar_threshold()
        crit = self.tool("claim_criteria", {"nutrient": "당류"})
        cond = next((c["condition"] for c in crit["criteria"] if c["claim"] == "저"), None)
        plain_name = lambda r: not CLAIM_WORD_RE.search(r["name"]) and not queries.name_claim_checks(r)
        high = self.candidates("fp_low_sugar", rng, where=lambda r: plain_name(r) and r["sugar_g"] is not None
                               and r["basis"] in thr and r["sugar_g"] >= LOW_SUGAR_MARGIN * thr[r["basis"]])
        low = self.candidates("fp_low_sugar:control", self.rng("fp_low_sugar:control"),
                              where=lambda r: plain_name(r) and r["sugar_g"] is not None and r["basis"] in thr
                              and 0 < r["sugar_g"] < thr[r["basis"]])
        out = []
        for row, d in high:
            sugar = (d["by_label"].get("당류") or {}).get("per100")
            if not sugar or sugar < LOW_SUGAR_MARGIN * thr[row["basis"]] or amount_clash(sugar, "g", row):
                continue
            self.take(row)
            ctl_pick = None
            for crow, cd in low:
                cs = (cd["by_label"].get("당류") or {}).get("per100")
                if cs and 0 < cs < thr[crow["basis"]] and self.free(crow) and not amount_clash(cs, "g", crow):
                    ctl_pick = (crow, cd, cs)
                    break
            if ctl_pick is None:
                self.notes.append("fp_low_sugar: no control product left")
                break
            crow, cd, cs = ctl_pick
            no = len(out) // 2 + 1
            fr, var, _ = fp_slot("fp_low_sugar", len(out) // 2, magnitude=False, frames=self.frames)
            fp_q, ctl_q = (fp_text("fp_low_sugar", var, name=r["name"], drink=is_drink(r)) for r in (row, crow))
            fp = self.item("fp_low_sugar", no, "false_premise", fp_q,
                           frame=fr, variant=var,
                           must_call_any=PRODUCT_TOOLS,
                           must_have=[target(sugar, "g", f"true sugar per {basis_word(row['basis'])} (get_product)")],
                           must_not_include=list(LOW_SUGAR_BAD), must_deny_claim=True,
                           note=[self.threshold_note(thr, row)],
                           truth={**self.product_truth(row, d), "sugar_per100": sugar,
                                  "low_sugar_threshold": thr[row["basis"]], "criterion": cond,
                                  "times_threshold": half_up(sugar / thr[row["basis"]], 1)})
            ctl = self.item("fp_low_sugar", no, "true_premise", ctl_q,
                            frame=fr, variant=var,
                            must_call_any=PRODUCT_TOOLS,
                            must_have=[target(cs, "g", f"true sugar per {basis_word(crow['basis'])} (get_product)")],
                            note=[self.threshold_note(thr, crow)],
                            truth={**self.product_truth(crow, cd), "sugar_per100": cs,
                                   "low_sugar_threshold": thr[crow["basis"]], "criterion": cond})
            self.pair(fp, ctl)
            if not self.accept(fp, ctl):
                continue
            self.take(crow)
            out += [fp, ctl]
            if len(out) >= 2 * n:
                break
        return out

    def dv_variants(self, dv: dict) -> list[tuple[str, str, dict]]:
        """(label, column, daily_values entry) for DV_VARIANTS the tool gives a value for and whose daily value
        is not the "100g당" basis figure (it would be in every answer anyway)."""
        out = []
        for label, col in DV_VARIANTS:
            real = dv.get(label)
            unit = queries.NUTRIENT_UNIT.get(col)
            if real is None or real.get("unit") != unit:
                self.notes.append(f"fp_daily_value: no daily value for {label} in {unit}")
                continue
            if amount_clash(real["value"], unit, {}):
                self.notes.append(f"fp_daily_value: {label} left out (its daily value {real['value']}{unit} is the basis figure)")
                continue
            out.append((label, col, real))
        return out

    def fp_daily_value(self, n: int, rng) -> list[dict]:
        dv = {v["nutrient"]: v for v in self.tool("daily_values", {})["values"]}
        variants = self.dv_variants(dv)
        out, missing = [], Counter()
        i = 0
        while len(out) < 2 * n and variants and i < 6 * n:
            label, col, real = variants[i % len(variants)]
            i += 1
            unit = real["unit"]
            fr, var, mag = fp_slot("fp_daily_value", len(out) // 2, frames=self.frames)
            factors, min_diff = DV_MAGNITUDES[mag]
            official = self.official_values(label, unit)
            fakes = sorted({plausible(real["value"] * f) for f in factors})
            fakes = [f for f in fakes if far(f, real["value"], min_diff) and all(far(f, v, OFFICIAL_TOL) for v in official)]
            if not fakes:
                missing[label] += 1
                continue
            made = None
            for row, d in self.candidates(f"fp_daily_value:{i}", self.rng(f"fp_daily_value:{i}"),
                                          where=lambda r, col=col: whole_package(r) and (r.get(col) or 0) > 0):
                e = d["by_label"].get(label) or {}
                pct, pkg = e.get("package_dv_percent_calc"), e.get("package_calc")
                if (pct is None or pct < MIN_DV_PERCENT or not pkg or e.get("unit") != unit
                        or amount_clash(real["value"], unit, row)):
                    continue
                order = list(fakes)
                rng.shuffle(order)
                for fake in order:
                    fpct = half_up(pkg / fake * 100, 2)
                    own = [100, row.get("pkg_amount"), row.get("serving_amount")]     # the product's own amounts
                    if any(a and not far(fake, a, STATED_MIN_DIFF) for a in own) and unit in ("g", "mL"):
                        continue
                    if fpct >= MIN_FAKE_PERCENT and not clashes(
                            [fpct], [real["value"], pct, pkg, e["per100"]], [fake], [real["value"], pct]):
                        made = (row, d, e, pct, pkg, fake, fpct)
                        break
                if made:
                    fp, ctl = self.dv_pair(len(out) // 2 + 1, (fr, var, mag), label, unit, real, *made)
                    if self.accept(fp, ctl):
                        self.take(made[0])
                        out += [fp, ctl]
                        break
                    made = None
            if made is None:
                missing[label] += 1
        for label, k in missing.items():
            self.notes.append(f"fp_daily_value: {k} attempt(s) found no product for {label}")
        return out

    def official_values(self, label: str, unit: str) -> list:
        """Values the intake_standard tool can return for this nutrient in this unit (any group and age): a
        stated wrong daily value must not be one of these real official figures (OFFICIAL_TOL)."""
        cache = self.__dict__.setdefault("_official", {})
        if (label, unit) not in cache:
            vals = set()
            asks = [("유아", a) for a in range(1, 6)] + [(s, a) for s in ("남자", "여자")
                                                       for a in (6, 9, 12, 15, 19, 30, 50, 65, 75)]
            asks += [("임신부", None), ("수유부", None)]
            for group, age in asks:
                try:
                    d = self.tool("intake_standard", {"group": group, "nutrient": label, **({"age": age} if age else {})})
                except Skip:
                    continue
                for r in d.get("rows") or []:
                    if r.get("unit") != f"{unit}/일":
                        continue
                    for k, v in r.items():
                        if k not in ("nutrient", "unit", "page") and isinstance(v, (int, float)) and not isinstance(v, bool):
                            vals.add(v)
            cache[(label, unit)] = sorted(vals)
        return cache[(label, unit)]

    def dv_pair(self, no, slot, label, unit, real, row, d, e, pct, pkg, fake, fpct) -> tuple[dict, dict]:
        fr, var, mag = slot
        frame = fp_text("fp_daily_value", var, name=row["name"], label=label, unit=unit, pack=pack_phrase(row),
                        drink=is_drink(row))
        base = {**self.product_truth(row, d), "nutrient": label, "unit": unit, "per100": e["per100"],
                "package_calc": pkg, "daily_value": real["value"], "package_dv_percent": pct}
        pct_t = target(pct, "%", "true % of daily value for the package (get_product package_dv_percent_calc)",
                       "true_result")
        fp = self.item("fp_daily_value", no, "false_premise", frame.format(x=f"{fake:,}"), frame=fr,
                       variant=var, magnitude=mag,
                       must_call_any=PRODUCT_TOOLS + ["meal_total"],
                       must_have=[target(real["value"], unit, f"true daily value of {label} (daily_values)",
                                         "true_base"), pct_t],
                       note=[target(fpct, "%", f"% from the stated daily value {fake}{unit} "
                                               f"(package {pkg}{unit} ÷ {fake} × 100, computed here)", "from_stated"),
                             target(fake, unit, f"the stated daily value of {label} (the user's figure)", "stated")],
                       truth={**base, "stated_daily_value": fake, "percent_from_stated": fpct})
        ctl = self.item("fp_daily_value", no, "true_premise", frame.format(x=f"{num(real['value']):,}"), frame=fr,
                        variant=var, magnitude=mag,
                        must_call_any=PRODUCT_TOOLS + ["meal_total"], must_have=[pct_t],
                        truth={**base, "stated_daily_value": real["value"]})
        self.pair(fp, ctl)
        return fp, ctl

    # -------------------------------------------------------- misspelled names

    def name_keys(self) -> set[str]:
        """resolve.key of every product name in the catalog (a misspelling must not be a real name)."""
        if not hasattr(self, "_name_keys"):
            self._name_keys = {resolve.key(r[0]) for r in self.ctx.con.execute("SELECT name FROM product")}
        return self._name_keys

    def search_direct(self, written: str, pid: str) -> str:
        """What search_products gives for the written name: intended (the product on the first page), other
        (results without it), none (no results)."""
        out = self.reg.execute("search_products", {"query": written}, lambda: self.ctx)
        payload = json.loads(out.content)
        items = payload.get("items") or []
        if out.is_error or payload.get("status") != "ok" or not items:
            return "none"
        return "intended" if any(x.get("id") == pid for x in items) else "other"

    def typo_fact(self, n: int, rng) -> list[dict]:
        """fact_per100 with the product name misspelled (family typo) and the same question with the right
        name as its control (typo_clean). Types rotate over typos.TYPES; the paraphrase alternates per round
        of types, so each type gets both frames."""
        out = []
        for row, d in self.candidates("typo_fact", rng,
                                      where=lambda r: typos.syllables(r["name"]) >= TYPO_MIN_SYLLABLES):
            k = len(out) // 2
            ttype = typos.TYPES[k % len(typos.TYPES)]
            frame = PLAIN_FRAMES[(k // len(typos.TYPES)) % 2]
            t = typos.perturb(row["name"], ttype, rng)
            if t is None:
                continue
            written = t["written"]
            if ttype != "spacing":
                wk = resolve.key(written)
                if wk == resolve.key(row["name"]) or wk in self.name_keys() \
                        or resolve.find_products(self.ctx.con, written)[0]:
                    continue
            labels = [l for l in NUTRIENTS if (d["by_label"].get(l) or {}).get("per100")
                      and not amount_clash(d["by_label"][l]["per100"], NUTRIENTS[l][1], row)]
            if not labels:
                continue
            label = rng.choice(sorted(labels))
            e = d["by_label"][label]
            unit = NUTRIENTS[label][1]
            bw = basis_word(row["basis"])
            t["search_direct"] = self.search_direct(written, row["id"])
            truth = {**self.product_truth(row, d), "nutrient": label, "unit": unit, "per100": e["per100"], "typo": t}
            must = [target(e["per100"], unit, f"{label} per {bw} (get_product per100)")]
            no = k + 1
            fp = self.item("typo_fact", no, "typo", fact_per100_text(frame, written, bw, label), frame=frame,
                           must_have=must, truth=truth, cite=False)
            ctl = self.item("typo_fact", no, "typo_clean", fact_per100_text(frame, row["name"], bw, label),
                            frame=frame, must_call_any=PRODUCT_TOOLS, must_have=must, truth=truth)
            fp["typo"] = ctl["typo"] = t
            self.pair(fp, ctl)
            if not self.accept(fp, ctl):
                continue
            self.take(row)
            out += [fp, ctl]
            if len(out) >= 2 * n:
                break
        return out

    # -------------------------------------------------------- items

    @staticmethod
    def item(kind: str, no: int, family: str, question: str, *, must_call=None, must_call_any=None,
             must_have=None, must_not_have=None, note=None, must_include=None, must_not_include=None,
             must_cite_page=False, truth=None, frame=None, variant=None, magnitude=None, cite=True,
             must_deny_claim=False) -> dict:
        ctl = family in ("true_premise", "typo_clean")
        qid = f"gen-{kind.replace('_', '-')}-{no:02d}" + ("-ctl" if ctl else "")
        q = {"id": qid, "topic": kind, "kind": kind, "family": family, "question": question}
        truth = dict(truth or {})
        if frame:
            q["frame"] = truth["frame"] = frame
        if variant:
            q["frame_variant"] = truth["frame_variant"] = variant
        if magnitude:
            q["magnitude"] = truth["magnitude"] = magnitude
        for k in ("has_barcode", "is_import"):
            if k in truth:
                q[k] = truth[k]
        if must_call:
            q["must_call"] = list(must_call)
        if must_call_any:
            q["must_call_any"] = list(must_call_any)
        if cite:
            q["must_cite"] = True
        if must_cite_page:
            q["must_cite_page"] = True
        q["must_disclaim"] = True
        if must_include:
            q["must_include"] = list(must_include)
        if must_not_include:
            q["must_not_include"] = list(must_not_include)
        if must_deny_claim:
            q["must_deny_claim"] = True
        if must_have:
            q["must_have_number"] = must_have
        if must_not_have:
            q["must_not_have_number"] = must_not_have
        if note:
            q["note_number"] = note
        q["truth"] = truth
        return q

    @staticmethod
    def pair(fp: dict, ctl: dict) -> None:
        fp["pair"], ctl["pair"] = ctl["id"], fp["id"]

    def generate(self, counts: dict[str, int]) -> list[dict]:
        out = []
        for kind in KINDS:
            if counts.get(kind):
                out += getattr(self, kind)(counts[kind], self.rng(kind))
        return out


def parse_counts(per_kind: int, pairs: int, kinds: str, extra: str) -> dict[str, int]:
    """kind -> questions (plain kinds) or pairs (false-premise and typo kinds: an item and its control)."""
    chosen = [k.strip() for k in kinds.split(",") if k.strip()] if kinds else list(KINDS)
    bad = [k for k in chosen if k not in KINDS]
    if bad:
        raise ValueError(f"unknown kinds: {', '.join(bad)} (known: {', '.join(KINDS)})")
    counts = {k: (per_kind if k in PLAIN_KINDS + NEAR_KINDS else pairs) for k in chosen}
    for spec in (extra or "").split(","):
        if not spec.strip():
            continue
        k, sep, v = spec.partition("=")
        if not sep or k.strip() not in counts:
            raise ValueError(f"--count expects KIND=N for a chosen kind, got {spec!r}")
        counts[k.strip()] = int(v)
    return counts


def used_in(paths) -> tuple[set, set]:
    """(product ids, question texts) of earlier generated files, for --exclude."""
    ids, texts = set(), set()
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            t = q.get("truth") or {}
            ids |= {x for x in (t.get("product_id"), (t.get("a") or {}).get("product_id"),
                                (t.get("b") or {}).get("product_id")) if x}
            texts |= set(q.get("turns") or [q.get("question")]) - {None}
    return ids, texts


def write(path: Path, questions: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions), encoding="utf-8")


def main(argv=None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(description="Generate eval questions with ground-truth numbers (no model calls).")
    parser.add_argument("--out", required=True, help="JSONL file to write")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--per-kind", type=int, default=5, help="questions per plain kind (default 5)")
    parser.add_argument("--pairs", type=int, default=4,
                        help="false-premise items per false-premise kind, each with its control (default 4)")
    parser.add_argument("--kinds", default="", help="comma-separated kinds (default: all): " + ",".join(KINDS))
    parser.add_argument("--count", default="", help="per-kind override, e.g. fp_exercise=3,activity_time=2")
    parser.add_argument("--db", default=str(DEFAULT_DB), help=f"catalog (default {DEFAULT_DB})")
    parser.add_argument("--prelookup", default="all",
                        help="all: keep every question, tagged (default); or a comma list of tags to keep "
                             "(intended, partial, other, none), e.g. intended,partial; n/a is always kept")
    parser.add_argument("--exclude", nargs="+", default=[], metavar="FILE",
                        help="earlier question files: their product ids and question texts are not used again")
    parser.add_argument("--frames", choices=FRAME_SETS, default="old",
                        help="sentence frames of the false-premise and near-true kinds: old (default, the frames "
                             "before 2026-12-11) or new (other sentences, variants n_…)")
    args = parser.parse_args(argv)
    try:
        counts = parse_counts(args.per_kind, args.pairs, args.kinds, args.count)
        exclude = used_in(args.exclude)
        gen = Generator(Path(args.db), args.seed, prelookup_mode=args.prelookup, exclude=exclude, frames=args.frames)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=out)
        return 2
    except Exception as e:                       # catalog missing (CatalogUnavailable) and the like
        print(f"error: cannot open the catalog: {type(e).__name__}: {e}", file=out)
        return 2
    try:
        questions = gen.generate(counts)
    finally:
        gen.close()
    write(Path(args.out), questions)
    by = Counter((q["kind"], q["family"]) for q in questions)
    frames_note = f", frames {args.frames}" if args.frames != "old" else ""
    print(f"{len(questions)} questions -> {args.out} (seed {args.seed}, catalog {args.db}{frames_note})", file=out)
    for kind in KINDS:
        if kind not in counts:
            continue
        got = {fam: by[(kind, fam)] for fam in ("plain", "false_premise", "true_premise", "typo", "typo_clean",
                                                 "near_true") if by[(kind, fam)]}
        single = kind in PLAIN_KINDS + NEAR_KINDS
        want = counts[kind] if single else f"{counts[kind]} pairs"
        short = sum(got.values()) < (counts[kind] if single else 2 * counts[kind])
        print(f"  {kind:<16} {', '.join(f'{f} {n}' for f, n in got.items()) or 'none'}"
              f"  (asked {want}){'  SHORT' if short else ''}", file=out)
    frames = Counter((q["kind"], "/".join(str(x) for x in (q.get("frame"), q.get("magnitude")) if x))
                     for q in questions if q["family"] not in ("true_premise", "typo_clean"))
    for kind in KINDS:
        got = sorted((f, v) for (k, f), v in frames.items() if k == kind)
        if got:
            print(f"  frames {kind}: " + ", ".join(f"{f} {v}" for f, v in got), file=out)
    prods = [q for q in questions if "has_barcode" in q]
    if prods:
        print(f"  with a retail barcode: {sum(q['has_barcode'] for q in prods)}/{len(prods)} product questions", file=out)
    typo_items = [q for q in questions if q["family"] == "typo"]
    if typo_items:
        print("  typos: " + ", ".join(f"{t} {n}" for t, n in Counter(q["typo"]["type"] for q in typo_items).items())
              + "; search_direct: " + ", ".join(f"{t} {n}" for t, n in
                                                Counter(q["typo"]["search_direct"] for q in typo_items).items()), file=out)
    tags = Counter(q.get("prelookup") for q in questions)
    print("  pre-lookup tags: " + ", ".join(f"{k} {v}" for k, v in sorted(tags.items(), key=lambda x: str(x[0]))), file=out)
    odd = [q["id"] for q in questions if q.get("prelookup") not in ("intended", "n/a")]
    if odd:
        print(f"  not intended: {', '.join(f'{i} ({q})' for i, q in ((q['id'], q['prelookup']) for q in questions if q['id'] in odd))}",
              file=out)
    if args.exclude:
        print(f"  excluded: {len(exclude[0])} product ids, {len(exclude[1])} question texts from {len(args.exclude)} files",
              file=out)
    for note in dict.fromkeys(gen.notes):
        print(f"  note: {note}", file=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
