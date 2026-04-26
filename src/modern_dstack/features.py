"""Silver + gold transformations via DuckDB SQL.

This module is the notebook-track equivalent of dbt staging + mart models.
SQL strings are kept as module constants so `extract_lineage()` can parse them.
"""
from __future__ import annotations

from typing import Tuple

import duckdb
import pandas as pd

# ---------------------------------------------------------------------------
# SQL strings (used both for execution and lineage extraction)
# ---------------------------------------------------------------------------

SILVER_SQL = """
WITH typed AS (
    SELECT
        event_id,
        CAST(ts AS TIMESTAMP)              AS ts,
        CAST(user_id AS BIGINT)            AS user_id,
        event_type,
        payload_json,
        json_extract_string(payload_json, '$.device')  AS payload_device,
        json_extract_string(payload_json, '$.country') AS payload_country,
        CAST(json_extract(payload_json, '$.amount') AS DOUBLE) AS payload_amount
    FROM bronze_events
    WHERE user_id IS NOT NULL
),
deduped AS (
    SELECT *
    FROM (
        SELECT *,
               ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY ts ASC) AS rn
        FROM typed
    )
    WHERE rn = 1
)
SELECT event_id, ts, user_id, event_type,
       payload_device, payload_country, payload_amount, payload_json
FROM deduped
"""

GOLD_DIM_USER_SQL = """
SELECT
    user_id,
    MIN(ts) AS first_seen_ts,
    MAX(ts) AS last_seen_ts,
    COUNT(*) AS total_events
FROM silver_events
GROUP BY user_id
"""

GOLD_FACT_EVENTS_DAILY_SQL = """
SELECT
    user_id,
    CAST(ts AS DATE) AS day,
    event_type,
    COUNT(*) AS n
FROM silver_events
GROUP BY user_id, CAST(ts AS DATE), event_type
"""

GOLD_FACT_FUNNEL_SQL = """
WITH per_user AS (
    SELECT
        user_id,
        MAX(CASE WHEN event_type = 'view'         THEN 1 ELSE 0 END) AS has_view,
        MAX(CASE WHEN event_type = 'click'        THEN 1 ELSE 0 END) AS has_click,
        MAX(CASE WHEN event_type = 'add_to_cart'  THEN 1 ELSE 0 END) AS has_add_to_cart,
        MAX(CASE WHEN event_type = 'purchase'     THEN 1 ELSE 0 END) AS has_purchase
    FROM silver_events
    GROUP BY user_id
)
SELECT
    user_id, has_view, has_click, has_add_to_cart, has_purchase,
    CASE
        WHEN has_purchase = 1 THEN 'purchase'
        WHEN has_add_to_cart = 1 THEN 'add_to_cart'
        WHEN has_click = 1 THEN 'click'
        WHEN has_view = 1 THEN 'view'
        ELSE 'none'
    END AS conversion_step
FROM per_user
"""


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def build_silver(bronze: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """Run the silver transform; return (df, metrics)."""
    con = duckdb.connect(database=":memory:")
    con.register("bronze_events", bronze)
    silver = con.execute(SILVER_SQL).df()
    quarantined = int(bronze["user_id"].isna().sum())
    # bronze_after_quarantine - silver = duplicates dropped
    dedup_dropped = int((len(bronze) - quarantined) - len(silver))
    con.close()
    return silver, {
        "silver_rows": len(silver),
        "dedup_dropped": max(dedup_dropped, 0),
        "quarantined": quarantined,
    }


def build_gold(silver: pd.DataFrame) -> Tuple[dict, dict]:
    con = duckdb.connect(database=":memory:")
    con.register("silver_events", silver)
    dim_user = con.execute(GOLD_DIM_USER_SQL).df()
    fact_events_daily = con.execute(GOLD_FACT_EVENTS_DAILY_SQL).df()
    fact_funnel = con.execute(GOLD_FACT_FUNNEL_SQL).df()
    con.close()
    gold = {
        "dim_user": dim_user,
        "fact_events_daily": fact_events_daily,
        "fact_funnel": fact_funnel,
    }
    metrics = {
        "dim_user_rows": len(dim_user),
        "fact_events_daily_rows": len(fact_events_daily),
        "fact_funnel_rows": len(fact_funnel),
    }
    return gold, metrics


# ---------------------------------------------------------------------------
# Lineage extraction (column-level)
# ---------------------------------------------------------------------------

# Hand-curated column mapping. In a dbt project this comes from `manifest.json`;
# here we maintain the same JSON shape so the production track can drop in.
_COLUMN_LINEAGE = [
    # bronze -> silver
    ("bronze_events.event_id",      "silver_events.event_id"),
    ("bronze_events.ts",            "silver_events.ts"),
    ("bronze_events.user_id",       "silver_events.user_id"),
    ("bronze_events.event_type",    "silver_events.event_type"),
    ("bronze_events.payload_json",  "silver_events.payload_device"),
    ("bronze_events.payload_json",  "silver_events.payload_country"),
    ("bronze_events.payload_json",  "silver_events.payload_amount"),
    ("bronze_events.payload_json",  "silver_events.payload_json"),
    # silver -> gold dim_user
    ("silver_events.user_id",       "gold_dim_user.user_id"),
    ("silver_events.ts",            "gold_dim_user.first_seen_ts"),
    ("silver_events.ts",            "gold_dim_user.last_seen_ts"),
    ("silver_events.event_id",      "gold_dim_user.total_events"),
    # silver -> gold fact_events_daily
    ("silver_events.user_id",       "gold_fact_events_daily.user_id"),
    ("silver_events.ts",            "gold_fact_events_daily.day"),
    ("silver_events.event_type",    "gold_fact_events_daily.event_type"),
    ("silver_events.event_id",      "gold_fact_events_daily.n"),
    # silver -> gold fact_funnel
    ("silver_events.user_id",       "gold_fact_funnel.user_id"),
    ("silver_events.event_type",    "gold_fact_funnel.has_view"),
    ("silver_events.event_type",    "gold_fact_funnel.has_click"),
    ("silver_events.event_type",    "gold_fact_funnel.has_add_to_cart"),
    ("silver_events.event_type",    "gold_fact_funnel.has_purchase"),
    ("silver_events.event_type",    "gold_fact_funnel.conversion_step"),
]

_TABLE_LINEAGE = [
    ("bronze_events", "silver_events"),
    ("silver_events", "gold_dim_user"),
    ("silver_events", "gold_fact_events_daily"),
    ("silver_events", "gold_fact_funnel"),
]


def extract_lineage() -> dict:
    return {
        "table_lineage": [{"from": a, "to": b} for a, b in _TABLE_LINEAGE],
        "column_lineage": [{"from": a, "to": b} for a, b in _COLUMN_LINEAGE],
    }
