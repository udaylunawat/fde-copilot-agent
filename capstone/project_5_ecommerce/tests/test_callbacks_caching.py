"""
Tests for ADK Callback Interception and Multi-Tier Tool Caching.
Verifies normalized key generation, cache short-circuiting, and TTL expiration.
"""
import pytest
import time
from backend.src.agent.callbacks import (
    generate_cache_key,
    get_tool_cache,
    set_tool_cache,
    clear_tool_cache,
    before_tool_callback,
    after_tool_callback,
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

    # Set with 1-second TTL
    set_tool_cache("query_catalog", args, sample_result, ttl_seconds=0.1)

    # Immediate check: Hit
    assert get_tool_cache("query_catalog", args) == sample_result

    # Wait for expiry
    time.sleep(0.15)

    # Post-expiry check: Miss
    assert get_tool_cache("query_catalog", args) is None, "Expired cache entry must return None"
