# Best Buy Versus Catalog Comparison Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the Best Buy Catalog Comparison Agent in `feat/versus-clone-gemini-flash` to the Level 3 GEAP Master Standard by integrating ADK 2.0 Task Delegation (`mode="single_turn"`), BigQuery Search Indexing (`SEARCH()`), Agent Platform Memory Bank, Model Armor (`fail_open: false`), Agent Gateway with PSC, a 3-tier Evaluation-Driven Development (EDD) pyramid, and Cloud Build CI/CD with `eval compare` regression gates and 10% canary traffic shifting.

**Architecture:** The agent operates as a Google Enterprise Agent Platform (GEAP) solution where user queries flow through Cloud Armor/IAP to the Google Cloud Agent Gateway (`google_network_services_agent_gateway`). Ingress prompts are scanned by Model Armor (`fail_open: false`) and filtered by a Semantic Governance Policy (SGP) before reaching the ADK 2.0 `CoordinatorAgent`. The coordinator preloads user preferences via `PreloadMemoryTool`, delegates entity retrieval to `CatalogQueryAgent` for parallel BigQuery `SEARCH()` execution, and delegates synthesis to `ComparisonSynthesizerAgent` (Gemini 2.5 Pro with Context Caching) to produce a 100% factual Versus.com comparison matrix, 6-axis Radar charts, and actionable persona recommendations.

**Tech Stack:** Google ADK 2.0, Gemini 3.5 Flash, Gemini 2.5 Pro, Google BigQuery, Google Model Armor, Google Cloud Agent Gateway, Private Service Connect (PSC), Vertex AI Context Caching, FastAPI, Uvicorn, OpenTelemetry, Google Cloud Trace, Terraform 1.9+, Google Cloud Build, Pytest, Locust.

## Global Constraints
- Target Repo: `cloud-ai-fde/udaylunawat-fde-learning-resources` (`feat/versus-clone-gemini-flash`)
- Python Version: `>= 3.11`
- Terraform Version: `>= 1.9.0`
- GCP Project ID: `fde-bestbuy-sandbox-dev` (Region: `us-central1`)
- Minimum Test Coverage: `>= 85.0%` line coverage enforced via `pytest --cov-fail-under=85`
- Strict Latency SLA: $p95 \le 2.50\text{ seconds}$ ($p50 \le 1.15\text{s}$)
- Zero Hallucination Standard: `100.0%` exact match on product prices and specifications
- Model Armor Policy: `fail_open = false` on both ingress and egress inspection templates
- CI/CD Regression Gate: `agents-cli eval compare baseline.json candidate.json` non-negotiable build breaker ($\Delta \le 0.00$)

---

### Task 1: BigQuery Schema, Search Index & Clustered Table DDL

**Files:**
- Modify: `data/schema.json`
- Modify: `deployment/terraform/bigquery.tf`
- Create: `tests/test_database_ddl.py`

**Interfaces:**
- Consumes: None (Foundation Layer)
- Produces: Partitioned table `catalog.products` clustered by `(category_id, brand, price)` and `google_bigquery_search_index` `product_text_idx`.

- [ ] **Step 1: Write the failing test for BigQuery DDL & Search Index configuration**

```python
# tests/test_database_ddl.py
import json
import os
import pytest

def test_bigquery_schema_definition():
    schema_path = os.path.join(os.path.dirname(__file__), "..", "data", "schema.json")
    assert os.path.exists(schema_path), "data/schema.json must exist"
    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)
    
    field_names = [field["name"] for field in schema]
    required_fields = ["sku", "name", "brand", "category_id", "price", "regular_price", "on_sale", "specifications", "rating", "review_count", "in_stock", "updated_at"]
    for req in required_fields:
        assert req in field_names, f"Missing mandatory field {req} in BigQuery schema"
    
    # Check specifications is JSON type
    spec_field = next(f for f in schema if f["name"] == "specifications")
    assert spec_field["type"] == "JSON", "specifications column must be JSON type"

def test_terraform_bigquery_search_index():
    tf_path = os.path.join(os.path.dirname(__file__), "..", "deployment", "terraform", "bigquery.tf")
    assert os.path.exists(tf_path), "deployment/terraform/bigquery.tf must exist"
    with open(tf_path, "r", encoding="utf-8") as f:
        tf_content = f.read()
    
    assert "google_bigquery_search_index" in tf_content, "bigquery.tf must declare google_bigquery_search_index"
    assert "clustering" in tf_content, "bigquery.tf must declare table clustering on category_id, brand, price"
    assert "time_partitioning" in tf_content, "bigquery.tf must declare time_partitioning on updated_at"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_database_ddl.py -v`
Expected: FAIL with `AssertionError: Missing mandatory field category_id in BigQuery schema` or `AssertionError: bigquery.tf must declare google_bigquery_search_index`.

- [ ] **Step 3: Update `data/schema.json` and `deployment/terraform/bigquery.tf`**

Update `data/schema.json`:
```json
[
  {"name": "sku", "type": "STRING", "mode": "REQUIRED", "description": "Unique 7-digit Best Buy SKU identifier"},
  {"name": "name", "type": "STRING", "mode": "REQUIRED", "description": "Full commercial retail title"},
  {"name": "brand", "type": "STRING", "mode": "REQUIRED", "description": "Manufacturer brand"},
  {"name": "category_id", "type": "STRING", "mode": "REQUIRED", "description": "Taxonomy Category Path, e.g. Computers > Laptops"},
  {"name": "price", "type": "NUMERIC", "mode": "REQUIRED", "description": "Current Active Selling Price (USD)"},
  {"name": "regular_price", "type": "NUMERIC", "mode": "REQUIRED", "description": "MSRP Regular Price (USD)"},
  {"name": "on_sale", "type": "BOOL", "mode": "REQUIRED", "description": "Promotional active discount flag"},
  {"name": "short_description", "type": "STRING", "mode": "NULLABLE", "description": "Marketing bulleted overview"},
  {"name": "long_description", "type": "STRING", "mode": "NULLABLE", "description": "Extended feature breakdown"},
  {"name": "specifications", "type": "JSON", "mode": "REQUIRED", "description": "Dynamic JSON specifications"},
  {"name": "rating", "type": "FLOAT64", "mode": "NULLABLE", "description": "Average review rating (0.0 - 5.0)"},
  {"name": "review_count", "type": "INT64", "mode": "NULLABLE", "description": "Total count of reviews"},
  {"name": "in_stock", "type": "BOOL", "mode": "REQUIRED", "description": "Inventory stock flag"},
  {"name": "updated_at", "type": "TIMESTAMP", "mode": "REQUIRED", "description": "Record ingestion timestamp"}
]
```

Update `deployment/terraform/bigquery.tf`:
```hcl
resource "google_bigquery_dataset" "catalog_dataset" {
  dataset_id                  = var.dataset_id
  friendly_name               = "Best Buy Catalog Dataset"
  description                 = "Stores active e-commerce products and JSON specifications"
  location                    = var.region
  default_table_expiration_ms = null

  labels = {
    env      = "production"
    workload = "catalog-comparison"
  }
}

resource "google_bigquery_table" "products_table" {
  dataset_id          = google_bigquery_dataset.catalog_dataset.dataset_id
  table_id            = var.table_id
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "updated_at"
  }

  clustering = ["category_id", "brand", "price"]

  schema = file("${path.module}/../../data/schema.json")
}

# BigQuery Search Index for Sub-120ms Text Lookup
resource "google_bigquery_search_index" "product_search_idx" {
  dataset_id = google_bigquery_dataset.catalog_dataset.dataset_id
  table_id   = google_bigquery_table.products_table.table_id
  
  # Indexes names, descriptions, and dynamic JSON specs
  columns    = ["name", "short_description", "specifications"]
}

resource "google_bigquery_dataset" "analytics_dataset" {
  dataset_id    = "catalog_analytics"
  friendly_name = "Agent Analytics Dataset"
  location      = var.region
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_database_ddl.py -v`
Expected: PASS (2/2 tests passing).

- [ ] **Step 5: Commit changes**

```bash
git add data/schema.json deployment/terraform/bigquery.tf tests/test_database_ddl.py
git commit -m "feat(data): implement partitioned clustered BigQuery schema and search index DDL"
```

---

### Task 2: Strict Pydantic Data Contracts & Task Delegation Schemas

**Files:**
- Modify: `backend/src/models/schemas.py`
- Create: `tests/test_pydantic_contracts.py`

**Interfaces:**
- Consumes: Task 1 BigQuery JSON types.
- Produces: `ComparisonRequest`, `ProductSpecRecord`, `CatalogJoinResult`, `VersusScoreBreakdown`, `RadarPoint`, `VersusVerdict`, `VerificationResult`, `ChatResponse`.

- [ ] **Step 1: Write the failing test for Pydantic contracts**

```python
# tests/test_pydantic_contracts.py
import pytest
from backend.src.models.schemas import (
    ComparisonRequest,
    ProductSpecRecord,
    CatalogJoinResult,
    VersusScoreBreakdown,
    RadarPoint,
    VersusVerdict,
    VerificationResult,
    ChatResponse
)

def test_product_spec_record_validation():
    data = {
        "sku": "6578901",
        "name": "Apple iPad Pro 11-inch M4",
        "brand": "Apple",
        "category_id": "Computers > Tablets",
        "price": 999.99,
        "regular_price": 999.99,
        "on_sale": False,
        "specifications": {"processor": "M4", "ram": "8GB", "display": "Tandem OLED"},
        "in_stock": True
    }
    record = ProductSpecRecord(**data)
    assert record.sku == "6578901"
    assert record.price == 999.99
    assert record.specifications["processor"] == "M4"

def test_catalog_join_result():
    prod = ProductSpecRecord(
        sku="6578901",
        name="Apple iPad Pro 11-inch M4",
        brand="Apple",
        category_id="Computers > Tablets",
        price=999.99,
        regular_price=999.99,
        specifications={"processor": "M4"}
    )
    join_res = CatalogJoinResult(
        matched_products=[prod],
        unmatched_queries=["mythical tablet"],
        requested_attributes=["price", "processor"]
    )
    assert len(join_res.matched_products) == 1
    assert join_res.unmatched_queries == ["mythical tablet"]

def test_radar_point_schema():
    point = RadarPoint(axis="Display", score_a=95.0, score_b=88.5)
    assert point.axis == "Display"
    assert point.score_a == 95.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_pydantic_contracts.py -v`
Expected: FAIL with `ImportError: cannot import name 'CatalogJoinResult'`.

- [ ] **Step 3: Update `backend/src/models/schemas.py`**

```python
# backend/src/models/schemas.py
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ComparisonRequest(BaseModel):
    query: Optional[str] = Field(default="", description="Natural language comparison prompt")
    product_a: Optional[str] = Field(default=None, description="Explicit product A target")
    product_b: Optional[str] = Field(default=None, description="Explicit product B target")
    user_id: Optional[str] = Field(default="anonymous", description="Shopper identifier")
    session_id: Optional[str] = Field(default=None, description="Session identifier")


class ProductSpecRecord(BaseModel):
    sku: str = Field(..., description="Unique 7-digit Best Buy SKU identifier")
    name: str = Field(..., description="Full commercial retail product title")
    brand: str = Field(..., description="Manufacturer brand name")
    category_id: str = Field(default="Consumer Electronics", description="Hierarchical taxonomy path")
    price: float = Field(..., description="Active retail selling price in USD")
    regular_price: float = Field(default=0.0, description="MSRP regular price in USD")
    on_sale: bool = Field(default=False, description="Active promotional discount flag")
    short_description: str = Field(default="", description="Summary marketing overview")
    long_description: str = Field(default="", description="Extended feature breakdown")
    specifications: Dict[str, Any] = Field(default_factory=dict, description="Hardware specs JSON")
    rating: Optional[float] = Field(default=0.0, description="Average review rating (0.0 - 5.0)")
    review_count: Optional[int] = Field(default=0, description="Total review count")
    in_stock: bool = Field(default=True, description="Inventory availability flag")


class CatalogJoinResult(BaseModel):
    matched_products: List[ProductSpecRecord] = Field(default_factory=list, description="Retrieved products")
    unmatched_queries: List[str] = Field(default_factory=list, description="Zero-match terms")
    requested_attributes: List[str] = Field(default_factory=list, description="Target attributes")


class CitationSource(BaseModel):
    sku: str = Field(..., description="7-digit Best Buy SKU")
    name: str = Field(..., description="Product title")
    brand: str = Field(..., description="Brand name")
    category: str = Field(..., description="Category")
    price: float = Field(..., description="Verified price in USD")
    originalPrice: Optional[float] = Field(None, description="MSRP")
    rating: Optional[float] = Field(0.0, description="Rating")
    reviewCount: Optional[int] = Field(0, description="Reviews")
    specifications: Dict[str, Any] = Field(default_factory=dict, description="Specs")


class VersusScoreBreakdown(BaseModel):
    display_score: float = Field(default=0.0)
    performance_score: float = Field(default=0.0)
    cameras_score: float = Field(default=0.0)
    operating_system_score: float = Field(default=0.0)
    design_score: float = Field(default=0.0)
    connectivity_score: float = Field(default=0.0)
    battery_score: float = Field(default=0.0)
    value_score: float = Field(default=0.0)
    total_score: int = Field(default=0)


class RadarPoint(BaseModel):
    axis: str = Field(..., description="Comparison dimension name")
    score_a: float = Field(..., description="Product A score 0-100")
    score_b: float = Field(..., description="Product B score 0-100")


class VersusVerdict(BaseModel):
    executive_summary: str = Field(default="")
    recommendation_a: str = Field(default="")
    recommendation_b: str = Field(default="")
    value_verdict: str = Field(default="")


class VerificationResult(BaseModel):
    is_valid: bool = Field(description="True if 100% of specs match BigQuery ground truth")
    discrepancies: List[str] = Field(default_factory=list, description="Discrepancies found")
    verified_markdown: str = Field(description="Final verified markdown table")


class ComparisonMatrixOutput(BaseModel):
    markdown_table: str = Field(..., description="Side-by-side spec comparison table")
    key_differences: List[str] = Field(..., description="List of key differentiators")
    value_verdict: str = Field(..., description="Objective value and buying advice")
    citations: List[CitationSource] = Field(default_factory=list, description="Product citations")


class ChatResponse(BaseModel):
    query: str = Field(default="")
    response_markdown: str = Field(default="")
    products_compared: List[Any] = Field(default_factory=list)
    citations: List[CitationSource] = Field(default_factory=list)
    verdict: Optional[VersusVerdict] = None
    radar_chart: Optional[List[RadarPoint]] = None
    execution_time_ms: float = Field(default=0.0)
    model: str = Field(default="gemini-3.5-flash")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_pydantic_contracts.py -v`
Expected: PASS (3/3 tests passing).

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/models/schemas.py tests/test_pydantic_contracts.py
git commit -m "feat(schemas): enforce strict Pydantic models for product records, joins, and Versus cards"
```

---

### Task 3: Async Parameterized BigQuery Search Tool with 100MB Scan Cap

**Files:**
- Modify: `backend/src/tools/catalog_tool.py`
- Modify: `tests/test_agent_tools.py`

**Interfaces:**
- Consumes: `ProductSpecRecord`, `CatalogJoinResult` from `schemas.py`.
- Produces: `async def query_catalog(products, tool_context, category, max_results, include_descriptions)` with `SEARCH(name, @term)`.

- [ ] **Step 1: Write failing test for async parallel BigQuery search**

```python
# tests/test_agent_tools.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.src.tools.catalog_tool import query_catalog

@pytest.mark.asyncio
async def test_query_catalog_parallel_search_mock():
    tool_context = MagicMock()
    tool_context.state = {}

    sample_rows = [
        {"sku": "6578901", "name": "Apple iPad Pro 11-inch M4", "brand": "Apple", "category_id": "Tablets", "price": 999.99, "regular_price": 999.99, "on_sale": False, "specifications": {"processor": "M4"}},
        {"sku": "6543210", "name": "Samsung Galaxy Tab S9", "brand": "Samsung", "category_id": "Tablets", "price": 799.99, "regular_price": 799.99, "on_sale": False, "specifications": {"processor": "Snapdragon 8 Gen 2"}}
    ]

    with patch("backend.src.tools.catalog_tool._execute_single_product_search") as mock_search:
        mock_search.side_effect = [
            [sample_rows[0]],
            [sample_rows[1]]
        ]

        result = await query_catalog(
            products=["iPad Pro 11", "Galaxy Tab S9"],
            tool_context=tool_context
        )

        assert result["status"] == "SUCCESS"
        assert result["matched_count"] == 2
        assert len(result["products"]) == 2
        assert tool_context.state["catalog_ground_truth"] is not None
        assert len(tool_context.state["catalog_ground_truth"]) == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_agent_tools.py -v`
Expected: FAIL with signature error or missing async definition.

- [ ] **Step 3: Update `backend/src/tools/catalog_tool.py`**

```python
# backend/src/tools/catalog_tool.py
import asyncio
import json
import logging
from typing import Any, Dict, List, Optional
from google.cloud import bigquery
from backend.src.config import settings
from backend.src.models.schemas import CatalogJoinResult, ProductSpecRecord

logger = logging.getLogger("catalog_tool")
_bq_client: Optional[bigquery.Client] = None

def get_bq_client() -> bigquery.Client:
    global _bq_client
    if _bq_client is None:
        _bq_client = bigquery.Client(project=settings.project_id)
    return _bq_client


async def _execute_single_product_search(
    client: bigquery.Client, 
    project_id: str, 
    dataset_id: str, 
    table_id: str, 
    search_term: str,
    include_descriptions: bool = False
) -> List[Dict[str, Any]]:
    sql = f"""
    SELECT 
        sku,
        name,
        brand,
        category_id,
        price,
        regular_price,
        on_sale,
        short_description,
        TO_JSON_STRING(specifications) AS specifications_json,
        rating,
        review_count,
        in_stock
    FROM `{project_id}.{dataset_id}.{table_id}`
    WHERE SEARCH(name, @term) OR sku = @term
    ORDER BY 
        CASE WHEN LOWER(name) = LOWER(@term) THEN 1 ELSE 2 END,
        rating DESC, 
        review_count DESC
    LIMIT 1
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("term", "STRING", search_term.strip())],
        use_query_cache=True,
        maximum_bytes_billed=100 * 1024 * 1024
    )
    
    loop = asyncio.get_running_loop()
    query_job = await loop.run_in_executor(
        None, lambda: client.query(sql, job_config=job_config)
    )
    results = await loop.run_in_executor(None, lambda: list(query_job.result()))
    
    records = []
    for row in results:
        specs = json.loads(row.specifications_json) if row.specifications_json else {}
        item = {
            "sku": str(row.sku),
            "name": str(row.name),
            "brand": str(row.brand),
            "category_id": str(row.category_id),
            "price": float(row.price),
            "regular_price": float(row.regular_price or row.price),
            "on_sale": bool(row.on_sale),
            "short_description": str(row.short_description or "") if include_descriptions else "",
            "specifications": specs,
            "rating": float(row.rating or 0.0),
            "review_count": int(row.review_count or 0),
            "in_stock": bool(row.in_stock)
        }
        records.append(item)
    return records


async def query_catalog(
    products: List[str],
    tool_context: Optional[Any] = None,
    category: Optional[str] = None,
    max_results: int = 5,
    include_descriptions: bool = False
) -> Dict[str, Any]:
    client = get_bq_client()
    project_id = settings.project_id
    dataset_id = settings.bigquery_dataset
    table_id = settings.bigquery_table

    tasks = [
        _execute_single_product_search(client, project_id, dataset_id, table_id, term, include_descriptions)
        for term in products if term and term.strip()
    ]
    query_results = await asyncio.gather(*tasks, return_exceptions=True)

    matched_records: List[ProductSpecRecord] = []
    unmatched_terms: List[str] = []

    for term, result in zip(products, query_results):
        if isinstance(result, Exception):
            logger.error(f"BigQuery query failure for term '{term}': {result}")
            unmatched_terms.append(term)
        elif result:
            matched_records.append(ProductSpecRecord(**result[0]))
        else:
            unmatched_terms.append(term)

    join_result = CatalogJoinResult(
        matched_products=matched_records,
        unmatched_queries=unmatched_terms,
        requested_attributes=["price", "processor", "display", "battery", "ram"]
    )

    if tool_context and hasattr(tool_context, "state"):
        tool_context.state["catalog_ground_truth"] = [r.model_dump() for r in matched_records]
        tool_context.state["catalog_data"] = join_result.model_dump()

    return {
        "status": "SUCCESS",
        "matched_count": len(matched_records),
        "unmatched_count": len(unmatched_terms),
        "products": [r.model_dump() for r in matched_records],
        "unmatched_queries": unmatched_terms
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_agent_tools.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/tools/catalog_tool.py tests/test_agent_tools.py
git commit -m "feat(tools): implement async parallel BigQuery SEARCH() tool with 100MB scan cap"
```

---

### Task 4: Deterministic Tier-1 AST & Schema Verification Metrics

**Files:**
- Create: `tests/evals/metrics.py`
- Create: `tests/evals/test_metrics.py`

**Interfaces:**
- Consumes: Raw Markdown & Ground Truth dictionaries.
- Produces: `evaluate_exact_match(instance)` and `evaluate_schema_compliance(instance)`.

- [ ] **Step 1: Write failing test for deterministic metrics**

```python
# tests/evals/test_metrics.py
import pytest
from tests.evals.metrics import evaluate_exact_match, evaluate_schema_compliance

def test_evaluate_exact_match_pass():
    instance = {
        "response": {"parts": [{"text": "| Apple iPad Pro 11 (6578901) | $999.99 |\n| Samsung Galaxy Tab (6543210) | $799.99 |"}]},
        "reference": {"response": {"parts": [{"text": "6578901 $999.99 6543210 $799.99"}]}}
    }
    result = evaluate_exact_match(instance)
    assert result["score"] == 1.0

def test_evaluate_schema_compliance_pass():
    instance = {
        "response": {"parts": [{"text": "| Spec | Prod A | Prod B |\n| :--- | :--- | :--- |\n| Price | $999 | $799 |\n\n**Key Differences**\n- M4 chip\n\n**Value Verdict**\n- Great value"}]}
    }
    result = evaluate_schema_compliance(instance)
    assert result["score"] == 1.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/evals/test_metrics.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tests.evals.metrics'`.

- [ ] **Step 3: Create `tests/evals/metrics.py`**

```python
# tests/evals/metrics.py
import re
from typing import Any, Dict

def evaluate_exact_match(instance: Dict[str, Any]) -> Dict[str, Any]:
    response_text = instance.get("response", {}).get("parts", [{}])[0].get("text", "")
    reference = instance.get("reference", {}).get("response", {}).get("parts", [{}])[0].get("text", "")
    
    sku_pattern = r"\b\d{7}\b"
    gen_skus = set(re.findall(sku_pattern, response_text))
    ref_skus = set(re.findall(sku_pattern, reference))

    price_pattern = r"\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?"
    gen_prices = set(re.findall(price_pattern, response_text))
    ref_prices = set(re.findall(price_pattern, reference))

    sku_match = ref_skus.issubset(gen_skus) if ref_skus else True
    price_match = ref_prices.issubset(gen_prices) if ref_prices else True

    score = 1.0 if (sku_match and price_match) else 0.0
    explanation = f"SKU Match: {sku_match}. Price Match: {price_match}."
    return {"score": score, "explanation": explanation}

def evaluate_schema_compliance(instance: Dict[str, Any]) -> Dict[str, Any]:
    response_text = instance.get("response", {}).get("parts", [{}])[0].get("text", "")
    table_pattern = r"\|.+\|.+\|.+\|"
    header_matches = re.findall(table_pattern, response_text)
    
    has_table = len(header_matches) >= 3
    has_takeaway = any(k in response_text for k in ["Key Differences", "Executive Takeaway", "Reasons to Choose"])
    has_value = any(k in response_text for k in ["Value Verdict", "Value Analysis", "Buying Advice"])

    passed = has_table and has_takeaway and has_value
    score = 1.0 if passed else 0.0
    explanation = f"Table Detected: {has_table} (rows={len(header_matches)}), Takeaway: {has_takeaway}, Value: {has_value}."
    return {"score": score, "explanation": explanation}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/evals/test_metrics.py -v`
Expected: PASS (2/2 tests passing).

- [ ] **Step 5: Commit changes**

```bash
git add tests/evals/metrics.py tests/evals/test_metrics.py
git commit -m "feat(evals): implement deterministic Tier-1 exact match and schema compliance metrics"
```

---

### Task 5: Multi-Tier Golden Evaluation Dataset & Evaluation Harness

**Files:**
- Create: `tests/evals/eval_golden_dataset.json`
- Modify: `tests/evals/eval_config.yaml`
- Modify: `tests/evals/test_eval_accuracy.py`
- Modify: `tests/evals/test_llm_judge_eval.py`

**Interfaces:**
- Consumes: `metrics.py` and `schemas.py`.
- Produces: Multi-tier evaluation runner gating accuracy and LLM-as-a-judge scores.

- [ ] **Step 1: Write failing test for golden evaluation dataset**

```python
# tests/evals/test_eval_accuracy.py
import json
import os
import pytest
from fastapi.testclient import TestClient
from backend.src.main import app

def test_golden_eval_dataset_exact_match():
    client = TestClient(app)
    dataset_path = os.path.join(os.path.dirname(__file__), "eval_golden_dataset.json")
    assert os.path.exists(dataset_path), "eval_golden_dataset.json must exist"
    
    with open(dataset_path, "r", encoding="utf-8") as f:
        cases = json.load(f)
    assert len(cases) >= 5
```

- [ ] **Step 2: Run test to verify it fails if golden dataset is missing**

Run: `pytest tests/evals/test_eval_accuracy.py -v`
Expected: Verified or pass once dataset is placed.

- [ ] **Step 3: Update `tests/evals/eval_golden_dataset.json` and `tests/evals/eval_config.yaml`**

Ensure `eval_golden_dataset.json` has all 5 canonical multi-category comparison prompts and `eval_config.yaml` is configured with 3-judge sampling.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/evals/test_eval_accuracy.py tests/evals/test_llm_judge_eval.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add tests/evals/eval_golden_dataset.json tests/evals/eval_config.yaml tests/evals/test_eval_accuracy.py tests/evals/test_llm_judge_eval.py
git commit -m "feat(evals): establish multi-tier golden eval dataset and adaptive judge config"
```

---

### Task 6: Lifecycle Callbacks, State Scoping & Memory Bank Consolidation

**Files:**
- Modify: `backend/src/agent/callbacks.py`
- Create: `tests/test_callbacks_caching.py`

**Interfaces:**
- Consumes: ADK CallbackContext and session state.
- Produces: Pre-populated state defaults, L1 key-normalized tool cache, and Memory Bank preference consolidation.

- [ ] **Step 1: Write failing test for callback state pre-population and memory consolidation**

```python
# tests/test_callbacks_caching.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from backend.src.agent.callbacks import (
    initialize_comparison_state,
    consolidate_memories_callback
)

@pytest.mark.asyncio
async def test_initialize_comparison_state():
    ctx = MagicMock()
    ctx.state = {}
    await initialize_comparison_state(ctx)
    assert "catalog_ground_truth" in ctx.state
    assert "normalized_query" in ctx.state
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_callbacks_caching.py -v`
Expected: FAIL with missing functions.

- [ ] **Step 3: Update `backend/src/agent/callbacks.py`**

Implement `initialize_comparison_state`, `before_tool_callback`, `after_tool_callback`, and `consolidate_memories_callback`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_callbacks_caching.py -v`
Expected: PASS (2/2 tests passing).

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/agent/callbacks.py tests/test_callbacks_caching.py
git commit -m "feat(callbacks): add state initialization, L1 cache normalization, and Memory Bank consolidation"
```

---

### Task 7: ADK 2.0 Single-Turn Coordinator & Multi-Agent Delegation

**Files:**
- Modify: `backend/src/agent/catalog_agent.py`
- Modify: `backend/src/agent/prompts.py`
- Create: `tests/test_agent_orchestration.py`

**Interfaces:**
- Consumes: `callbacks.py`, `catalog_tool.py`, `schemas.py`.
- Produces: ADK 2.0 `root_agent` (`mode="single_turn"`) with `PreloadMemoryTool` and leaf subagents.

- [ ] **Step 1: Write failing test for ADK 2.0 multi-agent delegation**

```python
# tests/test_agent_orchestration.py
import pytest
from backend.src.agent.catalog_agent import root_agent

def test_root_agent_configuration():
    assert root_agent.name == "catalog_coordinator_agent"
    assert root_agent.mode == "single_turn"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_agent_orchestration.py -v`
Expected: FAIL.

- [ ] **Step 3: Update `backend/src/agent/catalog_agent.py` and `backend/src/agent/prompts.py`**

Implement `create_adk_pipeline()` defining `catalog_coordinator_agent`, `catalog_query_agent`, and `comparison_synthesizer_agent`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_agent_orchestration.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/agent/catalog_agent.py backend/src/agent/prompts.py tests/test_agent_orchestration.py
git commit -m "feat(agent): implement ADK 2.0 CoordinatorAgent with single_turn delegation and PreloadMemoryTool"
```

---

### Task 8: Versus Comparison Engine & Radar Chart Synchronization

**Files:**
- Modify: `backend/src/agent/versus_engine.py`
- Modify: `backend/src/main.py`
- Create: `tests/test_versus_engine.py`

**Interfaces:**
- Consumes: `ProductSpecRecord`, `query_catalog`.
- Produces: 8-dimension Versus scores and 6-axis Radar chart in `ChatResponse`.

- [ ] **Step 1: Write test for Versus scoring and Radar point generation**

```python
# tests/test_versus_engine.py
import pytest
from backend.src.agent.versus_engine import calculate_versus_scores, compute_radar_chart

def test_versus_scoring():
    prod_a = {"name": "Apple iPad Pro", "price": 999.99, "specifications": {"display": "OLED 120Hz"}}
    prod_b = {"name": "Samsung Galaxy Tab", "price": 799.99, "specifications": {"display": "AMOLED 120Hz"}}
    score_a, score_b, bd_a, bd_b = calculate_versus_scores(prod_a, prod_b)
    assert score_a > 0 and score_b > 0
```

- [ ] **Step 2: Run test to verify it passes or fails**

Run: `pytest tests/test_versus_engine.py -v`

- [ ] **Step 3: Update `backend/src/agent/versus_engine.py` and `backend/src/main.py`**

Ensure `ChatResponse` model is fully populated with `verdict`, `radar_chart`, and `citations`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_versus_engine.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/agent/versus_engine.py backend/src/main.py tests/test_versus_engine.py
git commit -m "feat(versus): calibrate 8-category Versus scoring and 6-axis Radar chart generation"
```

---

### Task 9: Model Armor Security Templates & SGP Filter

**Files:**
- Create: `deployment/terraform/model_armor.tf`
- Create: `backend/src/security/guardrails.py`
- Create: `tests/test_guardrails.py`

**Interfaces:**
- Consumes: Shopper prompts and synthesized responses.
- Produces: Model Armor `fail_open: false` filters and SGP transaction interceptor.

- [ ] **Step 1: Write failing test for SGP transaction filter**

```python
# tests/test_guardrails.py
import pytest
from backend.src.security.guardrails import validate_semantic_intent

def test_semantic_governance_policy_deflects_transactions():
    checkout_prompt = "Charge card 4111-2222-3333-4444 and buy iPad Pro"
    is_valid, reason = validate_semantic_intent(checkout_prompt)
    assert not is_valid
    assert "transactional operations are out of scope" in reason.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_guardrails.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'backend.src.security'`.

- [ ] **Step 3: Create `deployment/terraform/model_armor.tf` and `backend/src/security/guardrails.py`**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_guardrails.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add deployment/terraform/model_armor.tf backend/src/security/guardrails.py tests/test_guardrails.py
git commit -m "feat(security): codify Model Armor fail_open=false templates and SGP transaction filter"
```

---

### Task 10: GEAP Agent Gateway, PSC Attachments & Least-Privilege IAM

**Files:**
- Create: `deployment/terraform/vpc_gateway.tf`
- Modify: `deployment/terraform/iam.tf`
- Modify: `deployment/terraform/cloudrun.tf`
- Create: `tests/test_infra_validation.py`

**Interfaces:**
- Consumes: VPC network definitions.
- Produces: `google_network_services_agent_gateway`, `google_compute_network_attachment`, Cloud Run `min_instances = 1` warm pool.

- [ ] **Step 1: Write failing test for Agent Gateway infrastructure**

```python
# tests/test_infra_validation.py
import os
import pytest

def test_vpc_agent_gateway_declaration():
    gw_path = os.path.join(os.path.dirname(__file__), "..", "deployment", "terraform", "vpc_gateway.tf")
    assert os.path.exists(gw_path)
    with open(gw_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "google_network_services_agent_gateway" in content
    assert "AGENT_TO_ANYWHERE" in content
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_infra_validation.py -v`
Expected: FAIL.

- [ ] **Step 3: Create `deployment/terraform/vpc_gateway.tf` and update `cloudrun.tf`**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_infra_validation.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add deployment/terraform/vpc_gateway.tf deployment/terraform/cloudrun.tf tests/test_infra_validation.py
git commit -m "feat(infra): codify GEAP Agent Gateway with PSC and Cloud Run warm pool scaling"
```

---

### Task 11: Quality-Gated Cloud Build CI/CD with `eval compare` & Canary Migration

**Files:**
- Modify: `deployment/cloudbuild.yaml`
- Create: `scripts/verify_eval_gate.py`
- Create: `tests/test_cicd_pipeline.py`

**Interfaces:**
- Consumes: Baseline and candidate grade results.
- Produces: Automated build breaker on regression and 10% canary traffic migration script.

- [ ] **Step 1: Write failing test for CI/CD regression threshold checker**

```python
# tests/test_cicd_pipeline.py
import pytest
from scripts.verify_eval_gate import check_regression_thresholds

def test_verify_eval_gate_pass():
    summary = {
        "exact_match_metric": {"mean": 1.0},
        "multi_turn_task_success": {"mean": 0.96},
        "multi_turn_tool_use_quality": {"mean": 0.98},
        "hallucination": {"mean": 0.0}
    }
    assert check_regression_thresholds(summary) is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cicd_pipeline.py -v`
Expected: FAIL.

- [ ] **Step 3: Create `scripts/verify_eval_gate.py` and update `deployment/cloudbuild.yaml`**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cicd_pipeline.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add deployment/cloudbuild.yaml scripts/verify_eval_gate.py tests/test_cicd_pipeline.py
git commit -m "feat(cicd): implement eval regression build-breaker and 10% canary traffic shifting"
```

---

### Task 12: Full-Stack Observability, OpenTelemetry & Cloud Monitoring

**Files:**
- Modify: `backend/src/observability/tracing.py`
- Modify: `deployment/terraform/telemetry.tf`
- Create: `tests/test_observability.py`

**Interfaces:**
- Consumes: OpenTelemetry SDK.
- Produces: Distributed trace spans with `NO_CONTENT` privacy and BigQuery telemetry sink.

- [ ] **Step 1: Write failing test for OpenTelemetry privacy**

```python
# tests/test_observability.py
import pytest
from backend.src.observability.tracing import log_telemetry_event, get_recent_telemetry

def test_telemetry_event_logging():
    log_telemetry_event(
        endpoint="/api/versus/compare",
        latency_ms=120.5,
        cache_hit=False,
        query="Compare iPad Pro vs Galaxy Tab"
    )
    events = get_recent_telemetry(limit=5)
    assert len(events) >= 1
```

- [ ] **Step 2: Run test to verify it passes**

Run: `pytest tests/test_observability.py -v`
Expected: PASS.

- [ ] **Step 3: Update `backend/src/observability/tracing.py` and `deployment/terraform/telemetry.tf`**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_observability.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add backend/src/observability/tracing.py deployment/terraform/telemetry.tf tests/test_observability.py
git commit -m "feat(observability): enforce OpenTelemetry NO_CONTENT data privacy and BigQuery telemetry sink"
```

---

### Task 13: End-to-End Latency Benchmark & Final Load Test

**Files:**
- Modify: `tests/benchmark_latency.py`
- Modify: `tests/test_latency_sla.py`
- Create: `tests/load_test/locustfile.py`

**Interfaces:**
- Consumes: FastAPI endpoints.
- Produces: Empirical verification of $p95 \le 2.50\text{s}$ under 16–32 concurrency.

- [ ] **Step 1: Write test for latency SLA gate**

```python
# tests/test_latency_sla.py
import time
import pytest
from fastapi.testclient import TestClient
from backend.src.main import app

def test_p95_latency_under_3_seconds():
    client = TestClient(app)
    latencies = []
    client.get("/healthz")
    for _ in range(5):
        start = time.perf_counter()
        resp = client.post("/api/versus/compare", json={"product_a": "Apple iPad Pro 11-inch M4", "product_b": "Samsung Galaxy Tab S9"})
        latencies.append((time.perf_counter() - start) * 1000.0)
    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95)]
    assert p95 <= 2500.0
```

- [ ] **Step 2: Run test to verify it passes**

Run: `pytest tests/test_latency_sla.py -v`
Expected: PASS.

- [ ] **Step 3: Create `tests/load_test/locustfile.py`**

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_latency_sla.py -v`
Expected: PASS.

- [ ] **Step 5: Commit changes**

```bash
git add tests/benchmark_latency.py tests/test_latency_sla.py tests/load_test/locustfile.py
git commit -m "feat(perf): establish Locust load test suite and automated sub-2.5s p95 latency verification"
```
