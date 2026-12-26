# Colombia Transmission Tracker

Which transmission projects in Colombia are late, how far has each date moved from one report to the next, and why?

This project tracks the projects awarded through UPME public tenders, using UPME's quarterly bulletins and planning committee (CAPT) minutes. It does not cover every transmission work in the country.

> Independent analysis. Not an official publication of UPME or Superservicios.

**Status:** the Bronze layer works. Extraction, the dbt model, evaluation, the agent and the dashboard are not built yet.

## Run it

Requires Python 3.11 or later.

```bash
pip install -e ".[dev]"
tracker ingest      # about 275 MB on the first run, into data/bronze
tracker discover    # documents UPME published that the manifest lacks
pytest
```

Running `tracker ingest` again adds nothing unless a source changed.

To copy Bronze to a Databricks volume, create the volume, sign in with the Databricks CLI and run:

```bash
pip install -e ".[databricks]"
tracker publish --profile <your-profile> --volume <catalog>.<schema>.<volume> --verify
```

To run it on a schedule with Airflow, start Docker, run `docker compose up --build` and open <http://localhost:8080>.

## How it works

```mermaid
flowchart LR
  M[config/sources.yaml] --> I[tracker ingest]
  U[UPME PDFs] --> I
  G[UPME geoviewer API] --> I
  I --> D[(documents by SHA-256)]
  I --> P[(text per page)]
  I --> X[(version index)]
  D & P & X -->|tracker publish| V[(Unity Catalog volume)]
  A[Airflow, weekly] --> I
  H[GitHub Actions, weekly] -->|geoviewer only| I
```

## Decisions

| ADR | Decision |
|---|---|
| [0001](docs/adr/0001-zero-cost-stack.md) | Zero-cost stack |
| [0002](docs/adr/0002-download-outside-databricks.md) | Download outside Databricks |
| [0003](docs/adr/0003-version-documents-by-hash.md) | Version documents by hash |
| [0004](docs/adr/0004-scope.md) | Scope: UPME tender projects first |
| [0005](docs/adr/0005-delay-definitions.md) | Delay definitions and source errors |
| [0006](docs/adr/0006-rules-for-fields-llm-for-text.md) | Rules for fields, LLM for text |
| [0010](docs/adr/0010-geoviewer-snapshots.md) | Weekly geoviewer snapshots |

Numbers 0007-0009 and 0011 are reserved for later phases. See [data sources](docs/data-sources.md) for what each source contains and its known errors.

## Licence

MIT for the code. The data belong to their publishers: UPME, Superservicios and the Ministry of Mines and Energy.
