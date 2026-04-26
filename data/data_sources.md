# Data Sources — #51 Modern Data Stack E2E

## Primary
| # | Source | URL | Fields used | License |
|---|--------|-----|-------------|---------|
| 1 | Python event simulator (this repo) | `src/modern_dstack/data.py` | event_id, ts, user_id, event_type, payload_json | MIT |

## Secondary / reference
| Source | URL | Use |
|--------|-----|-----|
| dbt artifacts spec | https://docs.getdbt.com/reference/artifacts/manifest-json | Lineage JSON shape we mirror |
| Airbyte connector catalog | https://docs.airbyte.com/integrations | Documented production swap-in for the simulator |
| DuckDB docs | https://duckdb.org/docs | SQL reference for silver / gold transforms |
| Snowflake docs | https://docs.snowflake.com | Production-track target |

## Synthetic fallback
The simulator is the only source. Determinism: `numpy.random.default_rng(seed)` with default seed 42.

## How to download
No download needed. Run:
```bash
python -m modern_dstack.data
```

## Attribution
If you publish results using this pipeline, cite:
- The dbt Labs *Manifest schema* docs for the lineage shape.
