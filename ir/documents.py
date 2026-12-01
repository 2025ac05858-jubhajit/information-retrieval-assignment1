"""Load PDF, Word, text, Excel, and CSV files into plain documents."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from docx import Document as WordDocument
from openpyxl import load_workbook
from pypdf import PdfReader

SUPPORTED = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".txt": "txt",
    ".xlsx": "xlsx",
    ".csv": "csv",
}


@dataclass(frozen=True)
class Document:
    doc_id: str
    name: str
    kind: str
    text: str


def extract_text(name: str, data: bytes) -> str:
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {suffix or name}")
    if suffix == ".txt":
        return data.decode("utf-8-sig", errors="replace")
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages)
    if suffix == ".docx":
        document = WordDocument(io.BytesIO(data))
        return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)
    if suffix == ".xlsx":
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        chunks: list[str] = []
        for sheet in workbook.worksheets:
            chunks.append(sheet.title)
            for row in sheet.iter_rows(values_only=True):
                cells = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if cells:
                    chunks.append(" ".join(cells))
        workbook.close()
        return "\n".join(chunks)
    rows: list[str] = []
    text = data.decode("utf-8-sig", errors="replace")
    for row in csv.reader(io.StringIO(text)):
        cells = [cell.strip() for cell in row if cell and cell.strip()]
        if cells:
            rows.append(" ".join(cells))
    return "\n".join(rows)


def load_dataset(root: Path) -> tuple[list[Document], list[str]]:
    documents: list[Document] = []
    warnings: list[str] = []
    files = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED
    ]
    for path in sorted(files):
        doc_id = path.relative_to(root).as_posix()
        try:
            text = extract_text(path.name, path.read_bytes()).strip()
        except Exception as exc:  # a bad file should not discard the rest
            warnings.append(f"{doc_id}: {exc}")
            continue
        if len(text) < 20:
            warnings.append(f"{doc_id}: almost no extractable text")
            continue
        documents.append(
            Document(
                doc_id=doc_id,
                name=path.name,
                kind=SUPPORTED[path.suffix.lower()],
                text=text,
            )
        )
    return documents, warnings


def document_from_upload(name: str, data: bytes) -> Document:
    text = extract_text(name, data).strip()
    if len(text) < 20:
        raise ValueError(f"{name} has almost no extractable text")
    suffix = Path(name).suffix.lower()
    return Document(doc_id=name, name=name, kind=SUPPORTED[suffix], text=text)
