# Dataset sources

Fifty-document Information Retrieval and AI collection for coursework.
Built by `scripts/build_dataset.py`. Regenerate with:

```
python scripts/build_dataset.py
```

## Licenses

- Wikipedia `.txt` and `.docx` files are text from the English Wikipedia, written by Wikipedia contributors and available under the [Creative Commons Attribution-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-sa/4.0/). Each file names its article URL. Article history is at `https://en.wikipedia.org/w/index.php?title=ARTICLE&action=history`.
- arXiv `.pdf` files and the `.xlsx` / `.csv` metadata (titles, authors, abstracts, links) come from the arXiv API (`https://export.arxiv.org/api/query`). Each paper keeps the license stated by its authors on arXiv. These copies are stored for this coursework project only.
- This folder does not include copyrighted textbooks.

## Files

| File | Title | Source |
| --- | --- | --- |
| `dataset/xlsx/stemming.xlsx` | arXiv metadata: stemming | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3Astemming |
| `dataset/xlsx/bm25.xlsx` | arXiv metadata: bm25 | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3ABM25 |
| `dataset/xlsx/inverted_index.xlsx` | arXiv metadata: inverted index | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3A%22inverted%20index%22 |
| `dataset/xlsx/query_expansion.xlsx` | arXiv metadata: query expansion | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3A%22query%20expansion%22 |
| `dataset/xlsx/spelling_correction.xlsx` | arXiv metadata: spelling correction | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3A%22spelling%20correction%22 |
| `dataset/xlsx/phrase_query.xlsx` | arXiv metadata: phrase query | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3Aphrase |
| `dataset/xlsx/evaluation_metrics.xlsx` | arXiv metadata: evaluation metrics | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3A%22mean%20average%20precision%22 |
| `dataset/xlsx/recommender_systems.xlsx` | arXiv metadata: recommender systems | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3Arecommender |
| `dataset/csv/information_retrieval.csv` | arXiv metadata: information retrieval | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20ti%3A%22information%20retrieval%22 |
| `dataset/csv/natural_language_processing.csv` | arXiv metadata: natural language processing | https://export.arxiv.org/api/query?search_query=cat%3Acs.IR%20AND%20all%3A%22natural%20language%22 |
| `dataset/pdf/1209.0126_evaluation_of_some_information_retrieval_models.pdf` | Evaluation of some Information Retrieval models for Gujarati Ad hoc Monolingual Tasks | https://arxiv.org/pdf/1209.0126.pdf |
| `dataset/pdf/1310.8226_bibliometric_enhanced_information_retrieval.pdf` | Bibliometric-enhanced Information Retrieval | https://arxiv.org/pdf/1310.8226.pdf |
| `dataset/pdf/1507.03077_a_new_hybrid_stemming_algorithm_for_persian.pdf` | A new hybrid stemming algorithm for Persian | https://arxiv.org/pdf/1507.03077.pdf |
| `dataset/pdf/1606.07608_using_word_embeddings_for_automatic_query_expans.pdf` | Using Word Embeddings for Automatic Query Expansion | https://arxiv.org/pdf/1606.07608.pdf |
| `dataset/pdf/1611.02815_an_automated_system_for_essay_scoring_of_online.pdf` | An Automated System for Essay Scoring of Online Exams in Arabic based on Stemming Techniques and Levenshtein Edit Operations | https://arxiv.org/pdf/1611.02815.pdf |
| `dataset/pdf/1811.00854_improving_information_retrieval_results_for_pers.pdf` | Improving Information Retrieval Results for Persian Documents using FarsNet | https://arxiv.org/pdf/1811.00854.pdf |
| `dataset/pdf/1811.03514_deep_neural_networks_for_query_expansion_using_w.pdf` | Deep Neural Networks for Query Expansion using Word Embeddings | https://arxiv.org/pdf/1811.03514.pdf |
| `dataset/pdf/1904.02496_multi_context_term_embeddings_the_use_case_of_co.pdf` | Multi-Context Term Embeddings: the Use Case of Corpus-based Term Set Expansion | https://arxiv.org/pdf/1904.02496.pdf |
| `dataset/pdf/1909.08863_asu_at_textgraphs_2019_shared_task_explanation_r.pdf` | ASU at TextGraphs 2019 Shared Task: Explanation ReGeneration using Language Models and Iterative Re-Ranking | https://arxiv.org/pdf/1909.08863.pdf |
| `dataset/pdf/2008.06176_a_hybrid_bert_and_lightgbm_based_model_for_predi.pdf` | A Hybrid BERT and LightGBM based Model for Predicting Emotion GIF Categories on Twitter | https://arxiv.org/pdf/2008.06176.pdf |
| `dataset/pdf/2104.08653_iitp_coliee_2019_legal_information_retrieval_usi.pdf` | IITP@COLIEE 2019: Legal Information Retrieval using BM25 and BERT | https://arxiv.org/pdf/2104.08653.pdf |
| `dataset/pdf/2305.01082_contextual_multilingual_spellchecker_for_user_qu.pdf` | Contextual Multilingual Spellchecker for User Queries | https://arxiv.org/pdf/2305.01082.pdf |
| `dataset/pdf/2305.03653_query_expansion_by_prompting_large_language_mode.pdf` | Query Expansion by Prompting Large Language Models | https://arxiv.org/pdf/2305.03653.pdf |
| `dataset/pdf/2609.14016_tf_idf_and_bm25_are_exact_kl_divergences.pdf` | TF-IDF and BM25 Are Exact KL Divergences | https://arxiv.org/pdf/2609.14016.pdf |
| `dataset/pdf/2610.05807_protocol_sensitive_evaluation_of_log_anomaly_det.pdf` | Protocol-Sensitive Evaluation of Log Anomaly Detection: Component Costs and Target-Access Sensitivity on HDFS and BGL | https://arxiv.org/pdf/2610.05807.pdf |
| `dataset/txt/b_tree.txt` | B-tree | https://en.wikipedia.org/wiki/B-tree |
| `dataset/txt/binary_search_tree.txt` | Binary search tree | https://en.wikipedia.org/wiki/Binary_search_tree |
| `dataset/txt/boolean_model_of_information_retrieval.txt` | Boolean model of information retrieval | https://en.wikipedia.org/wiki/Boolean_model_of_information_retrieval |
| `dataset/txt/edit_distance.txt` | Edit distance | https://en.wikipedia.org/wiki/Edit_distance |
| `dataset/txt/information_retrieval.txt` | Information retrieval | https://en.wikipedia.org/wiki/Information_retrieval |
| `dataset/txt/inverted_index.txt` | Inverted index | https://en.wikipedia.org/wiki/Inverted_index |
| `dataset/txt/lemmatization.txt` | Lemmatization | https://en.wikipedia.org/wiki/Lemmatization |
| `dataset/txt/n_gram.txt` | N-gram | https://en.wikipedia.org/wiki/N-gram |
| `dataset/txt/okapi_bm25.txt` | Okapi BM25 | https://en.wikipedia.org/wiki/Okapi_BM25 |
| `dataset/txt/precision_and_recall.txt` | Precision and recall | https://en.wikipedia.org/wiki/Precision_and_recall |
| `dataset/txt/soundex.txt` | Soundex | https://en.wikipedia.org/wiki/Soundex |
| `dataset/txt/stemming.txt` | Stemming | https://en.wikipedia.org/wiki/Stemming |
| `dataset/txt/stop_word.txt` | Stop word | https://en.wikipedia.org/wiki/Stop_word |
| `dataset/txt/tfidf.txt` | Tf–idf | https://en.wikipedia.org/wiki/Tf%E2%80%93idf |
| `dataset/txt/vector_space_model.txt` | Vector space model | https://en.wikipedia.org/wiki/Vector_space_model |
| `dataset/docx/search_engine_indexing.docx` | Search engine indexing | https://en.wikipedia.org/wiki/Search_engine_indexing |
| `dataset/docx/natural_language_processing.docx` | Natural language processing | https://en.wikipedia.org/wiki/Natural_language_processing |
| `dataset/docx/full_text_search.docx` | Full-text search | https://en.wikipedia.org/wiki/Full-text_search |
| `dataset/docx/query_expansion.docx` | Query expansion | https://en.wikipedia.org/wiki/Query_expansion |
| `dataset/docx/spell_checker.docx` | Spell checker | https://en.wikipedia.org/wiki/Spell_checker |
| `dataset/docx/pagerank.docx` | PageRank | https://en.wikipedia.org/wiki/PageRank |
| `dataset/docx/latent_semantic_analysis.docx` | Latent semantic analysis | https://en.wikipedia.org/wiki/Latent_semantic_analysis |
| `dataset/docx/bag_of_words_model.docx` | Bag-of-words model | https://en.wikipedia.org/wiki/Bag-of-words_model |
| `dataset/docx/cosine_similarity.docx` | Cosine similarity | https://en.wikipedia.org/wiki/Cosine_similarity |
| `dataset/docx/text_mining.docx` | Text mining | https://en.wikipedia.org/wiki/Text_mining |

Document count: 50.
