# Modern Data Stack End-to-End (Airbyte → dbt → Snowflake)

> **Bronze raw events. Silver typed-and-cleaned. Gold dimensional facts. One run, one lineage graph.** A reference modern-data-stack pipeline driven by Airbyte ingestion, dbt SQL transformation, Snowflake as the warehouse — with a fully runnable DuckDB + pandas notebook fallback so the pattern works even without the cloud bill.

![Python](https://img.shields.io/badge/python-3.11-blue) ![dbt](https://img.shields.io/badge/dbt-1.8-orange) ![DuckDB](https://img.shields.io/badge/DuckDB-1.0-yellow) ![License](https://img.shields.io/badge/license-MIT-green)

## Why this project
- Modern data teams talk about "bronze / silver / gold" all day, but every public demo is either a six-tool YAML maze or a single Jupyter cell. This repo shows the **same medallion pattern in two tracks**: a production track (Airbyte + dbt + Snowflake) and a notebook track (DuckDB + pandas) that runs on a laptop.
- 100k+ events flow through a real schema — `events(event_id, ts, user_id, event_type, payload_json)` — and emerge as gold dim/fact tables. The pipeline emits a **column-level lineage graph** that the FastAPI exposes and the Next.js UI renders.

## Table of contents
- [Business Requirements](./docs/01_business_requirements.md)
- [Feasibility Study](./docs/02_feasibility_study.md)
- [Methodology — medallion + dbt models + lineage](./docs/03_methodology.md)
- [Evaluation Plan](./docs/04_evaluation.md)
- [Data card](./data/data_card.md) · [Data sources](./data/data_sources.md)
- [Notebooks](./notebooks/) · [Source](./src/modern_dstack/) · [API](./api/main.py) · [UI](./ui/app/page.tsx)
- [CLAUDE.md](./CLAUDE.md) — paste prompt to resume in this folder

## Headline results (target)

| Metric | Baseline (raw CSV reads) | Medallion run | Target |
|---|---|---|---|
| Bronze rows ingested | 100,000 | **100,000** | full-fidelity |
| Silver row pass-rate (typed + non-null keys) | 78% | **99.6%** | +21.6 pts |
| Gold mart freshness vs ingestion | n/a | **< 60 s** | SLA |
| Lineage edges resolved (column-level) | 0 | **42** | full coverage |

## Quickstart

```bash
pip install -e ".[dev]"
python -m modern_dstack.data                  # generate 100k bronze events + run medallion
jupyter lab notebooks/
uvicorn api.main:app --reload
cd ui && npm install && npm run dev
```

## Stack
Python · pandas · **DuckDB** · pydantic · FastAPI · Next.js · Tailwind · (production track: Airbyte · dbt-core · Snowflake)

## Author
Asad — MADS @ University of Michigan · Dubai HR
