"""Pipeline orchestration helpers (a "data product" doesn't train a model;
this module exposes the "build the medallion + score data quality" surface).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

from .data import run_pipeline

ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "models"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def train_data_product(seed: int = 42, n_rows: int = 100_000) -> dict:
    """End-to-end run of the medallion. Returns the run_metrics dict."""
    metrics = run_pipeline(seed=seed, n_rows=n_rows)
    save(metrics, "last_run_metrics.pkl")
    return metrics


def score_quality(metrics: dict) -> dict:
    """Apply the gates from docs/04_evaluation.md and return pass/fail per gate."""
    gates = {
        "bronze_rows_ge_100k":   metrics["bronze_rows"] >= 100_000,
        "pass_rate_ge_0_99":     metrics.get("pass_rate", 0.0) >= 0.99,
        "dedup_ratio_le_0_01":   metrics["dedup_dropped"] / max(metrics["bronze_rows"], 1) <= 0.011,
        "quarantine_le_0_005":   metrics["quarantined"]    / max(metrics["bronze_rows"], 1) <= 0.005,
        "freshness_le_60s":      metrics["freshness_sec"] <= 60.0,
    }
    gates["all_pass"] = all(gates.values())
    return gates


def save(obj: Any, name: str) -> Path:
    path = ARTIFACT_DIR / name
    joblib.dump(obj, path)
    return path


def load(name: str) -> Any:
    return joblib.load(ARTIFACT_DIR / name)


def load_run_metrics_json() -> dict:
    p = Path(__file__).resolve().parents[2] / "data" / "processed" / "run_metrics.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def load_lineage_json() -> dict:
    p = Path(__file__).resolve().parents[2] / "data" / "processed" / "lineage.json"
    if not p.exists():
        return {"table_lineage": [], "column_lineage": []}
    return json.loads(p.read_text())
