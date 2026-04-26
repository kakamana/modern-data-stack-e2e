# Feasibility Study — Modern Data Stack E2E

## 1. Data feasibility
- **Source:** Python event simulator (`src/modern_dstack/data.py`) generating 100,000 events with a known mix of event types (`view`, `click`, `add_to_cart`, `purchase`, `error`).
- **Schema:** `event_id` (uuid), `ts` (UTC second-precision), `user_id` (10k unique), `event_type` (categorical), `payload_json` (string holding nested JSON).
- **Why simulated:** the entire portfolio's data contract is reproducible from one `python -m modern_dstack.data` call — no Kaggle download, no auth.
- **Production swap-in:** any Airbyte source (Postgres, Stripe, Segment) emitting the same event shape can replace the simulator with zero downstream code changes.

## 2. Technical feasibility
- **Notebook track (default):**
  - Bronze: `pandas.to_parquet` of raw event frame.
  - Silver: DuckDB SQL — type-cast `ts`, parse `payload_json` keys, dedup on `event_id`, drop rows with null `user_id`.
  - Gold: DuckDB SQL — `dim_user` (one row per user), `fact_events_daily` (user × day × event-type counts), `fact_funnel` (view → click → add_to_cart → purchase per user).
- **Production track:**
  - Bronze: Airbyte connector → Snowflake `RAW.EVENTS`.
  - Silver: dbt staging models with `{{ ref(...) }}` + tests (`unique`, `not_null`, `accepted_values`).
  - Gold: dbt mart models on top of staging.
  - Lineage: dbt's `manifest.json` provides table + column lineage; we mirror that JSON shape in the notebook track.
- **Compute:** notebook track runs in <30 seconds on a laptop CPU.

## 3. Economic feasibility
| Line item | Notebook track | Production track |
|-----------|----------------|------------------|
| Compute | $0 | ~$50/mo (small Snowflake warehouse) |
| Ingestion | $0 | Airbyte OSS self-host or $30/mo cloud |
| Storage | $0 | ~$5/mo for 100k events |
| **Total** | **~$0 / mo** | **~$85 / mo** |

## 4. Operational feasibility
- **Reruns:** deterministic under fixed seed → CI can assert exact bronze/silver row counts.
- **Monitoring:** `data/processed/run_metrics.json` — row counts, dedup ratio, freshness, schema-drift count — re-emitted on every run.
- **Alerting:** notebook track surfaces metrics through the API; production track wires the same JSON into Snowflake `INFORMATION_SCHEMA` queries + dbt `--store-failures` + Airbyte connection alerts.

## 5. Ethical / legal feasibility
- All data is synthetic; no PII; no real identifiers.
- `event_id` is uuid4; `user_id` is integer in `[0, 10_000)`.
- Payload JSON contains only synthetic keys (`device`, `country`, `amount`).

## 6. Recommendation
**Go.** The two-track design is the project's whole point: the notebook track keeps reproducibility cheap; the production track shows the real-world tooling. Both tracks share a JSON lineage shape so everything is portable.
