"""
Automated SLA Regression Gate for Query Latency.
Asserts that p95 response time for comparisons is strictly <= 3.0 seconds (3000ms).
"""
import time

from fastapi.testclient import TestClient

from backend.src.main import app


def test_query_latency_p95_sla():
    """Verify that p95 response latency is under 3.0s as required by North Star metrics."""
    client = TestClient(app)
    queries = [
        "Compare iPad Pro 11 and Samsung Galaxy Tab S9",
        "Compare MacBook Pro 14 and Dell XPS 14",
        "iPhone 16 Pro vs Samsung Galaxy S24 Ultra",
        "Sony WH-1000XM5 vs Bose QuietComfort Ultra",
        "Compare Lenovo Yoga Pro 9i and MacBook Pro 14"
    ]

    durations = []
    for q in queries:
        t0 = time.perf_counter()
        resp = client.post("/api/compare", json={"query": q, "session_id": "sla-test"})
        t1 = time.perf_counter()
        assert resp.status_code == 200
        durations.append((t1 - t0) * 1000)

    # Compute p95 latency
    durations.sort()
    p95_idx = int(0.95 * len(durations))
    p95_latency = durations[p95_idx]

    # Target: <= 3000ms (3.0 seconds)
    assert p95_latency <= 3000.0, f"p95 latency {p95_latency:.2f}ms exceeded 3000ms SLA target"
