from __future__ import annotations

from collections.abc import Callable
from io import BytesIO

import httpx
import pypdfium2 as pdfium
import pytest

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def make_pdf() -> Callable[[int], bytes]:
    def build(pages: int) -> bytes:
        document = pdfium.PdfDocument.new()
        for _ in range(pages):
            document.new_page(200, 200)
        buffer = BytesIO()
        document.save(buffer)
        document.close()
        return buffer.getvalue()

    return build


@pytest.fixture
def client_for() -> Callable[[Handler], httpx.Client]:
    return lambda handler: httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _: None)
