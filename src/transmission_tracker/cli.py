"""Command line entry point."""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from pathlib import Path

from transmission_tracker.ingest.bronze import BronzeStore
from transmission_tracker.ingest.discover import find_new
from transmission_tracker.ingest.http import SourceError, make_client
from transmission_tracker.ingest.manifest import SourceKind, load_manifest
from transmission_tracker.ingest.publish import PublishError, VolumeRemote, publish
from transmission_tracker.ingest.run import Status, ingest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tracker")
    parser.add_argument("--manifest", type=Path, default=Path("config/sources.yaml"))
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("ingest", help="download new versions into Bronze")
    run.add_argument("--bronze", type=Path, default=Path("data/bronze"))
    run.add_argument("--kind", action="append", type=SourceKind, choices=list(SourceKind))
    find = commands.add_parser("discover", help="list documents missing from the manifest")
    find.add_argument("--fail-on-new", action="store_true")
    copy = commands.add_parser("publish", help="copy Bronze to a Unity Catalog volume")
    copy.add_argument("--bronze", type=Path, default=Path("data/bronze"))
    copy.add_argument("--volume", default="transmission.bronze.documents")
    copy.add_argument("--profile", required=True, help="Databricks CLI profile")
    copy.add_argument("--verify", action="store_true", help="read documents back, check hashes")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.command == "publish":
        try:
            remote = VolumeRemote(args.volume, args.profile)
            print(publish(BronzeStore(args.bronze), remote, verify=args.verify))
        except PublishError as exc:
            print(f"publish failed: {exc}")
            return 1
        return 0

    manifest = load_manifest(args.manifest)

    with make_client() as client:
        if args.command == "ingest":
            results = ingest(client, BronzeStore(args.bronze), manifest.of_kind(args.kind))
            counts = Counter(result.status for result in results)
            print(", ".join(f"{status.value}={counts[status]}" for status in Status))
            return 1 if counts[Status.FAILED] else 0
        try:
            new = find_new(client, manifest)
        except SourceError as exc:
            print(f"discovery failed: {exc}")
            return 1
        print("\n".join(new) if new else "manifest is up to date")
        return 1 if new and args.fail_on_new else 0


if __name__ == "__main__":
    raise SystemExit(main())
