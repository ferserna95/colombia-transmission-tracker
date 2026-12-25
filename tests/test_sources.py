from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from transmission_tracker.cli import main
from transmission_tracker.ingest.discover import bulletin_urls, capt_urls, find_new
from transmission_tracker.ingest.http import SourceError, request
from transmission_tracker.ingest.manifest import Manifest, SourceKind, load_manifest

BASE = "https://docs.upme.gov.co/x"
HOME = f'<a href="{BASE}/Boletin_convocatorias_new.pdf"></a><a href="{BASE}/Other.pdf"></a>'
CAPT = (
    '<script>var d=[{"TITULO":"CAPT 217","FECHA_PUBLICACION":"2026-06-01","DOCUMENTOS":'
    f'[{{"URL_DOCUMENTO":"{BASE}/Acta 217.pdf"}},{{"URL_DOCUMENTO":"{BASE}/slides.pdf"}}]}},'
    '{"TITULO":"CAPT 10","FECHA_PUBLICACION":"1999-03-04","DOCUMENTOS":'
    f'[{{"URL_DOCUMENTO":"{BASE}/old.pdf"}}]}}];</script>'
)


def test_repository_manifest_is_valid():
    manifest = load_manifest(Path(__file__).parents[1] / "config/sources.yaml")
    assert len(manifest.of_kind([SourceKind.BULLETIN])) >= 9
    assert len(manifest.of_kind([SourceKind.GEOVIEWER])) == 3
    assert all(s.edition for s in manifest.sources if s.kind is not SourceKind.GEOVIEWER)


def test_manifest_rejects_repeated_urls():
    source = {"id": "a", "kind": "capt", "url": "https://example.test/a.pdf"}
    with pytest.raises(ValidationError, match="repeated source url"):
        Manifest.model_validate({"sources": [source, source | {"id": "b"}]})


def test_discovery_reports_only_unknown_documents(client_for):
    client = client_for(lambda r: httpx.Response(200, text=CAPT if "capt" in r.url.path else HOME))
    known = {"id": "a", "kind": "bulletin", "url": f"{BASE}/Boletin_convocatorias_new.pdf"}
    assert find_new(client, Manifest.model_validate({"sources": [known]})) == [
        f"{BASE}/Acta%20217.pdf"
    ]


def test_discovery_fails_when_the_site_changes(client_for):
    assert bulletin_urls("<html></html>") == set()
    with pytest.raises(SourceError, match="no longer embeds"):
        capt_urls("<html></html>")
    with pytest.raises(SourceError, match="no longer links"):
        find_new(client_for(lambda _: httpx.Response(200, text="")), Manifest(sources=[]))


def test_temporary_errors_are_retried_and_permanent_ones_are_not(client_for):
    calls: list[int] = []

    def flaky(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503 if len(calls) < 3 else 200)

    assert request(client_for(flaky), "GET", "https://example.test").status_code == 200
    assert len(calls) == 3

    calls.clear()

    def gone(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    with pytest.raises(SourceError, match="404"):
        request(client_for(gone), "GET", "https://example.test")
    assert len(calls) == 1


def test_cli_exits_with_error_when_a_source_fails(tmp_path, monkeypatch, client_for):
    manifest = tmp_path / "sources.yaml"
    manifest.write_text("sources: [{id: a, kind: capt, url: 'https://example.test/a.pdf'}]")
    client = client_for(lambda _: httpx.Response(404))
    monkeypatch.setattr("transmission_tracker.cli.make_client", lambda: client)
    args = ["--manifest", str(manifest), "ingest", "--bronze", str(tmp_path / "bronze")]
    assert main(args) == 1
