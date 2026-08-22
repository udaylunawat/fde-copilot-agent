# 🌐 GCP Setup & Production Deployment Guide
## Best Buy Catalog Comparison Agent — GEAP L300 Standard Runbook

This guide provides step-by-step instructions for provisioning and configuring Google Cloud Platform (GCP) environments adhering to **GEAP L300 Enterprise Best Practices**, including least-privilege IAM, VPC Service Controls, Terraform Infrastructure as Code (IaC), automated Cloud Build CI/CD, and OpenTelemetry observability.

---

## 📑 Table of Contents
1. [Prerequisites & Shell Environment Setup](#1-prerequisites--shell-environment-setup)
2. [Enabling Required Google Cloud APIs](#2-enabling-required-google-cloud-apis)
3. [IAM Architecture & Least-Privilege Service Accounts](#3-iam-architecture--least-privilege-service-accounts)
4. [BigQuery Catalog Initialization & Data Seeding](#4-bigquery-catalog-initialization--data-seeding)
5. [Artifact Registry & Container Setup](#5-artifact-registry--container-setup)
6. [Terraform Infrastructure as Code Deployment](#6-terraform-infrastructure-as-code-deployment)
7. [Cloud Build CI/CD Automation Setup](#7-cloud-build-cicd-automation-setup)
8. [Observability & Quality Flywheel Verification](#8-observability--quality-flywheel-verification)
9. [Production Day-2 Operations & Teardown](#9-production-day-2-operations--teardown)

---

## 1. Prerequisites & Shell Environment Setup

Open Google Cloud Shell or your local terminal authenticated to GCP:

```bash
# 1. Export target Project ID and Region
export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"
export APP_NAME="bestbuy-catalog-agent"

# 2. Set gcloud defaults
gcloud config set project ${PROJECT_ID}
gcloud config set compute/region ${REGION}

# 3. Authenticate Application Default Credentials (ADC)
gcloud auth application-default login
```

---

## 2. Enabling Required Google Cloud APIs

In accordance with **L300 Module 1 & 4**, enable only the required services to enforce security perimeters:

```bash
gcloud services enable \
    run.googleapis.com \
    bigquery.googleapis.com \
    aiplatform.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com \
    cloudtrace.googleapis.com \
    secretmanager.googleapis.com \
    monitoring.googleapis.com \
    logging.googleapis.com
```

*Verification:*
```bash
gcloud services list --enabled --filter="name:(run|bigquery|aiplatform|cloudtrace)"
```

---

## 3. IAM Architecture & Least-Privilege Service Accounts

Per **L300 Module 4 (Security & IAM Governance)**, the agent runtime must NEVER use default Compute Engine or Editor service accounts. Create a dedicated least-privilege service account:

```bash
# 1. Create dedicated Service Account for Agent Runtime
gcloud iam service-accounts create catalog-agent-sa \
    --display-name="Best Buy Catalog Comparison Agent Runtime SA" \
    --description="Least-privilege SA for Cloud Run agent querying BigQuery and Vertex AI"

export SA_EMAIL="catalog-agent-sa@${PROJECT_ID}.iam.gserviceaccount.com"

# 2. Bind Granular IAM Roles (No Project Editor/Owner)
# A. BigQuery Query Job Execution
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/bigquery.jobUser"

# B. Vertex AI / Gemini API access
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/aiplatform.user"

# C. Cloud Trace Spans (OpenTelemetry)
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/cloudtrace.agent"

# D. Cloud Logging
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/logging.logWriter"
```

---

## 4. BigQuery Catalog Initialization & Data Seeding

Create the catalog dataset and load the consumer electronics seed data:

```bash
# 1. Create BigQuery Dataset in us-central1
bq --location=${REGION} mk \
    --dataset \
    --description="Consumer Electronics Product Catalog" \
    ${PROJECT_ID}:catalog

# 2. Grant SA read permissions strictly scoped to the dataset
bq add-iam-policy-binding \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/bigquery.dataViewer" \
    ${PROJECT_ID}:catalog

# 3. Seed Catalog Products Table
cd capstone/project_5_ecommerce
python3 data/seed_data.py
```

*Verify Catalog Data:*
```bash
bq query --use_legacy_sql=false \
    "SELECT sku, name, category, price, specifications.processor FROM \`${PROJECT_ID}.catalog.products\` LIMIT 5"
```

---

## 5. Artifact Registry & Container Setup

Provision an immutable, regional container registry:

```bash
# 1. Create Docker repository
gcloud artifacts repositories create catalog-agent-repo \
    --repository-format=docker \
    --location=${REGION} \
    --description="Container images for Best Buy Catalog Agent"

# 2. Configure Docker authentication
gcloud auth configure-docker ${REGION}-docker.pkg.dev

# 3. Build & Submit Container to Artifact Registry
export IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/catalog-agent-repo/${APP_NAME}:v1.0.0"

gcloud builds submit \
    --tag ${IMAGE_URI} \
    --file backend/Dockerfile .
```

---

## 6. Terraform Infrastructure as Code Deployment

Deploy the entire architecture declaratively using the codified Terraform modules:

```bash
cd deployment/terraform

# 1. Initialize Terraform Providers
terraform init

# 2. Create Terraform execution plan
terraform plan \
    -var="project_id=${PROJECT_ID}" \
    -var="region=${REGION}" \
    -var="container_image=${IMAGE_URI}" \
    -out=tfplan

# 3. Apply Infrastructure Changes
terraform apply tfplan
```

*Terraform will provision:*
- `google_bigquery_dataset.catalog` & `google_bigquery_table.products`
- `google_service_account.agent_sa` with scoped IAM roles
- `google_cloud_run_v2_service.catalog_agent` (Autoscaling: 0-10, Concurrency: 40, Liveness/Readiness probes)
- `google_cloud_run_v2_service_iam_member.public_access`

---

## 7. Cloud Build CI/CD Automation Setup

Per **L300 Module 6**, all deployments must be automated via Cloud Build with built-in quality gates (Ruff linting + Pytest >80% coverage):

```bash
# 1. Retrieve Cloud Build default Service Account
export CB_SA="$(gcloud projects describe ${PROJECT_ID} --format='value(projectNumber)')@cloudbuild.gserviceaccount.com"

# 2. Grant Cloud Build permission to deploy to Cloud Run & act as Agent SA
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:${CB_SA}" \
    --role="roles/run.admin"

gcloud iam service-accounts add-iam-policy-binding ${SA_EMAIL} \
    --member="serviceAccount:${CB_SA}" \
    --role="roles/iam.serviceAccountUser"

# 3. Test Cloud Build Pipeline Locally / On-Demand
gcloud builds submit --config=deployment/cloudbuild.yaml .
```

---

## 8. Observability & Quality Flywheel Verification

### A. Health & Latency Probes
```bash
export SERVICE_URL="$(gcloud run services describe ${APP_NAME} --region=${REGION} --format='value(status.url)')"

# Verify Liveness
curl -i "${SERVICE_URL}/healthz"

# Test Natural Language Product Comparison
curl -X POST "${SERVICE_URL}/api/compare" \
    -H "Content-Type: application/json" \
    -d '{
        "query": "Compare the key specs and prices between iPad Pro 11 and Samsung Galaxy Tab S9",
        "session_id": "prod-demo-1"
    }'
```

### B. Distributed Tracing in Google Cloud Trace
1. Open the GCP Console -> **Trace** -> **Trace Explorer**.
2. Filter by Service: `bestbuy-catalog-agent`.
3. View span breakdowns: `compare_products` -> `BigQuery.query` -> `Gemini.generateContent`.

### C. Execute Live LLM-as-a-Judge Evaluation Flywheel
```bash
python3 tests/evals/live_llm_judge_eval.py
```

---

## 9. Production Day-2 Operations & Teardown

### View Live Application Logs:
```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=${APP_NAME}" \
    --limit=50 \
    --format="table(timestamp, textPayload, jsonPayload.message)"
```

### Safe Environment Teardown:
```bash
cd deployment/terraform
terraform destroy \
    -var="project_id=${PROJECT_ID}" \
    -var="region=${REGION}"
```
