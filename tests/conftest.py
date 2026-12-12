from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def _make_text_pdf(path: Path, lines: list[str]) -> None:
    """Write a minimal, valid one page PDF containing the given text lines."""
    content_lines = []
    y = 750
    for line in lines:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content_lines.append(f"BT /F1 14 Tf 72 {y} Td ({escaped}) Tj ET")
        y -= 24
    stream = "\n".join(content_lines).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    path.write_bytes(bytes(out))


@pytest.fixture()
def sample_pdf(tmp_path: Path) -> Path:
    pdf = tmp_path / "sample.pdf"
    _make_text_pdf(pdf, ["Hello PDF World", "Second line here"])
    return pdf


@pytest.fixture()
def csv_path() -> Path:
    return FIXTURES / "sample.csv"


@pytest.fixture()
def md_path() -> Path:
    return FIXTURES / "sample.md"


@pytest.fixture()
def txt_path() -> Path:
    return FIXTURES / "sample.txt"
