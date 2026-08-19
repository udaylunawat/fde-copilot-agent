variable "project_id" {
  type        = string
  description = "GCP Project ID (Argolis sandbox project)"
  default     = "fde-bestbuy-sandbox-dev"
}

variable "region" {
  type        = string
  description = "Primary GCP Region for deployment"
  default     = "us-central1"
}

variable "dataset_id" {
  type        = string
  description = "BigQuery dataset ID for product catalog"
  default     = "catalog"
}

variable "table_id" {
  type        = string
  description = "BigQuery table name for product catalog"
  default     = "products"
}

variable "container_image" {
  type        = string
  description = "Artifact Registry container image URI"
  default     = "us-central1-docker.pkg.dev/fde-bestbuy-sandbox-dev/catalog-repo/agent-image:latest"
}
