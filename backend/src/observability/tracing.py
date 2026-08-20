"""
OpenTelemetry, Google Cloud Trace, and BigQuery Telemetry logging for Catalog Agent.
Profiles latency across tool calls, BigQuery queries, and LLM reasoning steps.
"""
import os
import json
import uuid
import logging
from datetime import datetime, timezone
from contextlib import contextmanager
from typing import Generator, List, Dict, Any, Optional

from backend.src.config import settings

logger = logging.getLogger(__name__)

_tracer = None
_tracer_initialized = False

# In-memory circular buffer for telemetry events (persists recent events across local queries)
_telemetry_events: List[Dict[str, Any]] = []

def init_tracer():
    global _tracer, _tracer_initialized
    if _tracer_initialized:
        return _tracer
    _tracer_initialized = True

    if not settings.enable_otel_tracing or settings.environment in ("testing", "test"):
        return None

    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider()

        # Try configuring Google Cloud Trace Exporter if running in GCP
        try:
            from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
            cloud_exporter = CloudTraceSpanExporter(project_id=settings.project_id)
            provider.add_span_processor(BatchSpanProcessor(cloud_exporter))
            logger.info("Configured OpenTelemetry with Google Cloud Trace Exporter.")
        except Exception as e:
            logger.info(f"Using in-memory/standard TracerProvider (CloudTrace exporter omitted: {e})")

        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer(settings.otel_service_name, settings.app_version)
        return _tracer
    except ImportError:
        logger.warning("OpenTelemetry SDK not installed; tracing will be no-op.")
        return None

@contextmanager
def trace_span(name: str, attributes: dict = None) -> Generator:
    """
    Context manager for tracing custom code blocks and tool executions.
    Enriches spans with OpenTelemetry GenAI Semantic Conventions for GEAP Online Monitors and Cloud Trace.
    """
    global _tracer
    if not _tracer_initialized:
        init_tracer()

    if _tracer is not None:
        with _tracer.start_as_current_span(name) as span:
            # Inject GenAI Semantic Conventions
            span.set_attribute("gen_ai.system", "gemini")
            span.set_attribute("gen_ai.agent.name", settings.otel_service_name)
            span.set_attribute("gen_ai.request.model", settings.gemini_model)
            
            if attributes:
                for k, v in attributes.items():
                    if k in ("query", "prompt"):
                        span.set_attribute("gen_ai.prompt", str(v))
                    elif k in ("response", "completion"):
                        span.set_attribute("gen_ai.completion", str(v))
                    elif k in ("tool", "tool_name"):
                        span.set_attribute("gen_ai.tool.name", str(v))
                    elif k in ("session_id", "conversation_id"):
                        span.set_attribute("gen_ai.conversation.id", str(v))
                    span.set_attribute(str(k), str(v))
            yield span
    else:
        yield None


def log_telemetry_event(
    endpoint: str,
    latency_ms: float,
    cache_hit: bool,
    query: Optional[str] = None,
    products_compared: Optional[List[str]] = None,
    token_count: Optional[int] = None,
    rating: Optional[int] = None,
    comment: Optional[str] = None,
    metadata_json: Optional[Dict[str, Any]] = None,
    trace_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Records telemetry events into an in-memory buffer and streams to BigQuery catalog.telemetry_logs
    if running in a live GCP environment.
    """
    event = {
        "trace_id": trace_id or str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "endpoint": endpoint,
        "query": query,
        "products_compared": products_compared or [],
        "latency_ms": round(float(latency_ms), 2),
        "cache_hit": bool(cache_hit),
        "token_count": token_count,
        "rating": rating,
        "comment": comment,
        "metadata_json": metadata_json or {}
    }
    
    # Store in memory buffer (capped at 500 events)
    _telemetry_events.append(event)
    if len(_telemetry_events) > 500:
        _telemetry_events.pop(0)

    # Attempt BigQuery streaming if running in live Cloud Run environment
    is_live_env = bool(os.getenv("K_SERVICE")) or os.getenv("STREAM_TELEMETRY_TO_BIGQUERY", "").lower() == "true"
    if is_live_env and settings.environment not in ("testing", "test") and not settings.use_mock_data_fallback:
        try:
            from google.cloud import bigquery
            bq_client = bigquery.Client(project=settings.project_id)
            table_id = f"{settings.project_id}.{settings.bigquery_dataset}.telemetry_logs"
            row = {
                "trace_id": event["trace_id"],
                "timestamp": event["timestamp"],
                "endpoint": event["endpoint"],
                "query": event["query"],
                "products_compared": event["products_compared"],
                "latency_ms": event["latency_ms"],
                "cache_hit": event["cache_hit"],
                "token_count": event["token_count"],
                "rating": event["rating"],
                "comment": event["comment"],
                "metadata_json": json.dumps(event["metadata_json"])
            }
            errors = bq_client.insert_rows_json(table_id, [row])
            if errors:
                logger.warning(f"BigQuery telemetry insert returned errors: {errors}")
        except Exception as e:
            logger.debug(f"BigQuery telemetry streaming skipped/failed: {e}")

    return event

def get_recent_telemetry(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieve the most recent telemetry events."""
    return list(reversed(_telemetry_events[-limit:]))
