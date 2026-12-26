# 0002. Download outside Databricks

Status: accepted, 2026-12-24

## Context

Databricks Free Edition restricts outbound internet access, so it may not reach the UPME servers. The PDFs are 10-50 MB each.

## Decision

Download with plain Python, scheduled by Airflow. Bronze is a local folder that can be copied to a Unity Catalog volume. The download code does not depend on Airflow or Databricks.

## Consequences

- The same code runs from the CLI, Airflow, GitHub Actions and tests.
- `tracker publish` copies Bronze to the volume `transmission.bronze.documents`. It uploads only what is missing, writes the index last, and refuses to overwrite versions the local store lacks.
- The catalog had to be created with SQL. The Free Edition API rejects catalog creation because the workspace uses default storage.
- Publishing runs by hand, because the Airflow container has no Databricks credentials.
