# Business Requirements — Modern Data Stack E2E

## 1. Problem Statement
Product, marketing, and finance teams ask the same questions of the same event stream and get four different answers. The cause is rarely the SQL — it is the absence of a contract between **raw events**, **typed silver tables**, and **curated gold marts**. This project ships that contract end-to-end: an event-style source flows through bronze (raw, append-only), silver (typed, cleaned, deduped), and gold (dimensional facts) — with column-level lineage that any downstream user can inspect.

## 2. Stakeholders
| Role | Interest | Success criterion |
|------|----------|-------------------|
| Analytics Engineer | Reliable inputs to dbt models | Silver pass-rate ≥ 99% |
| BI Analyst | Stable gold marts | < 60s freshness vs ingestion |
| Data PM | Lineage across tools | Column-level lineage exposed via API |
| Data Platform Lead | Cost + reproducibility | Notebook fallback runs on a laptop |

## 3. Business Objectives
1. Move 100k+ raw events through bronze → silver → gold with **zero row loss** unless flagged.
2. Provide **column-level lineage** consumable by BI / data-catalog tools.
3. Match the **Airbyte → dbt → Snowflake** production track to a **DuckDB + pandas** local track so the design is portable.
4. Surface **data-quality gates** (schema drift, null-rate, dedup ratio, freshness) as visible KPIs.

## 4. KPIs
| KPI | Definition | Target | Baseline |
|-----|-----------|--------|----------|
| Silver pass-rate | rows passing schema + key-non-null checks | ≥ 99% | 78% (raw CSV) |
| Gold freshness | seconds between bronze ingest and gold update | ≤ 60s | n/a |
| Lineage coverage | % of gold columns with documented source path | 100% | 0% |
| Pipeline reproducibility | run-to-run determinism on fixed seed | exact | partial |

## 5. Scope
**In scope:** event-style records (`event_id, ts, user_id, event_type, payload_json`); 100,000 synthetic rows; medallion layers; lineage extraction; FastAPI + Next.js surface.
**Out of scope:** real-time CDC, schema-registry integration, Snowflake-specific cost-tuning.

## 6. Constraints & Assumptions
- **No cloud bill** for the notebook track — DuckDB only.
- Lineage is **column-level**, not just table-level.
- Data generator is **deterministic** under a fixed seed.

## 7. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Silver dedup logic drops valid late-arriving events | Medium | Medium | Keep a quarantine table + emit a metric |
| `payload_json` schema drift breaks gold | High | High | Schema-on-read in silver + explicit unknown-key handling |
| Notebook track diverges from production track | Medium | High | Document the mapping in `docs/03_methodology.md` and re-run both tracks' tests in CI |
| Lineage map goes stale | Medium | Medium | Regenerate lineage as part of every pipeline run, never hand-maintained |

## 8. Timeline
- **Week 1** — Bronze generator + silver typing + dedup
- **Week 2** — Gold dimensional facts + lineage extractor
- **Week 3** — FastAPI `/ingest` + `/lineage` + Next.js dashboard
- **Week 4** — Production-track docs (Airbyte / dbt / Snowflake) + content
