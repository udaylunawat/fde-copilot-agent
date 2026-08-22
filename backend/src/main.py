"""
FastAPI Backend Application for Best Buy Catalog Comparison Agent.
Provides REST and Streaming endpoints for user queries, feedback, telemetry, and health checks.
"""
import json
import logging
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from backend.src.agent.callbacks import (
    get_tool_cache,
    set_tool_cache,
)
from backend.src.agent.versus_engine import generate_versus_comparison, get_autocomplete_suggestions
from backend.src.config import settings
from backend.src.models.schemas import (
    ChatRequest,
    ChatResponse,
    FeedbackRequest,
    FeedbackResponse,
    SuggestionItem,
)
from backend.src.observability.failure_harvester import failure_harvester
from backend.src.observability.tracing import (
    get_recent_telemetry,
    init_tracer,
    log_telemetry_event,
    trace_span,
)
from backend.src.tools.catalog_tool import query_catalog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("main")

from backend.src.security.guardrails import classify_semantic_governance

# In-memory storage for feedback
_FEEDBACK_LOGS = []

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager to initialize OpenTelemetry and cache warmup on startup."""
    logger.info(f"Starting up {settings.app_name} (v{settings.app_version}) in {settings.environment} mode")
    init_tracer()
    yield
    logger.info(f"Shutting down {settings.app_name}")

# Initialize FastAPI App
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="High-precision e-commerce product comparison agent with Versus.com UI/UX, powered by Gemini 3.6 Flash High and BigQuery.",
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

frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

images_dir = os.path.join(frontend_dir, "static", "images")
if os.path.exists(images_dir):
    app.mount("/images", StaticFiles(directory=images_dir), name="images")

@app.get("/api/images/product", tags=["Media"])
def get_product_image(name: str):
    """Returns or dynamically generates a photorealistic AMOLED device render."""
    from backend.src.services.image_service import generate_and_cache_product_image
    url = generate_and_cache_product_image(name)
    return {"product_name": name, "image_url": url}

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

@app.get("/.well-known/agent-card.json", tags=["A2A Interoperability"])
@app.get("/a2a/app/.well-known/agent-card.json", tags=["A2A Interoperability"])
def get_agent_card():
    """
    Standard A2A Agent Card conforming to Google Enterprise Agent Platform (GEAP)
    and Google Agent Registry discovery standards.
    """
    # 1. Try loading from data directory or frontend static directory
    for potential_path in [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "agent-card.json")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "static", "agent-card.json"))
    ]:
        if os.path.exists(potential_path):
            try:
                with open(potential_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to read agent card from {potential_path}: {e}")

    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "High-precision Best Buy Consumer Electronics Catalog Comparison Agent grounded in Google BigQuery with 12,920+ product specifications.",
        "protocol": "a2a/v1",
        "endpoints": {
            "compare": "/api/compare",
            "versus": "/api/versus/compare",
            "chat": "/api/chat",
            "suggestions": "/api/suggestions",
            "products": "/api/products",
            "feedback": "/api/feedback",
            "telemetry": "/api/telemetry"
        },
        "capabilities": [
            "consumer-electronics-comparison",
            "hardware-spec-extraction",
            "bigquery-grounded-search",
            "side-by-side-matrix-synthesis",
            "versus-multi-attribute-scoring"
        ],
        "supported_categories": [
            "Smartphones",
            "Tablets",
            "Laptops",
            "Televisions",
            "Headphones",
            "Gaming",
            "Smartwatches",
            "Monitors"
        ],
        "authentication": {
            "type": "google_iam_oauth2",
            "scopes": ["https://www.googleapis.com/auth/cloud-platform"]
        }
    }

@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the interactive web frontend for the panel demo."""
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Best Buy Catalog Comparison Agent API is running. Visit /docs for OpenAPI specifications."}

@app.get("/api/suggestions", response_model=List[SuggestionItem], tags=["Catalog"])
def list_suggestions(q: Optional[str] = None, query: Optional[str] = None, search: Optional[str] = None, limit: int = 10):
    """Retrieve fast typeahead suggestions from the grounded catalog database."""
    term = query if query is not None else (q if q is not None else (search or ""))
    with trace_span("list_suggestions", {"query": term}):
        return get_autocomplete_suggestions(query=term, limit=limit)

@app.get("/api/products", response_model=List[Dict[str, Any]], tags=["Catalog"])
def list_products(category: Optional[str] = None, search: Optional[str] = None):
    """Retrieve catalog products with optional category and keyword filters."""
    with trace_span("list_products", {"category": category, "search": search}):
        query_terms = [search] if search else [""]
        products = query_catalog(products=query_terms, category=category, max_results=10, include_descriptions=True)
        return products

@app.get("/api/telemetry", tags=["Observability"])
def get_telemetry_logs(limit: int = 50):
    """Retrieve recent telemetry events from in-memory ring buffer."""
    events = get_recent_telemetry(limit=limit)
    return {"events": events, "total_buffered": len(events)}

@app.post("/api/feedback", response_model=FeedbackResponse, tags=["Quality Flywheel"])
def submit_feedback(feedback: FeedbackRequest):
    """
    Record user satisfaction rating and comments for the Human-in-the-Loop Quality Flywheel.
    Persists to in-memory buffer and streams to BigQuery catalog.telemetry_logs.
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

    # Stream to Telemetry Logs
    log_telemetry_event(
        endpoint="/api/feedback",
        latency_ms=0.5,
        cache_hit=False,
        query=feedback.query,
        rating=feedback.rating,
        comment=feedback.comment,
        metadata_json={"session_id": feedback.session_id, "feedback_id": feedback_id}
    )

    # Process into offline Quality Flywheel harvested dataset if negative
    try:
        failure_harvester.process_feedback_event(
            query=feedback.query or "",
            response_markdown="",
            rating=feedback.rating,
            feedback_comment=feedback.comment,
            session_id=feedback.session_id
        )
    except Exception as e:
        logger.debug(f"Failure harvesting skipped/encountered error: {e}")

    logger.info(f"[QUALITY FLYWHEEL] Recorded feedback {feedback_id} (rating: {feedback.rating})")
    return FeedbackResponse(
        status="success",
        message="Feedback recorded successfully",
        feedback_id=feedback_id
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["Agent"])
@app.post("/api/compare", response_model=ChatResponse, tags=["Agent"])
@app.post("/api/versus/compare", response_model=ChatResponse, tags=["Agent"])
def compare_products(request: ChatRequest):
    """
    Process natural language or dual-product comparison query using Versus Comparison Engine.
    Grounds all specifications in the BigQuery catalog and synthesizes structured Versus analysis.
    """
    start_time = time.time()
    query_text = (request.query or "").strip()

    with trace_span("compare_products", {"query": query_text, "product_a": request.product_a, "product_b": request.product_b}):
        # Semantic Governance Policy (SGP) & Model Armor Ingress Filter
        full_text = f"{query_text} {request.product_a or ''} {request.product_b or ''}".strip()
        decision = classify_semantic_governance(full_text)
        if decision["action"] == "BLOCK_AND_DEFLECT":
            exec_ms = (time.time() - start_time) * 1000
            log_telemetry_event(
                endpoint="/api/versus/compare",
                latency_ms=exec_ms,
                cache_hit=False,
                query=query_text or "Guardrail Deflection",
                metadata_json={"guardrail_refusal": True, "intent": decision.get("intent")}
            )
            return ChatResponse(
                query=query_text or "Guardrail Deflection",
                response_markdown=decision.get(
                    "deflection_message",
                    "I am specialized in consumer electronics product comparisons. I can only assist with comparing devices from our product catalog."
                ),
                products_compared=[],
                citations=[],
                execution_time_ms=exec_ms,
                model=settings.gemini_model
            )

        # 2. SHA-256 L1 Cache Lookup (3.75ms SLA)
        cache_args = {"query": query_text, "product_a": request.product_a, "product_b": request.product_b}
        with trace_span("agent.cache_lookup", cache_args):
            cached_result = get_tool_cache("compare_products", cache_args)
            if cached_result:
                exec_ms = (time.time() - start_time) * 1000
                log_telemetry_event(
                    endpoint="/api/versus/compare",
                    latency_ms=exec_ms,
                    cache_hit=True,
                    query=query_text,
                    products_compared=[p.name if hasattr(p, "name") else str(p) for p in getattr(cached_result, "products_compared", [])]
                )
                cached_result.execution_time_ms = exec_ms
                return cached_result

        resp: Optional[ChatResponse] = None

        # Case 1: Explicit Product A and Product B provided (from Versus Dual Search inputs)
        if request.product_a and request.product_b:
            resp = generate_versus_comparison(request.product_a, request.product_b, query_text)
        else:
            # Case 2: Natural language query parsing
            cleaned = re.sub(
                r'^(?:compare\s+(?:the\s+)?(?:key\s+)?(?:specs?\s+and\s+price\s+)?(?:differences?\s+(?:and\s+trade-offs\s+)?between\s+)?|what\s+is\s+the\s+difference\s+between\s+|difference\s+between\s+|should\s+i\s+buy\s+)',
                '',
                query_text,
                flags=re.IGNORECASE
            ).strip()
            cleaned = re.sub(
                r'\s+(?:for\s+.*|under\s+.*|cameras?\s+and\s+price.*|specs?\s+and\s+price.*|\?)$',
                '',
                cleaned,
                flags=re.IGNORECASE
            ).strip()

            # Split on vs, versus, against, and, or, &, compared to
            parts = re.split(r'\s+(?:vs\.?|versus|against|and|&|or|compared\s+to|compared\s+with)\s+', cleaned, flags=re.IGNORECASE)
            if len(parts) >= 2 and len(parts[0].strip()) > 1 and len(parts[1].strip()) > 1:
                term_a = parts[0].strip()
                term_b = parts[1].strip()
                resp = generate_versus_comparison(term_a, term_b, query_text)
            else:
                # Check for specific flagship device keywords
                q_lower = query_text.lower()
                known_flagships = [
                    ("ipad pro 11", "galaxy tab s9"),
                    ("macbook pro 14", "dell xps 14"),
                    ("iphone 16 pro", "galaxy s24 ultra"),
                    ("sony wh-1000xm5", "bose quietcomfort ultra"),
                    ("lenovo yoga pro 9i", "macbook pro 14"),
                    ("lg 65-inch c4", "samsung 65-inch s90d"),
                    ("lg c4", "samsung s90d"),
                    ("ps5", "xbox series x"),
                    ("apple watch ultra 2", "pixel 9 pro xl"),
                    ("apple watch ultra 2", "galaxy watch"),
                    ("odyssey oled g9", "lg c4"),
                    ("odyssey oled g9", "curved monitor"),
                    ("airpods max", "sony wh-1000xm5"),
                    ("rog zephyrus g14", "lenovo yoga pro 9i"),
                    ("surface pro 11", "ipad pro 11"),
                ]
                matched = False
                for pair_a, pair_b in known_flagships:
                    if pair_a in q_lower and pair_b in q_lower:
                        resp = generate_versus_comparison(pair_a, pair_b, query_text)
                        matched = True
                        break

                if not matched:
                    # Fallback to general tokens
                    tokens = [w for w in query_text.split() if len(w) > 3 and w.lower() not in ["compare", "difference", "between", "versus", "should"]][:2]
                    term_a = tokens[0] if len(tokens) > 0 else "iPad Pro"
                    term_b = tokens[1] if len(tokens) > 1 else "Galaxy Tab"
                    resp = generate_versus_comparison(term_a, term_b, query_text)

        exec_ms = (time.time() - start_time) * 1000
        resp.execution_time_ms = exec_ms

        # Cache in L1 memory
        set_tool_cache("compare_products", cache_args, resp)

        # Record Telemetry Event to BigQuery & in-memory buffer
        compared_names = [p.name if hasattr(p, "name") else str(p) for p in getattr(resp, "products_compared", [])]
        verdict_obj = getattr(resp, "verdict", None)
        winner = getattr(verdict_obj, "winner_name", None) if verdict_obj else None

        log_telemetry_event(
            endpoint="/api/versus/compare",
            latency_ms=exec_ms,
            cache_hit=False,
            query=query_text or f"{request.product_a} vs {request.product_b}",
            products_compared=compared_names,
            token_count=len(resp.response_markdown.split()) * 2 if resp.response_markdown else None,
            metadata_json={"winner": winner, "product_count": len(compared_names)}
        )

        return resp

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)  # nosec B104
