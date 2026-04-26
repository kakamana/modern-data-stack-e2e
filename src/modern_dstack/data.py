"""Bronze event generator + medallion runner (notebook-fallback track).

Generates ≥ 100,000 synthetic events:
    event_id, ts, user_id, event_type, payload_json

Then runs:
    bronze -> silver (typed, deduped, payload-parsed) via DuckDB
    silver -> gold (dim_user, fact_events_daily, fact_funnel) via DuckDB

Outputs (under data/processed/):
    bronze_events.parquet
    silver_events.parquet
    gold_dim_user.parquet
    gold_fact_events_daily.parquet
    gold_fact_funnel.parquet
    lineage.json
    run_metrics.json
"""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW = DATA_DIR / "raw"
PROCESSED = DATA_DIR / "processed"

EVENT_TYPES = ["view", "click", "add_to_cart", "purchase", "error"]
EVENT_TYPE_P = [0.60, 0.25, 0.08, 0.05, 0.02]
COUNTRIES = ["AE", "SA", "EG", "IN", "PK", "GB", "US", "DE", "FR", "JP"]
DEVICES = ["mobile", "desktop", "tablet"]
DEVICE_P = [0.65, 0.30, 0.05]


def generate_bronze(n_rows: int = 100_000, n_users: int = 10_000, seed: int = 42) -> pd.DataFrame:
    """Generate a deterministic bronze event log."""
    rng = np.random.default_rng(seed)
    base_ts = datetime(2025, 1, 1, tzinfo=timezone.utc)

    # base data
    ts_offsets = rng.integers(0, 60 * 60 * 24 * 30, size=n_rows)  # 30 days
    timestamps = [base_ts + timedelta(seconds=int(s)) for s in ts_offsets]
    user_ids = rng.integers(0, n_users, size=n_rows).astype("float64")  # float to allow NaN
    event_types = rng.choice(EVENT_TYPES, size=n_rows, p=EVENT_TYPE_P)
    devices = rng.choice(DEVICES, size=n_rows, p=DEVICE_P)
    countries = rng.choice(COUNTRIES, size=n_rows)
    amounts = np.round(rng.gamma(2.0, 25.0, size=n_rows), 2)

    payloads = [
        json.dumps({"device": d, "country": c, "amount": float(a)})
        for d, c, a in zip(devices, countries, amounts)
    ]
    event_ids = [str(uuid.UUID(int=int(rng.integers(0, 2**128)))) for _ in range(n_rows)]

    df = pd.DataFrame(
        {
            "event_id": event_ids,
            "ts": timestamps,
            "user_id": user_ids,
            "event_type": event_types,
            "payload_json": payloads,
        }
    )

    # Inject ~1% intentional duplicates (same event_id repeated within 5 min)
    n_dupes = max(1, int(0.01 * n_rows))
    dupe_idx = rng.choice(n_rows, size=n_dupes, replace=False)
    dupes = df.iloc[dupe_idx].copy()
    dupes["ts"] = dupes["ts"] + pd.Timedelta(minutes=5)
    df = pd.concat([df, dupes], ignore_index=True)

    # Inject ~0.07% NULL user_ids to exercise quarantine path
    n_nulls = max(1, int(0.0007 * n_rows))
    null_idx = rng.choice(len(df), size=n_nulls, replace=False)
    df.loc[null_idx, "user_id"] = np.nan

    return df


def write_bronze(df: pd.DataFrame) -> Path:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = PROCESSED / "bronze_events.parquet"
    df.to_parquet(out, index=False)
    return out


def run_pipeline(seed: int = 42, n_rows: int = 100_000) -> dict:
    """Generate bronze, build silver + gold via DuckDB, emit lineage + metrics."""
    from .features import build_silver, build_gold, extract_lineage

    t0 = time.time()
    bronze = generate_bronze(n_rows=n_rows, seed=seed)
    write_bronze(bronze)

    silver, silver_metrics = build_silver(bronze)
    silver.to_parquet(PROCESSED / "silver_events.parquet", index=False)

    gold, gold_metrics = build_gold(silver)
    gold["dim_user"].to_parquet(PROCESSED / "gold_dim_user.parquet", index=False)
    gold["fact_events_daily"].to_parquet(
        PROCESSED / "gold_fact_events_daily.parquet", index=False
    )
    gold["fact_funnel"].to_parquet(PROCESSED / "gold_fact_funnel.parquet", index=False)

    lineage = extract_lineage()
    (PROCESSED / "lineage.json").write_text(json.dumps(lineage, indent=2))

    elapsed = time.time() - t0
    metrics = {
        "run_id": str(uuid.uuid4()),
        "seed": seed,
        "bronze_rows": int(len(bronze)),
        "silver_rows": int(silver_metrics["silver_rows"]),
        "dedup_dropped": int(silver_metrics["dedup_dropped"]),
        "quarantined": int(silver_metrics["quarantined"]),
        "gold_rows": int(
            gold_metrics["dim_user_rows"]
            + gold_metrics["fact_events_daily_rows"]
            + gold_metrics["fact_funnel_rows"]
        ),
        "freshness_sec": round(elapsed, 3),
        "pass_rate": round(
            silver_metrics["silver_rows"] / max(len(bronze) - silver_metrics["quarantined"], 1),
            4,
        ),
    }
    (PROCESSED / "run_metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    m = run_pipeline()
    print(
        f"bronze {m['bronze_rows']:,} -> silver {m['silver_rows']:,} "
        f"(dropped {m['dedup_dropped']:,}, quarantined {m['quarantined']:,}) "
        f"-> gold {m['gold_rows']:,} in {m['freshness_sec']}s; "
        f"pass_rate={m['pass_rate']}"
    )
