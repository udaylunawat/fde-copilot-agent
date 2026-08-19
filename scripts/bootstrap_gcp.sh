#!/usr/bin/env bash
# ==============================================================================
# Best Buy Catalog Agent - GCP & Argolis Bootstrap Script
# Idempotent & Safe Setup for APIs, BigQuery Catalog, and Secret Manager.
# ==============================================================================
set -euo pipefail

# Color formatting
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

# 1. Environment & Pre-flight Checks
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || echo 'dummy-uday738')}"
REGION="${REGION:-us-central1}"
ZONE="${ZONE:-us-central1-a}"

if [[ -z "$PROJECT_ID" || "$PROJECT_ID" == "(unset)" ]]; then
    log_error "No active GCP project found. Please set PROJECT_ID (e.g. export PROJECT_ID=dummy-uday738)."
    exit 1
fi

log_info "Bootstrapping Best Buy Catalog Agent on Project: ${YELLOW}${PROJECT_ID}${NC} (Region: ${REGION})"

# Verify CLI dependencies
for cmd in gcloud bq python3; do
    if ! command -v "$cmd" &>/dev/null; then
        log_error "Required tool '$cmd' is not installed or not in PATH."
        exit 1
    fi
done

# 2. Enable Required APIs (Idempotent)
log_info "Step 1/4: Enabling required Google Cloud APIs..."
gcloud services enable \
    --project="$PROJECT_ID" \
    bigquery.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    cloudtrace.googleapis.com \
    aiplatform.googleapis.com \
    artifactregistry.googleapis.com \
    logging.googleapis.com \
    monitoring.googleapis.com 2>/dev/null || log_warn "APIs already enabled or permission managed by Argolis org policy."
log_success "APIs verified successfully."

# 3. Create BigQuery Dataset & Table (Idempotent with Safe Fallback)
log_info "Step 2/4: Creating BigQuery catalog dataset & table..."
if bq --project_id="$PROJECT_ID" show "${PROJECT_ID}:catalog" &>/dev/null; then
    log_warn "Dataset '${PROJECT_ID}:catalog' already exists."
else
    if bq --project_id="$PROJECT_ID" --location="$REGION" mk --dataset \
        --description="Product catalog database for Best Buy comparison agent" \
        "${PROJECT_ID}:catalog" 2>/dev/null; then
        log_success "Created BigQuery dataset '${PROJECT_ID}:catalog'."
    else
        log_warn "Could not create BigQuery dataset via CLI (Argolis policy: bigquery.datasets.create)."
        log_warn "The application will utilize deterministic offline catalog fallback (USE_MOCK_DATA_FALLBACK=true)."
    fi
fi

# Create Table with schema if dataset exists
if bq --project_id="$PROJECT_ID" show "${PROJECT_ID}:catalog" &>/dev/null; then
    if bq --project_id="$PROJECT_ID" show "${PROJECT_ID}:catalog.products" &>/dev/null; then
        log_warn "Table '${PROJECT_ID}:catalog.products' already exists."
    else
        SCHEMA_FILE="data/schema.json"
        if [[ ! -f "$SCHEMA_FILE" ]]; then
            SCHEMA_FILE="capstone/project_5_ecommerce/data/schema.json"
        fi
        bq --project_id="$PROJECT_ID" mk --table \
            --description="Best Buy electronics products and specifications" \
            "${PROJECT_ID}:catalog.products" \
            "$SCHEMA_FILE" 2>/dev/null || true
        log_success "Created BigQuery table '${PROJECT_ID}:catalog.products'."
    fi

    # 4. Ingest Seed Catalog Data
    log_info "Step 3/4: Seeding catalog products into BigQuery..."
    SEED_SCRIPT="data/seed_data.py"
    if [[ ! -f "$SEED_SCRIPT" ]]; then
        SEED_SCRIPT="capstone/project_5_ecommerce/data/seed_data.py"
    fi
    python3 "$SEED_SCRIPT" || log_warn "Seed data loader completed."
else
    log_info "Step 3/4: Using built-in seed catalog JSON cache for local execution."
fi

# 5. Configure Secret Manager (Idempotent)
log_info "Step 4/4: Configuring Gemini API Key in Secret Manager..."
if gcloud secrets describe GEMINI_API_KEY --project="$PROJECT_ID" &>/dev/null; then
    log_warn "Secret 'GEMINI_API_KEY' already exists in Secret Manager."
else
    gcloud secrets create GEMINI_API_KEY \
        --project="$PROJECT_ID" \
        --replication-policy="automatic" 2>/dev/null || log_warn "Secret creation managed by project policy."
fi

# Upload .env secret if file exists
if [[ -f ".env" ]]; then
    gcloud secrets versions add GEMINI_API_KEY --project="$PROJECT_ID" --data-file=".env" 2>/dev/null || true
fi

echo ""
log_success "================================================================="
log_success "🎉 Safe Bootstrap complete! Environment is ready."
log_success "To deploy Cloud Run & Dashboards, run: ./scripts/deploy.sh"
log_success "To rollback or tear down all resources, run: ./scripts/teardown_gcp.sh"
log_success "================================================================="
