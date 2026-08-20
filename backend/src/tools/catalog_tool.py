"""
BigQuery Catalog Tool for Google ADK Agent.
Provides parameterized SQL execution against BigQuery with retry logic,
token pruning, and deterministic offline mock fallback.
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional, Union
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from google.cloud import bigquery
from google.api_core.exceptions import (
    ServiceUnavailable,
    TooManyRequests,
    InternalServerError,
    BadGateway,
    GatewayTimeout
)
from backend.src.config import settings
from backend.src.models.schemas import CatalogQueryInput

logger = logging.getLogger("backend.src.tools.catalog_tool")

def _find_mock_data_path() -> str:
    """Dynamically search for sample_catalog.json across root and subdirectories."""
    candidate_paths = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "sample_catalog.json")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "sample_catalog.json")),
        os.path.abspath(os.path.join(os.getcwd(), "data", "sample_catalog.json")),
        os.path.abspath(os.path.join(os.getcwd(), "capstone", "project_5_ecommerce", "data", "sample_catalog.json")),
    ]
    for path in candidate_paths:
        if os.path.exists(path):
            return path
    return candidate_paths[0]

def _load_mock_catalog() -> List[Dict[str, Any]]:
    """Load local mock catalog JSON as fallback."""
    path = _find_mock_data_path()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def _prune_product_item(item: Dict[str, Any], include_descriptions: bool) -> Dict[str, Any]:
    """Helper to strip verbose description fields if include_descriptions is False."""
    item_copy = dict(item)
    if not include_descriptions:
        item_copy.pop("shortDescription", None)
        item_copy.pop("longDescription", None)
        item_copy.pop("short_description", None)
        item_copy.pop("long_description", None)
    return item_copy

def _query_local_mock(
    products: Union[List[str], CatalogQueryInput, Any], 
    category: Optional[str] = None, 
    max_results: int = 5,
    include_descriptions: bool = False
) -> List[Dict[str, Any]]:
    """Fallback local search over sample_catalog.json."""
    if isinstance(products, CatalogQueryInput) or hasattr(products, "products"):
        category = getattr(products, "category", category)
        max_results = getattr(products, "max_results", max_results)
        include_descriptions = getattr(products, "include_descriptions", include_descriptions)
        products = getattr(products, "products", [""])

    if not products:
        products = [""]

    catalog = _load_mock_catalog()
    matches = []

    # Clean product search terms
    terms = [p.lower().strip() for p in products if isinstance(p, str) and p.strip()]

    seen_skus = set()

    if not terms:
        for item in catalog:
            item_cat = item.get("category", "").lower()
            if category and category.lower() not in item_cat:
                continue
            matches.append(_prune_product_item(item, include_descriptions))
            if len(matches) >= max_results:
                break
    else:
        # Search for each term to ensure balanced multi-product retrieval
        for term in terms:
            for item in catalog:
                sku = item.get("sku", "")
                if sku in seen_skus:
                    continue
                item_name = item.get("name", "").lower()
                item_brand = item.get("brand", "").lower()
                item_sku = str(sku).lower()
                item_cat = item.get("category", "").lower()

                if category and category.lower() not in item_cat:
                    continue

                words = [w for w in term.replace("-", " ").split() if len(w) >= 2]
                if term in item_name or term in item_brand or term in item_sku or term in item_cat or (words and all(w in item_name or w in item_brand or w in item_sku for w in words)):
                    matches.append(_prune_product_item(item, include_descriptions))
                    seen_skus.add(sku)
                    break
            if len(matches) >= max_results:
                break

    return matches

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2.0),
    retry=retry_if_exception_type((ServiceUnavailable, TooManyRequests, InternalServerError, BadGateway, GatewayTimeout)),
    reraise=True
)
def _execute_bigquery_search(
    project_id: str,
    dataset: str,
    table: str,
    products: List[str],
    category: Optional[str] = None,
    max_results: int = 5,
    include_descriptions: bool = False
) -> List[Dict[str, Any]]:
    """Execute parameterized SQL query against BigQuery."""
    client = bigquery.Client(project=project_id)
    full_table = f"`{project_id}.{dataset}.{table}`"

    query_params = []
    where_clauses = []

    # Parameterize product search terms
    prod_filters = []
    for i, term in enumerate(products):
        if isinstance(term, str) and term.strip():
            param_name = f"prod_{i}"
            prod_filters.append(f"(LOWER(name) LIKE @{param_name} OR LOWER(brand) LIKE @{param_name} OR LOWER(sku) = @{param_name})")
            query_params.append(bigquery.ScalarQueryParameter(param_name, "STRING", f"%{term.strip().lower()}%"))

    if prod_filters:
        where_clauses.append(f"({' OR '.join(prod_filters)})")

    if category:
        where_clauses.append("LOWER(category) = @category")
        query_params.append(bigquery.ScalarQueryParameter("category", "STRING", category.strip().lower()))

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    query_params.append(bigquery.ScalarQueryParameter("limit_val", "INT64", max_results))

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
            longDescription,
            specifications
        FROM {full_table}
        {where_sql}
        LIMIT @limit_val
    """

    job_config = bigquery.QueryJobConfig(query_parameters=query_params)
    logger.info(f"Executing BigQuery Catalog Search with {len(products)} search terms.")
    query_job = client.query(sql, job_config=job_config)
    results = []
    for row in query_job.result():
        item = {
            "sku": row.sku,
            "name": row.name,
            "brand": row.brand,
            "category": row.category,
            "price": float(row.price),
            "originalPrice": float(row.originalPrice) if row.originalPrice is not None else None,
            "rating": float(row.rating) if row.rating is not None else None,
            "reviewCount": int(row.reviewCount) if row.reviewCount is not None else 0,
            "shortDescription": row.shortDescription if row.shortDescription else "",
            "longDescription": row.longDescription if row.longDescription else "",
            "specifications": json.loads(row.specifications) if isinstance(row.specifications, str) else (row.specifications or {})
        }
        results.append(_prune_product_item(item, include_descriptions))
    return results

def query_catalog(
    products: Union[List[str], CatalogQueryInput, Any],
    category: Optional[str] = None,
    max_results: int = 5,
    include_descriptions: bool = False
) -> List[Dict[str, Any]]:
    """
    Public Tool Seam: Search BigQuery electronics product catalog.
    
    Args:
        products: List of product names, models, or keywords (e.g. ['iPad Pro', 'Galaxy Tab'])
        category: Optional category filter (e.g. 'Tablets', 'Laptops')
        max_results: Maximum number of products to return (default 5)
        include_descriptions: If False, prunes verbose marketing blurbs to reduce reasoning token consumption.
        
    Returns:
        List of matching structured product dictionaries with pricing and specifications.
    """
    if isinstance(products, CatalogQueryInput) or hasattr(products, "products"):
        category = getattr(products, "category", category)
        max_results = getattr(products, "max_results", max_results)
        include_descriptions = getattr(products, "include_descriptions", include_descriptions)
        products = getattr(products, "products", [""])

    if not products:
        products = [""]

    if settings.environment in ("testing", "test", "development") and settings.use_mock_data_fallback:
        return _query_local_mock(
            products=products, 
            category=category, 
            max_results=max_results, 
            include_descriptions=include_descriptions
        )

    if settings.use_mock_data_fallback:
        try:
            return _execute_bigquery_search(
                project_id=settings.project_id,
                dataset=settings.bigquery_dataset,
                table=settings.bigquery_table,
                products=products,
                category=category,
                max_results=max_results,
                include_descriptions=include_descriptions
            )
        except Exception as e:
            logger.warning(f"BigQuery live call unavailable ({e}); utilizing local catalog cache.")
            return _query_local_mock(
                products=products, 
                category=category, 
                max_results=max_results, 
                include_descriptions=include_descriptions
            )

    return _execute_bigquery_search(
        project_id=settings.project_id,
        dataset=settings.bigquery_dataset,
        table=settings.bigquery_table,
        products=products,
        category=category,
        max_results=max_results,
        include_descriptions=include_descriptions
    )
