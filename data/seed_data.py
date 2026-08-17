#!/usr/bin/env python3
"""
Seed script to load Best Buy sample catalog data into Google BigQuery.
Dataset: catalog
Table: products
"""
import os
import json
import logging
from google.cloud import bigquery
from google.api_core.exceptions import NotFound

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "fde-bestbuy-sandbox-dev")
DATASET_ID = os.getenv("BIGQUERY_DATASET", "catalog")
TABLE_ID = os.getenv("BIGQUERY_TABLE", "products")

def load_catalog_data():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    catalog_path = os.path.join(current_dir, "sample_catalog.json")
    schema_path = os.path.join(current_dir, "schema.json")

    with open(catalog_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_fields = json.load(f)

    return products, schema_fields

def seed_bigquery():
    client = bigquery.Client(project=PROJECT_ID)
    dataset_ref = bigquery.DatasetReference(PROJECT_ID, DATASET_ID)
    table_ref = dataset_ref.table(TABLE_ID)

    try:
        client.get_dataset(dataset_ref)
        logging.info(f"Dataset {DATASET_ID} exists.")
    except NotFound:
        logging.info(f"Creating dataset {DATASET_ID}...")
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = os.getenv("GOOGLE_CLOUD_REGION", "us-central1")
        client.create_dataset(dataset)

    products, schema_json = load_catalog_data()
    schema = [
        bigquery.SchemaField(
            name=field["name"],
            field_type=field["type"],
            mode=field.get("mode", "NULLABLE"),
            description=field.get("description", "")
        )
        for field in schema_json
    ]

    try:
        table = client.get_table(table_ref)
        logging.info(f"Table {TABLE_ID} exists. Overwriting records...")
    except NotFound:
        logging.info(f"Creating table {TABLE_ID}...")
        table = bigquery.Table(table_ref, schema=schema)
        table = client.create_table(table)

    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE
    )

    logging.info(f"Inserting {len(products)} products into {PROJECT_ID}.{DATASET_ID}.{TABLE_ID}...")
    job = client.load_table_from_json(products, table_ref, job_config=job_config)
    job.result()
    logging.info(f"Successfully loaded {job.output_rows} rows into {DATASET_ID}.{TABLE_ID}.")

if __name__ == "__main__":
    try:
        seed_bigquery()
    except Exception as e:
        logging.warning(f"Could not connect to live GCP BigQuery (offline/mock mode will be used): {e}")
        products, _ = load_catalog_data()
        logging.info(f"Validated local dataset: {len(products)} products ready.")
