# 🛠️ GCP Production & Argolis Operations Guide (L300 Aligned)

**Project:** Best Buy Catalog Comparison Agent (Capstone Project 5)  
**Target Environment:** Google Cloud Platform (GCP) / Argolis Self-Managed Org (`udaylunawat.altostrat.com`)  
**Alignment:** GEAP L300 Curriculum (Modules 1–6) & Google ADK Best Practices  

---

## 📖 Architecture Overview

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

## 🌐 Section 0: Argolis Self-Managed Organization Setup (`udaylunawat.altostrat.com`)

In an **Argolis Self-Managed Organization (SMO)**, governance follows a two-tier identity model:
1. **Super Admin Identity (`admin@udaylunawat.altostrat.com`)**: Owns the organization and $2,000 funding account. Used for project provisioning and IAM delegation.
2. **Developer User Identity (`udaylunawat@gcp.altostrat.com`)**: Your daily Google employee account added to the project with **Least-Privilege Developer Roles**.

---

### 0.1 Step 1: Create the Project as Super Admin (`admin@udaylunawat.altostrat.com`)

1. Open **[Google Cloud Console](https://console.cloud.google.com/)** logged in as **`admin@udaylunawat.altostrat.com`**.
2. Select Organization: **`udaylunawat.altostrat.com`**.
3. Click **NEW PROJECT**:
   * **Project Name**: `Best Buy Catalog Agent`
   * **Project ID**: `bestbuy-catalog-agent`
   * **Billing Account**: Select your `$2,000` Argolis Billing Account.
4. Click **CREATE**.

---

### 0.2 Step 2: Grant Least-Privilege IAM Roles to Developer (`udaylunawat@gcp.altostrat.com`)

In Cloud Console (or Cloud Shell logged in as Admin):
1. Navigate to **IAM & Admin** $\to$ **IAM** in project `bestbuy-catalog-agent`.
2. Click **GRANT ACCESS**:
   * **New Principals**: `udaylunawat@gcp.altostrat.com`
   * **Assign Roles**:
     - `roles/bigquery.admin` (BigQuery Administrator)
     - `roles/run.admin` (Cloud Run Administrator)
     - `roles/artifactregistry.admin` (Artifact Registry Admin)
     - `roles/secretmanager.admin` (Secret Manager Admin)
     - `roles/iam.serviceAccountUser` (Service Account User)
     - `roles/cloudbuild.builds.editor` (Cloud Build Editor)
     - `roles/serviceusage.serviceUsageConsumer` (Service Usage Consumer)
     - `roles/monitoring.editor` (Monitoring Editor)
3. Click **SAVE**.

---

### 0.3 Step 3: Configure Developer Terminal (`udaylunawat@gcp.altostrat.com`)

In your local workstation terminal:

```bash
# 1. Switch gcloud configuration to argolis
gcloud config configurations activate argolis

# 2. Set active project and quota project
export PROJECT_ID="bestbuy-catalog-agent"
export REGION="us-central1"
export ZONE="us-central1-a"

gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE

# 3. Authenticate Application Default Credentials (ADC)
gcloud auth application-default login
gcloud auth application-default set-quota-project $PROJECT_ID

echo "Connected to Project: $PROJECT_ID on user udaylunawat@gcp.altostrat.com"
```

---

## 🚀 Task 1: Bootstrap BigQuery & Application Secrets

Execute the automated, safe bootstrap script:

```bash
cd /usr/local/google/home/udaylunawat/Desktop/l300/capstone/project_5_ecommerce

./scripts/bootstrap_gcp.sh
```

What this script does:
1. Enables required Google Cloud APIs (`bigquery.googleapis.com`, `run.googleapis.com`, `cloudbuild.googleapis.com`, `secretmanager.googleapis.com`, `cloudtrace.googleapis.com`, `aiplatform.googleapis.com`).
2. Creates BigQuery dataset `catalog` in `us-central1`.
3. Creates table `catalog.products` using `data/schema.json`.
4. Ingests the Best Buy electronics dataset via `data/seed_data.py`.
5. Uploads `GEMINI_API_KEY` from `.env` to Google Secret Manager.

---

## 🏗️ Task 2: Deploy to Google Cloud Run

Execute the automated deployment pipeline:

```bash
./scripts/deploy.sh
```

Pipeline Steps:
1. **Pytest Coverage Gate**: Runs all 27 unit, integration, and SLA tests enforcing $\ge 80\%$ code coverage (achieving **85.43%**).
2. **Container Build & Deploy**: Builds the multi-stage Docker container and deploys to **Google Cloud Run** with concurrency=40 and 1GiB memory.
3. **Live Health Probe**: Probes `${SERVICE_URL}/healthz` to verify zero-downtime startup.
4. **Output Table**: Prints all interactive URLs (Web App, Swagger UI, A2A Agent Card, Cloud Console).

---

## 🧹 Task 3: Safe Rollback & Teardown

If you need to tear down sandbox resources:

```bash
./scripts/teardown_gcp.sh
```

Prompts for confirmation and cleanly removes Cloud Run services, BigQuery datasets, and Secret Manager keys.

---

## 🎯 Architecture Compliance Matrix

| Capability | Implementation | L300 Module Alignment |
| :--- | :--- | :--- |
| **Governance & IAM** | SMO `udaylunawat.altostrat.com` + Least-Privilege RBAC | Module 1: Security & IAM |
| **Data Warehouse** | BigQuery `catalog.products` with partitioned schema | Module 2: BigQuery & MCP |
| **Orchestration** | Google ADK with `gemini-3.5-flash` + Callback Caching | Module 3: Agent Development |
| **Telemetry** | OpenTelemetry SDK + Cloud Trace + Monitoring Dashboard | Module 4: Observability |
| **Quality Flywheel** | Human Feedback API (`/api/feedback`) + ADK Eval Manifest | Module 4: Quality Flywheel |
| **IaC & CI/CD** | 100% Terraform + Google Cloud Build (>80% cov gate) | Module 5: Deploying Agents |
| **Enterprise Fleet** | Gemini Enterprise A2A publishing & Agent Registry | Module 6: Enterprise Publishing |
