# 0005. Delay definitions and source errors

Status: accepted, 2026-12-24

## Context

The bulletin's "Días de Desfase" is the estimated date minus the current official date. It shrinks when the official date is moved. Superservicios uses current minus initial for STN projects. In three of 61 cards checked, the published value contradicts the card's own dates.

## Decision

Compute three measures with distinct names: `slip_vs_current_days`, `official_shift_days` and `total_delay_days` (estimated minus initial, the main one). Keep the published value next to the recomputed one and flag differences. Never correct a source silently.

## Consequences

- Our figures will differ from the bulletin's, so the definition must appear next to them.
- Flagged rows need a decision before they enter a headline figure.
