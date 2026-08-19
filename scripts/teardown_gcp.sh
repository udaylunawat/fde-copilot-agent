#!/usr/bin/env bash
# ==============================================================================
# Best Buy Catalog Agent - GCP & Argolis Teardown / Rollback Script
# Safely tears down BigQuery tables, Secret Manager secrets, and Cloud Run resources.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

RAW_PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || echo 'dummy-uday738')}"
PROJECT_ID="$(echo "${RAW_PROJECT_ID}" | xargs)"
REGION="${REGION:-us-central1}"
FORCE="${1:-}"

if [[ -z "$PROJECT_ID" || "$PROJECT_ID" == "(unset)" ]]; then
    log_error "No active GCP project found."
    exit 1
fi

log_warn "================================================================="
log_warn "⚠️  WARNING: You are about to tear down resources in: ${PROJECT_ID}"
log_warn "This will delete:"
log_warn "  • Cloud Run service: bestbuy-catalog-agent"
log_warn "  • BigQuery dataset: ${PROJECT_ID}:catalog"
log_warn "  • Secret Manager: GEMINI_API_KEY"
log_warn "================================================================="

if [[ "$FORCE" != "--force" && "$FORCE" != "-f" ]]; then
    read -p "Are you sure you want to proceed with teardown/rollback? (y/N): " -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "Teardown aborted by user."
        exit 0
    fi
fi

# 1. Destroy Terraform Managed Resources (Cloud Run, Monitoring Dashboard)
log_info "Step 1/3: Destroying Cloud Run and Monitoring Dashboards via Terraform..."
TF_DIR="${PROJECT_ROOT}/deployment/terraform"
if [[ -d "$TF_DIR" ]]; then
    (
        cd "$TF_DIR"
        terraform destroy -auto-approve -var="project_id=${PROJECT_ID}" -var="region=${REGION}" 2>/dev/null || log_warn "Terraform destroy completed with warnings or was not previously applied."
    )
fi
# Direct Cloud Run delete fallback
gcloud run services delete bestbuy-catalog-agent --project="$PROJECT_ID" --region="$REGION" --quiet 2>/dev/null || true
log_success "Cloud Run service removed."

# 2. Delete BigQuery Dataset & Tables
log_info "Step 2/3: Removing BigQuery catalog dataset..."
if bq --project_id="$PROJECT_ID" show "${PROJECT_ID}:catalog" &>/dev/null; then
    bq --project_id="$PROJECT_ID" rm -r -f -d "${PROJECT_ID}:catalog" 2>/dev/null || true
    log_success "BigQuery dataset '${PROJECT_ID}:catalog' deleted."
else
    log_info "BigQuery dataset '${PROJECT_ID}:catalog' not found. Skipping."
fi

# 3. Delete Secret Manager Secret
log_info "Step 3/3: Removing Secret Manager credentials..."
if gcloud secrets describe GEMINI_API_KEY --project="$PROJECT_ID" &>/dev/null; then
    gcloud secrets delete GEMINI_API_KEY --project="$PROJECT_ID" --quiet 2>/dev/null || true
    log_success "Secret 'GEMINI_API_KEY' deleted."
else
    log_info "Secret 'GEMINI_API_KEY' not found. Skipping."
fi

echo ""
log_success "================================================================="
log_success "🧹 Clean rollback complete! All sandbox resources have been removed."
log_success "To re-bootstrap the project, run: ${SCRIPT_DIR}/bootstrap_gcp.sh"
log_success "================================================================="
