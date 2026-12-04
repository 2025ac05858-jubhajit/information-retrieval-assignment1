"""Build the Assignment 1 PDF report.

Leave VIDEO_URL empty until the demo recording link is available, then run:

    python scripts/build_report.py
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from fpdf import FPDF
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
SOURCES = (ROOT / "dataset" / "SOURCES.md").read_text(encoding="utf-8")
RESULTS = json.loads((ROOT / "report" / "results.json").read_text(encoding="utf-8"))
SHOTS = Path(r"c:\Users\Asus\AppData\Roaming\Cursor\browser-screenshots")
OUT_DIR = ROOT / "report"
IMAGE_DIR = OUT_DIR / "screenshots"
PDF_PATH = OUT_DIR / "IR_Group31_Assignment1_Report.pdf"

# Paste the demo recording URL here and regenerate the PDF.
VIDEO_URL = "https://drive.google.com/file/d/13d7xDmTtgYREMO4OAhnXY_JjFBackIhm/view?usp=sharing"
GITHUB_URL = "https://github.com/2025ac05858-jubhajit/information-retrieval-assignment1.git"
GROUP_NUMBER = "31"

# Wall-clock figures from the local Streamlit session in Figure 6.
# Comparisons and tree shape match that session; microseconds move slightly
# between runs, so the report quotes the numbers visible in the screenshot.
TREE_SCREEN = {
    "bst_search": 1.71,
    "btree_search": 4.57,
    "bst_retrieval": 2.92,
    "btree_retrieval": 5.94,
    "bst_comparisons": 13.0,
    "btree_comparisons": 23.1,
}

RUBRIC = [
    ("Streamlit end-to-end workflow", "1"),
    ("Text preprocessing", "1.5"),
    ("Stemming vs lemmatization", "1"),
    ("Phrase query using biword and positional index", "1.5"),
    ("Binary Tree and B-Tree comparison", "1.5"),
    ("Tolerant retrieval", "1.5"),
    ("Experimental evidence and inference", "1"),
]


def source_rows() -> list[tuple[str, str, str]]:
    rows = []
    for line in SOURCES.splitlines():
        if not line.startswith("| `dataset/"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        rows.append((cells[0], cells[1], cells[2]))
    return rows


class Report(FPDF):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.toc_entries: list[tuple[str, int, int]] = []
        self.record_toc = False

    def multi_cell(self, w, h=None, text="", **kwargs):
        if w == 0:
            kwargs.setdefault("new_x", "LMARGIN")
            kwargs.setdefault("new_y", "NEXT")
            self.set_x(self.l_margin)
        return super().multi_cell(w, h, text, **kwargs)

    def header(self) -> None:
        self.set_font("Body", "", 8)
        self.set_text_color(90, 90, 90)
        self.set_y(8)
        self.cell(
            0,
            5,
            "AIMLCZG537 / DSECLZG537   ·   Assignment 1   ·   Information Retrieval",
            align="L",
        )
        self.set_draw_color(210, 210, 210)
        self.set_line_width(0.2)
        self.line(self.l_margin, 14.5, self.w - self.r_margin, 14.5)
        self.set_text_color(20, 20, 20)
        self.set_xy(self.l_margin, 18)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Body", "", 8)
        self.set_text_color(90, 90, 90)
        self.cell(0, 6, f"Page {self.page_no()}", align="C")
        self.set_text_color(20, 20, 20)

    def h1(self, text: str) -> None:
        if self.record_toc:
            self.toc_entries.append((text, 1, self.page_no()))
        self.set_x(self.l_margin)
        self.ln(2)
        self.set_font("Body", "B", 15)
        self.set_text_color(18, 42, 74)
        self.multi_cell(0, 8, text)
        self.set_draw_color(18, 42, 74)
        self.set_line_width(0.4)
        y = self.get_y()
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(3)
        self.set_text_color(20, 20, 20)

    def h2(self, text: str) -> None:
        if self.record_toc:
            self.toc_entries.append((text, 2, self.page_no()))
        self.ln(1)
        self.set_font("Body", "B", 12)
        self.set_text_color(18, 42, 74)
        self.multi_cell(0, 6.5, text)
        self.ln(1)
        self.set_text_color(20, 20, 20)

    def body(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Body", "", 10.5)
        self.set_text_color(20, 20, 20)
        self.multi_cell(0, 5.4, text)
        self.ln(1.5)

    def bullet(self, text: str) -> None:
        self.set_font("Body", "", 10.5)
        self.multi_cell(0, 5.4, f"  •  {text}")

    def code_block(self, text: str) -> None:
        self.set_font("Body", "", 10)
        self.set_fill_color(244, 246, 248)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, text, fill=True)
        self.ln(2)

    def ensure(self, height: float) -> None:
        if self.get_y() + height > self.page_break_trigger:
            self.add_page()

    def tick(self, x: float, y: float) -> None:
        self.set_draw_color(22, 128, 58)
        self.set_line_width(0.7)
        self.line(x, y + 2.2, x + 1.4, y + 3.6)
        self.line(x + 1.4, y + 3.6, x + 4.2, y + 0.6)
        self.set_line_width(0.2)

    def table(self, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
        line_h = 4.6
        self.set_font("Body", "B", 8.5)

        def block_height(values: list[str], bold: bool) -> float:
            self.set_font("Body", "B" if bold else "", 8.5)
            tallest = line_h + 1.2
            for value, width in zip(values, widths):
                lines = self.multi_cell(width - 1.6, line_h, value, dry_run=True, output="LINES")
                tallest = max(tallest, max(1, len(lines)) * line_h + 1.2)
            return tallest

        def paint(values: list[str], bold: bool, fill: tuple[int, int, int]) -> None:
            height = block_height(values, bold)
            self.ensure(height + 1)
            self.set_font("Body", "B" if bold else "", 8.5)
            self.set_fill_color(*fill)
            self.set_draw_color(210, 214, 220)
            self.set_x(self.l_margin)
            x0, y0 = self.l_margin, self.get_y()
            x = x0
            for value, width in zip(values, widths):
                self.rect(x, y0, width, height, style="FD")
                self.set_xy(x + 0.8, y0 + 0.5)
                self.multi_cell(width - 1.6, line_h, value)
                x += width
            self.set_xy(x0, y0 + height)

        paint(headers, True, (226, 234, 244))
        for index, row in enumerate(rows):
            paint(row, False, (255, 255, 255) if index % 2 == 0 else (248, 249, 251))
        self.ln(3)

    def figure(self, path: Path, caption: str) -> None:
        image = Image.open(path)
        caption_h = 16
        self.add_page()
        max_w = self.epw
        max_h = self.page_break_trigger - self.get_y() - caption_h
        height = max_w * image.height / image.width
        width = max_w
        if height > max_h:
            height = max_h
            width = height * image.width / image.height
        x = self.l_margin + (self.epw - width) / 2
        y = self.get_y()
        self.image(str(path), x=x, y=y, w=width, h=height)
        self.set_xy(self.l_margin, y + height + 2)
        self.set_font("Body", "I", 9)
        self.set_text_color(60, 60, 60)
        self.multi_cell(0, 4.6, caption)
        self.ln(3)
        self.set_text_color(20, 20, 20)


def setup_pdf() -> Report:
    pdf = Report(format="A4", unit="mm")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_margins(16, 18, 16)
    pdf.add_font("Body", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("Body", "B", r"C:\Windows\Fonts\arialbd.ttf")
    pdf.add_font("Body", "I", r"C:\Windows\Fonts\ariali.ttf")
    return pdf


def write_cover(pdf: Report) -> None:
    pdf.add_page()
    pdf.set_font("Body", "B", 20)
    pdf.set_text_color(18, 42, 74)
    pdf.multi_cell(0, 9, "Information Retrieval System")
    pdf.set_font("Body", "", 12)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 6, "Assignment 1 report  ·  end-to-end Streamlit workflow")
    pdf.ln(2)
    pdf.set_font("Body", "", 11)
    pdf.multi_cell(0, 6, "Course: AIMLCZG537 / DSECLZG537")
    pdf.multi_cell(0, 6, f"Group number: {GROUP_NUMBER}")
    pdf.multi_cell(0, 6, "Date: 30 November 2026")
    pdf.ln(2)
    pdf.body(
        "This report records a local run of the Streamlit application on the included "
        "50-document collection (15 PDF, 15 TXT, 10 DOCX, 8 XLSX, and 2 CSV). "
        "The application was started with streamlit run app.py and opened at "
        "http://localhost:8501. Every screenshot below is from that session."
    )
    pdf.add_page()


def estimate_toc_pages(entry_count: int) -> int:
    return max(1, (entry_count + 33) // 34)


def write_table_of_contents(
    pdf: Report, entries: list[tuple[str, int, int]], page_shift: int
) -> int:
    toc_start = pdf.page_no()
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Body", "B", 15)
    pdf.set_text_color(18, 42, 74)
    pdf.multi_cell(0, 8, "Table of contents")
    pdf.ln(3)
    line_h = 6.0
    for title, level, page in entries:
        pdf.ensure(line_h + 1)
        indent = 0 if level == 1 else 7
        pdf.set_x(pdf.l_margin + indent)
        pdf.set_font("Body", "B" if level == 1 else "", 10 if level == 1 else 9)
        label = title if len(title) <= 70 else title[:67] + "..."
        pdf.cell(pdf.epw - indent - 14, line_h, label)
        pdf.set_font("Body", "", 10)
        pdf.cell(14, line_h, str(page + page_shift), align="R")
        pdf.ln(line_h)
    pdf.set_text_color(20, 20, 20)
    return pdf.page_no() - toc_start + 1


def write_github_section(pdf: Report) -> None:
    pdf.h1("3. Project repository")
    pdf.body("The complete project, including the dataset, Streamlit application, and report assets, is on GitHub.")
    pdf.set_fill_color(240, 248, 255)
    pdf.set_draw_color(160, 190, 230)
    pdf.set_font("Body", "B", 11)
    pdf.cell(0, 8, "GitHub repository", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Body", "", 9.5)
    pdf.set_text_color(20, 70, 140)
    link_top = pdf.get_y()
    pdf.multi_cell(0, 6, GITHUB_URL, border=1, fill=True, link=GITHUB_URL)
    pdf.link(pdf.l_margin, link_top, pdf.epw, pdf.get_y() - link_top, GITHUB_URL)
    pdf.set_text_color(20, 20, 20)
    pdf.ln(3)


def write_app_source(pdf: Report) -> None:
    pdf.h1("8. Application source code (app.py)")
    pdf.body(
        "The Streamlit front end below is the entry point for the assignment workflow. "
        "It calls the ir package for indexing, experiments, trees, and tolerant retrieval."
    )
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    pdf.set_font("Courier", "", 6.5)
    pdf.set_text_color(25, 25, 25)
    for line_no, line in enumerate(source.splitlines(), start=1):
        pdf.ensure(3.5)
        safe = line.replace("\t", "    ").encode("latin-1", "replace").decode("latin-1")
        text = f"{line_no:4d} | {safe}"
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 3.2, text)
    pdf.ln(2)
    pdf.set_text_color(20, 20, 20)


def build() -> None:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    shots = {
        "00-sidebar.png": "Figure 1. Sidebar options and document loading. Lowercasing and stop-word removal are on, hyphens are split, stemming is selectable, the Load the included 50 documents button is visible, and files can be uploaded.",
        "01-documents.png": "Figure 2. Documents tab after loading the included collection, with the sidebar still open.",
        "02-preprocessing.png": "Figure 3. Preprocessing tab: hyphen keep/split/join for next-generation, with tokenization and lowercasing.",
        "02b-stages-lemma.png": "Figure 4. Hyphen-split tokens, Porter stemming, and WordNet lemmatization on the same document.",
        "02c-inverted-index.png": "Figure 5. Inverted index entries for retrieval: document, term frequency, and token positions, plus the first dictionary terms.",
        "03-search.png": "Figure 6. Ranked search for information retrieval. Ranked vs Boolean AND, processed tokens, and 47 matches.",
        "04-stemming.png": "Figure 7. Porter stem beside WordNet lemma for the same surface words.",
        "05-phrase.png": "Figure 8. Worked biword false positive: new york university. Biword hits both example documents; the positional index hits only the true phrase.",
        "05b-positional.png": "Figure 9. Biword postings for inverted index (6 documents) and the positional index (term to document positions).",
        "06-trees.png": "Figure 10. Search time and retrieval time per query (microseconds) for the binary search tree and the B-tree, with key comparisons below.",
        "07-tolerant.png": "Figure 11. Tolerant retrieval: 6 of 6 planted misspellings corrected, with Soundex codes.",
        "08-inferences.png": "Figure 12. Inferences written by the running application from the measurements above.",
    }
    local_shots = {}
    for name, caption in shots.items():
        source = SHOTS / name
        target = IMAGE_DIR / name
        shutil.copyfile(source, target)
        local_shots[name] = (target, caption)

    pdf_probe = setup_pdf()
    write_cover(pdf_probe)
    # Page 2 is reserved for the table of contents in the final PDF.
    pdf_probe.add_page()
    pdf_probe.record_toc = True
    render_main(pdf_probe, local_shots)
    write_app_source(pdf_probe)
    toc_entries = pdf_probe.toc_entries

    pdf = setup_pdf()
    write_cover(pdf)
    write_table_of_contents(pdf, toc_entries, page_shift=0)
    pdf.add_page()
    render_main(pdf, local_shots)
    write_app_source(pdf)

    root_copy = ROOT / "IR_Group31_Assignment1_Report.pdf"
    pdf.output(str(PDF_PATH))
    shutil.copyfile(PDF_PATH, root_copy)
    rows = source_rows()
    print(f"Wrote {PDF_PATH}")
    print(f"Wrote {root_copy}")
    print(f"Sources listed: {len(rows)}")
    print(f"Table of contents entries: {len(toc_entries)}")


def render_main(pdf: Report, local_shots: list[tuple[Path, str]]) -> None:
    pdf.h1("1. Rubric checklist")
    pdf.body(
        "Each implemented component is ticked below. The seven items total 9 marks. "
        "The evidence for each tick is the screenshot and the measurement section named in the last column."
    )
    evidence = [
        "Sec. 5, Figs 1-2, 6",
        "Sec. 6.1, Figs 3-5, Table 2",
        "Sec. 6.2, Fig. 7, Table 3",
        "Sec. 6.3, Figs 8-9, Table 4",
        "Sec. 6.4, Fig. 10, Table 5",
        "Sec. 6.5, Fig. 11, Table 6",
        "Sec. 6.6, Fig. 12, Table 5",
    ]
    pdf.table(
        ["Done", "Component", "Marks", "Where it is shown"],
        [["Yes", item, marks, where] for (item, marks), where in zip(RUBRIC, evidence)],
        [16, 74, 16, 72],
    )
    pdf.h2("Completed items")
    for item, marks in RUBRIC:
        pdf.ensure(8)
        y = pdf.get_y()
        pdf.tick(pdf.l_margin, y + 0.4)
        pdf.set_xy(pdf.l_margin + 7, y)
        pdf.set_font("Body", "", 11)
        pdf.cell(0, 6, f"{item}   —   {marks} mark" + ("" if marks == "1" else "s"))
        pdf.ln(7)
    pdf.ln(1)
    pdf.body("Total of the ticked items: 9 marks.")

    pdf.h1("2. Demo video")
    pdf.body(
        "The screen recording of the running application is at the link below."
    )
    pdf.set_fill_color(255, 248, 220)
    pdf.set_draw_color(214, 176, 64)
    pdf.set_font("Body", "B", 11)
    pdf.cell(0, 8, "Demo video link", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Body", "", 10)
    pdf.set_text_color(20, 70, 140)
    link_text = VIDEO_URL if VIDEO_URL else "________________________________________________"
    link_top = pdf.get_y()
    pdf.multi_cell(0, 6, link_text, border=1, fill=True, link=VIDEO_URL or None)
    if VIDEO_URL:
        pdf.link(pdf.l_margin, link_top, pdf.epw, pdf.get_y() - link_top, VIDEO_URL)
    pdf.set_text_color(20, 20, 20)
    pdf.ln(3)

    write_github_section(pdf)

    pdf.h1("4. README")
    pdf.body("The project README is reproduced here in full.")
    for raw in README.splitlines():
        if raw.strip().startswith("```"):
            continue
        line = raw.rstrip().replace("**", "").replace("`", "")
        if line.startswith("# "):
            pdf.h2(line[2:].strip())
        elif line.startswith("## "):
            pdf.h2(line[3:].strip())
        elif line.startswith(("pip ", "streamlit ", "python ")):
            pdf.code_block(line)
        elif line.startswith(("1. ", "2. ", "3. ", "4. ", "5. ", "6. ", "7. ", "8. ")):
            pdf.bullet(line)
        elif line.strip():
            pdf.body(line)

    pdf.h1("5. Local execution")
    pdf.body(
        "The application was run locally. The sidebar holds lowercase, stop-word, hyphen, "
        "and stemming or lemmatization choices, the Load the included 50 documents button, "
        "and a file uploader. After load, the eight tabs ran on that same collection."
    )
    pdf.figure(*local_shots["00-sidebar.png"])
    pdf.figure(*local_shots["01-documents.png"])

    pdf.h1("6. Experimental evidence")
    pdf.body(
        "A document is treated as relevant for a query when its raw text contains any listed "
        "inflection of that query as a whole word. Precision, recall, and F1 are computed on "
        "the full result set. The query groups are retrieve, index, stem, correct, expand, "
        "search, compute, and classify. Dictionary terms used by the trees and by spelling "
        "correction are lowercase surface forms with hyphens split and stop words removed. "
        "Phrase indexes keep stop words so that neighbouring words stay in order."
    )

    pdf.h2("6.1 Text preprocessing")
    prep = RESULTS["prep"]
    pdf.body(prep["reason"])
    hyphen = prep["hyphen"]
    pdf.body(
        "Figure 3 shows the hyphen example from the file selected in that tab, "
        "information_retrieval.csv: next-generation stays intact, splits into next generation, "
        "or joins into nextgeneration. Across the collection, full-text is the clearer example. "
        f"It occurs in {hyphen['documents']} documents, including {hyphen['document']}. "
        f"Kept, it stays {hyphen['keep']}. Split, it becomes {hyphen['split']}. "
        f"Joined, it becomes {hyphen['join']}."
    )
    pdf.table(
        ["Preprocessing", "Vocabulary", "Tokens", "Mean F1"],
        [
            [row["preprocessing"], f"{row['vocabulary']:,}", f"{row['tokens']:,}", f"{row['mean_f1']:.3f}"]
            for row in prep["rows"]
        ],
        [68, 36, 36, 38],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(0, 4.5, "Table 2. Preprocessing settings on the same eight query groups.")
    pdf.ln(2)
    pdf.body(
        "Porter stemming is the setting that improves retrieval quality. It raises mean F1 from "
        "0.625 to 0.912 and reduces the vocabulary from 12,108 terms after stop-word removal to 9,068. "
        "Stop-word removal cuts the token count from 124,488 to 83,896 and leaves mean F1 at 0.625, "
        "because these queries are content words."
    )
    pdf.figure(*local_shots["02-preprocessing.png"])
    pdf.figure(*local_shots["02b-stages-lemma.png"])
    pdf.body(
        "The inverted index maps each term to the documents that contain it and the token "
        "positions in those documents. Figure 5 looks up retrieval: it occurs in 40 documents, "
        "with term frequency and positions listed for each hit (information_retrieval.txt has "
        "frequency 96 at positions including 1, 9, 25)."
    )
    pdf.figure(*local_shots["02c-inverted-index.png"])

    pdf.h2("6.2 Stemming and lemmatization")
    stem = RESULTS["stem"]
    pdf.body(stem["reason"])
    pdf.table(
        ["Word", "Porter stem", "WordNet lemma"],
        [[row["word"], row["porter_stem"], row["wordnet_lemma"]] for row in stem["words"]],
        [58, 60, 60],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(0, 4.5, "Table 3a. The same surface word under both normalisers.")
    pdf.ln(2)
    pdf.table(
        ["Query", "Rel.", "Stem P", "Stem R", "Stem F1", "Lemma P", "Lemma R", "Lemma F1"],
        [
            [
                row["query"],
                str(row["relevant_docs"]),
                f"{row['stem_precision']:.3f}",
                f"{row['stem_recall']:.3f}",
                f"{row['stem_f1']:.3f}",
                f"{row['lemma_precision']:.3f}",
                f"{row['lemma_recall']:.3f}",
                f"{row['lemma_f1']:.3f}",
            ]
            for row in stem["rows"]
        ],
        [24, 14, 22, 22, 24, 24, 24, 24],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(
        0,
        4.5,
        "Table 3b. Per-query precision, recall, and F1. Mean stemming F1 is "
        f"{stem['stem_f1']:.3f} (P {stem['stem_precision']:.3f}, R {stem['stem_recall']:.3f}). "
        f"Mean lemmatization F1 is {stem['lemma_f1']:.3f} "
        f"(P {stem['lemma_precision']:.3f}, R {stem['lemma_recall']:.3f}).",
    )
    pdf.ln(2)
    pdf.body(
        "Stemming is the better match for this collection. Porter folds retrieval, retrieving, "
        "and retrieved into retriev, so recall rises. WordNet often keeps the noun retrieval "
        "apart from the verb retrieve, which keeps precision higher and misses some relevant documents. "
        "The stemmer is also rougher: indices becomes indic, while the lemmatizer maps indices to index."
    )
    pdf.figure(*local_shots["04-stemming.png"])

    pdf.h2("6.3 Phrase query: biword index and positional index")
    pdf.body(
        "Phrase tokens are lowercased and hyphens are split. Stop words stay in the phrase. "
        "A biword query of three or more words is an AND of overlapping pairs, and those pairs "
        "can come from different sentences. A positional query requires the words to occupy successive positions."
    )
    pdf.body(
        "Worked false positive, shown in Figure 8. The query is “new york university”. "
        "One document is the token list [new, york, is, big, york, university, is, old]. "
        "It contains the adjacent pairs “new york” and “york university”, so the biword index returns it. "
        "The positional index rejects it because the three words are not contiguous. "
        "A second document that really contains the phrase is returned by both indexes. "
        "Biword hits: example-real-phrase and example-split-phrase. Positional hits: example-real-phrase."
    )
    pdf.body(
        "On the collection, the query “inverted index” returns the same 6 documents from both indexes: "
        "search_engine_indexing.docx, boolean_model_of_information_retrieval.txt, information_retrieval.txt, "
        "inverted_index.txt, evaluation_metrics.xlsx, and inverted_index.xlsx. "
        "A two-word query does not expose the biword gap, because one biword is already an adjacent pair."
    )
    pdf.body(
        "Figure 12 records a three-word false positive from this local session: "
        "“methodologies users interface” in information_retrieval.csv. The biword index returns that file "
        "because the pairs sit at positions 483 and 429. Those positions are not successive, so the "
        "positional index rejects the exact phrase. A separate run of the same finder recorded the further cases in Table 4."
    )
    pdf.table(
        ["Document", "Non-phrase", "Pair positions", "Biword", "Positional"],
        [
            [
                row["document"],
                row["phrase"],
                f"{row['first_pair_positions']} and {row['second_pair_positions']}",
                str(row["biword_docs"]),
                str(row["positional_docs"]),
            ]
            for row in RESULTS["phrases"]
        ],
        [46, 42, 48, 20, 22],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(
        0,
        4.5,
        "Table 4. Biword hits whose two pairs are not adjacent. Positional document count is 0 in every row.",
    )
    pdf.ln(2)
    pdf.body(
        "The positional index is the more accurate exact-phrase method. The biword index is smaller to consult "
        "and is exact for two-word phrases, and it admits false positives once a query has three or more words."
    )
    pdf.figure(*local_shots["05-phrase.png"])
    pdf.body(
        "Figure 9 is the index representation for the collection query inverted index. "
        "The biword posting is the pair inverted index in 6 documents. The positional index "
        "lists token positions: inverted appears in search_engine_indexing.docx at "
        "[410, 610, 795, 896, 903, 929, 974, 1094], and similarly in other files. "
        "Both methods return the same 6 documents for this two-word query."
    )
    pdf.figure(*local_shots["05b-positional.png"])

    pdf.h2("6.4 Binary search tree and B-tree")
    trees = RESULTS["trees"]
    pdf.body(
        f"Both trees store the same {trees['terms']:,} dictionary terms. "
        f"The binary search tree is balanced by median insertion and has height {trees['bst_height']}. "
        f"The B-tree has minimum degree {trees['minimum_degree']} and height {trees['btree_height']}. "
        f"Each of {len(trees['rows'])} queries was repeated {trees['repeats']} times. "
        "Search time is the key lookup. Retrieval time is the lookup plus walking the posting list."
    )
    pdf.body(
        f"In the local session shown in Figure 10, mean search time is {TREE_SCREEN['bst_search']:.2f} µs "
        f"for the binary search tree and {TREE_SCREEN['btree_search']:.2f} µs for the B-tree. "
        f"Mean retrieval time is {TREE_SCREEN['bst_retrieval']:.2f} µs and {TREE_SCREEN['btree_retrieval']:.2f} µs. "
        f"Mean key comparisons are {TREE_SCREEN['bst_comparisons']:.1f} and {TREE_SCREEN['btree_comparisons']:.1f}. "
        "The binary search tree was faster on wall-clock time."
    )
    pdf.body(
        "The B-tree is shallower, and each of its nodes is scanned linearly, so a shorter height does not "
        "by itself produce fewer comparisons. A B-tree pays off when a node is one disk page. "
        "This test keeps both trees in memory, so that disk saving is outside the measurement. "
        "Table 5a is search time and retrieval time per query. Table 5b is key comparisons."
    )
    pdf.table(
        ["Query", "Found", "Docs", "BST search", "B-tree search", "BST retr.", "B-tree retr."],
        [
            [
                row["query"],
                row["found"],
                str(row["postings"]),
                f"{row['bst_search_us']:.2f}",
                f"{row['btree_search_us']:.2f}",
                f"{row['bst_retrieval_us']:.2f}",
                f"{row['btree_retrieval_us']:.2f}",
            ]
            for row in trees["rows"]
        ],
        [28, 16, 16, 28, 32, 28, 30],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(
        0,
        4.5,
        "Table 5a. Search time and retrieval time per query, in microseconds (mean of 300 runs). "
        "These are the same columns shown in Figure 10.",
    )
    pdf.ln(2)
    pdf.table(
        ["Query", "Found", "Postings", "BST comparisons", "B-tree comparisons"],
        [
            [
                row["query"],
                row["found"],
                str(row["postings"]),
                str(row["bst_comparisons"]),
                str(row["btree_comparisons"]),
            ]
            for row in trees["rows"]
        ],
        [34, 24, 28, 46, 46],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(0, 4.5, "Table 5b. Key comparisons for the 18 timed queries.")
    pdf.ln(2)
    pdf.figure(*local_shots["06-trees.png"])

    pdf.h2("6.5 Tolerant retrieval")
    tolerant = RESULTS["tolerant"]
    pdf.body(
        f"Edit distance, limited to distance 2 and filtered by a 2-gram index, corrected "
        f"{tolerant['successes']} of {tolerant['tests']} planted misspellings. "
        f"The dictionary contains {tolerant['vocabulary']:,} surface terms. "
        f"Soundex assigns retrievel and retrieval the same code {tolerant['retrieval_soundex']}. "
        "Wildcard search builds the 2-grams of the pattern, including boundary markers, and then checks the survivors with a regular expression."
    )
    pdf.table(
        ["Misspelling", "Expected", "Distance", "Correct", "Soundex", "Code holds expected"],
        [
            [
                row["misspelling"],
                row["expected"],
                str(row["edit_distance"]),
                "yes" if row["correct_by_edit_distance"] else "no",
                row["soundex"],
                "yes" if row["soundex_contains_expected"] else "no",
            ]
            for row in tolerant["spelling_rows"]
        ],
        [30, 28, 22, 22, 24, 52],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(0, 4.5, "Table 6. Planted spelling errors. Edit distance recovered the intended word in every row.")
    pdf.ln(2)
    pdf.table(
        ["Pattern", "2-grams", "Candidates", "Matches"],
        [
            [
                row["pattern"],
                " ".join(row["grams"]),
                str(row["candidates"]),
                ", ".join(row["matches"]),
            ]
            for row in tolerant["wildcards"]
        ],
        [24, 38, 26, 90],
    )
    pdf.set_font("Body", "I", 9)
    pdf.multi_cell(
        0,
        4.5,
        "Table 7. Wildcard patterns. stem* returns 6 of 15 candidates, *gram returns 10 of 11, "
        "re*val returns 3 of 3 (removal, retieval, retrieval), and index* returns 6 of 6. "
        "The collection itself contains the typo retieval.",
    )
    pdf.ln(2)
    pdf.body(
        "Tolerance is useful, and it has limits. A frequent word within edit distance 2 can outrank "
        "the intended word. Soundex also groups unrelated words that only sound alike: "
        "informaton shares I516 with information, and the same code group contains words such as impair and imperfect. "
        "The interactive query “retrievel informaton” is corrected to “retrieval information”."
    )
    pdf.figure(*local_shots["07-tolerant.png"])

    pdf.h2("6.6 Inferences")
    pdf.body(
        "Which preprocessing technique improved retrieval quality? "
        "Plus Porter stemming, with mean F1 0.912. The gain comes from stemming. "
        "Deleting stop words reduces the token count and leaves F1 at 0.625 on this query set."
    )
    pdf.body(
        "Was stemming or lemmatization better for this dataset? "
        "Stemming, with mean F1 0.912 against 0.864. Stemming mean precision is 0.931 and recall is 0.906. "
        "Lemmatization mean precision is 0.992 and recall is 0.788."
    )
    pdf.body(
        "Which phrase index was more accurate? "
        "The positional index. It rejects “new york university” on the split example and rejects "
        "non-adjacent triples such as “methodologies users interface”, while the biword index returns them."
    )
    pdf.body(
        "Which tree was faster? "
        f"The binary search tree, at {TREE_SCREEN['bst_search']:.2f} µs mean search time against "
        f"{TREE_SCREEN['btree_search']:.2f} µs for the B-tree. The B-tree’s advantage appears when nodes "
        "are disk pages. Both trees were in memory here."
    )
    pdf.body(
        "How tolerant was the retrieval model? "
        "Edit distance corrected 6 of 6 planted errors. Wildcards such as stem* and index* return "
        "inflected forms that an exact dictionary lookup misses. Soundex recovers retrievel, and it also "
        "returns other words that share the code."
    )
    pdf.body(
        "Limitations. Ranking uses term frequency, so a long Wikipedia article can outscore a short "
        "but specific abstract. The stemming comparison uses morphological variants as the relevance labels. "
        "The trees are Python objects in RAM. Spreadsheet files contribute titles and abstracts. "
        "Spelling correction can repair only words that already occur in the collection."
    )
    pdf.body(
        "How the system can be improved. Replace the term-frequency score with BM25 and evaluate it "
        "on judged queries. Use a part-of-speech tagger before lemmatization. Store the positional index "
        "and the B-tree on disk and time the I/O. Add a proximity operator for phrases that are close "
        "but not adjacent. Rank spelling suggestions with query-log frequencies."
    )
    pdf.figure(*local_shots["08-inferences.png"])
    pdf.h2("6.7 Search on the loaded collection")
    pdf.body(
        "Figure 6 is the Search tab from the same local session. The query “information retrieval” "
        "is preprocessed to the tokens information and retrieval. Ranked term-frequency search returns "
        "47 documents. The top of the list includes information_retrieval.txt, information_retrieval.csv, "
        "and several of the downloaded arXiv papers and Wikipedia articles."
    )
    pdf.figure(*local_shots["03-search.png"])

    pdf.h1("7. Downloaded file URLs")
    pdf.body(
        "All 50 files were built by scripts/build_dataset.py. Wikipedia text is from the English Wikipedia "
        "and is available under the Creative Commons Attribution-ShareAlike 4.0 licence "
        "(https://creativecommons.org/licenses/by-sa/4.0/). Each arXiv paper keeps the licence stated by its authors. "
        "Spreadsheet and CSV rows are titles, authors, abstracts, and links from the arXiv API "
        "(https://export.arxiv.org/api/query). These copies are stored for this coursework project."
    )
    rows = source_rows()
    pdf.body(f"Document count: {len(rows)}.")
    for index, (path, title, url) in enumerate(rows, start=1):
        pdf.ensure(18)
        pdf.set_font("Body", "B", 9.5)
        pdf.set_text_color(20, 20, 20)
        pdf.multi_cell(0, 4.6, f"{index}. {path}")
        pdf.set_font("Body", "", 9.5)
        pdf.multi_cell(0, 4.6, title)
        pdf.set_font("Body", "", 8.5)
        pdf.set_text_color(20, 70, 140)
        pdf.multi_cell(0, 4.4, url, link=url)
        pdf.set_text_color(20, 20, 20)
        pdf.ln(1.2)


if __name__ == "__main__":
    build()
