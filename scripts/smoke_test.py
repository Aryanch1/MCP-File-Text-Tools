"""Live MCP protocol smoke test over stdio.

Starts the server as a subprocess, then speaks newline delimited JSON-RPC:
initialize, notifications/initialized, tools/list, and one tools/call
(text_stats). Prints every response so the output can be pasted into the
README as proof the protocol path works end to end.

Usage:
    python scripts/smoke_test.py
"""

from __future__ import annotations

import json
import subprocess
import sys


def send(proc: subprocess.Popen, payload: dict) -> None:
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()


def read_response(proc: subprocess.Popen, want_id: int) -> dict:
    while True:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("Server closed stdout unexpectedly")
        message = json.loads(line)
        if message.get("id") == want_id:
            return message


def main() -> int:
    proc = subprocess.Popen(
        [sys.executable, "-m", "mcp_file_text_tools.server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        send(proc, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "smoke-test", "version": "1.0.0"},
            },
        })
        init = read_response(proc, 1)
        print("initialize ->", json.dumps(init["result"]["serverInfo"]))

        send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        listing = read_response(proc, 2)
        names = [tool["name"] for tool in listing["result"]["tools"]]
        print("tools/list ->", ", ".join(names))
        expected = {
            "pdf_text_extract", "csv_analyze", "csv_filter", "markdown_to_html",
            "markdown_to_text", "text_stats", "file_info",
        }
        assert expected.issubset(set(names)), f"Missing tools: {expected - set(names)}"

        send(proc, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {
                "name": "text_stats",
                "arguments": {"text": "The cat sat. The cat naps."},
            },
        })
        call = read_response(proc, 3)
        payload = json.loads(call["result"]["content"][0]["text"])
        print("tools/call text_stats ->", json.dumps(payload))
        assert payload["word_count"] == 6
        print("SMOKE TEST PASSED")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
