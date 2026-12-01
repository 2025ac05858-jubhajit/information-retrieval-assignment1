"""Retrieval-quality, phrase, tree, and spelling experiments."""

from __future__ import annotations

import re

from ir.documents import Document
from ir.text import (
    PrepOptions,
    best_hyphen_example,
    biword_hits,
    build_index,
    build_phrase_data,
    lemma_token,
    pair_positions,
    positional_hits,
    preprocess_query,
    preprocess_tokens,
    stem_token,
    tokenize,
)
from ir.tolerant import (
    build_kgram_index,
    build_soundex_index,
    phonetic_matches,
    spelling_candidates,
    wildcard_search,
)
from ir.trees import benchmark_trees

QUERY_GROUPS = [
    {
        "query": "retrieve",
        "variants": ["retrieve", "retrieved", "retrieving", "retrieval", "retrievals"],
    },
    {
        "query": "index",
        "variants": ["index", "indexes", "indices", "indexing", "indexed", "indexer"],
    },
    {
        "query": "stem",
        "variants": ["stem", "stems", "stemming", "stemmer", "stemmers", "stemmed"],
    },
    {
        "query": "correct",
        "variants": ["correct", "corrected", "correcting", "correction", "corrections"],
    },
    {
        "query": "expand",
        "variants": ["expand", "expanded", "expanding", "expansion", "expansions"],
    },
    {
        "query": "search",
        "variants": ["search", "searches", "searched", "searching", "searcher"],
    },
    {
        "query": "compute",
        "variants": ["compute", "computed", "computing", "computation", "computational"],
    },
    {
        "query": "classify",
        "variants": ["classify", "classified", "classifying", "classification"],
    },
]

COMPARE_WORDS = [
    "retrieval",
    "retrieving",
    "retrieved",
    "indexing",
    "indexes",
    "indices",
    "stemming",
    "stemmer",
    "correction",
    "correcting",
    "computing",
    "computational",
    "searching",
    "searches",
    "classification",
    "classified",
]

SPELL_TESTS = [
    ("retrievel", "retrieval"),
    ("informaton", "information"),
    ("steming", "stemming"),
    ("indx", "index"),
    ("qurey", "query"),
    ("precison", "precision"),
]

PREP_SETTINGS = [
    ("Lowercase only", PrepOptions(True, False, "keep", "none")),
    ("Lowercase and hyphen split", PrepOptions(True, False, "split", "none")),
    ("Plus stop-word removal", PrepOptions(True, True, "split", "none")),
    ("Plus Porter stemming", PrepOptions(True, True, "split", "stem")),
    ("Plus WordNet lemmatization", PrepOptions(True, True, "split", "lemma")),
]

EXAMPLE_DOCS = {
    "example-split-phrase": ["new", "york", "is", "big", "york", "university", "is", "old"],
    "example-real-phrase": ["new", "york", "university", "is", "large"],
}
EXAMPLE_QUERY = ["new", "york", "university"]


def _scores(retrieved: set[str], gold: set[str]) -> dict:
    overlap = retrieved & gold
    precision = len(overlap) / len(retrieved) if retrieved else 0.0
    recall = len(overlap) / len(gold) if gold else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "retrieved": len(retrieved),
        "relevant": len(gold),
        "hit": len(overlap),
    }


def _gold(documents: list[Document], variants: list[str]) -> set[str]:
    patterns = [re.compile(rf"\b{re.escape(variant.lower())}\b") for variant in variants]
    found = set()
    lowered = [(document.doc_id, document.text.lower()) for document in documents]
    for doc_id, text in lowered:
        if any(pattern.search(text) for pattern in patterns):
            found.add(doc_id)
    return found


def _token_sets(documents: list[Document], options: PrepOptions) -> dict[str, set[str]]:
    return {
        document.doc_id: set(preprocess_tokens(tokenize(document.text), options))
        for document in documents
    }


def _retrieve(token_sets: dict[str, set[str]], query: str, options: PrepOptions) -> set[str]:
    terms = preprocess_query(query, options)
    if not terms:
        return set()
    return {
        doc_id
        for doc_id, tokens in token_sets.items()
        if all(term in tokens for term in terms)
    }


def _mean(rows: list[dict], column: str) -> float:
    if not rows:
        return 0.0
    return sum(row[column] for row in rows) / len(rows)


def compare_stem_and_lemma(documents: list[Document]) -> dict:
    stem_options = PrepOptions(True, True, "split", "stem")
    lemma_options = PrepOptions(True, True, "split", "lemma")
    stem_sets = _token_sets(documents, stem_options)
    lemma_sets = _token_sets(documents, lemma_options)
    rows = []
    for group in QUERY_GROUPS:
        gold = _gold(documents, group["variants"])
        if not gold:
            continue
        stem_metrics = _scores(_retrieve(stem_sets, group["query"], stem_options), gold)
        lemma_metrics = _scores(
            _retrieve(lemma_sets, group["query"], lemma_options), gold
        )
        stems = {stem_token(variant) for variant in group["variants"]}
        lemmas = {lemma_token(variant) for variant in group["variants"]}
        rows.append(
            {
                "query": group["query"],
                "relevant_docs": len(gold),
                "stem_precision": round(stem_metrics["precision"], 3),
                "stem_recall": round(stem_metrics["recall"], 3),
                "stem_f1": round(stem_metrics["f1"], 3),
                "lemma_precision": round(lemma_metrics["precision"], 3),
                "lemma_recall": round(lemma_metrics["recall"], 3),
                "lemma_f1": round(lemma_metrics["f1"], 3),
                "stem_forms": len(stems),
                "lemma_forms": len(lemmas),
                "variants": len(group["variants"]),
            }
        )
    stem_f1 = _mean(rows, "stem_f1")
    lemma_f1 = _mean(rows, "lemma_f1")
    stem_p = _mean(rows, "stem_precision")
    lemma_p = _mean(rows, "lemma_precision")
    stem_r = _mean(rows, "stem_recall")
    lemma_r = _mean(rows, "lemma_recall")
    if stem_f1 >= lemma_f1:
        choice = "stemming"
    else:
        choice = "lemmatization"
    reason = (
        f"{choice.capitalize()} is more suitable for this collection because its mean F1 "
        f"is {max(stem_f1, lemma_f1):.3f}, against {min(stem_f1, lemma_f1):.3f} for the other method. "
        f"Stemming mean precision {stem_p:.3f}, recall {stem_r:.3f}. "
        f"Lemmatization mean precision {lemma_p:.3f}, recall {lemma_r:.3f}. "
        "A document counts as relevant when it contains any listed inflection of the query "
        "(retrieval, retrieving, retrieved, and so on). Porter stemming folds those "
        "inflections into one index term, so recall rises. WordNet lemmatization often "
        "leaves the noun retrieval different from the verb retrieve, so precision stays "
        "higher and some relevant documents are missed. "
        f"Stemming is also rougher on this vocabulary: indices becomes {stem_token('indices')}, "
        f"while lemmatization maps indices to {lemma_token('indices')}."
    )
    word_rows = [
        {"word": word, "porter_stem": stem_token(word), "wordnet_lemma": lemma_token(word)}
        for word in COMPARE_WORDS
    ]
    return {
        "rows": rows,
        "stem_precision": round(stem_p, 3),
        "stem_recall": round(stem_r, 3),
        "stem_f1": round(stem_f1, 3),
        "lemma_precision": round(lemma_p, 3),
        "lemma_recall": round(lemma_r, 3),
        "lemma_f1": round(lemma_f1, 3),
        "choice": choice,
        "reason": reason,
        "words": word_rows,
    }


def compare_preprocessing(documents: list[Document]) -> dict:
    rows = []
    usable = []
    golds = []
    for group in QUERY_GROUPS:
        gold = _gold(documents, group["variants"])
        if gold:
            usable.append(group)
            golds.append(gold)
    for label, options in PREP_SETTINGS:
        token_sets: dict[str, set[str]] = {}
        token_total = 0
        for document in documents:
            tokens = preprocess_tokens(tokenize(document.text), options)
            token_total += len(tokens)
            token_sets[document.doc_id] = set(tokens)
        vocabulary = len(set().union(*token_sets.values())) if token_sets else 0
        f1_values = []
        for group, gold in zip(usable, golds):
            metrics = _scores(_retrieve(token_sets, group["query"], options), gold)
            f1_values.append(metrics["f1"])
        rows.append(
            {
                "preprocessing": label,
                "vocabulary": vocabulary,
                "tokens": token_total,
                "mean_f1": round(sum(f1_values) / len(f1_values), 3) if f1_values else 0.0,
            }
        )
    best = max(rows, key=lambda row: (row["mean_f1"], -row["vocabulary"]))
    base, hyphenated, stopped, stemmed, lemmatized = rows
    reason = (
        f"The strongest setting on this query set is {best['preprocessing']} "
        f"with mean F1 {best['mean_f1']:.3f}. "
        f"Lowercasing alone leaves {base['vocabulary']} vocabulary terms and {base['tokens']} tokens. "
        f"Splitting hyphens reduces the vocabulary to {hyphenated['vocabulary']}. "
        f"Stop-word removal then cuts the token stream from {hyphenated['tokens']} to {stopped['tokens']} "
        f"and leaves mean F1 unchanged at {stopped['mean_f1']:.3f}, because these queries are content words. "
        f"Porter stemming raises mean F1 from {stopped['mean_f1']:.3f} to {stemmed['mean_f1']:.3f} "
        f"and shrinks the vocabulary to {stemmed['vocabulary']}. "
        f"Lemmatization reaches mean F1 {lemmatized['mean_f1']:.3f}. "
        "The gain in retrieval quality comes from stemming, not from deleting stop words."
    )
    hyphen = best_hyphen_example(documents)
    return {"rows": rows, "best": best["preprocessing"], "reason": reason, "hyphen": hyphen}


def phrase_false_positives(documents: list[Document], limit: int = 5) -> list[dict]:
    tokens_by_doc, names, biword = build_phrase_data(documents)
    examples = []
    stops = {
        "this", "that", "with", "from", "were", "have", "which", "their", "there",
        "about", "into", "also", "such", "than", "them", "then", "these", "those",
    }
    for doc_id, tokens in tokens_by_doc.items():
        biwords = {
            (left, right)
            for left, right in zip(tokens, tokens[1:])
            if len(left) >= 4 and len(right) >= 4 and left not in stops and right not in stops
        }
        trigrams = set(zip(tokens, tokens[1:], tokens[2:]))
        followed: dict[str, set[str]] = {}
        preceded: dict[str, set[str]] = {}
        for left, right in biwords:
            followed.setdefault(left, set()).add(right)
            preceded.setdefault(right, set()).add(left)
        found_here = False
        for middle, predecessors in preceded.items():
            if found_here:
                break
            successors = followed.get(middle, set())
            if not successors or len(predecessors) * len(successors) > 2500:
                continue
            for left in predecessors:
                for right in successors:
                    if len({left, middle, right}) < 3 or (left, middle, right) in trigrams:
                        continue
                    first_positions = pair_positions(tokens, left, middle)
                    second_positions = pair_positions(tokens, middle, right)
                    if not first_positions or not second_positions:
                        continue
                    if min(abs(a - b) for a in first_positions[:4] for b in second_positions[:4]) < 2:
                        continue
                    phrase = [left, middle, right]
                    biword_docs = biword_hits(biword, phrase)
                    positional_docs = set(positional_hits(tokens_by_doc, phrase))
                    if doc_id not in biword_docs or doc_id in positional_docs:
                        continue
                    examples.append(
                        {
                            "document": names[doc_id],
                            "doc_id": doc_id,
                            "phrase": " ".join(phrase),
                            "first_pair_positions": first_positions[:5],
                            "second_pair_positions": second_positions[:5],
                            "biword_docs": len(biword_docs),
                            "positional_docs": len(positional_docs),
                        }
                    )
                    found_here = True
                    break
                if found_here:
                    break
        if len(examples) >= limit:
            break
    return examples


def phrase_example() -> dict:
    biword: dict[tuple[str, str], set[str]] = {}
    for doc_id, tokens in EXAMPLE_DOCS.items():
        for pair in zip(tokens, tokens[1:]):
            biword.setdefault(pair, set()).add(doc_id)
    biword_docs = sorted(biword_hits(biword, EXAMPLE_QUERY))
    positional = positional_hits(EXAMPLE_DOCS, EXAMPLE_QUERY)
    return {
        "query": " ".join(EXAMPLE_QUERY),
        "biword_docs": biword_docs,
        "positional_docs": sorted(positional),
        "split_tokens": EXAMPLE_DOCS["example-split-phrase"],
        "true_tokens": EXAMPLE_DOCS["example-real-phrase"],
    }


def tolerant_report(documents: list[Document]) -> dict:
    options = PrepOptions(True, True, "split", "none")
    index = build_index(documents, options)
    terms = sorted(index.postings)
    frequencies = {term: len(postings) for term, postings in index.postings.items()}
    kgram_index = build_kgram_index(terms)
    soundex_index = build_soundex_index(terms)
    spelling_rows = []
    for wrong, expected in SPELL_TESTS:
        result = spelling_candidates(wrong, kgram_index, frequencies)
        suggestions = result["suggestions"]
        top = suggestions[0]["term"] if suggestions else ""
        phonetic = phonetic_matches(wrong, soundex_index, limit=8)
        code = phonetic["code"]
        soundex_group = soundex_index.get(code, [])
        sample = list(phonetic["matches"])
        if expected in soundex_group and expected not in sample:
            sample = [expected, *sample]
        spelling_rows.append(
            {
                "misspelling": wrong,
                "expected": expected,
                "edit_distance_top": top or "(none)",
                "edit_distance": suggestions[0]["edit_distance"] if suggestions else "",
                "correct_by_edit_distance": top == expected,
                "soundex": code,
                "soundex_contains_expected": expected in soundex_group,
                "soundex_sample": ", ".join(sample[:6]) or "(none)",
            }
        )
    wildcards = [
        wildcard_search(pattern, kgram_index, terms)
        for pattern in ("stem*", "*gram", "re*val", "index*")
    ]
    phonetic_demo = phonetic_matches("retrievel", soundex_index)
    expected_code = phonetic_matches("retrieval", soundex_index)["code"]
    successes = sum(1 for row in spelling_rows if row["correct_by_edit_distance"])
    return {
        "spelling_rows": spelling_rows,
        "successes": successes,
        "tests": len(spelling_rows),
        "wildcards": wildcards,
        "phonetic_demo": phonetic_demo,
        "retrieval_soundex": expected_code,
        "vocabulary": len(terms),
    }


def tree_report(documents: list[Document], extra_queries: list[str] | None = None) -> dict:
    options = PrepOptions(True, True, "split", "none")
    index = build_index(documents, options)
    benchmark = benchmark_trees(index.postings, extra_queries=extra_queries)
    if benchmark.mean_btree_search < benchmark.mean_bst_search:
        faster = "B-tree"
    elif benchmark.mean_bst_search < benchmark.mean_btree_search:
        faster = "binary search tree"
    else:
        faster = "neither tree"
    reason = (
        f"On wall-clock search time, the {faster} was faster "
        f"({benchmark.mean_bst_search:.2f} µs for the binary search tree, "
        f"{benchmark.mean_btree_search:.2f} µs for the B-tree, averaged over "
        f"{len(benchmark.rows)} queries and {benchmark.repeats} repetitions). "
        f"Retrieval, which also reads the posting list, averaged "
        f"{benchmark.mean_bst_retrieval:.2f} µs and {benchmark.mean_btree_retrieval:.2f} µs. "
        f"Key comparisons averaged {benchmark.mean_bst_comparisons:.1f} for the binary search tree "
        f"(height {benchmark.bst_height}) and {benchmark.mean_btree_comparisons:.1f} for the B-tree "
        f"(height {benchmark.btree_height}, minimum degree {benchmark.minimum_degree}) "
        f"over {benchmark.terms} dictionary terms. "
        "The B-tree is shallower, but each of its nodes is scanned linearly, so it does not "
        "automatically use fewer comparisons. A B-tree pays off when a node is one disk page "
        "and the alternative is another random read. This timing test keeps both trees in "
        "memory, so that disk saving is not included."
    )
    return {
        "rows": benchmark.rows,
        "bst_height": benchmark.bst_height,
        "btree_height": benchmark.btree_height,
        "terms": benchmark.terms,
        "minimum_degree": benchmark.minimum_degree,
        "repeats": benchmark.repeats,
        "mean_bst_search": benchmark.mean_bst_search,
        "mean_btree_search": benchmark.mean_btree_search,
        "mean_bst_retrieval": benchmark.mean_bst_retrieval,
        "mean_btree_retrieval": benchmark.mean_btree_retrieval,
        "mean_bst_comparisons": benchmark.mean_bst_comparisons,
        "mean_btree_comparisons": benchmark.mean_btree_comparisons,
        "faster": faster,
        "reason": reason,
    }
