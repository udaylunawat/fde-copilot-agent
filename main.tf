# ==============================================================================
# FDE Co-Pilot Agent Deployment - Infrastructure as Code (Terraform main.tf)
# ==============================================================================

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ------------------------------------------------------------------------------
# Variables & Local Values
# ------------------------------------------------------------------------------
variable "project_id" {
  type        = string
  description = "Target GCP Project ID for FDE Co-Pilot deployment"
  default     = "fde-copilot-production"
}

variable "region" {
  type        = string
  description = "GCP region for Cloud Run agent service"
  default     = "us-central1"
}

variable "container_image" {
  type        = string
  description = "Artifact Registry image URL for FDE Co-Pilot service"
  default     = "us-central1-docker.pkg.dev/fde-copilot-production/fde-repo/fde-copilot-agent:v1.0.0"
}

# ------------------------------------------------------------------------------
# 1. Google Secret Manager for GEMINI_API_KEY
# ------------------------------------------------------------------------------
resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "GEMINI_API_KEY"

  replication {
    auto {}
  }

  labels = {
    environment = "production"
    app         = "fde-copilot"
    managed_by  = "terraform"
  }
}

resource "google_secret_manager_secret_version" "gemini_api_key_initial" {
  secret      = google_secret_manager_secret.gemini_api_key.id
  secret_data = "placeholder_replace_with_actual_api_key"

  lifecycle {
    ignore_changes = [secret_data]
  }
}

# ------------------------------------------------------------------------------
# 2. Least-Privilege Service Account for Cloud Run / Agent Engine
# ------------------------------------------------------------------------------
resource "google_service_account" "fde_copilot_sa" {
  account_id   = "fde-copilot-agent-sa"
  display_name = "FDE Co-Pilot Agent Service Account"
  description  = "Dedicated service account for running FDE Co-Pilot Cloud Run service"
}

# IAM Binding: Grant Secret Accessor to Service Account
resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = google_secret_manager_secret.gemini_api_key.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.fde_copilot_sa.email}"
}

# ------------------------------------------------------------------------------
# 3. Google Cloud Run Service Deployment
# ------------------------------------------------------------------------------
resource "google_cloud_run_v2_service" "fde_copilot_service" {
  name     = "fde-copilot-agent"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.fde_copilot_sa.email

    containers {
      image = var.container_image

      resources {
        limits = {
          cpu    = "2000m"
          memory = "2Gi"
        }
      }

      env {
        name  = "FLASH_MODEL"
        value = "gemini-2.5-flash"
      }
      env {
        name  = "PRO_MODEL"
        value = "gemini-2.5-pro"
      }
      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.gemini_api_key.secret_id
            version = "latest"
          }
        }
      }

      ports {
        container_port = 8080
      }

      startup_probe {
        initial_delay_seconds = 5
        timeout_seconds       = 3
        period_seconds        = 10
        failure_threshold     = 3
        tcp_socket {
          port = 8080
        }
      }
    }

    scaling {
      min_instance_count = 1
      max_instance_count = 10
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  depends_on = [
    google_secret_manager_secret_iam_member.secret_accessor
  ]
}

# ------------------------------------------------------------------------------
# 4. IAM Access Control (Least-Privilege Invoker)
# ------------------------------------------------------------------------------
resource "google_cloud_run_v2_service_iam_member" "cloud_run_invoker" {
  project  = google_cloud_run_v2_service.fde_copilot_service.project
  location = google_cloud_run_v2_service.fde_copilot_service.location
  name     = google_cloud_run_v2_service.fde_copilot_service.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.fde_copilot_sa.email}"
}

# ------------------------------------------------------------------------------
# Outputs
# ------------------------------------------------------------------------------
output "service_url" {
  value       = google_cloud_run_v2_service.fde_copilot_service.uri
  description = "The public URL endpoint of the deployed FDE Co-Pilot Agent Cloud Run service"
}

output "secret_manager_id" {
  value       = google_secret_manager_secret.gemini_api_key.id
  description = "Google Secret Manager secret ID for GEMINI_API_KEY"
}

output "service_account_email" {
  value       = google_service_account.fde_copilot_sa.email
  description = "Service Account email for FDE Co-Pilot Agent"
}