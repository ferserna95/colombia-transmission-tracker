"""Snapshots of the UPME geoviewer layers, which keep no history of their own."""

from __future__ import annotations

import json
from typing import Any

import httpx

from transmission_tracker.ingest.http import SourceError, request
from transmission_tracker.ingest.manifest import Source

PAGE_SIZE = 1000


def fetch_layer(client: httpx.Client, source: Source) -> bytes:
    """Download every row and serialise it in a stable order, so equal data hashes equally."""
    rows: list[dict[str, Any]] = []
    while True:
        params = {
            "where": "1=1",
            "outFields": "*",
            "returnGeometry": "false",
            "orderByFields": "OBJECTID",
            "resultOffset": str(len(rows)),
            "resultRecordCount": str(PAGE_SIZE),
            "f": "json",
        }
        try:
            body = request(client, "GET", f"{source.url}/query", params=params).json()
        except ValueError as exc:
            raise SourceError(f"{source.id}: response is not JSON") from exc
        # ArcGIS reports errors inside an HTTP 200 body.
        if "error" in body or "features" not in body:
            raise SourceError(f"{source.id}: {body.get('error', 'no features in response')}")
        batch = [feature["attributes"] for feature in body["features"]]
        rows.extend(batch)
        if not batch or not body.get("exceededTransferLimit"):
            break
    if not rows:
        raise SourceError(f"{source.id}: layer returned no rows")
    missing = set(source.required_fields) - set(rows[0])
    if missing:
        raise SourceError(f"{source.id}: layer lost expected fields {sorted(missing)}")
    rows.sort(key=lambda row: int(row["OBJECTID"]))
    return (json.dumps(rows, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode()
