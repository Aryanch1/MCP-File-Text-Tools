import csv

import pytest

from mcp_file_text_tools.tools import (
    csv_analyze,
    csv_filter,
    file_info,
    markdown_to_html,
    markdown_to_text,
    pdf_text_extract,
    text_stats,
)


# ------------------------------------------------------------------ PDF

def test_pdf_extract_page_count_and_text(sample_pdf):
    result = pdf_text_extract(str(sample_pdf))
    assert result["page_count"] == 1
    assert "Hello PDF World" in result["text"]
    assert "Second line here" in result["text"]
    assert result["char_count"] == len(result["text"])
    assert result["pages"][0]["page"] == 1


def test_pdf_missing_file():
    with pytest.raises(FileNotFoundError):
        pdf_text_extract("does/not/exist.pdf")


def test_pdf_rejects_non_pdf(txt_path):
    with pytest.raises(ValueError):
        pdf_text_extract(str(txt_path))


# ------------------------------------------------------------- csv_analyze

def test_csv_analyze_shape_and_columns(csv_path):
    result = csv_analyze(str(csv_path))
    assert result["row_count"] == 5
    assert result["column_count"] == 4
    assert result["columns"] == ["name", "team", "score", "city"]


def test_csv_analyze_numeric_stats(csv_path):
    stats = csv_analyze(str(csv_path))["numeric_columns"]["score"]
    assert stats["count"] == 4
    assert stats["min"] == 64.0
    assert stats["max"] == 90.0
    assert stats["mean"] == pytest.approx(77.75)
    assert stats["median"] == pytest.approx(78.5)
    assert stats["sum"] == pytest.approx(311.0)


def test_csv_analyze_missing_values(csv_path):
    result = csv_analyze(str(csv_path))
    assert result["missing_values"]["score"] == 1
    assert result["missing_values"]["name"] == 0
    assert "name" not in result["numeric_columns"]


def test_csv_analyze_missing_file():
    with pytest.raises(FileNotFoundError):
        csv_analyze("nope.csv")


# -------------------------------------------------------------- csv_filter

def test_csv_filter_equals(csv_path):
    result = csv_filter(str(csv_path), "team", "equals", "Red")
    assert result["matched_rows"] == 2
    assert {r["name"] for r in result["rows"]} == {"Asha", "Meera"}
    assert result["total_rows"] == 5


def test_csv_filter_greater_than_is_numeric(csv_path):
    result = csv_filter(str(csv_path), "score", "greater_than", "80")
    assert {r["name"] for r in result["rows"]} == {"Asha", "Kabir"}


def test_csv_filter_contains_case_insensitive(csv_path):
    result = csv_filter(str(csv_path), "city", "contains", "del")
    assert result["matched_rows"] == 3


def test_csv_filter_not_equals_and_limit(csv_path):
    result = csv_filter(str(csv_path), "city", "not_equals", "Delhi", limit=1)
    assert result["matched_rows"] == 2
    assert len(result["rows"]) == 1


def test_csv_filter_writes_output_file(csv_path, tmp_path):
    out = tmp_path / "blue.csv"
    result = csv_filter(str(csv_path), "team", "equals", "Blue", output_path=str(out))
    assert result["output_path"] == str(out)
    with out.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert [r["name"] for r in rows] == ["Ravi", "Kabir"]


def test_csv_filter_bad_column(csv_path):
    with pytest.raises(ValueError):
        csv_filter(str(csv_path), "age", "equals", "3")


def test_csv_filter_bad_operator(csv_path):
    with pytest.raises(ValueError):
        csv_filter(str(csv_path), "team", "regex", "R.*")


# --------------------------------------------------------------- markdown

def test_markdown_to_html_from_text():
    result = markdown_to_html(text="# Title\n\nSome **bold** text.")
    assert "<h1>Title</h1>" in result["html"]
    assert "<strong>bold</strong>" in result["html"]


def test_markdown_to_html_from_file(md_path):
    result = markdown_to_html(file_path=str(md_path))
    assert "<h1>Field Notes</h1>" in result["html"]
    assert 'href="https://example.com/soil"' in result["html"]


def test_markdown_to_html_requires_input():
    with pytest.raises(ValueError):
        markdown_to_html()


def test_markdown_to_text_strips_formatting():
    result = markdown_to_text(text="# Title\n\nSome **bold** and *calm* text.")
    assert result["text"] == "Title\n\nSome bold and calm text."


def test_markdown_to_text_links_and_lists(md_path):
    plain = markdown_to_text(file_path=str(md_path))["text"]
    assert "soil guide" in plain
    assert "https://example.com" not in plain
    assert "Water the tomatoes" in plain
    assert "**" not in plain and "#" not in plain


# -------------------------------------------------------------- text_stats

def test_text_stats_counts():
    result = text_stats(text="One two three. Four five!")
    assert result["word_count"] == 5
    assert result["sentence_count"] == 2
    assert result["char_count"] == 25


def test_text_stats_reading_time():
    text = " ".join(["word"] * 400)
    result = text_stats(text=text)
    assert result["word_count"] == 400
    assert result["reading_time_minutes"] == pytest.approx(2.0)
    assert result["reading_time_seconds"] == pytest.approx(120.0)


def test_text_stats_top_words_skip_stopwords():
    result = text_stats(text="The cat and the cat sat. Cat naps.", top_n=2)
    assert result["top_words"][0] == {"word": "cat", "count": 3}
    assert all(w["word"] != "the" for w in result["top_words"])


def test_text_stats_from_file(txt_path):
    result = text_stats(file_path=str(txt_path))
    assert result["word_count"] == 16
    assert result["line_count"] == 2
    assert result["paragraph_count"] == 1


def test_text_stats_empty_text_raises():
    with pytest.raises(ValueError):
        text_stats(text="")


# --------------------------------------------------------------- file_info

def test_file_info_text_file(txt_path):
    result = file_info(str(txt_path))
    assert result["name"] == "sample.txt"
    assert result["extension"] == ".txt"
    assert result["type"] == "text"
    assert result["is_text"] is True
    assert result["line_count"] == 2
    assert result["size_bytes"] == txt_path.stat().st_size


def test_file_info_csv_file(csv_path):
    result = file_info(str(csv_path))
    assert result["type"] == "csv"
    assert result["line_count"] == 6
    assert result["mime_type"] == "text/csv"


def test_file_info_pdf_has_no_line_count(sample_pdf):
    result = file_info(str(sample_pdf))
    assert result["type"] == "pdf"
    assert result["is_text"] is False
    assert result["line_count"] is None
    assert result["size_human"].endswith("B")


def test_file_info_missing_file():
    with pytest.raises(FileNotFoundError):
        file_info("missing.bin")
