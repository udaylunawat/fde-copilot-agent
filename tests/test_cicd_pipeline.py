import pytest
from scripts.verify_eval_gate import evaluate_regression_delta

def test_verify_eval_gate_pass():
    baseline = {"summary": {"exact_match_metric": {"mean": 1.0}, "multi_turn_task_success": {"mean": 0.98}}}
    candidate = {"summary": {"exact_match_metric": {"mean": 1.0}, "multi_turn_task_success": {"mean": 0.98}}}
    passed, explanation = evaluate_regression_delta(baseline, candidate)
    assert passed is True
    assert "PASSED" in explanation

def test_verify_eval_gate_regression_fail():
    baseline = {"summary": {"exact_match_metric": {"mean": 1.0}, "multi_turn_task_success": {"mean": 0.98}}}
    candidate = {"summary": {"exact_match_metric": {"mean": 0.85}, "multi_turn_task_success": {"mean": 0.80}}}
    passed, explanation = evaluate_regression_delta(baseline, candidate)
    assert passed is False
    assert "Regression" in explanation or "regression" in explanation
