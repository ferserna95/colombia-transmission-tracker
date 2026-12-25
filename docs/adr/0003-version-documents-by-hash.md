# 0003. Version documents by hash

Status: accepted, 2026-12-24

## Context

UPME re-issues bulletins under new names (v3, v4) and could replace a file at the same URL. File names follow no pattern.

## Decision

- Store each file once, named by its SHA-256.
- Append a line to `index.jsonl` only when a source's content changes.
- List sources in a reviewed manifest, with `edition` (quarter) and `revision` (re-issue) as separate fields.
- Skip the download when `Last-Modified` and size match the last version.
- Fail visibly if a file is not a PDF, or a layer is empty or loses a required field.

## Consequences

- Rerunning adds nothing when nothing changed.
- A file replaced with the same date and size would be missed. This is accepted to avoid downloading about 270 MB on every run.
- New documents need a manual manifest entry. `tracker discover` reports them.
