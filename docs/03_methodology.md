# Methodology — Modern Data Stack E2E

The project ships **two parallel tracks** that produce identical bronze/silver/gold contracts.

| Layer | Production track | Notebook fallback (default for this repo) |
|-------|------------------|--------------------------------------------|
| Source | Airbyte connector (Postgres / Stripe / Segment) | `src/modern_dstack/data.py` Python event simulator |
| Bronze (raw) | `RAW.EVENTS` table in Snowflake | `data/processed/bronze_events.parquet` |
| Silver (typed + cleaned) | dbt staging models in Snowflake | DuckDB SQL views over the bronze parquet |
| Gold (dimensional facts) | dbt mart models in Snowflake | DuckDB SQL tables persisted to parquet |
| Orchestration | Airbyte schedule + dbt Cloud | `python -m modern_dstack.data` |
| Lineage | dbt `manifest.json` | JSON of identical shape, emitted by `extract_lineage()` |

The notebook fallback is the **runnable demo of the same pattern**. The production track is documented but not executed in CI.

---

## 1. Bronze — append-only raw events

Schema (immutable):

| column | type | source |
|--------|------|--------|
| `event_id` | string (uuid4) | generator |
| `ts` | datetime UTC | generator |
| `user_id` | int [0, 10_000) | generator |
| `event_type` | enum {view, click, add_to_cart, purchase, error} | generator |
| `payload_json` | string | generator |

Bronze rule: **never modify; only append**. Idempotent re-runs append duplicates that silver is responsible for resolving.

## 2. Silver — type, parse, dedup, quarantine

DuckDB SQL transformation, expressed once in `src/modern_dstack/features.py::build_silver`:

```sql
-- 1. Cast to typed columns
-- 2. Parse payload_json into payload_device, payload_country, payload_amount
-- 3. Drop rows with NULL user_id (push to quarantine)
-- 4. Deduplicate on event_id, keeping the earliest ts
```

Quality gates emitted as JSON:

$$ \text{pass\_rate} = \frac{\text{silver\_rows}}{\text{bronze\_rows} - \text{quarantined}} $$

Target: pass_rate ≥ 0.99.

## 3. Gold — dimensional facts

Two facts and one dim:

- `dim_user(user_id, first_seen_ts, last_seen_ts, total_events)`
- `fact_events_daily(user_id, day, event_type, n)` — narrow long format for BI tools
- `fact_funnel(user_id, has_view, has_click, has_add_to_cart, has_purchase, conversion_step)` — wide one-row-per-user funnel

Gold is **deterministic** from silver: same silver in → same gold out.

## 4. Lineage — column-level

`extract_lineage()` walks the SQL strings used to build silver and gold and emits:

```json
{
  "table_lineage": [
    {"from": "bronze_events", "to": "silver_events"},
    {"from": "silver_events", "to": "gold_dim_user"},
    {"from": "silver_events", "to": "gold_fact_events_daily"},
    {"from": "silver_events", "to": "gold_fact_funnel"}
  ],
  "column_lineage": [
    {"from": "bronze_events.event_id", "to": "silver_events.event_id"},
    {"from": "silver_events.user_id",  "to": "gold_dim_user.user_id"},
    ...
  ]
}
```

This shape is intentionally a subset of dbt's `manifest.json` so the production track can replace the file in place.

## 5. Run-metrics contract

Every pipeline run writes `data/processed/run_metrics.json`:

```json
{"run_id": "...", "bronze_rows": 100000, "silver_rows": 99623, "gold_rows": 23741,
 "dedup_dropped": 312, "quarantined": 65, "freshness_sec": 12.4}
```

The FastAPI `/ingest` and `/lineage` endpoints are thin wrappers over these JSON files.

## 6. Why DuckDB for the fallback

- Same SQL dialect as Snowflake for ~95% of the queries used here.
- Zero infra; reads parquet directly.
- Sub-second on 100k rows.
- Lets the notebooks demonstrate the *transformation logic* without a warehouse.

## 7. Production-track notes

- Airbyte: configure a Postgres source emitting the same five columns; sync interval 5 min.
- dbt: `models/staging/stg_events.sql` mirrors `build_silver()`; `models/marts/dim_user.sql`, `models/marts/fact_events_daily.sql`, `models/marts/fact_funnel.sql` mirror gold.
- dbt tests: `unique` on `event_id`, `not_null` on `user_id`, `accepted_values` on `event_type`.
- Snowflake: `XS` warehouse + `auto_suspend=60`; daily storage cost negligible at 100k rows.

## 8. References
- Bauplan, *The Lakehouse Architecture*, 2023.
- Kimball & Ross, *The Data Warehouse Toolkit*, 3rd ed.
- dbt docs, *Manifest schema* — https://docs.getdbt.com/reference/artifacts/manifest-json
- Airbyte docs, *Connector specification reference*.
- DuckDB docs, *SQL on Parquet*.
