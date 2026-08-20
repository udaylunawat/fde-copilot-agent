"""
Unit tests for BigQuery catalog_tool.py.
Verifies parameter handling, filtering, pruning, mock fallbacks, and BigQuery execution.
"""
from unittest.mock import patch, MagicMock
from backend.src.tools.catalog_tool import (
    query_catalog,
    _query_local_mock,
    _find_mock_data_path,
    _load_mock_catalog,
    _prune_product_item,
    _execute_bigquery_search
)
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

def test_find_and_load_mock_catalog():
    """Verify path locator and catalog loading."""
    path = _find_mock_data_path()
    assert path.endswith("sample_catalog.json")
    catalog = _load_mock_catalog()
    assert len(catalog) >= 20

def test_prune_product_item():
    """Verify token pruning strips description fields when False and retains when True."""
    raw = {
        "sku": "TEST-1",
        "name": "Test Item",
        "shortDescription": "Short text",
        "longDescription": "Long text"
    }
    pruned = _prune_product_item(raw, include_descriptions=False)
    assert "shortDescription" not in pruned
    assert "longDescription" not in pruned

    retained = _prune_product_item(raw, include_descriptions=True)
    assert retained["shortDescription"] == "Short text"

@patch("google.cloud.bigquery.Client")
def test_execute_bigquery_search_mocked(mock_bq_client_class):
    """Verify SQL parameterized search execution and mapping."""
    mock_client = MagicMock()
    mock_job = MagicMock()
    
    mock_row = MagicMock()
    mock_row.sku = "TEST-SKU-1"
    mock_row.name = "Test Smartphone"
    mock_row.brand = "BrandX"
    mock_row.category = "Smartphones"
    mock_row.price = 799.0
    mock_row.originalPrice = 899.0
    mock_row.rating = 4.5
    mock_row.reviewCount = 100
    mock_row.shortDescription = "Desc"
    mock_row.longDescription = "Long Desc"
    mock_row.specifications = '{"display": "6.1 OLED"}'

    mock_job.result.return_value = [mock_row]
    mock_client.query.return_value = mock_job
    mock_bq_client_class.return_value = mock_client

    results = _execute_bigquery_search(
        project_id="test-proj",
        dataset="catalog",
        table="products",
        products=["Smartphone"],
        category="Smartphones",
        max_results=5,
        include_descriptions=False
    )
    assert len(results) == 1
    assert results[0]["sku"] == "TEST-SKU-1"
    assert results[0]["price"] == 799.0
    assert results[0]["specifications"] == {"display": "6.1 OLED"}
