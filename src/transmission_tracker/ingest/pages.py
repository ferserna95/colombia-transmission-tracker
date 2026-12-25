"""Page text extraction. Pages without text are flagged for OCR."""

from __future__ import annotations

import json

import pypdfium2 as pdfium

from transmission_tracker.ingest.http import SourceError


def extract_pages(content: bytes) -> bytes:
    """Return one JSON line per page: page number, text and needs_ocr."""
    try:
        document = pdfium.PdfDocument(content)
    except pdfium.PdfiumError as exc:
        raise SourceError(f"unreadable PDF: {exc}") from exc
    lines = []
    try:
        for number, page in enumerate(document, start=1):
            text_page = page.get_textpage()
            text = text_page.get_text_bounded().replace("\r\n", "\n")
            text_page.close()
            page.close()
            row = {"page": number, "needs_ocr": not text.strip(), "text": text}
            lines.append(json.dumps(row, ensure_ascii=False))
    finally:
        document.close()
    if not lines:
        raise SourceError("PDF has no pages")
    return ("\n".join(lines) + "\n").encode()
