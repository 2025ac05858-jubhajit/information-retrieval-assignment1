# Information Retrieval Assignment 1

Streamlit application for a 50-document Information Retrieval and AI collection. The interface loads the documents, preprocesses them, builds an inverted index, compares stemming with lemmatization, runs phrase queries on a biword index and a positional index, times a binary search tree against a B-tree, and corrects imperfect queries.

## Install

```bash
pip install -r requirements.txt
```

The first launch downloads WordNet (`wordnet` and `omw-1.4`) if those NLTK files are not already present. That step needs a network connection.

## Run

From this folder:

```bash
streamlit run app.py
```

In the sidebar, choose **Load the included 50 documents**. You can instead upload your own PDF, Word, text, Excel, or CSV files and choose **Use the uploaded files**.

## Dataset

The included files are under `dataset/` (15 PDF, 15 TXT, 10 DOCX, 8 XLSX, 2 CSV). Sources and licenses are in `dataset/SOURCES.md`. Regenerate the collection with:

```bash
python scripts/build_dataset.py
```

## What each tab shows

1. **Documents** — the loaded files and a text preview.
2. **Preprocessing and index** — tokenization, lowercasing, hyphen handling, stop-word removal, stemming, lemmatization, and the inverted index.
3. **Search** — a query from the sidebar settings, with the processed query and ranked or Boolean results.
4. **Stemming vs lemmatization** — Porter stem and WordNet lemma side by side, plus precision, recall, and F1.
5. **Phrase queries** — biword and positional representations, both result lists, and a false-positive case.
6. **BST and B-tree** — search time, retrieval time, and key comparisons.
7. **Tolerant retrieval** — wildcard queries, a 2-gram index, edit distance, and Soundex.
8. **Inferences** — the experimental conclusions, limitations, and possible improvements.
