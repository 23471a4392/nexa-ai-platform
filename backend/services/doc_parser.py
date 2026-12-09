"""Multi-format document text extraction parser for RAG ingestion."""
import csv
import io
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Tuple

MARKDOWN_LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]+\)")


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("script", "style"):
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag.lower() in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0 and data.strip():
            self._parts.append(data.strip())

    def get_text(self) -> str:
        return " ".join(self._parts)


def detect_doc_type(filename: str) -> str:
    """Infer normalized document type from filename extension."""
    ext = Path(filename or "").suffix.lower()
    mapping = {
        ".md": "Markdown",
        ".markdown": "Markdown",
        ".json": "JSON",
        ".csv": "CSV",
        ".txt": "TXT",
        ".log": "TXT",
        ".html": "HTML",
        ".htm": "HTML",
        ".pdf": "PDF",
        ".docx": "DOCX",
    }
    return mapping.get(ext, "TXT")


def format_size_bytes(num_bytes: int) -> str:
    """Format raw byte size into human-readable string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _flatten_json(obj, prefix: str = "") -> list:
    lines = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            lines.extend(_flatten_json(v, key))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj[:200]):
            lines.extend(_flatten_json(item, f"{prefix}[{idx}]"))
    else:
        lines.append(f"{prefix}: {obj}")
    return lines


def parse_document_bytes(raw_bytes: bytes, filename: str) -> Tuple[str, str]:
    """Extract searchable plain text and inferred doc_type from uploaded file bytes."""
    doc_type = detect_doc_type(filename)
    decoded = (raw_bytes or b"").decode("utf-8", errors="replace").strip()
    if not decoded:
        return "", doc_type

    if doc_type == "JSON":
        try:
            parsed = json.loads(decoded)
            return "\n".join(_flatten_json(parsed)), doc_type
        except json.JSONDecodeError:
            return decoded, doc_type

    if doc_type == "CSV":
        reader = csv.reader(io.StringIO(decoded))
        rows = list(reader)
        if not rows:
            return decoded, doc_type
        headers = rows[0]
        lines = []
        for row in rows[1:]:
            pairs = [f"{headers[i] if i < len(headers) else f'col_{i}'}: {val}" for i, val in enumerate(row)]
            lines.append(" | ".join(pairs))
        return "\n".join(lines) or " | ".join(headers), doc_type

    if doc_type == "HTML":
        extractor = _HTMLTextExtractor()
        extractor.feed(decoded)
        return extractor.get_text(), doc_type

    if doc_type == "Markdown":
        cleaned = MARKDOWN_LINK_RE.sub(r"\1", decoded)
        return cleaned, doc_type

    return decoded, doc_type
