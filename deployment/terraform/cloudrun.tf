resource "google_cloud_run_v2_service" "catalog_agent_service" {
  name     = "bestbuy-catalog-agent"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.catalog_agent_sa.email

    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }

    containers {
      image = var.container_image

      resources {
        limits = {
          cpu    = "1000m"
          memory = "512Mi"
        }
      }

      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_CLOUD_REGION"
        value = var.region
      }
      env {
        name  = "BIGQUERY_DATASET"
        value = var.dataset_id
      }
      env {
        name  = "BIGQUERY_TABLE"
        value = var.table_id
      }
      env {
        name  = "GEMINI_MODEL"
        value = "gemini-2.5-pro"
      }
      env {
        name  = "ENABLE_OTEL_TRACING"
        value = "true"
      }

      ports {
        container_port = 8080
      }

      startup_probe {
        http_get {
          path = "/healthz"
          port = 8080
        }
        initial_delay_seconds = 2
        timeout_seconds       = 3
        period_seconds        = 5
        failure_threshold     = 3
      }
    }
  }

  depends_on = [
    google_project_iam_member.bq_job_user,
    google_project_iam_member.vertex_ai_user,
    google_bigquery_table.products_table
  ]
}

# Optional public ingress (defaults to false for enterprise Zero-Trust, authorized via Discovery Engine SA)
resource "google_cloud_run_v2_service_iam_member" "public_access" {
  count    = var.enable_public_ingress ? 1 : 0
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.catalog_agent_service.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
