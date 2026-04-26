from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_pipeline_smoke():
    """Run the medallion on 1k rows and verify the gates we can enforce cheaply."""
    from modern_dstack.data import run_pipeline
    from modern_dstack.models import score_quality

    metrics = run_pipeline(seed=42, n_rows=1_000)
    assert metrics["bronze_rows"] >= 1_000  # injected dupes push above n_rows
    assert metrics["silver_rows"] > 0
    assert metrics["gold_rows"] > 0
    quality = score_quality(metrics)
    # only the freshness + quarantine gate are robust at 1k; row gate intentionally not asserted
    assert quality["freshness_le_60s"]
    assert quality["quarantine_le_0_005"]


def test_lineage_shape():
    from modern_dstack.features import extract_lineage

    lin = extract_lineage()
    assert "table_lineage" in lin and "column_lineage" in lin
    assert len(lin["table_lineage"]) == 4
    assert len(lin["column_lineage"]) >= 20


def test_silver_dedup_deterministic():
    """Same seed -> same silver row count."""
    from modern_dstack.data import generate_bronze
    from modern_dstack.features import build_silver

    a, _ = build_silver(generate_bronze(n_rows=2_000, seed=42))
    b, _ = build_silver(generate_bronze(n_rows=2_000, seed=42))
    assert len(a) == len(b)
