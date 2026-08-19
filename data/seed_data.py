#!/usr/bin/env python3
"""
Fast JSONL generator and BigQuery catalog loader.
Dataset: catalog
Table: products
"""
import os
import json
import subprocess
from datetime import datetime, timezone

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "bestbuy-catalog-agent")
DATASET_ID = os.getenv("BIGQUERY_DATASET", "catalog")
TABLE_ID = os.getenv("BIGQUERY_TABLE", "products")

def generate_jsonl_and_load():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    catalog_path = os.path.join(current_dir, "sample_catalog.json")
    schema_path = os.path.join(current_dir, "schema.json")
    jsonl_path = os.path.join(current_dir, "products.jsonl")

    with open(catalog_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    with open(jsonl_path, "w", encoding="utf-8") as out:
        for p in products:
            row = {
                "sku": p["sku"],
                "name": p["name"],
                "brand": p["brand"],
                "category": p["category"],
                "price": float(p["price"]),
                "originalPrice": float(p["originalPrice"]) if p.get("originalPrice") is not None else None,
                "rating": float(p["rating"]) if p.get("rating") is not None else None,
                "reviewCount": int(p["reviewCount"]) if p.get("reviewCount") is not None else 0,
                "shortDescription": p.get("shortDescription", ""),
                "longDescription": p.get("longDescription", ""),
                "specifications": json.dumps(p.get("specifications", {})),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            out.write(json.dumps(row) + "\n")

    print(f"Generated {len(products)} products in {jsonl_path}")

    # Truncate and bq load
    full_table = f"{PROJECT_ID}:{DATASET_ID}.{TABLE_ID}"
    subprocess.run(["bq", "query", "--use_legacy_sql=false", f"TRUNCATE TABLE `{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}`"], check=False)
    cmd = [
        "bq", "load",
        f"--project_id={PROJECT_ID}",
        "--source_format=NEWLINE_DELIMITED_JSON",
        full_table,
        jsonl_path,
        schema_path
    ]
    res = subprocess.run(cmd)
    if res.returncode == 0:
        print(f"🎉 Loaded {len(products)} products into BigQuery ({full_table})!")

if __name__ == "__main__":
    generate_jsonl_and_load()
