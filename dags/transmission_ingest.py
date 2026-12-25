"""Weekly Bronze ingestion. The logic lives in the package; this file only schedules it."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task

MANIFEST = Path(os.environ.get("TRACKER_MANIFEST", "/opt/tracker/config/sources.yaml"))
BRONZE = Path(os.environ.get("TRACKER_BRONZE", "/opt/tracker/data/bronze"))


@dag(
    schedule="0 11 * * 1",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    # All tasks append to one index file, so they must not overlap.
    max_active_runs=1,
    max_active_tasks=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["bronze"],
)
def transmission_ingest() -> None:
    @task
    def ingest_kind(kind: str) -> dict[str, int]:
        from collections import Counter

        from transmission_tracker.ingest.bronze import BronzeStore
        from transmission_tracker.ingest.http import make_client
        from transmission_tracker.ingest.manifest import SourceKind, load_manifest
        from transmission_tracker.ingest.run import Status, ingest

        sources = load_manifest(MANIFEST).of_kind([SourceKind(kind)])
        with make_client() as client:
            results = ingest(client, BronzeStore(BRONZE), sources)
        failed = [f"{r.source_id}: {r.detail}" for r in results if r.status is Status.FAILED]
        if failed:
            raise RuntimeError("; ".join(failed))
        return dict(Counter(r.status.value for r in results))

    @task(retries=0)
    def check_for_new_documents() -> None:
        from transmission_tracker.ingest.discover import find_new
        from transmission_tracker.ingest.http import make_client
        from transmission_tracker.ingest.manifest import load_manifest

        with make_client() as client:
            new = find_new(client, load_manifest(MANIFEST))
        if new:
            raise RuntimeError(f"add these documents to the manifest: {new}")

    for kind in ("bulletin", "capt", "geoviewer"):
        ingest_kind.override(task_id=f"ingest_{kind}")(kind)
    check_for_new_documents()


transmission_ingest()
