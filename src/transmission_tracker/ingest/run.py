"""Idempotent ingestion: running twice without upstream changes adds nothing."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

import httpx

from transmission_tracker.ingest.bronze import BronzeStore, Version, write_atomic
from transmission_tracker.ingest.geoviewer import fetch_layer
from transmission_tracker.ingest.http import SourceError, request
from transmission_tracker.ingest.manifest import Source, SourceKind
from transmission_tracker.ingest.pages import extract_pages

log = logging.getLogger(__name__)


class Status(StrEnum):
    NEW = "new"
    UNCHANGED = "unchanged"
    FAILED = "failed"


@dataclass(frozen=True)
class Result:
    source_id: str
    status: Status
    detail: str = ""


def _looks_unchanged(client: httpx.Client, source: Source, previous: Version) -> bool:
    """Compare server metadata, to avoid downloading large PDFs again."""
    headers = request(client, "HEAD", source.url).headers
    return (
        previous.last_modified is not None
        and headers.get("last-modified") == previous.last_modified
        and headers.get("content-length") == str(previous.size_bytes)
    )


def _ingest_one(
    client: httpx.Client, store: BronzeStore, source: Source, now: Callable[[], datetime]
) -> Result:
    is_pdf = source.kind is not SourceKind.GEOVIEWER
    previous = store.latest(source.id)
    complete = (
        previous is not None
        and previous.url == source.url
        and store.has_document(previous)
        and (not is_pdf or store.pages_path(previous.sha256).exists())
    )
    if is_pdf and complete and previous and _looks_unchanged(client, source, previous):
        return Result(source.id, Status.UNCHANGED, "same server metadata")

    last_modified = None
    if is_pdf:
        response = request(client, "GET", source.url)
        content = response.content
        last_modified = response.headers.get("last-modified")
        if not content.startswith(b"%PDF-"):
            raise SourceError("response is not a PDF")
        pages = extract_pages(content)
    else:
        content = fetch_layer(client, source)

    extension = "pdf" if is_pdf else "json"
    sha256 = store.put_document(content, extension)
    if is_pdf:
        write_atomic(store.pages_path(sha256), pages)
    if previous and previous.sha256 == sha256 and previous.url == source.url:
        return Result(source.id, Status.UNCHANGED, "same content")
    store.append(
        Version(
            source_id=source.id,
            kind=source.kind.value,
            edition=source.edition,
            revision=source.revision,
            url=source.url,
            sha256=sha256,
            extension=extension,
            size_bytes=len(content),
            last_modified=last_modified,
            fetched_at=now(),
        )
    )
    return Result(source.id, Status.NEW, sha256[:12])


def ingest(
    client: httpx.Client,
    store: BronzeStore,
    sources: Iterable[Source],
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> list[Result]:
    """Ingest every source. One failure is reported and does not stop the others."""
    results = []
    for source in sources:
        try:
            result = _ingest_one(client, store, source, now)
        except SourceError as exc:
            result = Result(source.id, Status.FAILED, str(exc))
        level = logging.ERROR if result.status is Status.FAILED else logging.INFO
        log.log(level, "%s: %s (%s)", result.source_id, result.status.value, result.detail)
        results.append(result)
    return results
