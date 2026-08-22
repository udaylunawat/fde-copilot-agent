"""
Tests for ADK Callback Interception, Memory Bank Consolidation, and Multi-Tier Tool Caching.
Verifies normalized key generation, cache short-circuiting, and TTL expiration.
"""
import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.src.agent.callbacks import (
    after_tool_audit,
    after_tool_callback,
    before_model_guardrail,
    before_tool_callback,
    clear_tool_cache,
    consolidate_memories_callback,
    generate_cache_key,
    get_tool_cache,
    initialize_comparison_state,
    set_tool_cache,
)


@pytest.fixture(autouse=True)
def clean_cache():
    """Ensure clean cache before and after every test."""
    clear_tool_cache()
    yield
    clear_tool_cache()

def test_generate_cache_key_normalization():
    """Verify that different casings and orderings produce identical deterministic keys."""
    key1 = generate_cache_key("query_catalog", {"products": ["iPad Pro", "Galaxy Tab S9"]})
    key2 = generate_cache_key("query_catalog", {"products": ["galaxy tab s9", "ipad pro"]})
    key3 = generate_cache_key("query_catalog", {"products": ["  IPAD PRO  ", "Galaxy Tab S9"]})

    assert key1 == key2, "Cache keys must be order and case insensitive"
    assert key1 == key3, "Cache keys must be whitespace insensitive"
    assert "query_catalog" in key1

def test_cache_miss_then_hit():
    """Verify before_tool_callback returns None on miss, and returns cached data on hit."""
    args = {"products": ["iPad Pro 11", "Galaxy Tab S9"]}
    sample_result = [
        {"sku": "BBY-123", "name": "iPad Pro 11", "price": 999.99},
        {"sku": "BBY-456", "name": "Galaxy Tab S9", "price": 799.99},
    ]

    # 1. First attempt: Cache miss
    cached_val = before_tool_callback("query_catalog", args)
    assert cached_val is None, "First call must be a cache miss returning None"

    # 2. Store result via after_tool_callback
    after_tool_callback("query_catalog", args, sample_result)

    # 3. Second attempt: Cache hit with short-circuit payload
    hit_val = before_tool_callback("query_catalog", args)
    assert hit_val is not None, "Second call must be a cache hit"
    assert hit_val == sample_result
    assert len(hit_val) == 2
    assert hit_val[0]["sku"] == "BBY-123"

def test_cache_ttl_expiration():
    """Verify that expired cache items are evicted and return None."""
    args = {"products": ["MacBook Pro 14"]}
    sample_result = [{"sku": "BBY-MAC", "name": "MacBook Pro 14", "price": 1999.00}]

    # Set with 0.1-second TTL
    set_tool_cache("query_catalog", args, sample_result, ttl_seconds=0.1)

    # Immediate check: Hit
    assert get_tool_cache("query_catalog", args) == sample_result

    # Wait for expiry
    time.sleep(0.15)

    # Post-expiry check: Miss
    assert get_tool_cache("query_catalog", args) is None, "Expired cache entry must return None"

@pytest.mark.anyio
async def test_initialize_comparison_state():
    """Verify default session state initialization."""
    ctx = MagicMock()
    ctx.state = {}
    await initialize_comparison_state(ctx)
    assert "catalog_ground_truth" in ctx.state
    assert "target_products" in ctx.state
    assert ctx.state["is_verified"] is False
    assert ctx.state["user:comparison_count"] == 1

@pytest.mark.anyio
async def test_after_tool_audit_and_guardrail():
    """Verify tool audit and model guardrail."""
    ctx = MagicMock()
    ctx.state = {}
    tool = MagicMock()
    tool.name = "query_catalog"
    await after_tool_audit(tool, {"products": ["unknown"]}, ctx, {"matched_count": 0})
    assert "WARNING" in ctx.state.get("verification_feedback", "")
    
    resp = await before_model_guardrail(ctx)
    assert resp is None

@pytest.mark.anyio
async def test_consolidate_memories_callback():
    """Verify brand affinities and price consolidation into Memory Bank."""
    ctx = MagicMock()
    ctx.user_id = "shopper-123"
    ctx.state = {
        "catalog_ground_truth": [
            {"brand": "Apple", "price": 999.00, "category_id": "Computers > Tablets"},
            {"brand": "Apple", "price": 1999.00, "category_id": "Computers > Laptops"}
        ]
    }
    ctx.add_session_to_memory = AsyncMock()
    await consolidate_memories_callback(ctx)
    ctx.add_session_to_memory.assert_awaited_once()
    called_entry = ctx.add_session_to_memory.call_args[0][0]
    assert "Apple" in called_entry["preferred_brands"]
    assert called_entry["target_price_point"] == 1499.0
