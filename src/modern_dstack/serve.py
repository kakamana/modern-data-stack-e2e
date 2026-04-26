"""Serve helpers used by the FastAPI."""
from __future__ import annotations

from functools import lru_cache

from . import data as data_mod
from . import models as models_mod


@lru_cache(maxsize=1)
def _last_run() -> dict:
    return models_mod.load_run_metrics_json()


def ingest_events(events: list[dict] | None = None, seed: int = 42, n_rows: int = 100_000) -> dict:
    """Re-run the medallion. `events` is accepted but currently re-generates a
    deterministic batch — the production-track Airbyte connector would persist
    the supplied batch to bronze first.
    """
    metrics = data_mod.run_pipeline(seed=seed, n_rows=n_rows)
    # invalidate cache
    _last_run.cache_clear()
    quality = models_mod.score_quality(metrics)
    return {
        "bronze_loaded": metrics["bronze_rows"],
        "silver_built":  metrics["silver_rows"],
        "gold_built":    metrics["gold_rows"],
        "run_id":        metrics["run_id"],
        "freshness_sec": metrics["freshness_sec"],
        "quality_gates": quality,
    }


def get_lineage() -> dict:
    return models_mod.load_lineage_json()


def get_run_metrics() -> dict:
    return _last_run() or models_mod.load_run_metrics_json()
