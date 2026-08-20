"""
Evaluation and Quality Flywheel runner.
Enforces 100% heuristic spec accuracy and regression gating on golden comparison cases.
"""
import os
import json
import pytest
from backend.src.config import settings

settings.environment = "testing"
settings.use_mock_data_fallback = True
settings.enable_otel_tracing = False

from backend.src.main import app
from fastapi.testclient import TestClient

def test_heuristic_spec_accuracy():
    """
    Quality Flywheel evaluation test.
    Asserts that 100% of prices and SKUs generated in comparison tables
    match the verified golden dataset catalog records.
    """
    client = TestClient(app)
    dataset_path = os.path.join(os.path.dirname(__file__), "eval_golden_dataset.json")
    with open(dataset_path, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    passed_cases = 0
    for case in test_cases:
        eval_id = case["eval_id"]
        prompt = case["prompt"]
        expected_skus = case["expected_skus"]
        expected_prices = case["expected_prices"]

        response = client.post("/api/compare", json={"query": prompt, "session_id": f"eval-{eval_id}"})
        assert response.status_code == 200, f"Case {eval_id} failed with HTTP {response.status_code}"

        data = response.json()
        citations = data.get("citations", [])
        citation_skus = [c["sku"] for c in citations]

        # Verify all expected SKUs are retrieved
        for sku in expected_skus:
            assert sku in citation_skus, f"Case {eval_id}: Expected SKU {sku} not found in {citation_skus}"

        # Verify prices match exactly (zero pricing hallucination)
        for citation in citations:
            sku = citation["sku"]
            if sku in expected_prices:
                expected_price = expected_prices[sku]
                actual_price = citation["price"]
                assert abs(actual_price - expected_price) < 0.01, (
                    f"Case {eval_id}: Price mismatch for {sku}. Expected ${expected_price}, got ${actual_price}"
                )

        passed_cases += 1

    accuracy_rate = (passed_cases / len(test_cases)) * 100
    assert accuracy_rate == 100.0, f"Heuristic accuracy rate {accuracy_rate}% is below required 100%"
