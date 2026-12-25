# 0010. Weekly geoviewer snapshots

Status: accepted, 2026-12-24

## Context

The UPME geoviewer publishes project data without authentication, but only the current state. A week that is not saved is lost.

## Decision

A scheduled GitHub Actions workflow saves the three tender layers and keeps them as assets of a GitHub release. Bot commits are avoided so the history has a single author. PDFs are not republished.

## Consequences

- History starts when the workflow is first enabled on GitHub.
- GitHub disables schedules in public repositories after 60 days without activity, so they must be checked.
- Local and GitHub snapshots are separate stores until a later phase joins them.
