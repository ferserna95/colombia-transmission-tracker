"""Content-addressed file store with an append-only version index.

<root>/index.jsonl            one line per new version of a source
<root>/documents/<sha>.<ext>  original bytes
<root>/pages/<sha>.jsonl      text per page (PDFs only)
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Version(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    kind: str
    edition: str | None
    revision: int
    url: str
    sha256: str
    extension: str
    size_bytes: int
    last_modified: str | None
    fetched_at: datetime


def write_atomic(path: Path, content: bytes) -> None:
    """Write through a temporary file, so a crash never leaves a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class BronzeStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.index_path = root / "index.jsonl"

    def versions(self) -> list[Version]:
        if not self.index_path.exists():
            return []
        lines = self.index_path.read_text(encoding="utf-8").splitlines()
        return [Version.model_validate_json(line) for line in lines if line.strip()]

    def latest(self, source_id: str) -> Version | None:
        return next((v for v in reversed(self.versions()) if v.source_id == source_id), None)

    def document_path(self, sha256: str, extension: str) -> Path:
        return self.root / "documents" / f"{sha256}.{extension}"

    def pages_path(self, sha256: str) -> Path:
        return self.root / "pages" / f"{sha256}.jsonl"

    def has_document(self, version: Version) -> bool:
        path = self.document_path(version.sha256, version.extension)
        return path.exists() and path.stat().st_size == version.size_bytes

    def put_document(self, content: bytes, extension: str) -> str:
        sha256 = hashlib.sha256(content).hexdigest()
        path = self.document_path(sha256, extension)
        if not path.exists() or path.stat().st_size != len(content):
            write_atomic(path, content)
        return sha256

    def append(self, version: Version) -> None:
        """Record a version. Call last, once its files are on disk."""
        self.root.mkdir(parents=True, exist_ok=True)
        with self.index_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(version.model_dump_json() + "\n")
