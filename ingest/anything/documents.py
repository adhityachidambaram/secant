"""Read text and tabular evidence only. Never run macros, formulas or linked resources."""
from __future__ import annotations

import csv
import io
import zipfile
from email import policy
from email.parser import BytesParser

LIMIT = 10_000_000
MAX_TEXT = 2_000_000


def extract(content: bytes, suffix: str) -> list[tuple[str, str]]:
    if len(content) > LIMIT:
        raise ValueError("oversized document")
    if suffix == ".eml":
        msg = BytesParser(policy=policy.default).parsebytes(content)
        part = msg.get_body(preferencelist=("plain",))
        return [("body", part.get_content())] if part else []
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted or len(reader.pages) > 100:
            raise ValueError("encrypted or oversized PDF")
        out, total = [], 0
        for i, page in enumerate(reader.pages, 1):
            text = page.extract_text()
            total += len(text)
            if total > MAX_TEXT:
                raise ValueError("too much text")
            if text.strip():
                out.append((f"page-{i}", text))
        return out
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        if len(z.infolist()) > 1000 or sum(x.file_size for x in z.infolist()) > 2 * LIMIT:
            raise ValueError("oversized Office file")
        if suffix == ".docx":
            from defusedxml.ElementTree import fromstring

            root = fromstring(z.read("word/document.xml"))
            lines = ["".join(node.text or "" for node in p.findall(".//{*}t")) for p in root.findall(".//{*}p")]
            return [("body", "\n".join(lines))]
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True, keep_links=False)
    try:
        out, cells, size = [], 0, 0
        for sheet in book.worksheets:
            if sheet.sheet_state != "visible":
                continue
            if (sheet.max_row or 0) > 50000 or (sheet.max_column or 0) > 512:
                raise ValueError("oversized sheet")
            buf = io.StringIO()
            writer = csv.writer(buf)
            for row in sheet.iter_rows(values_only=True):
                cells += len(row)
                if cells > 200000 or size + buf.tell() > MAX_TEXT:
                    raise ValueError("too many cells")
                if any(v is not None for v in row):
                    writer.writerow(row)
            size += buf.tell()
            if buf.tell():
                out.append((sheet.title, buf.getvalue()))
        return out
    finally:
        book.close()
