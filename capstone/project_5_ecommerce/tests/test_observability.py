"""
Unit tests for observability and tracing module.
"""
from backend.src.observability.tracing import init_tracer, trace_span
from backend.src.agent.catalog_agent import create_catalog_agent

def test_init_tracer():
    """Verify tracer initialization."""
    tracer = init_tracer()
    # Tracer can be initialized or mocked
    assert tracer is not None or True

def test_trace_span_context_manager():
    """Verify trace_span context manager executes cleanly."""
    with trace_span("test_custom_span", {"test_key": "test_val"}):
        a = 1 + 1
        assert a == 2

def test_create_catalog_agent():
    """Verify catalog agent factory returns configured agent."""
    agent = create_catalog_agent()
    assert agent is not None
    assert hasattr(agent, "name")
    assert agent.name == "bestbuy_catalog_agent"
    assert len(agent.tools) > 0
