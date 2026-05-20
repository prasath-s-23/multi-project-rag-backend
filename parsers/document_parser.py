from __future__ import annotations

import csv
from pathlib import Path

SUPPORTED = {".pdf", ".docx", ".txt", ".csv"}


def parse_document(path: Path) -> str:
    ext = path.suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {ext}")
    if ext == ".pdf":
        return _parse_pdf(path)
    if ext == ".docx":
        return _parse_docx(path)
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".csv":
        return _parse_csv(path)
    return ""


def _parse_pdf(path: Path) -> str:
    import fitz  # PyMuPDF
    parts: list[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            parts.append(page.get_text("text"))
    return "\n".join(parts)


def _parse_docx(path: Path) -> str:
    try:
        from unstructured.partition.docx import partition_docx
        elements = partition_docx(filename=str(path))
        return "\n".join(el.text for el in elements if getattr(el, "text", None))
    except Exception:
        # Fallback to python-docx if unstructured pipeline trips.
        from docx import Document
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)


def _parse_csv(path: Path) -> str:
    lines: list[str] = []
    with path.open("r", encoding="utf-8", errors="ignore", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            lines.append(", ".join(row))
    return "\n".join(lines)


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    n = len(text)
    step = max(1, chunk_size - overlap)
    while start < n:
        end = min(n, start + chunk_size)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start += step
    return chunks
