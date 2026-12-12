"""MCP server entry point for MCP File And Text Tools Plus.

Run over stdio:

    python -m mcp_file_text_tools.server

The server is a thin FastMCP wrapper (official MCP Python SDK) around the
pure functions in ``tools.py``.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from . import tools as impl

mcp = FastMCP("MCP File And Text Tools Plus")


@mcp.tool()
def pdf_text_extract(file_path: str) -> dict[str, Any]:
    """Extract text from a PDF file, with the page count and per page text.

    Args:
        file_path: Absolute or relative path to a .pdf file.
    """
    return impl.pdf_text_extract(file_path)


@mcp.tool()
def csv_analyze(file_path: str) -> dict[str, Any]:
    """Analyse a CSV file: row and column counts, column names, numeric
    column statistics (min, max, mean, median, sum), and missing values
    per column.

    Args:
        file_path: Path to a .csv file with a header row.
    """
    return impl.csv_analyze(file_path)


@mcp.tool()
def csv_filter(
    file_path: str,
    column: str,
    operator: str,
    value: str,
    output_path: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Filter CSV rows where a column matches a condition.

    Operators: equals, not_equals, contains, not_contains, greater_than,
    less_than, greater_or_equal, less_or_equal. Numeric comparisons are
    used automatically when both sides look numeric.

    Args:
        file_path: Path to a .csv file with a header row.
        column: Column name to test.
        operator: One of the operators listed above.
        value: Value to compare against.
        output_path: Optional path to also write the matched rows as CSV.
        limit: Optional cap on how many matched rows are returned.
    """
    return impl.csv_filter(file_path, column, operator, value, output_path, limit)


@mcp.tool()
def markdown_to_html(
    text: str | None = None, file_path: str | None = None
) -> dict[str, Any]:
    """Convert Markdown to HTML. Provide text, or file_path to a .md file."""
    return impl.markdown_to_html(text, file_path)


@mcp.tool()
def markdown_to_text(
    text: str | None = None, file_path: str | None = None
) -> dict[str, Any]:
    """Strip Markdown formatting to plain text. Provide text, or file_path."""
    return impl.markdown_to_text(text, file_path)


@mcp.tool()
def text_stats(
    text: str | None = None, file_path: str | None = None, top_n: int = 10
) -> dict[str, Any]:
    """Word and character counts, sentence and paragraph counts, estimated
    reading time, and the most frequent words. Provide text, or file_path."""
    return impl.text_stats(text, file_path, top_n)


@mcp.tool()
def file_info(file_path: str) -> dict[str, Any]:
    """Report a file's size, type, extension, MIME type, and (for text
    files) its line count.

    Args:
        file_path: Path to any file.
    """
    return impl.file_info(file_path)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
