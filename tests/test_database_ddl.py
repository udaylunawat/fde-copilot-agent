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
