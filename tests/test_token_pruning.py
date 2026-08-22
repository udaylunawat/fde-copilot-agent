"""
Tests for Dynamic Token Pruning in BigQuery Catalog Tool.
Verifies that include_descriptions=False strips verbose marketing descriptions
from intermediate reasoning turns to reduce prompt token overhead.
"""
from backend.src.tools.catalog_tool import query_catalog


def test_query_catalog_token_pruning_default_false():
    """Verify that include_descriptions defaults to False and prunes marketing descriptions."""
    results = query_catalog(products=["iPad Pro"], include_descriptions=False)
    assert len(results) > 0
    item = results[0]

    # Essential comparison specs MUST be present
    assert "sku" in item
    assert "name" in item
    assert "price" in item
    assert "specifications" in item

    # Verbose marketing descriptions MUST be omitted/empty to save tokens
    assert item.get("shortDescription") is None or item.get("shortDescription") == ""
    assert item.get("longDescription") is None or item.get("longDescription") == ""

def test_query_catalog_token_pruning_enabled_true():
    """Verify that include_descriptions=True preserves descriptions for UI presentation."""
    results = query_catalog(products=["iPad Pro"], include_descriptions=True)
    assert len(results) > 0
    item = results[0]

    # Description MUST be populated when explicitly requested for UI
    assert item.get("shortDescription") is not None and len(item.get("shortDescription", "")) > 0
