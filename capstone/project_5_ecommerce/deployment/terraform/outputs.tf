output "cloud_run_url" {
  value       = google_cloud_run_v2_service.catalog_agent_service.uri
  description = "Public URL of the deployed Best Buy Catalog Agent Cloud Run service"
}

output "bigquery_table_id" {
  value       = "${google_bigquery_dataset.catalog_dataset.dataset_id}.${google_bigquery_table.products_table.table_id}"
  description = "BigQuery Catalog Table Reference"
}

output "service_account_email" {
  value       = google_service_account.catalog_agent_sa.email
  description = "Service Account email used by Cloud Run"
}
