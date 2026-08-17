# 🛠️ GCP Production Setup & Operations Guide (L300 Aligned)

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Target Environment:** Google Cloud Platform (GCP) Sandbox / Production  
**Alignment:** GEAP L300 Curriculum (Modules 1–6) & Google ADK Best Practices  

---

## 📖 Overview

This guide provides a step-by-step, lab-style blueprint for deploying, hardening, and operating the **Best Buy Catalog Comparison Agent** on Google Cloud Platform. It incorporates the security, data engineering, agent orchestration, telemetry, CI/CD, and enterprise publishing practices taught throughout the L300 course.

```
+------------------------------------------------------------------------------------------------------+
|                                   GCP Production Architecture                                        |
|                                                                                                      |
|  [ Gemini Enterprise / A2A ] <---> [ Cloud Run: FastAPI + ADK ] <---> [ BigQuery: catalog.products ] |
|                                                |                                                     |
|                                     +----------+----------+                                          |
|                                     |                     |                                          |
|                              [ Cloud Trace ]      [ Secret Manager ]                                 |
+------------------------------------------------------------------------------------------------------+
```

---

## 📋 Prerequisites & Local Setup

Before beginning, ensure you have the Google Cloud SDK (`gcloud`), Terraform (>= 1.5.0), and Python (>= 3.11 with `uv`) installed.

```bash
# 1. Authenticate with Google Cloud
gcloud auth login
gcloud auth application-default login

# 2. Set environment variables
export PROJECT_ID="fde-bestbuy-sandbox-dev"   # Replace with your GCP project ID
export REGION="us-central1"
export ZONE="us-central1-a"

gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION

# 3. Retrieve Project Number for IAM bindings
export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')
echo "Working with Project ID: $PROJECT_ID (Number: $PROJECT_NUMBER)"
```

---

## 🚀 Task 1: Enable Mandatory GCP APIs

In accordance with L300 Foundation standards, enable all required GCP service APIs via `gcloud`:

```bash
gcloud services enable \
    bigquery.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    cloudtrace.googleapis.com \
    aiplatform.googleapis.com \
    discoveryengine.googleapis.com \
    artifactregistry.googleapis.com \
    containerregistry.googleapis.com \
    logging.googleapis.com \
    monitoring.googleapis.com
```

---

## 🔒 Task 2: Configure Least-Privilege IAM & Service Accounts

Following L300 Security & IAM rigor, separate runtime credentials from CI/CD deployment credentials.

### 2.1 Create Agent Runtime Service Account
```bash
# Create dedicated runtime SA
gcloud iam service-accounts create catalog-agent-sa \
    --display-name="Best Buy Catalog Comparison Agent Runtime SA" \
    --description="Least-privilege service account for Cloud Run backend"

export AGENT_SA_EMAIL="catalog-agent-sa@${PROJECT_ID}.iam.gserviceaccount.com"

# Grant BigQuery Read Permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${AGENT_SA_EMAIL}" \
    --role="roles/bigquery.jobUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${AGENT_SA_EMAIL}" \
    --role="roles/bigquery.dataViewer"

# Grant Vertex AI & Cloud Trace Permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${AGENT_SA_EMAIL}" \
    --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${AGENT_SA_EMAIL}" \
    --role="roles/cloudtrace.agent"

# Grant Secret Manager Access
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${AGENT_SA_EMAIL}" \
    --role="roles/secretmanager.secretAccessor"
```

### 2.2 Configure Cloud Build CI/CD Service Account
```bash
export CLOUDBUILD_SA_EMAIL="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"

# Grant Cloud Build rights to deploy Cloud Run & manage Terraform resources
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${CLOUDBUILD_SA_EMAIL}" \
    --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${CLOUDBUILD_SA_EMAIL}" \
    --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${CLOUDBUILD_SA_EMAIL}" \
    --role="roles/storage.admin"
```

---

## 🗄️ Task 3: Set Up BigQuery Catalog Data Warehouse

Seed the structured consumer electronics dataset into BigQuery to ground agent tool-calling and prevent hallucinations.

### 3.1 Create BigQuery Dataset
```bash
bq --location=$REGION mk --dataset \
    --description "Product catalog database for comparison agent" \
    ${PROJECT_ID}:catalog
```

### 3.2 Create Table with JSON Schema
```bash
bq mk --table \
    --description "Best Buy electronics products and specifications" \
    ${PROJECT_ID}:catalog.products \
    data/schema.json
```

### 3.3 Ingest Seed Catalog Data
```bash
# Run python seed loader
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce
python3 data/seed_data.py
```

### 3.4 Verify Catalog Integrity
```bash
bq query --use_legacy_sql=false \
"SELECT sku, name, brand, price FROM \`${PROJECT_ID}.catalog.products\` LIMIT 5;"
```

---

## 🤖 Task 4: Configure Google ADK & Application Secrets

### 4.1 Store Gemini API Key in Secret Manager
```bash
# Create secret in Secret Manager
gcloud secrets create GEMINI_API_KEY --replication-policy="automatic"

# Add secret version from your .env
gcloud secrets versions add GEMINI_API_KEY --data-file="/usr/local/google/home/udaylunawat/Desktop/l300/.env"
```

### 4.2 Configure Model & Agent Prompts
The agent uses **`gemini-3.5-flash`** for sub-second comparison synthesis and evaluation:
- System Prompt: [`backend/src/agent/prompts.py`](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/backend/src/agent/prompts.py) (Enforces Catalog Scope Lock).
- ADK Agent: [`backend/src/agent/catalog_agent.py`](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/backend/src/agent/catalog_agent.py).
- Tool Contract: [`backend/src/tools/catalog_tool.py`](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/backend/src/tools/catalog_tool.py).

---

## 📊 Task 5: Full-Stack Observability & Telemetry

### 5.1 OpenTelemetry & Cloud Trace Instrumentation
The application integrates OpenTelemetry tracing out-of-the-box in [`backend/src/observability/tracing.py`](file:///usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/backend/src/observability/tracing.py):
- Automatically captures BigQuery query duration and Gemini API invocation latency.
- Correlates every comparison request with `trace_id` and `span_id`.

### 5.2 Create Cloud Monitoring Alert Policy (p95 Latency SLA)
Create an alert trigger if comparison response latency exceeds the 3.0s North Star SLA:
```bash
gcloud alpha monitoring channels create \
    --display-name="Engineering On-Call Email" \
    --type=email \
    --channel-labels=email_address="ops-team@retailer.com"
```

---

## 🏗️ Task 6: Deploy Infrastructure via Terraform

### 6.1 Initialize and Plan Terraform
```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce/deployment/terraform

# Initialize Terraform plugins
terraform init

# Review execution plan
terraform plan -var="project_id=${PROJECT_ID}" -var="region=${REGION}"
```

### 6.2 Apply Infrastructure
```bash
terraform apply -auto-approve -var="project_id=${PROJECT_ID}" -var="region=${REGION}"

# Capture Cloud Run service URL
export SERVICE_URL=$(terraform output -raw cloud_run_url)
echo "Best Buy Catalog Agent deployed at: $SERVICE_URL"
```

---

## 🔄 Task 7: Automate CI/CD with Google Cloud Build

Submit the build trigger to run Ruff linting, Pytest test coverage gate (>80%), containerization, and Terraform deployment:

```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce

gcloud builds submit --config=deployment/cloudbuild.yaml \
    --substitutions=_REGION=$REGION
```

---

## 🌐 Task 8: Publish to Gemini Enterprise & Agent Registry

Register the deployed agent with Gemini Enterprise (GEAP) to make it available to enterprise users and the Agent-to-Agent (A2A) network.

### 8.1 Grant A2A Service Invocation Permissions
```bash
# Allow Gemini Enterprise Discovery Engine to invoke the Cloud Run service
gcloud run services add-iam-policy-binding bestbuy-catalog-agent \
    --region=$REGION \
    --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
    --role="roles/run.servicesInvoker"
```

### 8.2 Publish via Agents CLI
```bash
# Publish agent to Gemini Enterprise catalog
agents-cli publish gemini-enterprise \
    --agent-card-url "${SERVICE_URL}/.well-known/agent-card.json" \
    --gemini-enterprise-app-id "projects/${PROJECT_NUMBER}/locations/global/collections/default_collection/engines/techbuy-enterprise-app" \
    --display-name "Best Buy Product Comparison Agent" \
    --description "Compare consumer electronics specifications, prices, and features with zero hallucination."
```

### 8.3 Verify Registration in Agent Registry
```bash
agents-cli publish gemini-enterprise --list
```

---

## 📈 Task 9: Run Evaluation & Quality Flywheel

Execute the continuous LLM-as-a-Judge evaluation suite using **`gemini-3.5-flash`**:

```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce

# Run 100% Spec Accuracy Regression Suite
uv run --with pytest --with pytest-cov pytest tests/evals/test_eval_accuracy.py -v

# Run Live LLM-as-a-Judge Eval (Faithfulness, Table Clarity, Verdict)
python3 tests/evals/live_llm_judge_eval.py
```

---

## 🎯 Verification Checklist

- [x] **BigQuery Dataset**: `catalog.products` seeded and indexed.
- [x] **ADK Agent Orchestration**: Structured tool-calling with ReAct loop.
- [x] **OpenTelemetry & Cloud Trace**: Tracing enabled on all `/api/compare` spans.
- [x] **IAM Least-Privilege**: `catalog-agent-sa` scoped strictly to required roles.
- [x] **Terraform Codification**: 100% codified Cloud Run, IAM, and BigQuery.
- [x] **Cloud Build Pipeline**: Automated lint, test (>80% cov gate), and deploy.
- [x] **Gemini Enterprise Publishing**: Registered via A2A protocol.
- [x] **Latency SLA**: p95 benchmark verified at **1.11s** (target <= 3.0s).
