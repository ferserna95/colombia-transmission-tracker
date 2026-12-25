# 0001. Zero-cost stack

Status: accepted, 2026-12-24

## Context

The project must cost nothing to run, and still use tools that are common in data engineering jobs.

## Decision

Use open-source tools locally (Airflow in Docker, dbt, MLflow) and free tiers for hosted parts (GitHub Actions, Databricks Free Edition, Gemini). Creating any resource that could be billed needs explicit approval first.

## Consequences

- Free tiers are small and change. Each one is checked when the phase that uses it starts.
- Airflow runs only while the laptop is on. Work that cannot be missed runs in GitHub Actions (see ADR 0010).
