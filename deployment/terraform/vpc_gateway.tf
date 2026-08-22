/**
 * Terraform Module: Google Cloud Agent Gateway & Private Service Connect (PSC)
 * Implements AGENT_TO_ANYWHERE mode with dedicated PSC subnet and network attachment.
 */

# Dedicated VPC for Agent Governance
resource "google_compute_network" "agent_vpc" {
  name                    = "bestbuy-agent-vpc"
  auto_create_subnetworks = false
}

# Subnet for Internal Compute Services
resource "google_compute_subnetwork" "primary_subnet" {
  name          = "agent-primary-subnet"
  ip_cidr_range = "10.10.0.0/24"
  region        = var.region
  network       = google_compute_network.agent_vpc.id
}

# Dedicated Subnet for Agent Gateway Egress (PSC)
resource "google_compute_subnetwork" "gateway_egress_subnet" {
  name          = "agent-gateway-egress-subnet"
  ip_cidr_range = "10.20.0.0/28"
  region        = var.region
  network       = google_compute_network.agent_vpc.id
  purpose       = "PRIVATE_SERVICE_CONNECT"
}

# Network Attachment for PSC Interfaces
resource "google_compute_network_attachment" "gateway_attachment" {
  name                  = "agent-gateway-net-attachment"
  region                = var.region
  connection_preference = "ACCEPT_AUTOMATIC"
  subnetworks           = [google_compute_subnetwork.gateway_egress_subnet.id]
}

# Google Cloud Agent Gateway (GEAP)
resource "google_network_services_agent_gateway" "bestbuy_gateway" {
  name               = "bestbuy-catalog-gateway"
  location           = var.region
  description        = "Centralized GEAP Gateway for Best Buy Comparison Agent"
  mode               = "AGENT_TO_ANYWHERE"
  network_attachment = google_compute_network_attachment.gateway_attachment.id
}

# Mandatory 30-second stabilization buffer before attaching security policies
resource "time_sleep" "wait_gateway_stabilization" {
  depends_on      = [google_network_services_agent_gateway.bestbuy_gateway]
  create_duration = "30s"
}

# Policy binding Model Armor Security Templates to the Agent Gateway
resource "google_network_services_gateway_security_policy" "agent_gateway_security" {
  name        = "catalog-agent-gateway-security-policy"
  location    = var.region
  description = "Enforces Model Armor prompt sanitization and DLP egress inspection"

  depends_on = [
    time_sleep.wait_gateway_stabilization,
    google_model_armor_template.catalog_request_template,
    google_model_armor_template.catalog_response_template
  ]
}
