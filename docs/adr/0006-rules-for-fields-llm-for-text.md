# 0006. Rules for structured fields, LLM for text

Status: accepted, 2026-12-24

## Context

Bulletin cards have a text layer and a stable layout. A position-based parser read all three dates on 61 of 61 cards. Narratives and CAPT minutes are free text.

## Decision

Parse card fields with rules. Use an LLM for delay causes, events in narratives and CAPT minutes. Also run the LLM on card fields, but only as an evaluation against a hand-verified sample.

## Consequences

- Card data is reproducible and uses no quota.
- A layout change breaks the parser, so its contract must fail visibly.
- The LLM is used where it adds value, and the comparison shows it.
