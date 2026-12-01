"""Tokenization, normalization, inverted index, and phrase indexes."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from nltk.stem import PorterStemmer, WordNetLemmatizer

from ir.documents import Document

TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")

STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "did", "do", "does", "doing", "down",
    "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me",
    "more", "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on",
    "once", "only", "or", "other", "our", "ours", "ourselves", "out", "over",
    "own", "same", "she", "should", "so", "some", "such", "than", "that", "the",
    "their", "theirs", "them", "themselves", "then", "there", "these", "they",
    "this", "those", "through", "to", "too", "under", "until", "up", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "with", "you", "your", "yours", "yourself", "yourselves",
}

_STEMMER = PorterStemmer()
_LEMMATIZER: WordNetLemmatizer | None = None


def ensure_wordnet() -> None:
    global _LEMMATIZER
    if _LEMMATIZER is not None:
        return
    import nltk

    for package in ("wordnet", "omw-1.4"):
        try:
            nltk.data.find(f"corpora/{package}")
        except LookupError:
            nltk.download(package, quiet=True)
    _LEMMATIZER = WordNetLemmatizer()


@lru_cache(maxsize=100_000)
def stem_token(token: str) -> str:
    return _STEMMER.stem(token)


@lru_cache(maxsize=100_000)
def lemma_token(token: str) -> str:
    ensure_wordnet()
    assert _LEMMATIZER is not None
    if not token.isalpha() or len(token) <= 2:
        return token
    best = token
    for pos in ("v", "n", "a", "r"):
        form = _LEMMATIZER.lemmatize(token, pos)
        if form != token and len(form) < len(best):
            best = form
    return best


@dataclass(frozen=True)
class PrepOptions:
    lowercase: bool = True
    stopwords: bool = True
    hyphen: str = "split"  # keep, split, join
    normalize: str = "none"  # none, stem, lemma


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text)


def apply_hyphen(tokens: list[str], mode: str) -> list[str]:
    if mode == "keep":
        return list(tokens)
    output: list[str] = []
    for token in tokens:
        if "-" not in token:
            output.append(token)
            continue
        parts = [part for part in token.split("-") if part]
        if mode == "join":
            output.append("".join(parts))
        else:
            output.extend(parts)
    return output


def preprocess_tokens(tokens: list[str], options: PrepOptions) -> list[str]:
    processed = list(tokens)
    if options.lowercase or options.normalize != "none":
        processed = [token.lower() for token in processed]
    processed = apply_hyphen(processed, options.hyphen)
    if options.stopwords:
        processed = [token for token in processed if token.lower() not in STOPWORDS]
    processed = [token for token in processed if len(token) > 1]
    if options.normalize == "stem":
        processed = [stem_token(token) for token in processed]
    elif options.normalize == "lemma":
        processed = [lemma_token(token) for token in processed]
    return processed


def phrase_tokens(text: str) -> list[str]:
    """Lowercase and split hyphens, but keep stop words and word order."""
    tokens = [token.lower() for token in tokenize(text)]
    return [token for token in apply_hyphen(tokens, "split") if token]


@dataclass
class CorpusIndex:
    postings: dict[str, dict[str, list[int]]]
    names: dict[str, str]
    vocabulary: int
    token_count: int


def build_index(documents: list[Document], options: PrepOptions) -> CorpusIndex:
    postings: dict[str, dict[str, list[int]]] = {}
    names = {document.doc_id: document.name for document in documents}
    token_count = 0
    for document in documents:
        tokens = preprocess_tokens(tokenize(document.text), options)
        token_count += len(tokens)
        for position, token in enumerate(tokens):
            postings.setdefault(token, {}).setdefault(document.doc_id, []).append(position)
    return CorpusIndex(
        postings=postings,
        names=names,
        vocabulary=len(postings),
        token_count=token_count,
    )


def preprocess_query(query: str, options: PrepOptions) -> list[str]:
    return preprocess_tokens(tokenize(query), options)


def search_index(
    index: CorpusIndex, query: str, options: PrepOptions, mode: str = "ranked"
) -> tuple[list[str], list[tuple[str, int]]]:
    terms = preprocess_query(query, options)
    scores: dict[str, int] = {}
    for term in terms:
        for doc_id, positions in index.postings.get(term, {}).items():
            scores[doc_id] = scores.get(doc_id, 0) + len(positions)
    if mode == "AND" and terms:
        scores = {
            doc_id: score
            for doc_id, score in scores.items()
            if all(doc_id in index.postings.get(term, {}) for term in terms)
        }
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return terms, ranked


def snippet(text: str, terms: list[str], radius: int = 160) -> str:
    haystack = text.lower()
    position = -1
    for term in terms:
        position = haystack.find(term.lower())
        if position >= 0:
            break
    if position < 0:
        position = 0
    start = max(0, position - 70)
    end = min(len(text), position + radius)
    chunk = " ".join(text[start:end].split())
    prefix = "... " if start else ""
    suffix = " ..." if end < len(text) else ""
    return prefix + chunk + suffix


def preprocessing_stages(text: str) -> list[tuple[str, list[str]]]:
    raw = tokenize(text)
    lower = [token.lower() for token in raw]
    split = apply_hyphen(lower, "split")
    without_stops = [token for token in split if token not in STOPWORDS and len(token) > 1]
    return [
        ("Tokenization (hyphenated words kept intact)", raw),
        ("Lowercasing", lower),
        ("Hyphen handling: split on the hyphen", split),
        ("Stop-word removal", without_stops),
        ("Stemming (Porter)", [stem_token(token) for token in without_stops]),
        ("Lemmatization (WordNet)", [lemma_token(token) for token in without_stops]),
    ]


def first_hyphenated(text: str) -> str | None:
    fallback = None
    for token in tokenize(text):
        if "-" not in token:
            continue
        parts = [part for part in token.split("-") if part]
        if not parts or not all(part.isalpha() for part in parts):
            continue
        if all(len(part) >= 4 for part in parts):
            return token
        if fallback is None and len(token) > 4:
            fallback = token
    return fallback


def best_hyphen_example(documents: list[Document]) -> dict | None:
    counts: dict[str, int] = {}
    owner: dict[str, str] = {}
    for document in documents:
        seen: set[str] = set()
        for token in tokenize(document.text):
            parts = token.split("-")
            if len(parts) < 2 or not all(part.isalpha() and len(part) >= 4 for part in parts):
                continue
            key = token.lower()
            if key in seen:
                continue
            seen.add(key)
            counts[key] = counts.get(key, 0) + 1
            owner.setdefault(key, document.name)
    if not counts:
        return None
    preferred = ("full-text", "pseudo-relevance", "term-document", "large-scale")
    token = next((item for item in preferred if counts.get(item, 0) >= 2), None)
    if token is None:
        token = max(counts, key=lambda item: counts[item])
    return {
        "token": token,
        "document": owner[token],
        "documents": counts[token],
        "keep": token,
        "split": " ".join(apply_hyphen([token], "split")),
        "join": "".join(apply_hyphen([token], "join")),
    }


def build_phrase_data(
    documents: list[Document],
) -> tuple[dict[str, list[str]], dict[str, str], dict[tuple[str, str], set[str]]]:
    tokens_by_doc: dict[str, list[str]] = {}
    names: dict[str, str] = {}
    biword: dict[tuple[str, str], set[str]] = {}
    for document in documents:
        tokens = phrase_tokens(document.text)
        tokens_by_doc[document.doc_id] = tokens
        names[document.doc_id] = document.name
        for left, right in zip(tokens, tokens[1:]):
            biword.setdefault((left, right), set()).add(document.doc_id)
    return tokens_by_doc, names, biword


def positional_hits(
    tokens_by_doc: dict[str, list[str]], terms: list[str]
) -> dict[str, list[int]]:
    width = len(terms)
    if width == 0:
        return {}
    hits: dict[str, list[int]] = {}
    for doc_id, tokens in tokens_by_doc.items():
        positions = [
            index
            for index in range(len(tokens) - width + 1)
            if tokens[index : index + width] == terms
        ]
        if positions:
            hits[doc_id] = positions
    return hits


def biword_hits(
    biword: dict[tuple[str, str], set[str]], terms: list[str]
) -> set[str]:
    if len(terms) < 2:
        return set()
    postings = [biword.get((left, right), set()) for left, right in zip(terms, terms[1:])]
    if any(not posting for posting in postings):
        return set()
    return set.intersection(*postings)


def pair_positions(tokens: list[str], left: str, right: str) -> list[int]:
    return [
        index
        for index in range(len(tokens) - 1)
        if tokens[index] == left and tokens[index + 1] == right
    ]
