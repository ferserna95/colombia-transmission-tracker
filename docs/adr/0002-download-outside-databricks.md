# 0002. Download outside Databricks

Status: accepted, 2026-12-24

## Context

Databricks Free Edition restricts outbound internet access, so it may not reach the UPME servers. The PDFs are 10-50 MB each.

## Decision

Download with plain Python, scheduled by Airflow. Bronze is a local folder that can be copied to a Unity Catalog volume. The download code does not depend on Airflow or Databricks.

## Consequences

- The same code runs from the CLI, Airflow, GitHub Actions and tests.
- Copying to the volume is a separate step and is **not built yet**.
