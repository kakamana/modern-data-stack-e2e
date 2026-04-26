"""FastAPI for Modern Data Stack E2E.

Endpoints:
    GET  /health
    POST /ingest           -> {bronze_loaded, silver_built, gold_built, run_id, ...}
    GET  /lineage          -> {table_lineage, column_lineage}
    GET  /metrics          -> last run_metrics.json
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Modern Data Stack E2E", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class IngestRequest(BaseModel):
    seed: int = Field(default=42, ge=0)
    n_rows: int = Field(default=100_000, ge=1_000, le=1_000_000)
    events: list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional batch of bronze events to append. Notebook track "
                    "regenerates a deterministic batch instead.",
    )


class IngestResponse(BaseModel):
    bronze_loaded: int
    silver_built:  int
    gold_built:    int
    run_id: str
    freshness_sec: float
    quality_gates: dict[str, bool]


class LineageResponse(BaseModel):
    table_lineage:  list[dict[str, str]]
    column_lineage: list[dict[str, str]]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
def ingest(req: IngestRequest) -> IngestResponse:
    try:
        from src.modern_dstack.serve import ingest_events  # noqa: WPS433
        result = ingest_events(events=req.events, seed=req.seed, n_rows=req.n_rows)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    return IngestResponse(**result)


@app.get("/lineage", response_model=LineageResponse)
def lineage() -> LineageResponse:
    try:
        from src.modern_dstack.serve import get_lineage  # noqa: WPS433
        return LineageResponse(**get_lineage())
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/metrics")
def metrics():
    try:
        from src.modern_dstack.serve import get_run_metrics  # noqa: WPS433
        return get_run_metrics()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
