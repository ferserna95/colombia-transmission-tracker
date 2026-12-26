"""Copy the local Bronze store to a Unity Catalog volume."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from io import BytesIO
from typing import Protocol

from transmission_tracker.ingest.bronze import BronzeStore


class PublishError(RuntimeError):
    """The copy would lose data or did not arrive intact."""


class Remote(Protocol):
    def sizes(self, folder: str) -> dict[str, int]: ...
    def read(self, path: str) -> bytes | None: ...
    def write(self, path: str, content: bytes) -> None: ...


class VolumeRemote:
    """Files API access to a volume. Needs the `databricks` extra."""

    def __init__(self, volume: str, profile: str) -> None:
        from databricks.sdk import WorkspaceClient

        self.files = WorkspaceClient(profile=profile).files
        self.root = "/Volumes/" + volume.replace(".", "/")

    def sizes(self, folder: str) -> dict[str, int]:
        from databricks.sdk.errors import NotFound

        try:
            entries = list(self.files.list_directory_contents(f"{self.root}/{folder}"))
        except NotFound:
            return {}
        return {str(e.name): int(e.file_size or 0) for e in entries if not e.is_directory}

    def read(self, path: str) -> bytes | None:
        from databricks.sdk.errors import NotFound

        try:
            contents = self.files.download(f"{self.root}/{path}").contents
        except NotFound:
            return None
        if contents is None:
            raise PublishError(f"{path}: empty download response")
        with contents:
            return bytes(contents.read())

    def write(self, path: str, content: bytes) -> None:
        self.files.upload(f"{self.root}/{path}", BytesIO(content), overwrite=True)


@dataclass(frozen=True)
class Summary:
    uploaded: int
    skipped: int
    verified: int


def publish(store: BronzeStore, remote: Remote, *, verify: bool = False) -> Summary:
    """Upload what is missing. With verify, read every document back and check its hash."""
    versions = store.versions()
    if not versions:
        raise PublishError("the local Bronze store is empty")
    index = store.index_path.read_bytes()
    remote_index = remote.read("index.jsonl")
    if remote_index and not index.startswith(remote_index):
        raise PublishError("the volume has versions this store lacks; refusing to overwrite them")

    documents = {f"{v.sha256}.{v.extension}": v.sha256 for v in versions}
    paths = [store.root / "documents" / name for name in sorted(documents)]
    paths += [store.pages_path(v.sha256) for v in versions if v.extension == "pdf"]
    missing = [p.name for p in paths if not p.exists()]
    if missing:
        raise PublishError(f"files in the index are not on disk: {missing}")

    present = {folder: remote.sizes(folder) for folder in ("documents", "pages")}
    uploaded = skipped = 0
    for path in paths:
        folder = path.parent.name
        if present[folder].get(path.name) == path.stat().st_size:
            skipped += 1
            continue
        remote.write(f"{folder}/{path.name}", path.read_bytes())
        uploaded += 1

    verified = 0
    if verify:
        for name, sha256 in documents.items():
            content = remote.read(f"documents/{name}")
            if content is None or hashlib.sha256(content).hexdigest() != sha256:
                raise PublishError(f"documents/{name} did not arrive intact")
            verified += 1

    # The index goes last, so it never points to a file that is not uploaded.
    if remote_index != index:
        remote.write("index.jsonl", index)
    return Summary(uploaded, skipped, verified)
