"""
BigQuery Catalog Query Tool for ADK Agent.
Executes parameterized SQL queries against catalog.products to eliminate hallucinations.
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPICallError

from backend.src.config import settings
from backend.src.models.schemas import CatalogQueryInput

logger = logging.getLogger(__name__)

# Fallback local data loader for sandbox/offline/test environments
_LOCAL_CATALOG_CACHE: Optional[List[Dict[str, Any]]] = None

def _get_local_catalog() -> List[Dict[str, Any]]:
    global _LOCAL_CATALOG_CACHE
    if _LOCAL_CATALOG_CACHE is None:
        data_path = os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "data", "sample_catalog.json"
        )
        if os.path.exists(data_path):
            with open(data_path, "r", encoding="utf-8") as f:
                _LOCAL_CATALOG_CACHE = json.load(f)
        else:
            _LOCAL_CATALOG_CACHE = []
    return _LOCAL_CATALOG_CACHE

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(GoogleAPICallError),
    reraise=True
)
def _query_bigquery(query_input: CatalogQueryInput) -> List[Dict[str, Any]]:
    """Execute parameterized SQL query against Google BigQuery."""
    client = bigquery.Client(project=settings.project_id)
    table_fqn = f"`{settings.project_id}.{settings.bigquery_dataset}.{settings.bigquery_table}`"

    search_patterns = [f"%{p.strip()}%" for p in query_input.products if p.strip()]
    if not search_patterns:
        return []

    sql = f"""
        SELECT 
            sku,
            name,
            brand,
            category,
            price,
            originalPrice,
            rating,
            reviewCount,
            shortDescription,
            specifications
        FROM {table_fqn}
        WHERE (
            name LIKE ANY (UNNEST(@search_patterns))
            OR brand LIKE ANY (UNNEST(@search_patterns))
            OR sku LIKE ANY (UNNEST(@search_patterns))
        )
    """

    query_params = [
        bigquery.ArrayQueryParameter("search_patterns", "STRING", search_patterns)
    ]

    if query_input.category:
        sql += " AND LOWER(category) = LOWER(@category)"
        query_params.append(bigquery.ScalarQueryParameter("category", "STRING", query_input.category))

    sql += " LIMIT @max_results"
    query_params.append(bigquery.ScalarQueryParameter("max_results", "INT64", query_input.max_results))

    job_config = bigquery.QueryJobConfig(query_parameters=query_params)
    logger.info(f"Executing BigQuery Catalog Search with patterns: {search_patterns}")
    
    query_job = client.query(sql, job_config=job_config)
    results = query_job.result()

    rows = []
    for row in results:
        item = dict(row)
        if isinstance(item.get("specifications"), str):
            try:
                item["specifications"] = json.loads(item["specifications"])
            except Exception:
                pass
        rows.append(item)
    return rows

def _query_local_mock(query_input: CatalogQueryInput) -> List[Dict[str, Any]]:
    """Deterministic local filter for offline development and unit tests."""
    catalog = _get_local_catalog()
    results = []
    query_terms = [p.lower().strip() for p in query_input.products if p.strip()]

    for item in catalog:
        item_text = f"{item.get('name', '')} {item.get('brand', '')} {item.get('sku', '')}".lower()
        if any(term in item_text for term in query_terms):
            if query_input.category:
                if item.get("category", "").lower() != query_input.category.lower():
                    continue
            results.append(item)

    return results[:query_input.max_results]

def query_catalog(
    products: List[str],
    attributes: Optional[List[str]] = None,
    category: Optional[str] = None,
    max_results: int = 5
) -> List[Dict[str, Any]]:
    """
    Search and retrieve structured product specifications and pricing from the catalog.
    
    Args:
        products: List of product names, models, or keywords to search (e.g. ['iPad Pro', 'Galaxy Tab S9']).
        attributes: Specific attributes requested for comparison (e.g. ['price', 'processor', 'ram']).
        category: Optional category filter (e.g. 'Tablets', 'Laptops').
        max_results: Maximum number of products to return (default 5).

    Returns:
        A list of dictionary objects with accurate product specifications, SKUs, and prices.
    """
    params = CatalogQueryInput(
        products=products,
        attributes=attributes,
        category=category,
        max_results=max_results
    )

    try:
        if not settings.use_mock_data_fallback:
            return _query_bigquery(params)
        else:
            try:
                return _query_bigquery(params)
            except Exception as e:
                logger.warning(f"BigQuery live call unavailable ({e}); utilizing local catalog cache.")
                return _query_local_mock(params)
    except Exception as e:
        logger.error(f"Catalog query failed: {e}")
        return _query_local_mock(params)
