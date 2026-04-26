# Evaluation Plan — Modern Data Stack E2E

## 1. Held-out evaluation
A "data product" is evaluated on contract conformance, not on a held-out test split. We run two end-to-end pipeline runs (seed=42 and seed=43) and compare metrics.

## 2. Primary scorecard

| Gate | Definition | Target |
|------|-----------|--------|
| Bronze rows | rows ingested per run | ≥ 100,000 |
| Silver pass-rate | (silver_rows) / (bronze_rows − quarantined) | ≥ 0.99 |
| Dedup ratio | dedup_dropped / bronze_rows | ≤ 0.01 |
| Quarantine ratio | quarantined / bronze_rows | ≤ 0.005 |
| Gold freshness | seconds between bronze write and gold write | ≤ 60s |
| Determinism | same seed → byte-identical run_metrics.json | exact |

## 3. Schema-drift simulation
- Inject `event_type="checkout"` (unknown enum) into 0.5% of bronze rows.
- Expect: silver quarantines them; gold remains correct; `unknown_event_type_count` metric > 0.

## 4. Reproducibility
- `pytest tests/test_smoke.py` runs the full bronze → silver → gold cycle on a 1,000-row sample and checks all gates above.

## 5. Lineage completeness
- Every gold column must trace back to ≥ 1 silver column, which must trace back to ≥ 1 bronze column.
- Test: `assert all(g["from"] in known_columns for g in lineage["column_lineage"])`.

## 6. Production-track parity
- Documented (not executed): the same gates apply in dbt via `dbt test` — `unique`, `not_null`, `accepted_values`, plus `dbt_utils.equal_rowcount` between silver and gold-base.
- Snowflake `INFORMATION_SCHEMA.QUERY_HISTORY` is the source of truth for freshness in production.

## 7. Deployment readiness checklist
- [ ] All scorecard gates pass on seed=42
- [ ] Lineage JSON written and loadable by FastAPI
- [ ] `run_metrics.json` fields stable across runs
- [ ] `mlops/model_card.md` (data-product card) populated
- [ ] UI renders pipeline status + lineage graph
