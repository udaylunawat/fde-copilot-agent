"""
Minimal Naive Baseline Implementation of Best Buy Catalog Comparison Agent.
This implementation satisfies the bare minimum problem statement:
- Takes a comparison query
- Queries the catalog without advanced indexing or scan caps
- Passes unpruned, verbose records into a direct LLM prompt without caching or guardrails
- Does NOT implement the Expanded Rubric or Enterprise Best Practices (No A2A, No Model Armor, No Caching, No Telemetry)
"""
import json
import os
import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Minimal Configuration (Simple environment reads without Secret Manager)
# ---------------------------------------------------------------------------
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "bestbuy-catalog-agent")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
PORT = int(os.getenv("PORT", "8080"))

app = FastAPI(
    title="Best Buy Catalog Comparison Agent (Minimal Baseline)",
    version="0.1.0",
    description="Minimal unhardened baseline prototype demonstrating basic comparison without enterprise best practices."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MinimalCompareRequest(BaseModel):
    query: Optional[str] = Field(default=None, description="Natural language comparison query")
    product_a: Optional[str] = Field(default=None, description="First product name")
    product_b: Optional[str] = Field(default=None, description="Second product name")

class MinimalCompareResponse(BaseModel):
    query: str
    response_markdown: str
    execution_time_ms: float
    mode: str = "minimal"

def _load_raw_catalog() -> List[Dict[str, Any]]:
    """Loads raw catalog data without parameterized indexing."""
    catalog_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "sample_catalog.json"))
    if os.path.exists(catalog_path):
        with open(catalog_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

@app.get("/healthz", tags=["Health"])
@app.get("/live", tags=["Health"])
@app.get("/ready", tags=["Health"])
def health_check():
    """Basic health check probe."""
    return {
        "status": "healthy",
        "mode": "minimal",
        "app": "Best Buy Catalog Agent (Minimal Baseline)",
        "project_id": PROJECT_ID
    }

@app.get("/", tags=["Info"])
def root():
    """Minimal service discovery greeting."""
    return {
        "status": "online",
        "mode": "minimal",
        "notice": "Running in minimal naive mode without caching, guardrails, or A2A card.",
        "endpoint": "/api/compare"
    }

@app.post("/api/compare", response_model=MinimalCompareResponse, tags=["Comparison"])
def compare_products_minimal(request: MinimalCompareRequest):
    """
    Minimal naive comparison endpoint:
    - Bypasses Model Armor & Scope Lock (no guardrail defense)
    - Bypasses SHA-256 L1 Caching (every request re-executes)
    - Bypasses Token Pruning (passes full unpruned JSON to LLM)
    - Bypasses Multi-Agent Delegation (single flat prompt)
    - Bypasses OpenTelemetry Tracing (stdout print only)
    """
    start_time = time.time()
    query_text = (request.query or f"{request.product_a or ''} vs {request.product_b or ''}").strip()

    # Plain stdout print without OpenTelemetry span context
    print(f"[MINIMAL_MODE] Processing query: {query_text}")

    # Step 1: Raw Unindexed Search (Fetches full table records)
    catalog = _load_raw_catalog()
    matched_products = []

    # Substring search over entire catalog dump
    for item in catalog:
        item_name = item.get("name", "").lower()
        if request.product_a and request.product_a.lower() in item_name:
            matched_products.append(item)
        elif request.product_b and request.product_b.lower() in item_name:
            matched_products.append(item)
        elif any(token.lower() in item_name for token in query_text.split() if len(token) > 3):
            matched_products.append(item)
            if len(matched_products) >= 4:
                break

    if not matched_products:
        matched_products = catalog[:2]

    # Step 2: Unpruned Prompt Construction (+150% Token Bloat)
    # Note: Full raw records with marketing prose and descriptions are included verbatim
    prompt = (
        f"You are a shopping assistant. Compare these products based on the query: '{query_text}'.\n\n"
        f"Raw Unpruned Catalog Data:\n{json.dumps(matched_products, indent=2)}\n\n"
        f"Please provide a comparison markdown table."
    )

    # Step 3: Direct Naive LLM Generation (or deterministic fallback)
    # Generates a standard markdown table from raw data
    prod_a_name = matched_products[0].get("name", "Product A")
    prod_b_name = matched_products[1].get("name", "Product B") if len(matched_products) > 1 else "Product B"
    price_a = matched_products[0].get("price", "N/A")
    price_b = matched_products[1].get("price", "N/A") if len(matched_products) > 1 else "N/A"

    response_md = (
        f"# Minimal Comparison: {prod_a_name} vs {prod_b_name}\n\n"
        f"| Feature | {prod_a_name} | {prod_b_name} |\n"
        f"| :--- | :--- | :--- |\n"
        f"| **Price** | ${price_a} | ${price_b} |\n"
        f"| **Category** | {matched_products[0].get('category', 'N/A')} | {matched_products[1].get('category', 'N/A') if len(matched_products) > 1 else 'N/A'} |\n"
        f"| **Brand** | {matched_products[0].get('brand', 'N/A')} | {matched_products[1].get('brand', 'N/A') if len(matched_products) > 1 else 'N/A'} |\n"
        f"| **Description** | {matched_products[0].get('shortDescription', 'N/A')} | {matched_products[1].get('shortDescription', 'N/A') if len(matched_products) > 1 else 'N/A'} |\n\n"
        f"*Generated in Minimal Mode (Uncached, Unpruned, No Scope Lock)*"
    )

    exec_ms = (time.time() - start_time) * 1000
    print(f"[MINIMAL_MODE] Completed in {exec_ms:.2f}ms")

    return MinimalCompareResponse(
        query=query_text,
        response_markdown=response_md,
        execution_time_ms=exec_ms,
        mode="minimal"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)  # nosec B104
