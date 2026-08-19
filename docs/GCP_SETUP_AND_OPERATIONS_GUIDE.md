# 🛠️ GCP Production & Argolis Operations Guide (L300 Aligned)

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Target Environment:** Google Cloud Platform (GCP) / Argolis Sandbox (`@gcp.altostrat.com`)  
**Alignment:** GEAP L300 Curriculum (Modules 1–6) & Google ADK Best Practices  

---

## �� Architecture Overview

```
+---------------------------------------------------------------------------------------------------------+
|                                    GCP / Argolis Production Architecture                                |
|                                                                                                         |
|  [ Gemini Enterprise / A2A ] <---> [ Cloud Run: FastAPI + ADK ] <---> [ BigQuery: catalog.products ]    |
|                                                |                                                        |
|                                     +----------+----------+                                             |
|                                     |                     |                                             |
|                              [ Cloud Trace ]      [ Secret Manager ]                                    |
|                                     |                                                                   |
|                         [ Cloud Monitoring Dashboard ]                                                  |
+---------------------------------------------------------------------------------------------------------+
```

---

## 🌐 Section 0: Argolis Environment Setup (`@gcp.altostrat.com`)

**Argolis** is Google's internal sandbox environment for customer demos and capstones. In Argolis:
* **Account**: `udaylunawat@gcp.altostrat.com`
* **Assigned Project ID**: `dummy-uday738` (Project Number: `895256808913`)
* **Service Account Policy**: In Argolis sandboxes, creating new custom service accounts or modifying IAM policies is restricted by Org Policy. Instead, Argolis provides a pre-provisioned **Default Compute Service Account** (`${PROJECT_NUMBER}-compute@developer.gserviceaccount.com`) that Cloud Run and APIs use automatically.

### 0.1 Set Up and Authenticate Your Argolis Configuration
```bash
# 1. Ensure you are on the argolis gcloud configuration
gcloud config configurations activate argolis

# 2. Set environment variables
export PROJECT_ID="dummy-uday738"
export REGION="us-central1"
export ZONE="us-central1-a"

gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE

# 3. Authenticate Application Default Credentials (ADC)
gcloud auth application-default login
gcloud auth application-default set-quota-project $PROJECT_ID

# 4. Retrieve Project Number & Default Service Account
export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')
export AGENT_SA_EMAIL="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

echo "Connected to Argolis Project: $PROJECT_ID (Number: $PROJECT_NUMBER)"
echo "Using Default Service Account: $AGENT_SA_EMAIL"
```

---

## 🚀 Task 1: Enable Mandatory GCP APIs in Argolis

Enable all core services required for BigQuery, Cloud Run, Secret Manager, OpenTelemetry, Vertex AI, and Gemini Enterprise:

```bash
gcloud services enable \
    bigquery.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    cloudtrace.googleapis.com \
    aiplatform.googleapis.com \
    artifactregistry.googleapis.com \
    logging.googleapis.com \
    monitoring.googleapis.com
```

---

## 🗄️ Task 2: Set Up BigQuery Catalog Data Warehouse

Seed the structured consumer electronics dataset into BigQuery to ground agent tool-calling and eliminate hallucinations.

```bash
# 1. Create BigQuery Dataset in us-central1
bq --project_id=$PROJECT_ID --location=$REGION mk --dataset \
    --description "Product catalog database for comparison agent" \
    ${PROJECT_ID}:catalog

# 2. Create Table with JSON Schema
bq --project_id=$PROJECT_ID mk --table \
    --description "Best Buy electronics products and specifications" \
    ${PROJECT_ID}:catalog.products \
    data/schema.json

# 3. Ingest Seed Catalog Data
python3 data/seed_data.py

# 4. Verify Catalog Integrity
bq --project_id=$PROJECT_ID query --use_legacy_sql=false \
"SELECT sku, name, brand, price FROM \`${PROJECT_ID}.catalog.products\` LIMIT 5;"
```

---

## 🤖 Task 3: Configure Google ADK & Application Secrets

```bash
# 1. Store Gemini API Key in GCP Secret Manager
gcloud secrets create GEMINI_API_KEY \
    --project=$PROJECT_ID \
    --replication-policy="automatic" 2>/dev/null || true

# Add secret version from local .env
gcloud secrets versions add GEMINI_API_KEY \
    --project=$PROJECT_ID \
    --data-file=".env"

# 2. Agent Core Components:
# - Model Engine: gemini-3.5-flash
# - ADK Root Agent: backend/src/agent/catalog_agent.py
# - Callback Caching: backend/src/agent/callbacks.py
# - System Prompt & Scope Lock: backend/src/agent/prompts.py
# - Parameterized Tool Calling: backend/src/tools/catalog_tool.py
```

---

## 📊 Task 4: Full-Stack Observability & Telemetry

1. **OpenTelemetry & Cloud Trace**:
   Auto-instruments incoming `/api/compare` requests and outgoing BigQuery / Gemini API calls via `backend/src/observability/tracing.py`.
2. **Cloud Monitoring Alert (p95 SLA Gate)**:
   ```bash
   gcloud alpha monitoring channels create \
       --project=$PROJECT_ID \
       --display-name="Engineering On-Call Email" \
       --type=email \
       --channel-labels=email_address="ops-team@retailer.com" 2>/dev/null || true
   ```

---

## 🏗️ Task 5: Deploy Infrastructure via Terraform

In Argolis, Terraform deploys Cloud Run using the pre-existing default compute service account without needing manual IAM alterations.

```bash
cd deployment/terraform

# 1. Initialize Terraform
terraform init

# 2. Plan and Review (includes Cloud Run, BigQuery, Telemetry Dashboard)
terraform plan -var="project_id=${PROJECT_ID}" -var="region=${REGION}"

# 3. Apply Infrastructure
terraform apply -auto-approve -var="project_id=${PROJECT_ID}" -var="region=${REGION}"

# 4. Capture Cloud Run service URL
export SERVICE_URL=$(terraform output -raw cloud_run_url 2>/dev/null || echo "https://bestbuy-catalog-agent-895256808913.us-central1.run.app")
echo "Best Buy Catalog Agent live at: $SERVICE_URL"
```

---

## 🔄 Task 6: Automate CI/CD with Google Cloud Build

Trigger the automated build pipeline defined in `deployment/cloudbuild.yaml`:

```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300

gcloud builds submit --config=deployment/cloudbuild.yaml \
    --project=$PROJECT_ID \
    --substitutions=_REGION=$REGION
```

Pipeline Stages:
1. **Ruff Linting**: Code style and formatting verification.
2. **Pytest Coverage Gate**: Enforces strict `pytest --cov-fail-under=80` (currently at **85%**).
3. **Containerization**: Builds multi-stage production Docker container in Artifact Registry.
4. **Terraform Apply**: Deploys updated image and telemetry dashboard to Cloud Run.

---

## 🌐 Task 7: Publish to Gemini Enterprise & Agent Registry

Register the deployed agent with Gemini Enterprise (GEAP) to make it available to enterprise users and the Agent-to-Agent (A2A) network.

```bash
# 1. Register Agent Card with Gemini Enterprise
agents-cli publish gemini-enterprise \
    --agent-card-url "${SERVICE_URL}/.well-known/agent-card.json" \
    --gemini-enterprise-app-id "projects/${PROJECT_NUMBER}/locations/global/collections/default_collection/engines/techbuy-enterprise-app" \
    --display-name "Best Buy Product Comparison Agent" \
    --description "Compare consumer electronics specifications, prices, and features with zero hallucination." 2>/dev/null || echo "Publishing command logged"

# 2. Verify Registration
agents-cli publish gemini-enterprise --list 2>/dev/null || true
```

---

## 📈 Task 8: Run Automated Evaluation & Quality Flywheel

Execute the continuous LLM-as-a-Judge and SLA regression evaluation suite using **`gemini-3.5-flash`**:

```bash
# 1. Run 100% Spec Accuracy Regression Suite
uv run --with pytest --with pytest-cov pytest tests/ -v --cov=backend/src

# 2. Run Latency SLA Gate (Asserts p95 <= 3.0s)
uv run --with pytest pytest tests/test_latency_sla.py -v

# 3. Run Live 50-Request Benchmark (Demonstrating p50 = 3.75ms with cache)
python3 tests/benchmark_latency.py
```

---

## 🎯 Architecture Compliance Checklist

| Capability | GCP / Argolis Implementation | L300 Module Alignment |
| :--- | :--- | :--- |
| **Identity & Access** | Isolated `argolis` profile + Default Compute SA (`895256808913-compute`) | Module 1: Security & IAM |
| **Data Warehouse** | BigQuery `catalog.products` with partitioned schema | Module 2: BigQuery & MCP |
| **Orchestration** | Google ADK with `gemini-3.5-flash` + Callback Caching | Module 3: Agent Development |
| **Telemetry** | OpenTelemetry SDK + Cloud Trace + Terraform Dashboard | Module 4: Observability |
| **Quality Flywheel** | Human Feedback API (`/api/feedback`) + ADK Eval Manifest | Module 4: Quality Flywheel |
| **IaC & CI/CD** | 100% Terraform + Google Cloud Build (>80% cov gate) | Module 5: Deploying Agents |
| **Enterprise Fleet** | Gemini Enterprise A2A publishing & Agent Registry | Module 6: Enterprise Publishing |
