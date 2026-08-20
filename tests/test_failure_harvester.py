"""
tests/test_failure_harvester.py
Unit tests for the Failure Harvester and PII sanitization engine.
"""
import os
import shutil
import tempfile
import pytest
from backend.src.observability.failure_harvester import FailureHarvester, sanitize_pii

def test_sanitize_pii_removes_sensitive_data():
    raw_text = "Contact customer at john.doe@example.com or call +1 (555) 123-4567 regarding order with card 4111-2222-3333-4444 and ssn 123-45-6789."
    sanitized = sanitize_pii(raw_text)
    
    assert "[EMAIL_REDACTED]" in sanitized
    assert "john.doe@example.com" not in sanitized
    assert "[PHONE_REDACTED]" in sanitized
    assert "555" not in sanitized
    assert "[CARD_REDACTED]" in sanitized
    assert "[SSN_REDACTED]" in sanitized

def test_failure_harvester_captures_negative_rating():
    temp_dir = tempfile.mkdtemp()
    try:
        harvester = FailureHarvester(output_dir=temp_dir)
        case = harvester.process_feedback_event(
            query="Compare iPad Pro vs Surface Pro with customer john@test.com",
            response_markdown="iPad Pro vs Surface Pro comparison",
            rating=1,
            feedback_comment="Price was wrong for iPad",
            citations=[{"sku": "TAB-APL-IPRO11-M4", "price": 999.00}]
        )
        assert case is not None
        assert case["prompt"]["parts"][0]["text"] == "Compare iPad Pro vs Surface Pro with customer [EMAIL_REDACTED]"
        assert case["harvest_metadata"]["original_rating"] == 1

        saved_cases = harvester.get_harvested_cases()
        assert len(saved_cases) == 1
        assert saved_cases[0]["eval_case_id"] == case["eval_case_id"]
    finally:
        shutil.rmtree(temp_dir)

def test_failure_harvester_ignores_positive_rating():
    temp_dir = tempfile.mkdtemp()
    try:
        harvester = FailureHarvester(output_dir=temp_dir)
        case = harvester.process_feedback_event(
            query="Compare iPhone 16 Pro vs Galaxy S24 Ultra",
            response_markdown="Comparison table",
            rating=5,
            feedback_comment="Great comparison!"
        )
        assert case is None
        assert len(harvester.get_harvested_cases()) == 0
    finally:
        shutil.rmtree(temp_dir)
