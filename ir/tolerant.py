"""Wildcard queries, k-gram filtering, edit distance, and Soundex."""

from __future__ import annotations

import re
from collections import defaultdict


def kgrams(term: str, k: int = 2) -> list[str]:
    padded = f"${term.lower()}$"
    if len(padded) <= k:
        return [padded]
    return [padded[index : index + k] for index in range(len(padded) - k + 1)]


def build_kgram_index(terms: list[str], k: int = 2) -> dict[str, set[str]]:
    index: dict[str, set[str]] = defaultdict(set)
    for term in terms:
        for gram in kgrams(term, k):
            index[gram].add(term)
    return index


def build_soundex_index(terms: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for term in terms:
        if term.isalpha():
            grouped[soundex(term)].append(term)
    return grouped


def wildcard_grams(pattern: str, k: int = 2) -> list[str]:
    parts = pattern.lower().split("*")
    required: list[str] = []
    last = len(parts) - 1
    for index, part in enumerate(parts):
        if not part:
            continue
        padded = part
        if index == 0:
            padded = "$" + padded
        if index == last:
            padded = padded + "$"
        if len(padded) < k:
            continue
        required.extend(
            padded[offset : offset + k] for offset in range(len(padded) - k + 1)
        )
    return required


def wildcard_regex(pattern: str) -> re.Pattern[str]:
    body = "".join(".*" if char == "*" else re.escape(char) for char in pattern.lower())
    return re.compile("^" + body + "$")


def wildcard_search(
    pattern: str, kgram_index: dict[str, set[str]], terms: list[str], k: int = 2
) -> dict:
    pattern = pattern.lower().strip()
    expression = wildcard_regex(pattern)
    required = wildcard_grams(pattern, k)
    if required:
        candidates: set[str] | None = None
        for gram in required:
            bucket = kgram_index.get(gram, set())
            candidates = set(bucket) if candidates is None else candidates & bucket
        pool = candidates or set()
    else:
        pool = set(terms)
    matches = sorted(term for term in pool if expression.match(term))
    return {
        "pattern": pattern,
        "grams": required,
        "candidates": len(pool),
        "matches": matches[:40],
        "match_count": len(matches),
    }


def edit_distance(left: str, right: str, max_distance: int = 2) -> int:
    if abs(len(left) - len(right)) > max_distance:
        return max_distance + 1
    previous = list(range(len(right) + 1))
    for index, left_char in enumerate(left, start=1):
        current = [index]
        smallest = index
        for right_index, right_char in enumerate(right, start=1):
            insert_cost = current[right_index - 1] + 1
            delete_cost = previous[right_index] + 1
            replace_cost = previous[right_index - 1] + (left_char != right_char)
            best = min(insert_cost, delete_cost, replace_cost)
            current.append(best)
            if best < smallest:
                smallest = best
        if smallest > max_distance:
            return max_distance + 1
        previous = current
    return previous[-1]


def spelling_candidates(
    word: str,
    kgram_index: dict[str, set[str]],
    document_frequency: dict[str, int],
    max_distance: int = 2,
    k: int = 2,
) -> dict:
    word = word.lower()
    grams = kgrams(word, k)
    shared: dict[str, int] = defaultdict(int)
    for gram in grams:
        for term in kgram_index.get(gram, ()):
            if term != word:
                shared[term] += 1
    threshold = max(1, len(grams) // 2)
    pool = [term for term, count in shared.items() if count >= threshold]
    used_fallback = False
    if not pool:
        pool = list(document_frequency)
        used_fallback = True
    ranked = []
    for term in pool:
        distance = edit_distance(word, term, max_distance)
        if distance <= max_distance:
            ranked.append((distance, -document_frequency.get(term, 0), term))
    ranked.sort()
    suggestions = [
        {
            "term": term,
            "edit_distance": distance,
            "document_frequency": document_frequency.get(term, 0),
        }
        for distance, _, term in ranked[:8]
    ]
    return {
        "word": word,
        "kgram_pool": 0 if used_fallback else len(pool),
        "used_full_scan": used_fallback,
        "suggestions": suggestions,
    }


def soundex(word: str) -> str:
    letters = "".join(char for char in word.upper() if char.isalpha())
    if not letters:
        return ""
    codes = {}
    for char, code in zip("BFPV", "1111"):
        codes[char] = code
    for char in "CGJKQSXZ":
        codes[char] = "2"
    codes["D"] = "3"
    codes["T"] = "3"
    codes["L"] = "4"
    codes["M"] = "5"
    codes["N"] = "5"
    codes["R"] = "6"
    digits: list[str] = []
    previous = codes.get(letters[0], "")
    for char in letters[1:]:
        if char in {"H", "W"}:
            continue
        code = codes.get(char)
        if code is None:
            previous = ""
            continue
        if code != previous:
            digits.append(code)
        previous = code
    return (letters[0] + "".join(digits) + "000")[:4]


def phonetic_matches(word: str, soundex_index: dict[str, list[str]], limit: int = 12) -> dict:
    code = soundex(word)
    terms = [term for term in soundex_index.get(code, []) if term != word.lower()]
    terms.sort()
    return {"word": word.lower(), "code": code, "matches": terms[:limit], "match_count": len(terms)}
