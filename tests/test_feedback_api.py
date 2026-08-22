"""
Tests for Human-in-the-Loop Feedback API.
Verifies recording of user ratings (+1/-1) and comments for the Quality Flywheel.
"""

def test_submit_feedback_five_stars(client):
    """Verify submitting 5-star rating succeeds."""
    payload = {
        "session_id": "session-test-555",
        "query": "Compare MacBook Pro and Dell XPS",
        "rating": 5,
        "comment": "Excellent hardware specs breakdown!"
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "feedback_id" in data
    assert "session-test-555" in data["feedback_id"]

def test_submit_feedback_one_star(client):
    """Verify submitting 1-star feedback succeeds with constructive comments."""
    payload = {
        "session_id": "session-test-456",
        "query": "Compare MacBook Pro and Dell XPS",
        "rating": 1,
        "comment": "Missing battery life row"
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

def test_submit_feedback_invalid_rating_zero(client):
    """Verify rating of 0 is rejected with 422 validation error."""
    payload = {
        "session_id": "session-test-789",
        "query": "Compare laptops",
        "rating": 0
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 422

def test_submit_feedback_invalid_rating_negative(client):
    """Verify negative rating is rejected with 422 validation error."""
    payload = {
        "session_id": "session-test-789",
        "query": "Compare laptops",
        "rating": -1
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 422

def test_submit_feedback_invalid_rating_overflow(client):
    """Verify rating > 5 is rejected with 422 validation error."""
    payload = {
        "session_id": "session-test-789",
        "query": "Compare laptops",
        "rating": 6
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 422
