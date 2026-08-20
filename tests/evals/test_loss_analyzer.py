"""
tests/evals/test_loss_analyzer.py
Unit tests for the Automatic Loss Analyzer failure clustering engine.
"""
import pytest
from tests.evals.loss_analyzer import LossAnalyzer

def test_loss_analyzer_all_passing():
    analyzer = LossAnalyzer()
    cases = [
        {"eval_id": "TC-1", "scores": {"spec_faithfulness": 1.0, "schema_compliance": 1.0, "attribute_coverage": 1.0, "trajectory_efficiency": 1.0}, "latency_ms": 500},
        {"eval_id": "TC-2", "scores": {"spec_faithfulness": 1.0, "schema_compliance": 1.0, "attribute_coverage": 1.0, "trajectory_efficiency": 1.0}, "latency_ms": 600}
    ]
    report = analyzer.analyze_results(cases)
    assert report["total_cases_evaluated"] == 2
    assert report["passed_cases"] == 2
    assert report["pass_rate_percentage"] == 100.0
    assert len(report["loss_clusters"]) == 0

def test_loss_analyzer_clusters_failures():
    analyzer = LossAnalyzer()
    cases = [
        {"eval_id": "TC-1", "scores": {"spec_faithfulness": 0.0, "schema_compliance": 1.0}, "latency_ms": 400},
        {"eval_id": "TC-2", "scores": {"spec_faithfulness": 0.0, "schema_compliance": 1.0}, "latency_ms": 450},
        {"eval_id": "TC-3", "scores": {"spec_faithfulness": 1.0, "schema_compliance": 0.0}, "latency_ms": 3500},
        {"eval_id": "TC-4", "scores": {"spec_faithfulness": 1.0, "schema_compliance": 1.0, "attribute_coverage": 0.5}, "latency_ms": 500}
    ]
    report = analyzer.analyze_results(cases)
    assert report["total_cases_evaluated"] == 4
    assert report["passed_cases"] == 0
    assert report["pass_rate_percentage"] == 0.0
    
    categories = {c["category"]: c for c in report["loss_clusters"]}
    assert "SPEC_DISCREPANCY" in categories
    assert categories["SPEC_DISCREPANCY"]["count"] == 2
    assert "TC-1" in categories["SPEC_DISCREPANCY"]["case_ids"]
    assert "TC-2" in categories["SPEC_DISCREPANCY"]["case_ids"]

    assert "FORMAT_NON_COMPLIANT" in categories
    assert "LATENCY_SLA_BREACH" in categories
    assert "COVERAGE_DEFICIT" in categories
