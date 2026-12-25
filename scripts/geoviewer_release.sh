#!/usr/bin/env bash
# Keep geoviewer snapshots in a GitHub release: durable, free, and no bot commits.
# Usage: geoviewer_release.sh restore|publish <bronze-dir>
set -euo pipefail

tag="geoviewer-snapshots"
action="$1"
bronze="$2"
mkdir -p "$bronze/documents"

# A failed listing aborts here. Treating it as "no release" would overwrite the history.
tags="$(gh release list --limit 100 --json tagName --jq '.[].tagName')"
exists=false
if grep -qx "$tag" <<<"$tags"; then exists=true; fi

case "$action" in
  restore)
    if ! $exists; then
      echo "no snapshots yet"
      exit 0
    fi
    gh release download "$tag" --dir "$bronze/documents" --clobber
    mv "$bronze/documents/index.jsonl" "$bronze/index.jsonl"
    ;;
  publish)
    if ! $exists; then
      gh release create "$tag" --title "Geoviewer snapshots" --latest=false \
        --notes "Weekly copies of the public UPME geoviewer layers. Source: UPME."
    fi
    # The index goes last, so it never points to a file that is not uploaded.
    gh release upload "$tag" "$bronze"/documents/*.json --clobber
    gh release upload "$tag" "$bronze/index.jsonl" --clobber
    ;;
  *)
    echo "unknown action: $action" >&2
    exit 2
    ;;
esac
