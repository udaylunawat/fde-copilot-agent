"""
Unit tests for BigQuery catalog_tool.py.
Verifies parameter handling, filtering, and mock fallbacks.
"""
from backend.src.tools.catalog_tool import query_catalog, _query_local_mock
from backend.src.models.schemas import CatalogQueryInput

def test_query_catalog_basic():
    """Verify basic search returns matching products."""
    results = query_catalog(products=["iPad Pro"])
    assert len(results) > 0
    item = results[0]
    assert "iPad Pro" in item["name"]
    assert item["price"] == 999.00
    assert item["sku"] == "TAB-APL-IPRO11-M4"
    assert "processor" in item["specifications"]

def test_query_catalog_multi_product():
    """Verify multi-item search retrieves multiple brands."""
    results = query_catalog(products=["iPad", "Galaxy Tab"])
    assert len(results) >= 2
    skus = [r["sku"] for r in results]
    assert "TAB-APL-IPRO11-M4" in skus
    assert "TAB-SAM-GTS9-128" in skus

def test_query_catalog_category_filter():
    """Verify category filtering isolates correct hardware."""
    laptop_results = query_catalog(products=["Apple", "Dell"], category="Laptops")
    for item in laptop_results:
        assert item["category"] == "Laptops"

    tablet_results = query_catalog(products=["Apple"], category="Tablets")
    for item in tablet_results:
        assert item["category"] == "Tablets"

def test_query_catalog_empty_and_unknown():
    """Verify unknown product keywords return empty list without exceptions."""
    results = query_catalog(products=["NonExistentDeviceX9999"])
    assert results == []

def test_query_local_mock_limit():
    """Verify max_results parameter bounds returned list length."""
    params = CatalogQueryInput(products=["Apple", "Samsung", "Dell"], max_results=2)
    results = _query_local_mock(params)
    assert len(results) <= 2
