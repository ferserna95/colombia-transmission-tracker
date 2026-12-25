"""The reviewed list of sources to ingest."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceKind(StrEnum):
    BULLETIN = "bulletin"
    CAPT = "capt"
    GEOVIEWER = "geoviewer"


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_-]+$")
    kind: SourceKind
    url: str = Field(pattern=r"^https://")
    edition: str | None = None
    revision: int = 1
    required_fields: tuple[str, ...] = ()


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: list[Source]

    @model_validator(mode="after")
    def _unique(self) -> Manifest:
        for name in ("id", "url"):
            values = [getattr(s, name) for s in self.sources]
            repeated = sorted({v for v in values if values.count(v) > 1})
            if repeated:
                raise ValueError(f"repeated source {name}: {repeated}")
        return self

    def of_kind(self, kinds: list[SourceKind] | None) -> list[Source]:
        return [s for s in self.sources if not kinds or s.kind in kinds]


def load_manifest(path: Path) -> Manifest:
    return Manifest.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
