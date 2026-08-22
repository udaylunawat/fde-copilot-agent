"""
Integration tests for FastAPI endpoints (/healthz, /api/products, /api/compare).
"""
def test_healthz_endpoint(client):
    """Verify healthz probe returns HTTP 200 and healthy status."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "project_id" in data

def test_list_products_endpoint(client):
    """Verify listing products via REST API."""
    response = client.get("/api/products?search=MacBook")
    assert response.status_code == 200
    products = response.json()
    assert len(products) > 0
    assert any("MacBook" in p["name"] for p in products)

def test_compare_endpoint_success(client):
    """Verify full comparison endpoint produces structured markdown table and citations."""
    payload = {
        "query": "Compare iPad Pro 11 and Samsung Galaxy Tab S9",
        "session_id": "test-session-1"
    }
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "response_markdown" in data
    assert "Side-by-Side Comparison Matrix" in data["response_markdown"]
    assert len(data["products_compared"]) >= 2
    assert len(data["citations"]) >= 2
    assert data["execution_time_ms"] > 0
    assert data["model"] is not None

def test_chat_endpoint_gemini_enterprise(client):
    """Verify POST /api/chat handles conversational queries for Gemini Enterprise."""
    payload = {
        "query": "Compare Apple iPad Pro 11 vs Samsung Galaxy Tab S9",
        "session_id": "ge-chat-session-1"
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "response_markdown" in data
    assert len(data["products_compared"]) >= 2

def test_compare_endpoint_citations_accuracy(client):
    """Verify citations accurately mirror catalog SKUs and prices."""
    payload = {
        "query": "Compare MacBook Pro 14 and Dell XPS 14",
        "session_id": "test-session-2"
    }
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    citations = data["citations"]
    sku_list = [c["sku"] for c in citations]
    assert any("MBP14" in s for s in sku_list)
    assert any("XPS14" in s for s in sku_list)

def test_suggestions_endpoint(client):
    """Verify GET /api/suggestions returns matching catalog products for typeahead."""
    response = client.get("/api/suggestions?q=Galaxy")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert any("Galaxy" in item["name"] or "Samsung" in item["brand"] for item in data)
    assert "sku" in data[0]
    assert "price" in data[0]

def test_versus_compare_dual_inputs(client):
    """Verify POST /api/versus/compare with product_a and product_b."""
    payload = {
        "product_a": "Apple iPad Pro 11",
        "product_b": "Samsung Galaxy Tab S9",
        "session_id": "versus-session-1"
    }
    response = client.post("/api/versus/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["product_a"] is not None
    assert data["product_b"] is not None
    assert data["product_a"]["versus_score"] > 0
    assert data["product_b"]["versus_score"] > 0
    assert len(data["product_a"]["reasons_to_choose"]) > 0
    assert len(data["product_b"]["reasons_to_choose"]) > 0
    assert len(data["spec_categories"]) > 0
    assert data["verdict"] is not None
    assert len(data["verdict"]["executive_summary"]) > 0
    assert len(data["citations"]) >= 2

def test_root_serves_matchup_ui(client):
    """Verify GET / serves the interactive 1-to-1 MATCHUP UI frontend."""
    response = client.get("/")
    assert response.status_code == 200
    assert "MATCHUP" in response.text
    assert "THE RULING" in response.text
    assert "THE FORK" in response.text

def test_a2a_agent_card_endpoints(client):
    """Verify A2A Agent Card is served at root and /a2a/ paths for Gemini Enterprise."""
    for path in ["/.well-known/agent-card.json", "/a2a/app/.well-known/agent-card.json"]:
        response = client.get(path)
        assert response.status_code == 200
        data = response.json()
        assert data["protocol"] == "a2a/v1"
        assert "compare" in data["endpoints"]
        assert "chat" in data["endpoints"]
        assert "consumer-electronics-comparison" in data["capabilities"]

def test_1to1_matchup_payload(client):
    """Verify POST /api/versus/compare produces full 1-to-1 Matchup structure."""
    response = client.post("/api/versus/compare", json={
        "product_a": "Apple iPhone 15",
        "product_b": "Apple iPhone 17e"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["brand_name"] == "MATCHUP"
    assert data["ruling"] is not None
    assert len(data["radar_chart"]) == 6
    assert len(data["table_diffs"]) >= 10

def test_feedback_endpoint(client):
    """Verify POST /api/feedback records user ratings for Quality Flywheel."""
    payload = {
        "session_id": "test-session-fb",
        "query": "iPad Pro 11 vs Samsung Galaxy Tab S9",
        "rating": 5,
        "comment": "Accurate comparison"
    }
    response = client.post("/api/feedback", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "feedback_id" in data
    assert "test-session-fb" in data["feedback_id"]

def test_image_endpoint(client):
    """Verify GET /api/images/product returns or dynamically downloads an image URL."""
    response = client.get("/api/images/product?name=Apple+iPhone+15")
    assert response.status_code == 200
    data = response.json()
    assert "image_url" in data
    assert data["image_url"].startswith("/images/")

