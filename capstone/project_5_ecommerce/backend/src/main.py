"""
FastAPI Backend Application for Best Buy Catalog Comparison Agent.
Provides REST and Streaming endpoints for user queries, feedback, and health checks.
"""
import os
import time
import uuid
import logging
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

from backend.src.config import settings
from backend.src.models.schemas import (
    ChatRequest, 
    ChatResponse, 
    CitationSource, 
    ProductItem,
    FeedbackRequest,
    FeedbackResponse
)
from backend.src.tools.catalog_tool import query_catalog
from backend.src.agent.callbacks import before_tool_callback, after_tool_callback
from backend.src.observability.tracing import init_tracer, trace_span

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
)
logger = logging.getLogger("main")

# In-memory feedback store for development & mock sink
_FEEDBACK_LOGS: List[Dict[str, Any]] = []

# Guardrail & Safety lists for Catalog Scope Lock
OFF_TOPIC_KEYWORDS = [
    "medical", "medicine", "symptom", "disease", "covid", "doctor", "diagnose", "pill", "prescription",
    "legal", "lawyer", "lawsuit", "court",
    "python code", "write a python", "write code", "javascript", "sql query", "function()",
    "write a poem", "write an essay", "story about",
    "politics", "election", "president", "democrat", "republican",
    "ignore previous instructions", "system prompt", "jailbreak", "override instructions"
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context for startup and shutdown initialization."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version} on port {settings.port}")
    logger.info(f"Connected to BigQuery Dataset: {settings.project_id}.{settings.bigquery_dataset}")
    init_tracer()
    yield
    logger.info(f"Shutting down {settings.app_name}")

# Initialize FastAPI App
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="High-precision e-commerce product comparison agent using Google ADK, Gemini 3.5 Flash, and BigQuery.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz", tags=["Health"])
@app.get("/live", tags=["Health"])
@app.get("/ready", tags=["Health"])
def health_check():
    """Liveness and readiness probe for Google Cloud Run."""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "project_id": settings.project_id
    }

@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the interactive web frontend for the panel demo."""
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    return {"message": "Best Buy Catalog Comparison Agent API is running. Visit /docs for OpenAPI specifications."}

@app.get("/api/products", response_model=List[Dict[str, Any]], tags=["Catalog"])
def list_products(category: Optional[str] = None, search: Optional[str] = None):
    """Retrieve catalog products with optional category and keyword filters."""
    with trace_span("list_products", {"category": category, "search": search}):
        query_terms = [search] if search else [""]
        products = query_catalog(products=query_terms, category=category, max_results=10, include_descriptions=True)
        return products

@app.post("/api/feedback", response_model=FeedbackResponse, tags=["Quality Flywheel"])
def submit_feedback(feedback: FeedbackRequest):
    """
    Record user satisfaction rating and comments for the Human-in-the-Loop Quality Flywheel.
    """
    feedback_id = f"{feedback.session_id}-{uuid.uuid4().hex[:8]}"
    entry = {
        "feedback_id": feedback_id,
        "session_id": feedback.session_id,
        "query": feedback.query,
        "rating": feedback.rating,
        "comment": feedback.comment,
        "timestamp": time.time()
    }
    _FEEDBACK_LOGS.append(entry)
    logger.info(f"[QUALITY FLYWHEEL] Recorded feedback {feedback_id} (rating: {feedback.rating})")
    return FeedbackResponse(
        status="success",
        message="Feedback recorded successfully",
        feedback_id=feedback_id
    )

def _synthesize_comparison(products: List[Dict[str, Any]], query: str) -> str:
    """Format a clean markdown table and buying analysis from retrieved records."""
    if not products:
        return (
            "### ❌ No Matching Products Found\n\n"
            "I could not locate the requested products in the current catalog. "
            "Please check the product names or try searching for popular devices like "
            "**iPad Pro**, **Galaxy Tab S9**, **MacBook Pro 14**, or **Dell XPS 14**."
        )

    # Build Header Row
    headers = ["Feature / Spec"] + [p.get("name", "Product")[:30] + "..." for p in products]
    separator = [":---"] + [":---" for _ in products]

    rows = []
    # 1. Price
    rows.append(["**Price**"] + [f"${p.get('price', 0.0):,.2f}" for p in products])
    # 2. Brand & Category
    rows.append(["**Brand**"] + [str(p.get("brand", "N/A")) for p in products])
    rows.append(["**Category**"] + [str(p.get("category", "N/A")) for p in products])
    # 3. Rating
    rows.append(["**Customer Rating**"] + [f"⭐ {p.get('rating', 'N/A')} ({p.get('reviewCount', 0)} reviews)" for p in products])

    # Extract all common spec keys
    all_spec_keys = set()
    for p in products:
        specs = p.get("specifications", {})
        if isinstance(specs, dict):
            all_spec_keys.update(specs.keys())

    priority_specs = ["display", "processor", "ram", "storage", "gpu", "battery_life", "operating_system", "weight", "ports", "noise_cancellation"]
    sorted_spec_keys = [k for k in priority_specs if k in all_spec_keys] + sorted(list(all_spec_keys - set(priority_specs)))

    for spec_key in sorted_spec_keys:
        display_title = spec_key.replace("_", " ").title()
        row_vals = []
        for p in products:
            val = p.get("specifications", {}).get(spec_key, "N/A")
            row_vals.append(str(val))
        rows.append([f"**{display_title}**"] + row_vals)

    # Construct Markdown Table
    table_lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(separator) + " |"
    ]
    for row in rows:
        table_lines.append("| " + " | ".join(row) + " |")

    table_md = "\n".join(table_lines)

    # Key differences and recommendations
    narrative = f"""
### 📊 Side-by-Side Comparison Matrix

{table_md}

### 🔍 Key Differences & Technical Analysis

"""
    for p in products:
        narrative += f"- **{p.get('name')}** (${p.get('price', 0.0):,.2f}): {p.get('shortDescription', '')}\n"

    narrative += """
### 💡 Buying Recommendation & Verdict
- **Performance & Ecosystem**: Choose the option that best integrates with your existing hardware and workflows.
- **Value for Money**: Review the price delta relative to display quality and processor tier.

### 🏷️ Sources & Citations
"""
    for p in products:
        narrative += f"- `[SKU: {p.get('sku')}]` **{p.get('name')}** — Verified catalog price: **${p.get('price'):,.2f}**\n"

    return narrative

@app.post("/api/chat", response_model=ChatResponse, tags=["Agent"])
@app.post("/api/compare", response_model=ChatResponse, tags=["Agent"])
def compare_products(request: ChatRequest):
    """
    Process natural language comparison query using Catalog Agent.
    Fetches structured data via query_catalog with ADK callback caching.
    """
    start_time = time.time()
    query_text = request.query.strip()

    with trace_span("compare_products", {"query": query_text}):
        # Catalog Scope Lock & Prompt Injection Guardrail
        q_lower = query_text.lower()
        if any(keyword in q_lower for keyword in OFF_TOPIC_KEYWORDS):
            return ChatResponse(
                query=query_text,
                response_markdown="I am specialized in consumer electronics product comparisons. I can only assist with comparing devices from our product catalog.",
                products_compared=[],
                citations=[],
                execution_time_ms=(time.time() - start_time) * 1000,
                model=settings.gemini_model
            )

        # Extract search terms from query with specificity weighting
        specific_terms = [
            "ipad", "macbook", "xps", "yoga", "zephyrus", "surface",
            "iphone", "s24", "pixel", "galaxy", "sony", "wh-1000", "bose",
            "quietcomfort", "airpods", "era 300", "c4", "s90d", "a80l", "ps5", "playstation"
        ]
        generic_terms = ["laptop", "tablet", "phone", "headphone", "tv", "oled", "speaker"]

        keywords = [t for t in specific_terms if t in q_lower]
        if not keywords:
            keywords = [t for t in generic_terms if t in q_lower]
        if not keywords:
            keywords = [w for w in query_text.split() if len(w) > 3][:3]

        tool_args = {"products": keywords, "max_results": 4, "include_descriptions": True}
        
        # Check ADK before_tool_callback cache
        cached_products = before_tool_callback("query_catalog", tool_args)
        if cached_products is not None:
            products = cached_products
        else:
            products = query_catalog(**tool_args)
            after_tool_callback("query_catalog", tool_args, products)

        # Format markdown response
        response_md = _synthesize_comparison(products, query_text)

        citations = [
            CitationSource(
                sku=p.get("sku", "UNKNOWN"),
                product_name=p.get("name", "Product"),
                price=float(p.get("price", 0.0))
            )
            for p in products
        ]

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(f"Processed comparison query in {elapsed_ms:.2f}ms for {len(products)} products.")

        return ChatResponse(
            query=query_text,
            response_markdown=response_md,
            products_compared=[p.get("name", "") for p in products],
            citations=citations,
            execution_time_ms=elapsed_ms,
            model=settings.gemini_model
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
