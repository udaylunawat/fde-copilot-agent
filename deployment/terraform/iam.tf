# Custom Least-Privilege Service Account for Catalog Agent
resource "google_service_account" "catalog_agent_sa" {
  account_id   = "catalog-agent-sa"
  display_name = "Best Buy Catalog Agent Service Account"
  description  = "Least-privilege identity used by Cloud Run container to query BigQuery and invoke Gemini"
}

# Grant BigQuery Job User (to execute SQL queries)
resource "google_project_iam_member" "bq_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.catalog_agent_sa.email}"
}

# Grant BigQuery Data Viewer on the specific dataset
resource "google_bigquery_dataset_iam_member" "bq_data_viewer" {
  dataset_id = google_bigquery_dataset.catalog_dataset.dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.catalog_agent_sa.email}"
}

# Grant Vertex AI User (for Gemini model calls)
resource "google_project_iam_member" "vertex_ai_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.catalog_agent_sa.email}"
}

# Grant Cloud Trace Agent (for distributed tracing)
resource "google_project_iam_member" "cloud_trace_agent" {
  project = var.project_id
  role    = "roles/cloudtrace.agent"
  member  = "serviceAccount:${google_service_account.catalog_agent_sa.email}"
}

# Grant Cloud Logging Writer (for structured JSON logging)
resource "google_project_iam_member" "log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.catalog_agent_sa.email}"
}

# Grant Gemini Enterprise Discovery Engine SA permission to invoke Cloud Run over A2A
resource "google_cloud_run_v2_service_iam_member" "gemini_enterprise_invoker" {
  name     = google_cloud_run_v2_service.catalog_agent_service.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${var.project_number}@gcp-sa-discoveryengine.iam.gserviceaccount.com"
}

# Grant Cloud Build SA permissions for deployment & Gemini Enterprise registration
resource "google_cloud_run_v2_service_iam_member" "cloudbuild_run_admin" {
  name     = google_cloud_run_v2_service.catalog_agent_service.name
  location = var.region
  role     = "roles/run.admin"
  member   = "serviceAccount:${var.project_number}@cloudbuild.gserviceaccount.com"
}

resource "google_service_account_iam_member" "cloudbuild_sa_user" {
  service_account_id = google_service_account.catalog_agent_sa.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${var.project_number}@cloudbuild.gserviceaccount.com"
}

resource "google_project_iam_member" "cloudbuild_discoveryengine_editor" {
  project = var.project_id
  role    = "roles/discoveryengine.editor"
  member  = "serviceAccount:${var.project_number}@cloudbuild.gserviceaccount.com"
}
