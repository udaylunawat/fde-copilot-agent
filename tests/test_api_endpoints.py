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
