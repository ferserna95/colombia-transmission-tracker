from __future__ import annotations

import hashlib
from datetime import UTC, datetime

import pytest

from transmission_tracker.ingest.bronze import BronzeStore, Version, write_atomic
from transmission_tracker.ingest.publish import PublishError, Summary, publish


class FakeRemote:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.writes: list[str] = []

    def sizes(self, folder: str) -> dict[str, int]:
        return {
            path.split("/")[1]: len(content)
            for path, content in self.files.items()
            if path.startswith(f"{folder}/")
        }

    def read(self, path: str) -> bytes | None:
        return self.files.get(path)

    def write(self, path: str, content: bytes) -> None:
        self.files[path] = content
        self.writes.append(path)


def add(store: BronzeStore, content: bytes) -> str:
    sha = store.put_document(content, "pdf")
    write_atomic(store.pages_path(sha), b"{}\n")
    store.append(
        Version(
            source_id="a",
            kind="capt",
            edition=None,
            revision=1,
            url="https://example.test/a.pdf",
            sha256=sha,
            extension="pdf",
            size_bytes=len(content),
            last_modified=None,
            fetched_at=datetime.now(UTC),
        )
    )
    return sha


def test_publish_is_idempotent_and_writes_the_index_last(tmp_path):
    store, remote = BronzeStore(tmp_path), FakeRemote()
    add(store, b"one")
    assert publish(store, remote, verify=True) == Summary(uploaded=2, skipped=0, verified=1)
    assert remote.writes[-1] == "index.jsonl"

    remote.writes.clear()
    assert publish(store, remote) == Summary(uploaded=0, skipped=2, verified=0)
    assert remote.writes == []

    add(store, b"two")
    assert publish(store, remote).uploaded == 2


def test_publish_never_drops_remote_history(tmp_path):
    remote = FakeRemote()
    first, second = BronzeStore(tmp_path / "1"), BronzeStore(tmp_path / "2")
    add(first, b"one")
    publish(first, remote)
    add(second, b"other")
    remote.writes.clear()
    with pytest.raises(PublishError, match="refusing"):
        publish(second, remote)
    assert remote.writes == []


def test_verify_detects_corruption_of_equal_size(tmp_path):
    store, remote = BronzeStore(tmp_path), FakeRemote()
    sha = add(store, b"one")
    remote.files[f"documents/{sha}.pdf"] = b"eno"
    assert hashlib.sha256(b"eno").hexdigest() != sha
    with pytest.raises(PublishError, match="intact"):
        publish(store, remote, verify=True)
    assert "index.jsonl" not in remote.files


def test_publish_stops_when_a_local_file_is_missing(tmp_path):
    store, remote = BronzeStore(tmp_path), FakeRemote()
    store.pages_path(add(store, b"one")).unlink()
    with pytest.raises(PublishError, match="not on disk"):
        publish(store, remote)
    assert remote.writes == []
