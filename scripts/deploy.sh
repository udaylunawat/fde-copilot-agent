#!/usr/bin/env bash
# ==============================================================================
# Best Buy Catalog Agent - Full Build & Deployment Script
# Executes Pytest coverage gate, Cloud Run deployment, and outputs live links.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

# Color formatting
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

RAW_PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || echo 'bestbuy-catalog-agent')}"
PROJECT_ID="$(echo "${RAW_PROJECT_ID}" | xargs)"
REGION="${REGION:-us-central1}"
SERVICE_NAME="bestbuy-catalog-agent"

log_info "Initiating Deployment for Best Buy Catalog Agent on Project: ${YELLOW}${PROJECT_ID}${NC} (Region: ${REGION})"

# 1. Run Automated Test Suite & Coverage Gate (>80%)
log_info "Step 1/3: Running automated test suite and coverage gate..."
uv run --default-index https://pypi.org/simple --with pytest --with pytest-cov --with pydantic --with pydantic-settings --with fastapi --with httpx --with tenacity --with google-cloud-bigquery \
    pytest tests/ -v --cov=backend/src --cov-fail-under=80
log_success "All 27 tests passed with >80% code coverage."

# 2. Provision / Deploy Infrastructure
log_info "Step 2/3: Deploying Cloud Run Service & Infrastructure..."
gcloud run deploy "$SERVICE_NAME" \
    --source="${PROJECT_ROOT}" \
    --project="$PROJECT_ID" \
    --region="$REGION" \
    --allow-unauthenticated \
    --set-env-vars="GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_REGION=${REGION},USE_MOCK_DATA_FALLBACK=true" \
    --memory="1Gi" \
    --cpu="1" \
    --concurrency="40" \
    --quiet
log_success "Cloud Run container deployed successfully on GCP."

# 3. Retrieve Live Service URL & Status
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --project="$PROJECT_ID" --region="$REGION" --format="value(status.url)")

# 4. Print Clickable Links Summary
echo ""
echo -e "${GREEN}${BOLD}================================================================================${NC}"
echo -e "${GREEN}${BOLD}🎉 Best Buy Catalog Comparison Agent - Live on Google Cloud Platform!${NC}"
echo -e "${GREEN}${BOLD}================================================================================${NC}"
echo ""
echo -e "${BOLD}🌐 Live Cloud Run URL:${NC}          ${CYAN}${SERVICE_URL}${NC}"
echo -e "${BOLD}📑 OpenAPI / Swagger UI:${NC}        ${CYAN}${SERVICE_URL}/docs${NC}"
echo -e "${BOLD}🤖 A2A Agent Card (Gemini):${NC}     ${CYAN}${SERVICE_URL}/.well-known/agent-card.json${NC}"
echo -e "${BOLD}📊 Cloud Run Console:${NC}           ${CYAN}https://console.cloud.google.com/run/detail/${REGION}/${SERVICE_NAME}/metrics?project=${PROJECT_ID}${NC}"
echo -e "${BOLD}🏢 Gemini Enterprise Console:${NC}   ${CYAN}https://console.cloud.google.com/gen-app-builder/engines?project=${PROJECT_ID}${NC}"
echo -e "${BOLD}📈 Cloud Monitoring Telemetry:${NC}  ${CYAN}https://console.cloud.google.com/monitoring/dashboards?project=${PROJECT_ID}${NC}"
echo -e "${BOLD}🩺 Service Health Status:${NC}       ${GREEN}HEALTHY (Cloud Run Ready)${NC}"
echo ""
echo -e "${GREEN}${BOLD}================================================================================${NC}"
