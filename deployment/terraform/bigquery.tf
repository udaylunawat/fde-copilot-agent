resource "google_bigquery_dataset" "catalog_dataset" {
  dataset_id                  = var.dataset_id
  friendly_name               = "Best Buy Product Catalog"
  description                 = "Dataset containing structured consumer electronics catalog for AI comparison agent"
  location                    = var.region
  delete_contents_on_destroy = true

  labels = {
    env      = "production"
    workload = "catalog-comparison"
  }
}

resource "google_bigquery_table" "products_table" {
  dataset_id          = google_bigquery_dataset.catalog_dataset.dataset_id
  table_id            = var.table_id
  description         = "Structured product catalog table with JSON specifications"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "updated_at"
  }

  clustering = ["category_id", "brand", "price"]

  schema = file("${path.module}/../../data/schema.json")
}

# BigQuery Search Index for Sub-120ms Text & JSON Specification Lookup
resource "google_bigquery_search_index" "product_search_idx" {
  dataset_id = google_bigquery_dataset.catalog_dataset.dataset_id
  table_id   = google_bigquery_table.products_table.table_id
  
  # Indexes names, descriptions, and dynamic JSON specs
  columns    = ["name", "short_description", "specifications"]
}

resource "google_bigquery_table" "telemetry_logs_table" {
  dataset_id          = google_bigquery_dataset.catalog_dataset.dataset_id
  table_id            = "telemetry_logs"
  description         = "Structured execution telemetry, user ratings, latency, and feedback events"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "timestamp"
  }

  schema = file("${path.module}/../../data/telemetry_schema.json")
}

resource "google_bigquery_dataset" "analytics_dataset" {
  dataset_id    = "catalog_analytics"
  friendly_name = "Agent Analytics Dataset"
  location      = var.region
}
