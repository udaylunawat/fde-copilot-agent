"""
Tests for Human-in-the-Loop Feedback API.
Verifies recording of user ratings (+1/-1) and comments for the Quality Flywheel.
"""

def test_submit_feedback_positive(client):
    """Verify submitting thumbs-up feedback succeeds."""
    payload = {
        "session_id": "session-test-123",
        "query": "Compare iPad Pro and Galaxy Tab S9",
        "rating": 1,
        "comment": "Great side-by-side comparison table!"
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "feedback_id" in data
    assert "session-test-123" in data["feedback_id"]

def test_submit_feedback_negative(client):
    """Verify submitting thumbs-down feedback succeeds."""
    payload = {
        "session_id": "session-test-456",
        "query": "Compare MacBook Pro and Dell XPS",
        "rating": -1,
        "comment": "Missing battery life row"
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

def test_submit_feedback_invalid_rating(client):
    """Verify invalid rating numbers are rejected with 422 validation error."""
    payload = {
        "session_id": "session-test-789",
        "query": "Compare laptops",
        "rating": 5  # Only 1 and -1 are allowed
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 422
