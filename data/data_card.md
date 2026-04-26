# Data Card — #51 Modern Data Stack E2E

## Dataset composition

| Layer | Source | Rows × cols | Purpose |
|-------|--------|-------------|---------|
| Bronze | Python event simulator | 100,000 × 5 | Raw append-only event log |
| Silver | DuckDB transform of bronze | ~99,600 × 8 | Typed, deduped, payload-parsed |
| Gold dim_user | DuckDB aggregate of silver | 10,000 × 4 | One row per user |
| Gold fact_events_daily | DuckDB aggregate of silver | ~150,000 × 4 | User × day × event-type counts |
| Gold fact_funnel | DuckDB aggregate of silver | 10,000 × 6 | One row per user funnel state |

## Bronze schema

| column | type | nullable | notes |
|--------|------|----------|-------|
| `event_id` | string | no | uuid4 |
| `ts` | datetime | no | UTC, second precision |
| `user_id` | int | yes (~0.07%) | nullable on purpose to test silver gate |
| `event_type` | string | no | view / click / add_to_cart / purchase / error |
| `payload_json` | string | no | JSON: `{device, country, amount}` |

## Known biases / quirks
- Event-type mix is fixed (view 60%, click 25%, add_to_cart 8%, purchase 5%, error 2%) — change in `data.py`.
- 1% of `event_id`s intentionally duplicated within a 5-minute window so silver dedup logic is exercised.
- 0.07% of rows have NULL `user_id` so the quarantine path is exercised.

## PII
None. All fields are synthetic. `user_id` is an integer in `[0, 10_000)`; `payload.country` is a 2-letter ISO code drawn from a fixed set.

## Splits
Not applicable — this is a data-product, not a model. Two seeds (42, 43) are used for reproducibility checks.

## Reproducing
```bash
python -m modern_dstack.data
```
Outputs:
- `data/processed/bronze_events.parquet`
- `data/processed/silver_events.parquet`
- `data/processed/gold_dim_user.parquet`
- `data/processed/gold_fact_events_daily.parquet`
- `data/processed/gold_fact_funnel.parquet`
- `data/processed/lineage.json`
- `data/processed/run_metrics.json`

## Licensing
- Synthetic data — MIT (this repo).
