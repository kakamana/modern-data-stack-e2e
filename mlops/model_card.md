# Data-Product Card — Modern Data Stack E2E

> This is a **data-product card**, not a model card. The artifact is a medallion data pipeline (bronze → silver → gold) plus a lineage manifest, served by FastAPI.

## Intended use
Reference implementation of the medallion architecture in two parallel tracks: production (Airbyte / dbt / Snowflake) and notebook fallback (DuckDB / pandas). Use as a teaching artifact, a starter template, or as the data-quality scaffold around an ML project.

## Inputs
- 100,000 synthetic events `(event_id, ts, user_id, event_type, payload_json)` from `src/modern_dstack/data.py`. Production swap-in: any Airbyte source emitting the same shape.

## Outputs
- `bronze_events.parquet` — append-only raw
- `silver_events.parquet` — typed, deduped, payload parsed
- `gold_dim_user.parquet`, `gold_fact_events_daily.parquet`, `gold_fact_funnel.parquet`
- `lineage.json` (column-level)
- `run_metrics.json`

## Quality gates (held to in CI)
| Gate | Target |
|------|--------|
| Bronze rows | ≥ 100,000 |
| Silver pass-rate | ≥ 99% |
| Dedup ratio | ≤ 1% |
| Quarantine ratio | ≤ 0.5% |
| Freshness | ≤ 60s |

## Limitations
- Synthetic data; no real schema-drift unless injected.
- Lineage map is hand-curated in the notebook track; the production track derives it from `manifest.json`.

## Ethical considerations
- No PII in any layer.
- Quality gates are mandatory before publishing gold to BI users.

## Ownership
- On-call: Asad
- Runbook: `mlops/runbook.md` (TBD)
