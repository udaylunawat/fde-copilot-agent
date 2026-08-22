#!/usr/bin/env python3
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient

from backend.src.main import app

client = TestClient(app)

queries = [
    "Compare iPad Pro 11 and Samsung Galaxy Tab S9",
    "Compare MacBook Pro 14 and Dell XPS 14",
    "iPhone 16 Pro vs Samsung Galaxy S24 Ultra",
    "Sony WH-1000XM5 vs Bose QuietComfort Ultra",
    "Compare Lenovo Yoga Pro 9i and MacBook Pro 14",
    "Compare tablets under $1000",
    "Compare pro laptops for software engineering",
    "Compare noise canceling wireless headphones"
]

latencies = []
print("Running 50 consecutive comparison requests to benchmark latency...")

for i in range(50):
    q = queries[i % len(queries)]
    t0 = time.perf_counter()
    resp = client.post("/api/compare", json={"query": q, "session_id": f"bench-{i}"})
    t1 = time.perf_counter()
    duration_ms = (t1 - t0) * 1000
    latencies.append(duration_ms)
    assert resp.status_code == 200

sorted_lat = sorted(latencies)
p50_idx = int(0.50 * len(sorted_lat))
p90_idx = int(0.90 * len(sorted_lat))
p95_idx = int(0.95 * len(sorted_lat))
p99_idx = int(0.99 * len(sorted_lat))

p50 = sorted_lat[p50_idx]
p90 = sorted_lat[p90_idx]
p95 = sorted_lat[p95_idx]
p99 = sorted_lat[p99_idx]
avg = statistics.mean(latencies)

print("\n" + "="*60)
print("🎯 LATENCY BENCHMARK RESULTS (North Star SLA: p95 <= 3.0s / 3000ms)")
print("="*60)
print(f"Total Requests Tested:  {len(latencies)}")
print(f"Average (Mean) Latency: {avg:.2f} ms")
print(f"p50 Median Latency:     {p50:.2f} ms")
print(f"p90 Latency:            {p90:.2f} ms")
print(f"p95 Latency:            {p95:.2f} ms")
print(f"p99 Max Latency:        {p99:.2f} ms")
print(f"SLA Target Met:         {'✅ PASSED (Well within 3.0s limit)' if p95 <= 3000.0 else '❌ FAILED'}")
print("="*60)
