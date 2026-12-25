from __future__ import annotations

import hashlib
import json

import httpx
import pytest

from transmission_tracker.ingest.bronze import BronzeStore
from transmission_tracker.ingest.manifest import Source, SourceKind
from transmission_tracker.ingest.run import Status, ingest

PDF = Source(id="bulletin-x", kind=SourceKind.BULLETIN, url="https://example.test/x.pdf")
LAYER = Source(
    id="layer", kind=SourceKind.GEOVIEWER, url="https://example.test/l/1", required_fields=("fpo",)
)


class PdfServer:
    def __init__(self, content: bytes, last_modified: str = "Mon") -> None:
        self.content, self.last_modified, self.methods = content, last_modified, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.methods.append(request.method)
        headers = {"last-modified": self.last_modified, "content-length": str(len(self.content))}
        body = b"" if request.method == "HEAD" else self.content
        return httpx.Response(200, headers=headers, content=body)


def test_second_run_adds_nothing_and_skips_the_download(tmp_path, make_pdf, client_for):
    server, store = PdfServer(make_pdf(2)), BronzeStore(tmp_path)
    client = client_for(server)

    assert ingest(client, store, [PDF])[0].status is Status.NEW
    before = store.index_path.read_bytes()
    assert ingest(client, store, [PDF])[0].status is Status.UNCHANGED

    assert store.index_path.read_bytes() == before
    assert server.methods == ["GET", "HEAD"]
    version = store.latest(PDF.id)
    stored = store.document_path(version.sha256, "pdf").read_bytes()
    assert hashlib.sha256(stored).hexdigest() == version.sha256
    assert len(store.pages_path(version.sha256).read_text().splitlines()) == 2


def test_changed_file_at_same_url_becomes_a_new_version(tmp_path, make_pdf, client_for):
    server, store = PdfServer(make_pdf(1)), BronzeStore(tmp_path)
    client = client_for(server)
    ingest(client, store, [PDF])
    server.content, server.last_modified = make_pdf(3), "Tue"

    assert ingest(client, store, [PDF])[0].status is Status.NEW
    first, second = store.versions()
    assert first.sha256 != second.sha256
    assert store.has_document(first) and store.has_document(second)


def test_touched_file_with_same_bytes_is_unchanged(tmp_path, make_pdf, client_for):
    server, store = PdfServer(make_pdf(1)), BronzeStore(tmp_path)
    client = client_for(server)
    ingest(client, store, [PDF])
    server.last_modified = "Tue"

    assert ingest(client, store, [PDF])[0].status is Status.UNCHANGED
    assert len(store.versions()) == 1


@pytest.mark.parametrize("lost", ["document", "pages"])
def test_missing_local_file_is_restored(tmp_path, make_pdf, client_for, lost):
    store = BronzeStore(tmp_path)
    client = client_for(PdfServer(make_pdf(1)))
    ingest(client, store, [PDF])
    sha = store.versions()[0].sha256
    path = store.document_path(sha, "pdf") if lost == "document" else store.pages_path(sha)
    path.unlink()

    ingest(client, store, [PDF])
    assert path.exists()
    assert len(store.versions()) == 1


def test_error_page_is_rejected_and_does_not_stop_the_rest(tmp_path, make_pdf, client_for):
    good = PDF.model_copy(update={"id": "good", "url": "https://example.test/good.pdf"})
    pdf = make_pdf(1)

    def handler(request: httpx.Request) -> httpx.Response:
        ok = request.url.path == "/good.pdf"
        return httpx.Response(200, content=pdf if ok else b"<html>Not found</html>")

    store = BronzeStore(tmp_path)
    results = ingest(client_for(handler), store, [PDF, good])
    assert [r.status for r in results] == [Status.FAILED, Status.NEW]
    assert [v.source_id for v in store.versions()] == ["good"]


def test_layer_hash_ignores_row_order(tmp_path, client_for):
    rows = [{"attributes": {"OBJECTID": i, "fpo": "1/1/2027"}} for i in (1, 2)]
    client = client_for(lambda _: httpx.Response(200, json={"features": rows}))
    store = BronzeStore(tmp_path)
    ingest(client, store, [LAYER])
    rows.reverse()
    assert ingest(client, store, [LAYER])[0].status is Status.UNCHANGED


def test_layer_is_paginated(tmp_path, client_for):
    def handler(request: httpx.Request) -> httpx.Response:
        offset = int(request.url.params["resultOffset"])
        row = {"attributes": {"OBJECTID": offset + 1, "fpo": ""}}
        return httpx.Response(200, json={"features": [row], "exceededTransferLimit": offset < 2})

    store = BronzeStore(tmp_path)
    ingest(client_for(handler), store, [LAYER])
    version = store.versions()[0]
    assert len(json.loads(store.document_path(version.sha256, "json").read_bytes())) == 3


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"error": {"code": 404}}, "404"),
        ({"features": []}, "no rows"),
        ({"features": [{"attributes": {"OBJECTID": 1}}]}, "lost expected fields"),
    ],
)
def test_layer_contract_failures_are_visible(tmp_path, client_for, body, message):
    client = client_for(lambda _: httpx.Response(200, json=body))
    store = BronzeStore(tmp_path)
    result = ingest(client, store, [LAYER])[0]
    assert result.status is Status.FAILED
    assert message in result.detail
    assert store.versions() == []
