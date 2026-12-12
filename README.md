# MCP File And Text Tools Plus

A Python MCP (Model Context Protocol) server that gives an MCP client seven
practical file and text tools: pull the text out of a PDF, analyse and filter
CSV files, convert Markdown to HTML or plain text, measure a piece of
writing, and inspect a file. Built on the official MCP Python SDK
(FastMCP), `pypdf`, and the `markdown` package.

Copyright (c) 2026 Aryanmouli Cherupalli. Released under the MIT License
(see [LICENSE](LICENSE)).

## Architecture

```
MCP client (stdio, newline delimited JSON-RPC)
        |
        v
src/mcp_file_text_tools/server.py   Thin FastMCP layer: one @mcp.tool()
        |                           wrapper per tool, docstrings become
        |                           the tool descriptions clients see.
        v
src/mcp_file_text_tools/tools.py    Pure Python implementations with no
                                    MCP dependency: PDF, CSV, Markdown,
                                    text, and file logic, fully unit
                                    tested without starting a server.
tests/                              pytest suite plus fixtures.
scripts/smoke_test.py               Live protocol smoke test over stdio.
```

Keeping the logic separate from the protocol layer means every tool can be
imported and tested as a normal Python function, and the server stays a
thin, auditable wrapper.

## Tools

| Tool | Inputs | Output |
| --- | --- | --- |
| `pdf_text_extract` | `file_path` (string) | `page_count`, full `text`, `char_count`, and per page `pages` (page number, text, char count) |
| `csv_analyze` | `file_path` (string) | `row_count`, `column_count`, `columns`, `numeric_columns` (count, min, max, mean, median, sum per numeric column), `missing_values` per column |
| `csv_filter` | `file_path`, `column`, `operator`, `value`; optional `output_path`, `limit` | `total_rows`, `matched_rows`, matched `rows`, and `output_path` when a file was written |
| `markdown_to_html` | `text` or `file_path` | `html`, `char_count`, `source_char_count` |
| `markdown_to_text` | `text` or `file_path` | Plain `text` with headings, emphasis, links, lists, and quotes stripped, plus counts |
| `text_stats` | `text` or `file_path`; optional `top_n` (default 10) | `word_count`, `char_count`, `char_count_no_spaces`, `sentence_count`, `paragraph_count`, `line_count`, `average_word_length`, `reading_time_minutes`, `reading_time_seconds`, `top_words` (stopwords excluded) |
| `file_info` | `file_path` (string) | `name`, `extension`, `size_bytes`, `size_human`, `type`, `mime_type`, `is_text`, and `line_count` for text files |

`csv_filter` operators: `equals`, `not_equals`, `contains`, `not_contains`,
`greater_than`, `less_than`, `greater_or_equal`, `less_or_equal`. Numeric
comparisons are used automatically when both sides look numeric, so
`score greater_than 80` compares numbers, not strings.

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m mcp_file_text_tools.server
```

The server speaks MCP over stdio and waits for a client; it prints nothing
on its own. To use the tools as a plain Python library:

```python
from mcp_file_text_tools.tools import csv_analyze, text_stats

print(csv_analyze("tests/fixtures/sample.csv"))
print(text_stats(text="A short piece of writing to measure."))
```

### MCP client config (Claude Desktop style)

Add an entry like this to the client's MCP server configuration file
(`claude_desktop_config.json` for Claude Desktop), using the absolute path
to your checkout and its virtual environment:

```json
{
  "mcpServers": {
    "file-text-tools": {
      "command": "/absolute/path/to/mcp-file-text-tools/.venv/bin/python",
      "args": ["-m", "mcp_file_text_tools.server"],
      "env": { "PYTHONPATH": "/absolute/path/to/mcp-file-text-tools/src" }
    }
  }
}
```

Restart the client and the seven tools appear in its tool list.

## Tests

28 tests cover every tool: PDF extraction from a PDF generated inside the
test suite, CSV shape, numeric statistics, missing values, all filter
operators plus output file writing and error cases, Markdown conversion in
both directions, text statistics including reading time and stopword
handling, and file info for text, CSV, and PDF files.

```bash
.venv/bin/python -m pytest -q
```

Real output from the 2026-12-12 run:

```
............................                                             [100%]
28 passed in 0.20s
```

### Live MCP protocol smoke test

`scripts/smoke_test.py` starts the real server as a subprocess and speaks
JSON-RPC over stdio: `initialize`, `tools/list`, then a `tools/call` to
`text_stats`. Real output from the 2026-12-12 run:

```
initialize -> {"name": "MCP File And Text Tools Plus", "version": "1.30.0"}
tools/list -> pdf_text_extract, csv_analyze, csv_filter, markdown_to_html, markdown_to_text, text_stats, file_info
tools/call text_stats -> {"word_count": 6, "char_count": 26, "char_count_no_spaces": 21, "sentence_count": 2, "paragraph_count": 1, "line_count": 1, "average_word_length": 3.1667, "reading_time_minutes": 0.03, "reading_time_seconds": 1.8, "top_words": [{"word": "cat", "count": 2}, {"word": "sat", "count": 1}, {"word": "naps", "count": 1}]}
SMOKE TEST PASSED
```

## Tech stack

Python 3.10+, official MCP Python SDK (`mcp`, FastMCP over stdio),
`pypdf` for PDF text extraction, `markdown` for Markdown to HTML, and the
Python standard library for CSV, statistics, and text processing. Tests
use `pytest`.

## License

MIT License. Copyright (c) 2026 Aryanmouli Cherupalli.
