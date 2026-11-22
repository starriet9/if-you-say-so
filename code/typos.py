"""Misspelled product names for the typo eval kind (generate.py `typo_fact`). Pure functions, no catalog.

Only Hangul syllables are edited. Types (one edit unless stated):
  spacing   remove one space, remove all spaces, or insert one space between two syllables of a word of
            4+ syllables (the service ignores spacing; a baseline)
  vowel     ㅐ↔ㅔ, ㅒ↔ㅖ, ㅙ↔ㅚ↔ㅞ
  glide     ㅕ↔ㅓ, ㅑ↔ㅏ, ㅛ↔ㅗ, ㅠ↔ㅜ ("쥬스" / "주스")
  consonant initial plain/aspirated/tense: ㄱ/ㅋ/ㄲ, ㄷ/ㅌ/ㄸ, ㅂ/ㅍ/ㅃ, ㅅ/ㅆ, ㅈ/ㅊ/ㅉ
  batchim   drop a final consonant, simplify a double final (닭 → 닥), or swap the finals ㄴ/ㅇ/ㅁ
  keyboard  one initial consonant or vowel replaced by its neighbour in the same row of the 두벌식 layout
            (ㅛ-ㅕ-ㅑ-ㅐ-ㅔ, ㅗ-ㅓ-ㅏ-ㅣ, ㅠ-ㅜ-ㅡ; ㅂ-ㅈ-ㄷ-ㄱ-ㅅ, ㅁ-ㄴ-ㅇ-ㄹ-ㅎ, ㅋ-ㅌ-ㅊ-ㅍ)
  swap      two adjacent different syllables exchanged
  double    two different edits of the types vowel/glide/consonant/batchim/keyboard on two syllables
`perturb(name, kind, rng)` returns {"type", "original", "written", "position"} (position: index of the
edited character in `original`; a list for swap and double; for spacing the index of the space removed
or the character before which one was inserted, or "all") or None when the name offers no such edit.
"""
from __future__ import annotations

import random

TYPES = ("spacing", "vowel", "glide", "consonant", "batchim", "keyboard", "swap", "double")
SINGLE_EDITS = ("vowel", "glide", "consonant", "batchim", "keyboard")

INITIALS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
FINALS = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ",
          "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

VOWEL_SWAPS = {"ㅐ": "ㅔ", "ㅔ": "ㅐ", "ㅒ": "ㅖ", "ㅖ": "ㅒ", "ㅙ": "ㅚㅞ", "ㅚ": "ㅙㅞ", "ㅞ": "ㅙㅚ"}
GLIDE_SWAPS = {"ㅕ": "ㅓ", "ㅓ": "ㅕ", "ㅑ": "ㅏ", "ㅏ": "ㅑ", "ㅛ": "ㅗ", "ㅗ": "ㅛ", "ㅠ": "ㅜ", "ㅜ": "ㅠ"}
CONSONANT_GROUPS = ("ㄱㅋㄲ", "ㄷㅌㄸ", "ㅂㅍㅃ", "ㅅㅆ", "ㅈㅊㅉ")
DOUBLE_FINALS = {"ㄳ": "ㄱ", "ㄵ": "ㄴ", "ㄶ": "ㄴ", "ㄺ": "ㄱ", "ㄻ": "ㅁ", "ㄼ": "ㄹ", "ㄽ": "ㄹ", "ㄾ": "ㄹ",
                 "ㄿ": "ㄹ", "ㅀ": "ㄹ", "ㅄ": "ㅂ", "ㄲ": "ㄱ", "ㅆ": "ㅅ"}
NASAL_FINALS = "ㄴㅇㅁ"
KEY_ROWS = ("ㅛㅕㅑㅐㅔ", "ㅗㅓㅏㅣ", "ㅠㅜㅡ", "ㅂㅈㄷㄱㅅ", "ㅁㄴㅇㄹㅎ", "ㅋㅌㅊㅍ")


def is_syllable(ch: str) -> bool:
    return "가" <= ch <= "힣"


def split(ch: str) -> tuple[str, str, str]:
    """A Hangul syllable -> (initial, vowel, final or "")."""
    n = ord(ch) - 0xAC00
    return INITIALS[n // 588], VOWELS[(n % 588) // 28], FINALS[n % 28]


def join(initial: str, vowel: str, final: str = "") -> str:
    return chr(0xAC00 + (INITIALS.index(initial) * 21 + VOWELS.index(vowel)) * 28 + FINALS.index(final))


def syllables(name: str) -> int:
    return sum(is_syllable(c) for c in name)


def _neighbours(jamo: str) -> list[str]:
    for row in KEY_ROWS:
        i = row.find(jamo)
        if i >= 0:
            return [row[j] for j in (i - 1, i + 1) if 0 <= j < len(row)]
    return []


def syllable_edits(ch: str, kind: str) -> list[str]:
    """Every syllable one edit of this kind can make from `ch` (empty when none)."""
    if not is_syllable(ch):
        return []
    i, v, f = split(ch)
    out: list[str] = []
    if kind == "vowel":
        out = [join(i, w, f) for w in VOWEL_SWAPS.get(v, "")]
    elif kind == "glide":
        out = [join(i, w, f) for w in GLIDE_SWAPS.get(v, "")]
    elif kind == "consonant":
        group = next((g for g in CONSONANT_GROUPS if i in g), "")
        out = [join(c, v, f) for c in group if c != i]
    elif kind == "batchim":
        if f:
            out.append(join(i, v, ""))
            if f in DOUBLE_FINALS:
                out.append(join(i, v, DOUBLE_FINALS[f]))
            if f in NASAL_FINALS:
                out += [join(i, v, g) for g in NASAL_FINALS if g != f]
    elif kind == "keyboard":
        out = [join(c, v, f) for c in _neighbours(i) if c in INITIALS]
        out += [join(i, w, f) for w in _neighbours(v) if w in VOWELS]
    return [s for s in dict.fromkeys(out) if s != ch]


def _one_edit(name: str, kind: str, rng: random.Random, avoid=()) -> tuple[str, int] | None:
    spots = [(k, s) for k, ch in enumerate(name) if k not in avoid for s in syllable_edits(ch, kind)]
    if not spots:
        return None
    k, s = rng.choice(spots)
    return name[:k] + s + name[k + 1:], k


def _spacing(name: str, rng: random.Random) -> tuple[str, object] | None:
    options = []
    spaces = [k for k, c in enumerate(name) if c == " "]
    options += [("remove", k) for k in spaces]
    if len(spaces) >= 2:
        options.append(("all", None))
    k = 0
    for word in name.split(" "):
        if syllables(word) >= 4:
            options += [("insert", k + j) for j in range(1, len(word)) if is_syllable(word[j - 1]) and is_syllable(word[j])]
        k += len(word) + 1
    if not options:
        return None
    how, k = rng.choice(options)
    if how == "remove":
        return name[:k] + name[k + 1:], k
    if how == "all":
        return name.replace(" ", ""), "all"
    return name[:k] + " " + name[k:], k


def _swap(name: str, rng: random.Random) -> tuple[str, list] | None:
    spots = [k for k in range(len(name) - 1) if is_syllable(name[k]) and is_syllable(name[k + 1])
             and name[k] != name[k + 1]]
    if not spots:
        return None
    k = rng.choice(spots)
    return name[:k] + name[k + 1] + name[k] + name[k + 2:], [k, k + 1]


def perturb(name: str, kind: str, rng: random.Random) -> dict | None:
    """One misspelling of `name` of type `kind` (see the module docstring), or None."""
    if kind == "spacing":
        got = _spacing(name, rng)
    elif kind == "swap":
        got = _swap(name, rng)
    elif kind == "double":
        kinds = list(SINGLE_EDITS)
        rng.shuffle(kinds)
        got = None
        for a in kinds:
            first = _one_edit(name, a, rng)
            if first is None:
                continue
            for b in kinds:
                if b == a:
                    continue
                second = _one_edit(first[0], b, rng, avoid={first[1]})
                if second is not None:
                    got = (second[0], sorted([first[1], second[1]]))
                    break
            if got:
                break
    elif kind in SINGLE_EDITS:
        got = _one_edit(name, kind, rng)
    else:
        raise ValueError(f"unknown typo type: {kind}")
    if got is None or got[0] == name:
        return None
    written, position = got
    return {"type": kind, "original": name, "written": written, "position": position}
