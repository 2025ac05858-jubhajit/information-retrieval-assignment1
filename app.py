"""Streamlit front end for the information retrieval assignment."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from ir.documents import Document, document_from_upload, load_dataset
from ir.experiments import (
    compare_preprocessing,
    compare_stem_and_lemma,
    phrase_example,
    phrase_false_positives,
    tolerant_report,
    tree_report,
)
from ir.text import (
    PrepOptions,
    build_index,
    build_phrase_data,
    biword_hits,
    first_hyphenated,
    positional_hits,
    preprocessing_stages,
    search_index,
    snippet,
)
from ir.tolerant import build_kgram_index, build_soundex_index, phonetic_matches, spelling_candidates, wildcard_search

DATASET = Path(__file__).resolve().parent / "dataset"

st.set_page_config(
    page_title="IR Assignment 1",
    layout="wide",
    initial_sidebar_state="expanded",
)


def pack_documents(documents: list[Document]) -> tuple:
    return tuple(
        (document.doc_id, document.name, document.kind, document.text)
        for document in documents
    )


def unpack_documents(rows: tuple) -> list[Document]:
    return [Document(*row) for row in rows]


@st.cache_data(show_spinner=False)
def cached_index(rows: tuple, lowercase: bool, stopwords: bool, hyphen: str, normalize: str):
    options = PrepOptions(lowercase, stopwords, hyphen, normalize)
    return build_index(unpack_documents(rows), options)


@st.cache_data(show_spinner=False)
def cached_phrase(rows: tuple):
    return build_phrase_data(unpack_documents(rows))


@st.cache_data(show_spinner=False)
def cached_stem(rows: tuple):
    return compare_stem_and_lemma(unpack_documents(rows))


@st.cache_data(show_spinner=False)
def cached_prep(rows: tuple):
    return compare_preprocessing(unpack_documents(rows))


@st.cache_data(show_spinner=False)
def cached_false_positives(rows: tuple):
    return phrase_false_positives(unpack_documents(rows))


@st.cache_data(show_spinner=False)
def cached_trees(rows: tuple, extra: str):
    queries = [part.strip() for part in extra.split(",") if part.strip()]
    return tree_report(unpack_documents(rows), extra_queries=queries)


@st.cache_data(show_spinner=False)
def cached_tolerant(rows: tuple):
    return tolerant_report(unpack_documents(rows))


@st.cache_data(show_spinner=False)
def cached_surface(rows: tuple):
    index = build_index(unpack_documents(rows), PrepOptions(True, True, "split", "none"))
    terms = sorted(index.postings)
    frequencies = {term: len(postings) for term, postings in index.postings.items()}
    return index, terms, frequencies, build_kgram_index(terms), build_soundex_index(terms)


def sidebar_options() -> PrepOptions:
    st.sidebar.header("Preprocessing used for search")
    lowercase = st.sidebar.checkbox("Lowercasing", value=True)
    stopwords = st.sidebar.checkbox("Stop-word removal", value=True)
    hyphen = st.sidebar.selectbox(
        "Hyphen handling",
        ["split", "keep", "join"],
        format_func=lambda mode: {
            "split": "Split (state-of-the-art → state, of, the, art)",
            "keep": "Keep the hyphenated token",
            "join": "Join (state-of-the-art → stateoftheart)",
        }[mode],
    )
    normalize = st.sidebar.radio(
        "Stemming or lemmatization",
        ["none", "stem", "lemma"],
        format_func=lambda mode: {
            "none": "Neither",
            "stem": "Porter stemming",
            "lemma": "WordNet lemmatization",
        }[mode],
    )
    st.sidebar.caption(
        "Search, the inverted index, and the dictionary trees use these settings. "
        "Phrase search keeps word order and stop words so a phrase is not broken apart. "
        "Spelling correction uses surface forms, not stems."
    )
    return PrepOptions(lowercase, stopwords, hyphen, normalize)


def load_controls() -> list[Document] | None:
    st.sidebar.header("Document collection")
    if st.sidebar.button("Load the included 50 documents", type="primary"):
        documents, warnings = load_dataset(DATASET)
        st.session_state["documents"] = documents
        st.session_state["warnings"] = warnings
    uploads = st.sidebar.file_uploader(
        "Or upload PDF, Word, text, Excel, or CSV files",
        type=["pdf", "docx", "txt", "xlsx", "csv"],
        accept_multiple_files=True,
    )
    if uploads and st.sidebar.button("Use the uploaded files"):
        documents = []
        warnings = []
        for upload in uploads:
            try:
                documents.append(document_from_upload(upload.name, upload.getvalue()))
            except Exception as exc:
                warnings.append(f"{upload.name}: {exc}")
        st.session_state["documents"] = documents
        st.session_state["warnings"] = warnings
    documents = st.session_state.get("documents")
    if documents:
        st.sidebar.success(f"{len(documents)} documents loaded")
    for warning in st.session_state.get("warnings", []):
        st.sidebar.warning(warning)
    return documents


def show_documents(documents: list[Document]) -> None:
    st.subheader("Uploaded documents")
    st.dataframe(
        [
            {
                "document": document.doc_id,
                "type": document.kind,
                "characters": len(document.text),
            }
            for document in documents
        ],
        width="stretch",
        hide_index=True,
    )
    selected = st.selectbox(
        "View one document",
        documents,
        format_func=lambda document: document.doc_id,
    )
    st.text_area(
        selected.doc_id,
        selected.text[:4000],
        height=280,
        disabled=True,
    )
    if len(selected.text) > 4000:
        st.caption(f"Showing the first 4,000 of {len(selected.text):,} characters.")


def show_preprocessing(documents: list[Document], rows: tuple, options: PrepOptions) -> None:
    st.subheader("Effect of each preprocessing step")
    st.write(
        "The sample below always runs every step, so you can see what each one changes. "
        "The search index on the next tab follows the choices in the sidebar."
    )
    selected = st.selectbox(
        "Document to preprocess",
        documents,
        format_func=lambda document: document.doc_id,
        key="prep_doc",
    )
    hyphenated = first_hyphenated(selected.text)
    if hyphenated:
        from ir.text import apply_hyphen

        token = hyphenated.lower()
        st.info(
            f"Hyphen example from this file: `{token}`. "
            f"Keep → `{token}`. "
            f"Split → `{' '.join(apply_hyphen([token], 'split'))}`. "
            f"Join → `{''.join(apply_hyphen([token], 'join'))}`."
        )
    stages = preprocessing_stages(selected.text)
    columns = st.columns(2)
    for index, (label, tokens) in enumerate(stages):
        with columns[index % 2]:
            st.markdown(f"**{label}**")
            st.caption(f"{len(tokens)} tokens")
            st.write(", ".join(tokens[:20]) + (" ..." if len(tokens) > 20 else ""))
    index = cached_index(
        rows, options.lowercase, options.stopwords, options.hyphen, options.normalize
    )
    st.subheader("Inverted index for the sidebar settings")
    st.write(
        f"{index.vocabulary:,} terms and {index.token_count:,} tokens "
        f"across {len(documents)} documents. "
        "Each term points to the documents that contain it and the token positions in those documents."
    )
    lookup = st.text_input("Look up one term in the inverted index", "retrieval")
    processed = lookup.strip().lower()
    postings = index.postings.get(processed, {})
    if processed and postings:
        st.write(f"`{processed}` occurs in {len(postings)} documents.")
        st.markdown("**Inverted index entries (document, term frequency, positions)**")
        st.dataframe(
            [
                {
                    "document": index.names.get(doc_id, doc_id),
                    "term_frequency": len(positions),
                    "positions": ", ".join(str(position) for position in positions[:12]),
                }
                for doc_id, positions in sorted(postings.items(), key=lambda item: -len(item[1]))[:15]
            ],
            width="stretch",
            hide_index=True,
        )
    elif processed:
        st.warning(f"`{processed}` is not in the index. Try the stemmed or lemmatized form if that option is on.")
    sample = []
    for term in sorted(index.postings)[:25]:
        sample.append(
            {
                "term": term,
                "document_frequency": len(index.postings[term]),
            }
        )
    st.markdown("**First 25 terms in the dictionary**")
    st.dataframe(sample, width="stretch", hide_index=True)


def show_search(documents: list[Document], rows: tuple, options: PrepOptions) -> None:
    st.subheader("Search the collection")
    query = st.text_input("Query", "information retrieval")
    mode = st.radio("Retrieval", ["ranked", "AND"], horizontal=True, format_func=lambda item: {
        "ranked": "Ranked by term frequency",
        "AND": "Boolean AND",
    }[item])
    if not query.strip():
        return
    index = cached_index(
        rows, options.lowercase, options.stopwords, options.hyphen, options.normalize
    )
    terms, ranked = search_index(index, query, options, mode=mode)
    st.write("Query after preprocessing:", ", ".join(f"`{term}`" for term in terms) or "(empty)")
    if not terms:
        st.warning("Every query token was removed by preprocessing. Turn off stop-word removal or use a content word.")
        return
    texts = {document.doc_id: document.text for document in documents}
    st.write(f"{len(ranked)} documents matched.")
    st.dataframe(
        [
            {
                "rank": rank,
                "document": index.names.get(doc_id, doc_id),
                "score": score,
                "snippet": snippet(texts[doc_id], terms),
            }
            for rank, (doc_id, score) in enumerate(ranked[:12], start=1)
        ],
        width="stretch",
        hide_index=True,
    )


def show_stemming(rows: tuple) -> None:
    st.subheader("Stemming versus lemmatization")
    st.write(
        "Both methods are applied after lowercasing, hyphen splitting, and stop-word removal. "
        "A document is relevant to a query when the raw text contains any listed inflection "
        "of that query. Precision, recall, and F1 are computed on the full retrieved set."
    )
    with st.spinner("Comparing stemming and lemmatization on the collection..."):
        result = cached_stem(rows)
    st.dataframe(result["words"], width="stretch", hide_index=True)
    left, right, third = st.columns(3)
    left.metric("Stemming mean F1", f"{result['stem_f1']:.3f}")
    right.metric("Lemmatization mean F1", f"{result['lemma_f1']:.3f}")
    third.metric("More suitable", result["choice"])
    st.dataframe(result["rows"], width="stretch", hide_index=True)
    st.success(result["reason"])
    st.subheader("Which preprocessing step changed retrieval quality?")
    with st.spinner("Running the preprocessing comparison..."):
        prep = cached_prep(rows)
    st.dataframe(prep["rows"], width="stretch", hide_index=True)
    if prep["hyphen"]:
        item = prep["hyphen"]
        st.write(
            f"Hyphen example `{item['token']}` occurs in {item['documents']} documents, "
            f"including `{item['document']}`. "
            f"Kept, it stays `{item['keep']}`. "
            f"Split, it becomes `{item['split']}`. "
            f"Joined, it becomes `{item['join']}`."
        )
    st.info(prep["reason"])


def show_phrase(documents: list[Document], rows: tuple) -> None:
    st.subheader("Phrase query: biword index and positional index")
    st.write(
        "Phrase tokens are lowercased and hyphens are split. Stop words stay in the phrase, "
        "because removing them would glue together words that were not a phrase."
    )
    tokens_by_doc, names, biword = cached_phrase(rows)
    example = phrase_example()
    st.markdown("**Worked example of a biword false positive**")
    st.write(
        f"Query: `{example['query']}`. "
        "The split document contains the adjacent pairs `new york` and `york university`, "
        "but not the contiguous phrase. The second document contains the real phrase."
    )
    st.write("Split document tokens:", " ".join(example["split_tokens"]))
    st.write(
        f"Biword hits: {', '.join(example['biword_docs']) or '(none)'}. "
        f"Positional hits: {', '.join(example['positional_docs']) or '(none)'}."
    )
    st.caption(
        "A biword query of three or more words is an AND of overlapping pairs. "
        "Those pairs can come from different sentences. A positional query checks that "
        "the words occupy successive positions, so this false hit disappears."
    )
    query = st.text_input("Phrase query", "inverted index")
    terms = [token for token in query.lower().split() if token]
    if len(terms) < 2:
        st.warning("Enter at least two words. False positives need three or more.")
        return
    biword_docs = biword_hits(biword, terms)
    positional = positional_hits(tokens_by_doc, terms)
    false_docs = sorted(biword_docs - set(positional))
    st.markdown("**Biword postings for this query**")
    for left_term, right_term in zip(terms, terms[1:]):
        posting = sorted(biword.get((left_term, right_term), set()))
        st.write(
            f"`{left_term} {right_term}` → {len(posting)} documents. "
            + ", ".join(names[doc_id] for doc_id in posting[:8])
        )
    st.markdown("**Positional index for the query terms**")
    st.caption("Each term maps to documents and the token positions inside those documents.")
    for term in terms:
        located = []
        for doc_id, tokens in tokens_by_doc.items():
            positions = [index for index, token in enumerate(tokens) if token == term]
            if positions:
                located.append((names[doc_id], positions[:8]))
            if len(located) >= 5:
                break
        if located:
            preview = "; ".join(
                f"{name} @ {positions}" for name, positions in located
            )
            st.write(f"`{term}`: {preview}")
        else:
            st.write(f"`{term}`: not in the collection")
    st.write(f"Biword result: {len(biword_docs)} documents. Positional result: {len(positional)} documents.")
    texts = {document.doc_id: document.text for document in documents}
    rows_out = []
    for doc_id in sorted(biword_docs | set(positional)):
        in_biword = doc_id in biword_docs
        in_positional = doc_id in positional
        if in_biword and not in_positional:
            verdict = "biword only (false positive for an exact phrase)"
        elif in_biword and in_positional:
            verdict = "both"
        else:
            verdict = "positional only"
        rows_out.append(
            {
                "document": names[doc_id],
                "verdict": verdict,
                "snippet": snippet(texts[doc_id], terms),
            }
        )
    st.dataframe(rows_out[:20], width="stretch", hide_index=True)
    if len(terms) == 2:
        st.info(
            "A two-word query is a single biword. It describes the same adjacent pair the "
            "positional index checks, so the two result sets match. Add a third word to "
            "expose a false positive."
        )
    elif false_docs:
        st.error(
            f"{len(false_docs)} document(s) match the biword query but not the positional query. "
            "The positional index is the more accurate exact-phrase result."
        )
    else:
        st.success(
            "On this query the biword hits and the positional hits agree. "
            "That happens when every document that contains the overlapping pairs "
            "also contains them as one contiguous phrase."
        )
    st.markdown("**False positives found in this collection**")
    with st.spinner("Searching the collection for a biword false positive..."):
        found = cached_false_positives(rows)
    if not found:
        st.write("No three-word false positive was found in the loaded collection.")
    else:
        st.dataframe(
            [
                {
                    "phrase": item["phrase"],
                    "document": item["document"],
                    "pair positions": (
                        f"{item['first_pair_positions']} and {item['second_pair_positions']}"
                    ),
                    "biword documents": item["biword_docs"],
                    "positional documents": item["positional_docs"],
                }
                for item in found
            ],
            width="stretch",
            hide_index=True,
        )
        st.write(
            "The two pairs occur at different positions, so the biword index returns the "
            "document and the positional index does not. The positional index is more "
            "accurate for an exact phrase because it requires successive positions, not "
            "only that each adjacent pair occurs somewhere in the document."
        )


def show_trees(rows: tuple) -> None:
    st.subheader("Dictionary search with a binary search tree and a B-tree")
    st.write(
        "The dictionary is the vocabulary after lowercasing, hyphen splitting, and "
        "stop-word removal, with no stemming. The binary search tree is filled by "
        "median insertion so its height stays near log n. The B-tree has minimum degree 8. "
        "Search time is the time to find the key. Retrieval time is the time to find the "
        "key and read its posting list. Each figure is a mean over 300 repetitions."
    )
    extra = st.text_input(
        "Extra dictionary queries, separated by commas",
        "retrieval, indexing, stemming",
    )
    with st.spinner("Timing both trees..."):
        result = cached_trees(rows, extra)
    one, two, three, four = st.columns(4)
    one.metric("Dictionary terms", f"{result['terms']:,}")
    two.metric("BST height", result["bst_height"])
    three.metric("B-tree height", result["btree_height"])
    four.metric("Faster search", result["faster"])
    st.markdown("**Search time and retrieval time per query (microseconds, mean of 300 runs)**")
    st.dataframe(
        [
            {
                "query": row["query"],
                "found": row["found"],
                "postings": row["postings"],
                "BST search µs": row["bst_search_us"],
                "B-tree search µs": row["btree_search_us"],
                "BST retrieval µs": row["bst_retrieval_us"],
                "B-tree retrieval µs": row["btree_retrieval_us"],
            }
            for row in result["rows"]
        ],
        width="stretch",
        hide_index=True,
    )
    st.markdown("**Key comparisons per query**")
    st.dataframe(
        [
            {
                "query": row["query"],
                "BST comparisons": row["bst_comparisons"],
                "B-tree comparisons": row["btree_comparisons"],
            }
            for row in result["rows"]
        ],
        width="stretch",
        hide_index=True,
    )
    st.write(
        f"Mean search: BST {result['mean_bst_search']:.2f} µs, "
        f"B-tree {result['mean_btree_search']:.2f} µs. "
        f"Mean retrieval: BST {result['mean_bst_retrieval']:.2f} µs, "
        f"B-tree {result['mean_btree_retrieval']:.2f} µs. "
        f"Mean key comparisons: BST {result['mean_bst_comparisons']:.1f}, "
        f"B-tree {result['mean_btree_comparisons']:.1f}."
    )
    st.info(result["reason"])


def show_tolerant(documents: list[Document], rows: tuple) -> None:
    st.subheader("Tolerant retrieval")
    st.write(
        "Imperfect queries are handled with a 2-gram index, edit distance, Soundex, "
        "and wildcard matching. Corrections are looked up in the unstemmed dictionary, "
        "then the chosen term is retrieved from the inverted index."
    )
    with st.spinner("Building the k-gram index and running spelling tests..."):
        report = cached_tolerant(rows)
    st.write(
        f"Edit distance returned the intended word for {report['successes']} of "
        f"{report['tests']} misspellings. Dictionary size: {report['vocabulary']:,} terms."
    )
    st.dataframe(report["spelling_rows"], width="stretch", hide_index=True)
    st.markdown("**Wildcard queries (2-gram filter, then a pattern check)**")
    for item in report["wildcards"]:
        preview = ", ".join(item["matches"][:18]) or "(none)"
        grams = ", ".join(item["grams"]) if item["grams"] else "(none)"
        st.text(
            f"Pattern {item['pattern']}: kept {item['match_count']} of "
            f"{item['candidates']} k-gram candidates. Grams: {grams}. Matches: {preview}."
        )
    demo = report["phonetic_demo"]
    st.markdown("**Phonetic correction**")
    st.write(
        f"`retrievel` and `retrieval` both have Soundex `{report['retrieval_soundex']}`. "
        f"Other dictionary words with that code include: "
        f"{', '.join(demo['matches'][:10]) or '(none)'}."
    )
    st.markdown("**Try a query**")
    rough = st.text_input("Imperfect query", "retrievel informaton")
    if not rough.strip():
        return
    options = PrepOptions(True, True, "split", "none")
    index, terms, frequencies, kgram_index, soundex_index = cached_surface(rows)
    corrected = []
    for token in rough.lower().split():
        if token in index.postings:
            corrected.append(token)
            st.write(f"`{token}` is already in the dictionary.")
            continue
        if "*" in token:
            found = wildcard_search(token, kgram_index, terms)
            st.write(
                f"Wildcard `{token}` matched {found['match_count']} terms: "
                + ", ".join(found["matches"][:12])
            )
            if found["matches"]:
                corrected.append(found["matches"][0])
            continue
        spelled = spelling_candidates(token, kgram_index, frequencies)
        phonetic = phonetic_matches(token, soundex_index)
        top = spelled["suggestions"][0]["term"] if spelled["suggestions"] else ""
        soundex_hits = list(phonetic["matches"])
        if top and top in soundex_index.get(phonetic["code"], []) and top not in soundex_hits:
            soundex_hits.insert(0, top)
        st.write(
            f"`{token}` → edit-distance suggestion `{top or 'none'}`. "
            f"Soundex `{phonetic['code']}` also matches: "
            + ", ".join(soundex_hits[:8])
        )
        if top:
            corrected.append(top)
    if not corrected:
        return
    rewritten = " ".join(corrected)
    st.write("Corrected query:", f"`{rewritten}`")
    _, ranked = search_index(index, rewritten, options, mode="ranked")
    texts = {document.doc_id: document.text for document in documents}
    st.dataframe(
        [
            {
                "rank": rank,
                "document": index.names.get(doc_id, doc_id),
                "score": score,
                "snippet": snippet(texts[doc_id], corrected),
            }
            for rank, (doc_id, score) in enumerate(ranked[:8], start=1)
        ],
        width="stretch",
        hide_index=True,
    )


def show_inferences(rows: tuple) -> None:
    st.subheader("Inferences")
    with st.spinner("Collecting the experimental results..."):
        stem = cached_stem(rows)
        prep = cached_prep(rows)
        trees = cached_trees(rows, "retrieval, indexing, stemming")
        tolerant = cached_tolerant(rows)
        false_hits = cached_false_positives(rows)
    st.markdown("**Which preprocessing technique improved retrieval quality?**")
    st.write(prep["reason"])
    st.markdown("**Was stemming or lemmatization better for this dataset?**")
    st.write(stem["reason"])
    st.markdown("**Which phrase index was more accurate?**")
    if false_hits:
        sample = false_hits[0]
        st.write(
            f"The positional index was more accurate. For `{sample['phrase']}` in "
            f"`{sample['document']}`, the biword index returns the document because the "
            f"pairs occur at positions {sample['first_pair_positions']} and "
            f"{sample['second_pair_positions']}. Those positions are not successive, so "
            "the positional index correctly rejects the exact phrase. A two-word query "
            "does not show this gap, because one biword is already an adjacent pair."
        )
    else:
        st.write(
            "The positional index is the more accurate exact-phrase method. In the worked "
            "example, `new york university` matches a document that only contains the "
            "separate pairs `new york` and `york university`. The positional index rejects it."
        )
    st.markdown("**Which tree was faster?**")
    st.write(trees["reason"])
    st.markdown("**How tolerant was the retrieval model?**")
    st.write(
        f"Edit distance, restricted by a 2-gram candidate filter, corrected "
        f"{tolerant['successes']} of {tolerant['tests']} planted misspellings "
        "(retrievel, informaton, steming, indx, qurey, precison) to the intended dictionary word. "
        f"Soundex gives `retrievel` and `retrieval` the same code `{tolerant['retrieval_soundex']}`, "
        "so phonetic matching can recover that error even when several other words share the code. "
        "Wildcard patterns such as `stem*` and `index*` return the inflected forms the "
        "exact dictionary would miss. Tolerance is useful, and it is not perfect: a frequent "
        "word within edit distance 2 can outrank the intended word, and Soundex groups "
        "unrelated words that only sound alike."
    )
    st.markdown("**Limitations**")
    st.write(
        "Ranking uses term frequency, not BM25 or cosine similarity, so a long Wikipedia "
        "article can outscore a short but specific abstract. The stemming comparison uses "
        "morphological variants as the relevance labels, not judgments from a human assessor. "
        "The trees are Python objects in RAM, so the timing does not include the disk reads "
        "where a B-tree usually wins. Spreadsheet files contribute titles and abstracts rather "
        "than full papers. Spelling correction depends on the collection vocabulary, so a "
        "misspelling of a word that never occurs cannot be repaired."
    )
    st.markdown("**How the system can be improved**")
    st.write(
        "Replace the term-frequency score with BM25, and evaluate it on a larger set of "
        "judged queries. Use a part-of-speech tagger before lemmatization so nouns and verbs "
        "are not guessed. Persist the positional index and the B-tree on disk and time the "
        "I/O. Add a proximity operator for phrases that are close but not adjacent. "
        "Rank spelling suggestions with real query-log frequencies instead of document frequency alone."
    )


def main() -> None:
    st.title("Information Retrieval System")
    st.caption("AIMLCZG537 / DSECLZG537 · Assignment 1 · end-to-end Streamlit workflow")
    options = sidebar_options()
    documents = load_controls()
    if not documents:
        st.info(
            "Load the included 50-document collection from the sidebar, or upload your own "
            "PDF, Word, text, Excel, and CSV files. Every later tab uses that collection."
        )
        st.stop()
    rows = pack_documents(documents)
    workflow, preprocess, search, stemming, phrase, trees, tolerant, inferences = st.tabs(
        [
            "1. Documents",
            "2. Preprocessing and index",
            "3. Search",
            "4. Stemming vs lemmatization",
            "5. Phrase queries",
            "6. BST and B-tree",
            "7. Tolerant retrieval",
            "8. Inferences",
        ]
    )
    with workflow:
        show_documents(documents)
    with preprocess:
        show_preprocessing(documents, rows, options)
    with search:
        show_search(documents, rows, options)
    with stemming:
        show_stemming(rows)
    with phrase:
        show_phrase(documents, rows)
    with trees:
        show_trees(rows)
    with tolerant:
        show_tolerant(documents, rows)
    with inferences:
        show_inferences(rows)


main()
