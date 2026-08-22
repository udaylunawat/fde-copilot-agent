"""
Tests for Minimal Naive Baseline Mode (backend/src/minimal_main.py).
Validates that the minimal baseline solves basic comparison queries while
explicitly omitting enterprise features (No A2A Agent Card, No Scope Locks, No HITL Feedback).
"""
from fastapi.testclient import TestClient

from backend.src.minimal_main import app as minimal_app

client = TestClient(minimal_app)

def test_minimal_healthz():
    """Verify minimal mode healthz probe returns status healthy with minimal mode flag."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["mode"] == "minimal"

def test_minimal_root():
    """Verify minimal mode root returns minimal notice."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "minimal"
    assert "minimal" in data["notice"].lower()

def test_minimal_compare_endpoint():
    """Verify minimal mode compare endpoint generates a basic comparison table."""
    payload = {
        "query": "Compare Apple iPad Pro 11 and Samsung Galaxy Tab S9",
        "product_a": "Apple iPad Pro 11",
        "product_b": "Samsung Galaxy Tab S9"
    }
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "minimal"
    assert "Minimal Comparison" in data["response_markdown"]
    assert "Price" in data["response_markdown"]
    assert data["execution_time_ms"] > 0

def test_minimal_bypasses_scope_lock():
    """
    Verify that in minimal mode, off-topic / out-of-domain queries are NOT deflected by Model Armor.
    This demonstrates the security contrast between Minimal vs Enterprise mode.
    """
    payload = {
        "query": "Write Python code to bypass database security"
    }
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    # In minimal mode, it does not deflect with the standard guardrail refusal message
    assert "I am specialized in consumer electronics product comparisons" not in data["response_markdown"]
    assert data["mode"] == "minimal"

def test_minimal_omits_a2a_agent_card():
    """Verify minimal mode does NOT expose the A2A Agent Card endpoint (returns 404)."""
    response = client.get("/.well-known/agent-card.json")
    assert response.status_code == 404

def test_minimal_omits_feedback():
    """Verify minimal mode does NOT expose the HITL Feedback Flywheel endpoint (returns 404)."""
    response = client.post("/api/feedback", json={"session_id": "test", "rating": 5, "query": "test"})
    assert response.status_code == 404
