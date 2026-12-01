"""Build a 50-file Information Retrieval and AI document collection.

Sources:
- arXiv API (open-access PDFs and abstract metadata)
- English Wikipedia API (plain text, saved as .txt and .docx)

Wikipedia text is used under CC BY-SA 4.0. Each arXiv PDF keeps the
license stated on that paper and is stored for this coursework only.
"""

from __future__ import annotations

import csv
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

import requests
from docx import Document
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"

USER_AGENT = (
    "IRAssignmentCorpus/1.0 "
    "(BITS Pilani coursework; educational dataset builder)"
)

ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"

# One workbook per subtopic. Each query stays inside cs.IR.
XLSX_TOPICS = [
    ("stemming", 'cat:cs.IR AND all:stemming', 'cat:cs.IR AND all:stemmer'),
    ("bm25", 'cat:cs.IR AND all:BM25', 'cat:cs.IR AND all:"okapi"'),
    ("inverted_index", 'cat:cs.IR AND all:"inverted index"', 'cat:cs.IR AND all:indexing'),
    (
        "query_expansion",
        'cat:cs.IR AND all:"query expansion"',
        'cat:cs.IR AND all:"relevance feedback"',
    ),
    (
        "spelling_correction",
        'cat:cs.IR AND all:"spelling correction"',
        'all:"spelling correction" AND all:retrieval',
    ),
    (
        "phrase_query",
        'cat:cs.IR AND all:phrase',
        'cat:cs.IR AND all:"query processing"',
    ),
    (
        "evaluation_metrics",
        'cat:cs.IR AND all:"mean average precision"',
        'cat:cs.IR AND all:nDCG',
    ),
    (
        "recommender_systems",
        'cat:cs.IR AND all:recommender',
        'cat:cs.IR AND all:"collaborative filtering"',
    ),
]

CSV_TOPICS = [
    (
        "information_retrieval",
        'cat:cs.IR AND ti:"information retrieval"',
        'cat:cs.IR AND all:"information retrieval"',
    ),
    (
        "natural_language_processing",
        'cat:cs.IR AND all:"natural language"',
        'cat:cs.CL AND all:"information retrieval"',
    ),
]

TXT_TITLES = [
    "Information retrieval",
    "Inverted index",
    "Stemming",
    "Okapi BM25",
    "Tf–idf",
    "Precision and recall",
    "Stop word",
    "N-gram",
    "Edit distance",
    "Soundex",
    "B-tree",
    "Binary search tree",
    "Porter stemmer",
    "Vector space model",
    "Boolean model of information retrieval",
]

DOCX_TITLES = [
    "Search engine indexing",
    "Natural language processing",
    "Full-text search",
    "Query expansion",
    "Spell checker",
    "PageRank",
    "Latent semantic analysis",
    "Bag-of-words model",
    "Cosine similarity",
    "Text mining",
]

# Used only when a requested article is missing, too short, or a duplicate.
WIKI_FALLBACKS = [
    "Lemmatisation",
    "Lexical analysis",
    "Approximate string matching",
    "Levenshtein distance",
    "Phonetic algorithm",
    "Metaphone",
    "Trie",
    "Semantic search",
    "Recommender system",
    "Word embedding",
    "Language model",
    "Web crawler",
    "Question answering",
    "Named-entity recognition",
    "Information extraction",
    "Collaborative filtering",
    "Relevance feedback",
    "Document classification",
    "Feature selection",
    "Sentiment analysis",
    "Wildcard character",
    "Search engine",
    "Index term",
    "Controlled vocabulary",
    "Web search engine",
]

PDF_TARGET = 15
TXT_TARGET = 15
DOCX_TARGET = 10
MAX_PDF_BYTES = 8 * 1024 * 1024
PREFERRED_PAGES = 25

SHEET_COLUMNS = ["title", "authors", "year", "abstract", "url", "arxiv_id"]


class PoliteClient:
    """HTTP client that spaces requests to the same host."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last: dict[str, float] = {}

    def get(self, url: str, delay: float, **kwargs) -> requests.Response:
        host = urlparse(url).netloc
        elapsed = time.time() - self._last.get(host, 0.0)
        if elapsed < delay:
            time.sleep(delay - elapsed)
        last_error: Exception | None = None
        for attempt in range(6):
            try:
                response = self.session.get(url, timeout=90, **kwargs)
                self._last[host] = time.time()
                if response.status_code in {429, 503}:
                    wait = 20 * (attempt + 1)
                    print(f"  HTTP {response.status_code}; waiting {wait}s")
                    last_error = requests.HTTPError(
                        f"{response.status_code} for {url}"
                    )
                    time.sleep(wait)
                    continue
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_error = exc
                self._last[host] = time.time()
                time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"Failed to fetch {url}") from last_error


def slugify(text: str, limit: int = 48) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", ascii_text).strip("_").lower()
    slug = (slug[:limit] or "document").strip("_")
    return slug


def page_count(comment: str) -> int | None:
    match = re.search(r"(\d+)\s*pages?", comment or "", flags=re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def arxiv_id_from_url(url: str) -> str:
    match = re.search(r"(\d{4}\.\d{4,5})(v\d+)?", url)
    if match:
        return match.group(1)
    tail = url.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", tail)


def parse_arxiv_feed(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    papers = []
    for entry in root.findall(f"{ATOM}entry"):
        title = " ".join((entry.findtext(f"{ATOM}title") or "").split())
        abstract = " ".join((entry.findtext(f"{ATOM}summary") or "").split())
        if not title or not abstract:
            continue
        lowered = f"{title} {abstract}".lower()
        if "this paper has been withdrawn" in lowered or title.lower().startswith(
            "withdrawn"
        ):
            continue
        published = entry.findtext(f"{ATOM}published") or ""
        abs_url = (entry.findtext(f"{ATOM}id") or "").strip()
        authors = [
            (author.findtext(f"{ATOM}name") or "").strip()
            for author in entry.findall(f"{ATOM}author")
        ]
        authors = [name for name in authors if name]
        comment = entry.findtext(f"{ARXIV_NS}comment") or ""
        pdf_url = ""
        for link in entry.findall(f"{ATOM}link"):
            if link.get("title") == "pdf" or link.get("type") == "application/pdf":
                pdf_url = link.get("href") or ""
                break
        arxiv_id = arxiv_id_from_url(abs_url or pdf_url)
        if not pdf_url and arxiv_id:
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        if pdf_url.startswith("http://"):
            pdf_url = "https://" + pdf_url[len("http://") :]
        papers.append(
            {
                "title": title,
                "authors": "; ".join(authors),
                "year": published[:4],
                "abstract": abstract,
                "url": abs_url.replace("http://", "https://"),
                "arxiv_id": arxiv_id,
                "pdf_url": pdf_url,
                "pages": page_count(comment),
                "comment": " ".join(comment.split()),
            }
        )
    return papers


def search_arxiv(client: PoliteClient, query: str, max_results: int = 12) -> list[dict]:
    params = urlencode(
        {
            "search_query": query,
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    print(f"arXiv search: {query}")
    response = client.get(url, delay=3.0)
    return parse_arxiv_feed(response.text)


def papers_for_topic(client: PoliteClient, query: str, fallback: str) -> list[dict]:
    papers = search_arxiv(client, query)
    if len(papers) < 4:
        print(f"  only {len(papers)} hits; broadening the query")
        seen = {paper["arxiv_id"] for paper in papers}
        for paper in search_arxiv(client, fallback):
            if paper["arxiv_id"] not in seen:
                papers.append(paper)
                seen.add(paper["arxiv_id"])
    return papers


def write_xlsx(path: Path, rows: list[dict]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "papers"
    sheet.append(SHEET_COLUMNS)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append([row.get(column, "") for column in SHEET_COLUMNS])
    for column in sheet.columns:
        letter = column[0].column_letter
        sheet.column_dimensions[letter].width = 28 if letter != "D" else 80
    for row in sheet.iter_rows(min_row=2, max_col=len(SHEET_COLUMNS)):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    sheet.freeze_panes = "A2"
    workbook.save(path)


def write_csv_file(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in SHEET_COLUMNS})


def fetch_wikipedia(client: PoliteClient, title: str) -> dict | None:
    params = urlencode(
        {
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "prop": "extracts|info",
            "inprop": "url",
            "explaintext": "1",
            "redirects": "1",
            "titles": title,
        }
    )
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    response = client.get(url, delay=3.0)
    payload = response.json()
    pages = payload.get("query", {}).get("pages", [])
    if not pages:
        return None
    page = pages[0]
    if page.get("missing") or page.get("invalid"):
        return None
    extract = (page.get("extract") or "").strip()
    resolved = (page.get("title") or title).strip()
    if len(extract) < 800:
        return None
    head = extract[:600].lower()
    if "may refer to:" in head:
        return None
    page_url = page.get("fullurl") or (
        "https://en.wikipedia.org/wiki/" + quote(resolved.replace(" ", "_"))
    )
    return {"title": resolved, "text": extract, "url": page_url, "requested": title}


def write_txt(path: Path, page: dict) -> None:
    body = (
        f"{page['title']}\n\n"
        f"Source: {page['url']}\n"
        "License: CC BY-SA 4.0. Text by Wikipedia contributors.\n"
        "https://creativecommons.org/licenses/by-sa/4.0/\n\n"
        f"{page['text']}\n"
    )
    path.write_text(body, encoding="utf-8")


def write_docx(path: Path, page: dict) -> None:
    document = Document()
    document.add_heading(page["title"], level=0)
    document.add_paragraph(f"Source: {page['url']}")
    document.add_paragraph(
        "License: CC BY-SA 4.0. Text by Wikipedia contributors. "
        "https://creativecommons.org/licenses/by-sa/4.0/"
    )
    for block in re.split(r"\n\s*\n", page["text"]):
        paragraph = " ".join(block.split())
        if paragraph:
            document.add_paragraph(paragraph)
    document.save(path)


def collect_wiki_pages(
    client: PoliteClient,
    wanted: list[str],
    target: int,
    used_titles: set[str],
) -> list[dict]:
    collected: list[dict] = []
    queue = list(wanted) + list(WIKI_FALLBACKS)
    attempted: set[str] = set()
    for title in queue:
        if len(collected) >= target:
            break
        key = title.casefold()
        if key in attempted:
            continue
        attempted.add(key)
        print(f"Wikipedia: {title}")
        page = fetch_wikipedia(client, title)
        if page is None:
            print("  skipped (missing or too short)")
            continue
        resolved = page["title"].casefold()
        if resolved in used_titles:
            print(f"  skipped duplicate of {page['title']}")
            continue
        used_titles.add(resolved)
        collected.append(page)
    if len(collected) < target:
        raise RuntimeError(
            f"Only collected {len(collected)} of {target} Wikipedia articles"
        )
    return collected


def download_pdf(client: PoliteClient, paper: dict, dest: Path) -> bool:
    url = paper.get("pdf_url") or ""
    if not url and paper.get("arxiv_id"):
        url = f"https://arxiv.org/pdf/{paper['arxiv_id']}.pdf"
    if not url:
        return False
    print(f"PDF: {paper['arxiv_id']} {paper['title'][:70]}")
    try:
        response = client.get(url, delay=1.0, stream=True)
    except RuntimeError as exc:
        print(f"  download failed: {exc}")
        return False
    content_type = response.headers.get("Content-Type", "")
    length = response.headers.get("Content-Length")
    if length and int(length) > MAX_PDF_BYTES:
        print("  skipped (file too large)")
        response.close()
        return False
    data = response.content
    if len(data) < 2000 or not data.startswith(b"%PDF") or b"<html" in data[:200].lower():
        print(f"  skipped (not a PDF; content-type={content_type})")
        return False
    if len(data) > MAX_PDF_BYTES:
        print("  skipped (file too large)")
        return False
    dest.write_bytes(data)
    return True


def choose_pdfs(pool: list[dict]) -> list[dict]:
    unique: dict[str, dict] = {}
    for paper in pool:
        if paper.get("arxiv_id") and paper["arxiv_id"] not in unique:
            unique[paper["arxiv_id"]] = paper

    def sort_key(paper: dict) -> tuple:
        pages = paper.get("pages")
        if isinstance(pages, int) and pages <= PREFERRED_PAGES:
            return (0, pages, paper["title"].lower())
        if isinstance(pages, int):
            return (1, pages, paper["title"].lower())
        return (2, 999, paper["title"].lower())

    return sorted(unique.values(), key=sort_key)


def markdown_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def write_sources(records: list[dict]) -> None:
    lines = [
        "# Dataset sources",
        "",
        "Fifty-document Information Retrieval and AI collection for coursework.",
        "Built by `scripts/build_dataset.py`. Regenerate with:",
        "",
        "```",
        "python scripts/build_dataset.py",
        "```",
        "",
        "## Licenses",
        "",
        "- Wikipedia `.txt` and `.docx` files are text from the English Wikipedia, "
        "written by Wikipedia contributors and available under the "
        "[Creative Commons Attribution-ShareAlike 4.0 International License]"
        "(https://creativecommons.org/licenses/by-sa/4.0/). "
        "Each file names its article URL. Article history is at "
        "`https://en.wikipedia.org/w/index.php?title=ARTICLE&action=history`.",
        "- arXiv `.pdf` files and the `.xlsx` / `.csv` metadata (titles, authors, "
        "abstracts, links) come from the arXiv API (`https://export.arxiv.org/api/query`). "
        "Each paper keeps the license stated by its authors on arXiv. "
        "These copies are stored for this coursework project only.",
        "- This folder does not include copyrighted textbooks.",
        "",
        "## Files",
        "",
        "| File | Title | Source |",
        "| --- | --- | --- |",
    ]
    for record in records:
        lines.append(
            f"| `{record['file']}` | {markdown_escape(record['title'])} | {record['url']} |"
        )
    lines.append("")
    lines.append(f"Document count: {len(records)}.")
    lines.append("")
    (DATASET / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


def load_table(path: Path) -> list[dict]:
    if path.suffix == ".xlsx":
        workbook = load_workbook(path, read_only=True, data_only=True)
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        workbook.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))
    if not rows:
        return []
    header = [str(cell or "") for cell in rows[0]]
    papers = []
    for raw in rows[1:]:
        if raw is None:
            continue
        values = [("" if cell is None else str(cell)) for cell in raw]
        paper = {
            header[index]: values[index] if index < len(values) else ""
            for index in range(len(header))
        }
        if paper.get("title") and len(paper.get("abstract", "")) > 80:
            papers.append(paper)
    return papers


def spreadsheet_record(folder: str, name: str, query: str) -> dict:
    return {
        "file": f"dataset/{folder}/{name}.{ 'xlsx' if folder == 'xlsx' else 'csv'}",
        "title": f"arXiv metadata: {name.replace('_', ' ')}",
        "url": "https://export.arxiv.org/api/query?search_query=" + quote(query),
    }


def valid_pdfs() -> list[Path]:
    ready = []
    for path in sorted((DATASET / "pdf").glob("*.pdf")):
        with path.open("rb") as handle:
            header = handle.read(5)
        if path.stat().st_size > 2000 and header.startswith(b"%PDF"):
            ready.append(path)
    return ready


def records_from_txt() -> tuple[list[dict], set[str]]:
    records = []
    used: set[str] = set()
    for path in sorted((DATASET / "txt").glob("*.txt")):
        lines = path.read_text(encoding="utf-8").splitlines()
        title = lines[0].strip() if lines else path.stem
        source = next(
            (line[len("Source: ") :].strip() for line in lines[:8] if line.startswith("Source: ")),
            "",
        )
        if path.stat().st_size < 500 or not source:
            continue
        used.add(title.casefold())
        records.append(
            {"file": f"dataset/txt/{path.name}", "title": title, "url": source}
        )
    return records, used


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for folder in ("pdf", "docx", "txt", "xlsx", "csv"):
        (DATASET / folder).mkdir(parents=True, exist_ok=True)

    client = PoliteClient()
    records: list[dict] = []
    pdf_pool: list[dict] = []

    for name, query, fallback in XLSX_TOPICS:
        path = DATASET / "xlsx" / f"{name}.xlsx"
        existing = load_table(path) if path.exists() else []
        if len(existing) >= 4:
            print(f"reuse {path.name} ({len(existing)} rows)")
            papers = existing
        else:
            papers = papers_for_topic(client, query, fallback)
            if len(papers) < 4 or not any(len(paper["abstract"]) > 80 for paper in papers):
                raise RuntimeError(f"No usable arXiv rows for spreadsheet {name}")
            write_xlsx(path, papers)
            print(f"  wrote {path.name} ({len(papers)} rows)")
        pdf_pool.extend(papers)
        records.append(spreadsheet_record("xlsx", name, query))

    for name, query, fallback in CSV_TOPICS:
        path = DATASET / "csv" / f"{name}.csv"
        existing = load_table(path) if path.exists() else []
        if len(existing) >= 4:
            print(f"reuse {path.name} ({len(existing)} rows)")
            papers = existing
        else:
            papers = papers_for_topic(client, query, fallback)
            if len(papers) < 4 or not any(len(paper["abstract"]) > 80 for paper in papers):
                raise RuntimeError(f"No usable arXiv rows for spreadsheet {name}")
            write_csv_file(path, papers)
            print(f"  wrote {path.name} ({len(papers)} rows)")
        pdf_pool.extend(papers)
        records.append(spreadsheet_record("csv", name, query))

    by_id = {paper.get("arxiv_id", ""): paper for paper in pdf_pool if paper.get("arxiv_id")}
    ready_pdfs = valid_pdfs()
    if len(ready_pdfs) >= PDF_TARGET:
        print(f"reuse {len(ready_pdfs)} PDFs")
        for path in ready_pdfs[:PDF_TARGET]:
            arxiv_id = path.name.split("_", 1)[0]
            paper = by_id.get(arxiv_id, {})
            records.append(
                {
                    "file": f"dataset/pdf/{path.name}",
                    "title": paper.get("title") or path.stem,
                    "url": paper.get("pdf_url")
                    or f"https://arxiv.org/pdf/{arxiv_id}.pdf",
                }
            )
    else:
        downloaded = 0
        used_ids = {path.name.split("_", 1)[0] for path in ready_pdfs}
        for paper in choose_pdfs(pdf_pool):
            if downloaded + len(ready_pdfs) >= PDF_TARGET:
                break
            if paper["arxiv_id"] in used_ids:
                continue
            filename = f"{paper['arxiv_id']}_{slugify(paper['title'])}.pdf"
            dest = DATASET / "pdf" / filename
            if dest.exists() or download_pdf(client, paper, dest):
                used_ids.add(paper["arxiv_id"])
                downloaded += 1
                records.append(
                    {
                        "file": f"dataset/pdf/{filename}",
                        "title": paper["title"],
                        "url": paper.get("pdf_url")
                        or f"https://arxiv.org/pdf/{paper['arxiv_id']}.pdf",
                    }
                )
        if len(valid_pdfs()) < PDF_TARGET:
            raise RuntimeError(
                f"Only have {len(valid_pdfs())} of {PDF_TARGET} PDFs"
            )

    txt_records, used_titles = records_from_txt()
    if len(txt_records) >= TXT_TARGET:
        print(f"reuse {len(txt_records)} text files")
        records.extend(txt_records[:TXT_TARGET])
    else:
        txt_pages = collect_wiki_pages(client, TXT_TITLES, TXT_TARGET, used_titles)
        for page in txt_pages:
            filename = f"{slugify(page['title'], 60)}.txt"
            write_txt(DATASET / "txt" / filename, page)
            records.append(
                {
                    "file": f"dataset/txt/{filename}",
                    "title": page["title"],
                    "url": page["url"],
                }
            )

    docx_pages = collect_wiki_pages(client, DOCX_TITLES, DOCX_TARGET, used_titles)
    for page in docx_pages:
        filename = f"{slugify(page['title'], 60)}.docx"
        write_docx(DATASET / "docx" / filename, page)
        records.append(
            {
                "file": f"dataset/docx/{filename}",
                "title": page["title"],
                "url": page["url"],
            }
        )

    write_sources(records)
    print(f"Done. {len(records)} documents listed in dataset/SOURCES.md")


if __name__ == "__main__":
    main()
