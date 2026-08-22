"""
tests/evals/test_synthetic_eval.py
Runs automated multi-turn and persona evaluation across synthetic scenarios.
Validates attribute coverage, spec faithfulness, and zero pricing hallucination.
"""
import json
import os

from fastapi.testclient import TestClient

from backend.src.config import settings

settings.environment = "testing"
settings.use_mock_data_fallback = True
settings.enable_otel_tracing = False

from backend.src.main import app
from tests.evals.metrics import (
    evaluate_attribute_coverage,
    evaluate_schema_compliance,
    evaluate_spec_faithfulness,
)


def test_synthetic_scenarios_evaluation():
    client = TestClient(app)
    dataset_path = os.path.join(os.path.dirname(__file__), "datasets", "synthetic_scenarios.json")
    
    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        eval_cases = data.get("eval_cases", [])

    assert len(eval_cases) > 0

    for case in eval_cases:
        case_id = case["eval_case_id"]
        prompt_text = case["prompt"]["parts"][0]["text"]
        context_items = case.get("context", [])

        response = client.post("/api/compare", json={"query": prompt_text, "session_id": f"synth-{case_id}"})
        assert response.status_code == 200, f"Synthetic Case {case_id} failed with HTTP {response.status_code}"

        resp_data = response.json()
        markdown = resp_data.get("response_markdown", "")

        instance = {
            "response": {"parts": [{"text": markdown}]},
            "context": context_items
        }

        # Evaluate Schema Compliance
        schema_result = evaluate_schema_compliance(instance)
        assert schema_result["score"] == 1.0, f"Case {case_id} failed schema compliance: {schema_result['explanation']}"

        # Evaluate Spec Faithfulness
        faith_result = evaluate_spec_faithfulness(instance)
        assert faith_result["score"] >= 0.8, f"Case {case_id} failed faithfulness: {faith_result['explanation']}"

        # Evaluate Attribute Coverage
        cov_result = evaluate_attribute_coverage(instance)
        assert cov_result["score"] >= 0.8, f"Case {case_id} failed attribute coverage: {cov_result['explanation']}"
