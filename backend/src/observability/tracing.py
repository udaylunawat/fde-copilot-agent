"""
OpenTelemetry and Google Cloud Trace configuration for Catalog Agent.
Profiles latency across tool calls, BigQuery queries, and LLM reasoning steps.
"""
import logging
from contextlib import contextmanager
from typing import Generator

from backend.src.config import settings

logger = logging.getLogger(__name__)

_tracer = None

def init_tracer():
    global _tracer
    if not settings.enable_otel_tracing:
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
    """Context manager for tracing custom code blocks and tool executions."""
    global _tracer
    if _tracer is None:
        init_tracer()

    if _tracer is not None:
        with _tracer.start_as_current_span(name) as span:
            if attributes:
                for k, v in attributes.items():
                    span.set_attribute(str(k), str(v))
            yield span
    else:
        yield None
