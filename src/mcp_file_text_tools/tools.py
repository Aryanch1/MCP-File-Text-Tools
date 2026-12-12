"""Pure tool implementations for MCP File And Text Tools Plus.

Every function here is plain Python with no MCP dependency, so the logic can
be unit tested directly and reused outside the server. The MCP layer in
``server.py`` is a thin wrapper around these functions.
"""

from __future__ import annotations

import csv
import mimetypes
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

import markdown as markdown_lib
from pypdf import PdfReader

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "have", "in", "is", "it", "its", "of", "on", "or", "that",
    "the", "to", "was", "were", "will", "with",
}

FILTER_OPERATORS = (
    "equals", "not_equals", "contains", "not_contains",
    "greater_than", "less_than", "greater_or_equal", "less_or_equal",
)


def _require_file(file_path: str) -> Path:
    path = Path(file_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    return path


def _text_or_file(text: str | None, file_path: str | None, label: str) -> str:
    if text is not None and text != "":
        return text
    if file_path:
        return _require_file(file_path).read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"Provide either text or file_path for {label}")


# ---------------------------------------------------------------- PDF ----

def pdf_text_extract(file_path: str) -> dict[str, Any]:
    """Extract text from a PDF, page by page."""
    path = _require_file(file_path)
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {path.name}")
    reader = PdfReader(str(path))
    pages: list[dict[str, Any]] = []
    combined: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        pages.append(
            {"page": index, "text": page_text, "char_count": len(page_text)}
        )
        combined.append(page_text)
    full_text = "\n".join(combined)
    return {
        "file_path": str(path),
        "page_count": len(reader.pages),
        "text": full_text,
        "char_count": len(full_text),
        "pages": pages,
    }


# ---------------------------------------------------------------- CSV ----

def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row")
        columns = [name for name in reader.fieldnames]
        rows = [
            {col: (row.get(col) or "") for col in columns} for row in reader
        ]
    return columns, rows


def _numeric_values(rows: list[dict[str, str]], column: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        raw = row[column].strip()
        if raw == "":
            continue
        try:
            values.append(float(raw))
        except ValueError:
            return []
    return values


def csv_analyze(file_path: str) -> dict[str, Any]:
    """Summarise a CSV: shape, columns, numeric stats, missing values."""
    path = _require_file(file_path)
    columns, rows = _read_csv(path)
    missing = {
        col: sum(1 for row in rows if row[col].strip() == "") for col in columns
    }
    numeric: dict[str, Any] = {}
    for col in columns:
        values = _numeric_values(rows, col)
        present = sum(1 for row in rows if row[col].strip() != "")
        if values and len(values) == present:
            numeric[col] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": round(statistics.fmean(values), 6),
                "median": statistics.median(values),
                "sum": round(sum(values), 6),
            }
    return {
        "file_path": str(path),
        "row_count": len(rows),
        "column_count": len(columns),
        "columns": columns,
        "numeric_columns": numeric,
        "missing_values": missing,
    }


def _matches(cell: str, operator: str, value: str) -> bool:
    if operator == "contains":
        return value.lower() in cell.lower()
    if operator == "not_contains":
        return value.lower() not in cell.lower()
    if operator in ("greater_than", "less_than", "greater_or_equal", "less_or_equal"):
        try:
            left, right = float(cell), float(value)
        except ValueError:
            return False
        return {
            "greater_than": left > right,
            "less_than": left < right,
            "greater_or_equal": left >= right,
            "less_or_equal": left <= right,
        }[operator]
    if operator == "equals":
        try:
            return float(cell) == float(value)
        except ValueError:
            return cell == value
    if operator == "not_equals":
        try:
            return float(cell) != float(value)
        except ValueError:
            return cell != value
    raise ValueError(
        f"Unknown operator '{operator}'. Use one of: {', '.join(FILTER_OPERATORS)}"
    )


def csv_filter(
    file_path: str,
    column: str,
    operator: str,
    value: str,
    output_path: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Filter CSV rows by a condition on one column."""
    if operator not in FILTER_OPERATORS:
        raise ValueError(
            f"Unknown operator '{operator}'. Use one of: {', '.join(FILTER_OPERATORS)}"
        )
    path = _require_file(file_path)
    columns, rows = _read_csv(path)
    if column not in columns:
        raise ValueError(f"Column '{column}' not found. Columns: {', '.join(columns)}")
    matched = [row for row in rows if _matches(row[column], operator, str(value))]
    written_to: str | None = None
    if output_path:
        out = Path(output_path).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(matched)
        written_to = str(out)
    returned = matched if limit is None else matched[:limit]
    return {
        "file_path": str(path),
        "column": column,
        "operator": operator,
        "value": str(value),
        "total_rows": len(rows),
        "matched_rows": len(matched),
        "rows": returned,
        "output_path": written_to,
    }


# ------------------------------------------------------------ Markdown ----

def markdown_to_html(
    text: str | None = None, file_path: str | None = None
) -> dict[str, Any]:
    """Convert Markdown text (or a Markdown file) to HTML."""
    source = _text_or_file(text, file_path, "markdown_to_html")
    html = markdown_lib.markdown(source, extensions=["extra", "sane_lists"])
    return {"html": html, "char_count": len(html), "source_char_count": len(source)}


def markdown_to_text(
    text: str | None = None, file_path: str | None = None
) -> dict[str, Any]:
    """Strip Markdown formatting and return plain text."""
    source = _text_or_file(text, file_path, "markdown_to_text")
    plain = source
    plain = re.sub(r"```.*?```", lambda m: m.group(0)[3:-3], plain, flags=re.S)
    plain = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", plain)          # images -> alt
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)           # links -> text
    plain = re.sub(r"`([^`]+)`", r"\1", plain)                       # inline code
    plain = re.sub(r"(\*\*|__)(.*?)\1", r"\2", plain)                # bold
    plain = re.sub(r"(\*|_)(.*?)\1", r"\2", plain)                   # italic
    plain = re.sub(r"~~(.*?)~~", r"\1", plain)                       # strikethrough
    plain = re.sub(r"^#{1,6}\s+", "", plain, flags=re.M)             # headings
    plain = re.sub(r"^>\s?", "", plain, flags=re.M)                  # blockquotes
    plain = re.sub(r"^\s*[-*+]\s+", "", plain, flags=re.M)          # bullets
    plain = re.sub(r"^\s*\d+\.\s+", "", plain, flags=re.M)           # numbered lists
    plain = re.sub(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", "", plain, flags=re.M)
    plain = re.sub(r"<[^>]+>", "", plain)                            # raw HTML tags
    plain = re.sub(r"\n{3,}", "\n\n", plain).strip()
    return {"text": plain, "char_count": len(plain), "source_char_count": len(source)}


# ---------------------------------------------------------------- Text ----

def text_stats(
    text: str | None = None, file_path: str | None = None, top_n: int = 10
) -> dict[str, Any]:
    """Word and character counts, reading time, and most frequent words."""
    source = _text_or_file(text, file_path, "text_stats")
    words = re.findall(r"[A-Za-z0-9']+", source)
    sentences = [s for s in re.split(r"[.!?]+", source) if s.strip()]
    paragraphs = [p for p in re.split(r"\n\s*\n", source) if p.strip()]
    lowered = [w.lower() for w in words]
    frequent = Counter(w for w in lowered if w not in STOPWORDS)
    word_count = len(words)
    reading_minutes = round(word_count / 200, 4) if word_count else 0.0
    return {
        "word_count": word_count,
        "char_count": len(source),
        "char_count_no_spaces": len(re.sub(r"\s", "", source)),
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "line_count": len(source.splitlines()),
        "average_word_length": round(
            sum(len(w) for w in words) / word_count, 4
        ) if word_count else 0.0,
        "reading_time_minutes": reading_minutes,
        "reading_time_seconds": round(reading_minutes * 60, 2),
        "top_words": [
            {"word": word, "count": count}
            for word, count in frequent.most_common(max(1, top_n))
        ],
    }


# ---------------------------------------------------------------- File ----

_EXTENSION_TYPES = {
    ".pdf": "pdf", ".csv": "csv", ".md": "markdown", ".markdown": "markdown",
    ".txt": "text", ".json": "json", ".html": "html", ".htm": "html",
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
    ".zip": "archive",
}
_TEXT_EXTENSIONS = {
    ".txt", ".csv", ".md", ".markdown", ".json", ".html", ".htm",
    ".py", ".js", ".ts", ".xml", ".yaml", ".yml", ".log",
}


def _human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.2f} {unit}"
        value /= 1024
    return f"{size} B"


def file_info(file_path: str) -> dict[str, Any]:
    """Basic facts about a file: size, type, and line count for text files."""
    path = _require_file(file_path)
    size = path.stat().st_size
    extension = path.suffix.lower()
    is_text = extension in _TEXT_EXTENSIONS
    line_count: int | None = None
    if is_text:
        content = path.read_text(encoding="utf-8", errors="replace")
        line_count = len(content.splitlines())
    mime, _ = mimetypes.guess_type(path.name)
    return {
        "file_path": str(path),
        "name": path.name,
        "extension": extension,
        "size_bytes": size,
        "size_human": _human_size(size),
        "type": _EXTENSION_TYPES.get(extension, "unknown"),
        "mime_type": mime,
        "is_text": is_text,
        "line_count": line_count,
    }
