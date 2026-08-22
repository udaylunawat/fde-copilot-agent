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

output "agent_gateway_id" {
  value       = google_network_services_agent_gateway.bestbuy_gateway.id
  description = "Resource ID of the Google Cloud Agent Gateway"
}

output "model_armor_request_template_id" {
  value       = google_model_armor_template.catalog_request_template.id
  description = "Resource ID of the Model Armor prompt sanitization template"
}
